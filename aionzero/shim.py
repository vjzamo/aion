"""shim.py — endpoint OpenAI-compatible que sirve el resolvedor ZERO.

Mandato de compatibilidad universal (ADR-014): cualquier app/SDK que hable
el protocolo OpenAI (OpenAI, DeepSeek, vLLM, Ollama, LM Studio, LangChain,
curl, ...) puede manejar un store AION ZERO SIN adaptación: apunta su
base_url al shim y envía mensajes estructurales. El shim es determinista
(y no es un LLM): responde con coste de API cero.

Endpoints:
  GET  /v1/models            → lista "zero/store" (descubrimiento SDK)
  POST /v1/chat/completions  → respuesta con forma chat.completion

Protocolo estructural (contenido del último mensaje user, como JSON):
  {"ops": [...]}                          → aplica el lote → applied/results/error/schemas
  {"call": {"name"|"hash": ..., "args": [...]}}  → ejecuta → {"value": ...}
  {"query": {"name"|"hash": ...}}         → esquema (nunca el cuerpo)
  {"list": true}                          → superficies disponibles

Cualquier contenido que no sea JSON estructural recibe un error honesto
(`non_structural`): el shim no finge generación. Los errores de ops son
estructurados {code, message, repair} y viajan en el content (HTTP 200)
para que el bucle de reparación del app-LLM los consuma; solo los errores
de transporte (body no-JSON) son HTTP 400.

Ejecutar:
  python3 -m aionzero.shim --port 8765 [--base ruta_modulo.aion]

Tests (servidor local, sin red externa):
  python3 -m pytest aionzero/test_shim.py -q
"""
import argparse
import json
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .store import HashStore
from .ops import apply_ops

MODEL_ID = "zero/store"


class ZeroState:
    """Estado compartido del shim: un HashStore + contador determinista de ids."""

    def __init__(self, base_src: str | None = None):
        self.lock = threading.Lock()
        self.store = HashStore()
        self.n = 0
        if base_src:
            self.store.load_as_units(base_src)

    def next_id(self) -> str:
        with self.lock:
            self.n += 1
            return f"chatcmpl-zero-{self.n:06d}"


def dispatch(state: ZeroState, content: str) -> dict:
    """Interpreta el protocolo estructural. SIEMPRE devuelve un dict JSON-able
    con 'ok' y, si falla, 'error' estructurado {code, message, repair}."""
    try:
        msg = json.loads(content)
    except Exception:  # noqa: BLE001
        return {"ok": False, "error": {
            "code": "non_structural",
            "message": ("el shim ZERO es determinista: no es un LLM ni genera "
                        "texto. Envía el protocolo estructural como JSON."),
            "repair": ("contenido = JSON: {\"ops\":[...]} | {\"call\":{name|hash,args}} "
                       "| {\"query\":{name|hash}} | {\"list\":true}")}}
    if not isinstance(msg, dict):
        return {"ok": False, "error": {
            "code": "non_structural", "message": "el mensaje debe ser un objeto JSON",
            "repair": "envía un objeto con una de las claves del protocolo"}}

    with state.lock:
        if "ops" in msg:
            ops = msg["ops"]
            if not isinstance(ops, list):
                return {"ok": False, "error": {
                    "code": "bad_ops", "message": "'ops' debe ser una lista",
                    "repair": '{"ops": [{"op": "add", "src": "..."}]}'}}
            r = apply_ops(state.store, ops)
            out = {"ok": r["ok"], "schemas": state.store.available()}
            if r["ok"]:
                out["results"] = r.get("results")
            else:
                out["error"] = r.get("error")
            return out
        if "call" in msg:
            c = msg["call"]
            op = {"op": "call"}
            for k in ("name", "hash"):
                if k in c:
                    op[k] = c[k]
            op["args"] = c.get("args", [])
            r = apply_ops(state.store, [op])
            if not r["ok"]:
                return {"ok": False, "error": r.get("error")}
            return {"ok": True, "value": r["results"][0]["value"]}
        if "query" in msg:
            q = msg["query"]
            op = {"op": "query"}
            for k in ("name", "hash"):
                if k in q:
                    op[k] = q[k]
            r = apply_ops(state.store, [op])
            if not r["ok"]:
                return {"ok": False, "error": r.get("error")}
            # la op query devuelve el esquema directamente (name/schema/hash)
            return {"ok": True, "schema": {k: v for k, v in r["results"][0].items()
                                           if k in ("name", "schema", "hash")}}
        if msg.get("list") is True:
            return {"ok": True, "schemas": state.store.available()}
    return {"ok": False, "error": {
        "code": "unknown_request",
        "message": "el objeto JSON no contiene ops/call/query/list",
        "repair": "usa una de las claves del protocolo estructural"}}


