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
  {"telemetry": true}                     → contadores de la sesión (changelog XIV)

Cualquier contenido que no sea JSON estructural recibe un error honesto
(`non_structural`): el shim no finge generación. Los errores de ops son
estructurados {code, message, repair} y viajan en el content (HTTP 200)
para que el bucle de reparación del app-LLM los consuma; solo los errores
de transporte (body no-JSON) son HTTP 400.

Ejecutar:
  python3 -m aionzero.shim --port 8765 [--base ruta_modulo.aion]
                                 [--snapshot ruta.json] [--persist ruta.json]
  --snapshot restaura el store al arrancar (excluyente con --base);
  --persist guarda un snapshot tras cada lote {"ops":[...]} exitoso
  (best-effort: si falla el IO, la respuesta ok lleva "persist_error").

Tests (servidor local, sin red externa):
  python3 -m pytest aionzero/test_shim.py aionzero/test_shim_snapshot.py -q
"""
import argparse
import ipaddress
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .store import HashStore
from .ops import apply_ops
from .snapshot import load_snapshot, save_snapshot_file

MODEL_ID = "zero/store"

# Revisión XLIII — el shim NO autentica. Dos reglas cierran el vector del
# navegador (una página web dirigiendo el shim del usuario):
#  - `Origin` solo lo envían los navegadores → se rechaza siempre. El shim es
#    para SDKs y clientes locales; las respuestas no llevan CORS, así que un
#    navegador no podía leerlas de todos modos.
#  - con bind de loopback, `Host` debe ser un literal IP o `localhost`: tras un
#    DNS rebinding el `Host` sigue siendo el dominio del atacante.
# Un bind que no es de loopback es exposición explícita: se avisa y no se
# valida `Host` (los contenedores hablan por nombre de servicio).
MAX_BODY_BYTES = 32 * 1024 * 1024   # coherente con el tope de trama del servidor MCP


def _host_is_local(host_header: str) -> bool:
    """`Host` de una petición dirigida a esta máquina: literal IP o localhost,
    con puerto opcional. Un nombre de dominio nunca lo es."""
    if not host_header:
        return True                      # HTTP/1.0 sin Host
    hostname = host_header
    if hostname.startswith("["):         # [::1]:8765
        hostname = hostname[1:].split("]", 1)[0]
    elif hostname.count(":") == 1:
        hostname = hostname.split(":", 1)[0]
    hostname = hostname.strip("[]").lower()
    if hostname == "localhost":
        return True
    try:
        ipaddress.ip_address(hostname)
        return True
    except ValueError:
        return False


def _binds_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host.strip("[]")).is_loopback
    except ValueError:
        return False


def exposure_warning(host: str) -> str | None:
    """Aviso para un bind que no es de loopback; None si solo escucha en local."""
    if _binds_loopback(host):
        return None
    return (f"ADVERTENCIA: el shim escucha en {host} SIN autenticación: cualquier equipo "
            "que alcance el puerto puede modificar el store y ejecutar definiciones. "
            "Úsalo solo en una red de confianza.")

# contadores de telemetría por sesión (changelog XIV, in-memory y honestos)
_TELEMETRY_KEYS = ("requests", "ops_valid", "ops_invalid", "calls",
                   "calls_valid", "queries", "queries_valid", "lists",
                   "non_structural", "unknown_request")


class ZeroState:
    """Estado compartido del shim: un HashStore + contador determinista de ids
    + telemetría de la sesión (changelog XIV)."""

    def __init__(self, base_src: str | None = None,
                 snapshot_data: str | None = None,
                 persist_path: str | None = None):
        if base_src and snapshot_data:
            raise ValueError("base_src y snapshot_data son excluyentes")
        self.lock = threading.RLock()  # reentrante: bump() se llama bajo lock
        self.store = (load_snapshot(snapshot_data) if snapshot_data
                      else HashStore())
        self.n = 0
        self.persist_path = persist_path
        self.telemetry = {k: 0 for k in _TELEMETRY_KEYS}
        if base_src:
            self.store.load_as_units(base_src)

    def next_id(self) -> str:
        with self.lock:
            self.n += 1
            return f"chatcmpl-zero-{self.n:06d}"

    def bump(self, key: str) -> None:
        with self.lock:
            self.telemetry[key] += 1


def dispatch(state: ZeroState, content: str) -> dict:
    """Interpreta el protocolo estructural. SIEMPRE devuelve un dict JSON-able
    con 'ok' y, si falla, 'error' estructurado {code, message, repair}."""
    state.bump("requests")
    try:
        msg = json.loads(content)
    except Exception:  # noqa: BLE001
        state.bump("non_structural")
        return {"ok": False, "error": {
            "code": "non_structural",
            "message": ("el shim ZERO es determinista: no es un LLM ni genera "
                        "texto. Envía el protocolo estructural como JSON."),
            "repair": ("contenido = JSON: {\"ops\":[...]} | {\"call\":{name|hash,args}} "
                       "| {\"query\":{name|hash}} | {\"list\":true} | "
                       "{\"telemetry\":true}")}}
    if not isinstance(msg, dict):
        state.bump("non_structural")
        return {"ok": False, "error": {
            "code": "non_structural", "message": "el mensaje debe ser un objeto JSON",
            "repair": "envía un objeto con una de las claves del protocolo"}}

    with state.lock:
        if "ops" in msg:
            ops = msg["ops"]
            if not isinstance(ops, list):
                state.bump("ops_invalid")
                return {"ok": False, "error": {
                    "code": "bad_ops", "message": "'ops' debe ser una lista",
                    "repair": '{"ops": [{"op": "add", "src": "..."}]}'}}
            r = apply_ops(state.store, ops)
            out = {"ok": r["ok"], "schemas": state.store.available()}
            if r["ok"]:
                state.bump("ops_valid")
                out["results"] = r.get("results")
                # persistencia best-effort (changelog XIV): el lote YA aplicado
                # no se revierte; un fallo de IO se reporta, no se oculta.
                if state.persist_path:
                    try:
                        save_snapshot_file(state.persist_path, state.store)
                    except Exception as e:  # noqa: BLE001
                        out["persist_error"] = f"{type(e).__name__}: {e}"
            else:
                state.bump("ops_invalid")
                out["error"] = r.get("error")
            return out
        if "call" in msg:
            c = msg["call"]
            op = {"op": "call"}
            for k in ("name", "hash"):
                if k in c:
                    op[k] = c[k]
            op["args"] = c.get("args", [])
            state.bump("calls")
            r = apply_ops(state.store, [op])
            if not r["ok"]:
                return {"ok": False, "error": r.get("error")}
            state.bump("calls_valid")
            return {"ok": True, "value": r["results"][0]["value"]}
        if "query" in msg:
            q = msg["query"]
            op = {"op": "query"}
            for k in ("name", "hash"):
                if k in q:
                    op[k] = q[k]
            state.bump("queries")
            r = apply_ops(state.store, [op])
            if not r["ok"]:
                return {"ok": False, "error": r.get("error")}
            state.bump("queries_valid")
            # la op query devuelve el esquema directamente (name/schema/hash)
            return {"ok": True, "schema": {k: v for k, v in r["results"][0].items()
                                           if k in ("name", "schema", "hash")}}
        if msg.get("list") is True:
            state.bump("lists")
            return {"ok": True, "schemas": state.store.available()}
        if msg.get("telemetry") is True:
            return {"ok": True, "telemetry": dict(state.telemetry)}
    state.bump("unknown_request")
    return {"ok": False, "error": {
        "code": "unknown_request",
        "message": "el objeto JSON no contiene ops/call/query/list/telemetry",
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


def make_handler(state: ZeroState, loopback_only: bool = True):
    """`loopback_only=False` solo tiene sentido cuando el bind no es de loopback
    (exposición explícita): entonces no se valida `Host`."""
    class ShimHandler(BaseHTTPRequestHandler):
        timeout = 60                      # un cliente lento no retiene un hilo para siempre

        def _send(self, code: int, obj: dict):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _reject_browser(self) -> bool:
            """403 si la petición viene de un navegador o de un dominio ajeno."""
            code = None
            if self.headers.get("Origin"):
                code = "forbidden_origin"
            elif loopback_only and not _host_is_local(self.headers.get("Host", "")):
                code = "forbidden_host"
            if code is None:
                return False
            self._send(403, {"error": {
                "message": "el shim es un servicio local sin autenticación: no acepta "
                           "peticiones de navegador ni con Host ajeno",
                "type": "permission_error", "code": code}})
            return True

        def do_GET(self):  # noqa: N802
            if self._reject_browser():
                return
            if self.path.rstrip("/") in ("/v1/models", "/models"):
                self._send(200, {"object": "list", "data": [
                    {"id": MODEL_ID, "object": "model",
                     "owned_by": "aion-zero", "created": 0}]})
            else:
                self._send(404, {"error": {"message": f"ruta {self.path} no existe",
                                           "type": "not_found"}})

        def do_POST(self):  # noqa: N802
            if self._reject_browser():
                return
            if self.path.rstrip("/") not in ("/v1/chat/completions", "/chat/completions"):
                self._send(404, {"error": {"message": f"ruta {self.path} no existe",
                                           "type": "not_found"}})
                return
            # Tope ANTES de leer: no se reserva memoria ni se espera el cuerpo.
            try:
                n = int(self.headers.get("Content-Length", 0))
            except ValueError:
                n = -1
            if n < 0:
                self._send(400, {"error": {"message": "Content-Length inválido",
                                           "type": "invalid_request_error",
                                           "code": "bad_content_length"}})
                return
            if n > MAX_BODY_BYTES:
                self._send(413, {"error": {"message": f"body mayor que {MAX_BODY_BYTES} bytes",
                                           "type": "invalid_request_error",
                                           "code": "body_too_large"}})
                return
            try:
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
                base_src: str | None = None,
                snapshot_data: str | None = None,
                persist_path: str | None = None):
    """Crea el servidor (puerto 0 = efímero). Devuelve (server, thread, state)."""
    state = ZeroState(base_src, snapshot_data, persist_path)
    srv = _ZeroServer((host, port), make_handler(state, _binds_loopback(host)))
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, t, state


def main():
    ap = argparse.ArgumentParser(description="shim OpenAI-compatible de AION ZERO")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--base", help="módulo AION base a cargar (.aion) al arrancar")
    ap.add_argument("--snapshot", help="snapshot aionzero-snapshot/v1 a restaurar "
                                       "al arrancar (excluyente con --base)")
    ap.add_argument("--persist", help="guardar snapshot tras cada lote ops exitoso")
    a = ap.parse_args()
    if a.base and a.snapshot:
        ap.error("--base y --snapshot son excluyentes")
    base_src = None
    snapshot_data = None
    if a.base:
        from pathlib import Path
        base_src = Path(a.base).read_text(encoding="utf-8")
    if a.snapshot:
        from pathlib import Path
        snapshot_data = Path(a.snapshot).read_text(encoding="utf-8")
    aviso = exposure_warning(a.host)
    if aviso:
        print(aviso, file=sys.stderr, flush=True)
    state = ZeroState(base_src, snapshot_data, a.persist)
    srv = _ZeroServer((a.host, a.port), make_handler(state, _binds_loopback(a.host)))
    n_defs = len(state.store.available())
    origen = (f"snapshot: {a.snapshot}" if a.snapshot
              else f"base: {a.base}" if a.base else "vacío")
    print(f"AION ZERO shim en http://{a.host}:{srv.server_address[1]}/v1 "
          f"(modelos: {MODEL_ID}; defs: {n_defs}; store: {origen}; "
          f"persist: {a.persist or 'no'}; coste API: 0)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()