def chat_response(state: ZeroState, content: str) -> dict:
    """Envuelve el resultado del dispatch con la FORMA OpenAI chat.completion.
    usage en 0: el shim computation local no consume tokens de API (honesto)."""
    try:
        out = dispatch(state, content)
    except Exception as e:  # noqa: BLE001  (mensaje malformado → error estructurado)
        out = {"ok": False, "error": {
            "code": "malformed_request",
            "message": f"{type(e).__name__}: {e}",
            "repair": "revisa la forma: {\"call\":{\"name\":...,\"args\":[...]}}"}}
    return {
        "id": state.next_id(),
        "object": "chat.completion",
        "created": int(time.time()),
        "model": MODEL_ID,
        "choices": [{"index": 0,
                     "message": {"role": "assistant",
                                 "content": json.dumps(out, ensure_ascii=False)},
                     "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }


def make_handler(state: ZeroState):
    class ShimHandler(BaseHTTPRequestHandler):
        def _send(self, code: int, obj: dict):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):  # noqa: N802
            if self.path.rstrip("/") in ("/v1/models", "/models"):
                self._send(200, {"object": "list", "data": [
                    {"id": MODEL_ID, "object": "model",
                     "owned_by": "aion-zero", "created": 0}]})
            else:
                self._send(404, {"error": {"message": f"ruta {self.path} no existe",
                                           "type": "not_found"}})

        def do_POST(self):  # noqa: N802
            if self.path.rstrip("/") not in ("/v1/chat/completions", "/chat/completions"):
                self._send(404, {"error": {"message": f"ruta {self.path} no existe",
                                           "type": "not_found"}})
                return
            try:
                n = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(n) or b"{}")
            except Exception:  # noqa: BLE001
                self._send(400, {"error": {"message": "body no es JSON válido",
                                           "type": "invalid_request_error",
                                           "code": "bad_body"}})
                return
            messages = body.get("messages") or []
            user_msgs = [m.get("content", "") for m in messages
                         if isinstance(m, dict) and m.get("role") == "user"]
            if not user_msgs:
                self._send(400, {"error": {"message": "sin mensaje user",
                                           "type": "invalid_request_error",
                                           "code": "no_user_message"}})
                return
            self._send(200, chat_response(state, user_msgs[-1]))

        def log_message(self, *args):  # silencio en tests/uso local
            pass

    return ShimHandler


class _ZeroServer(ThreadingHTTPServer):
    """Backlog amplio: el relevo multiagente (E5) y las apps paralelas no
    deben desbordar el queue por defecto (5) y recibir connection-reset."""
    request_queue_size = 64
    daemon_threads = True


def make_server(host: str = "127.0.0.1", port: int = 0,
                base_src: str | None = None):
    """Crea el servidor (puerto 0 = efímero). Devuelve (server, thread, state)."""
    state = ZeroState(base_src)
    srv = _ZeroServer((host, port), make_handler(state))
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, t, state


def main():
    ap = argparse.ArgumentParser(description="shim OpenAI-compatible de AION ZERO")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--base", help="módulo AION base a cargar (.aion) al arrancar")
    a = ap.parse_args()
    base_src = None
    if a.base:
        from pathlib import Path
        base_src = Path(a.base).read_text(encoding="utf-8")
    state = ZeroState(base_src)
    srv = _ZeroServer((a.host, a.port), make_handler(state))
    n_defs = len(state.store.available())
    print(f"AION ZERO shim en http://{a.host}:{srv.server_address[1]}/v1 "
          f"(modelos: {MODEL_ID}; defs base: {n_defs}; coste API: 0)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()