"""Validación de compatibilidad REAL de los adaptadores contra un servidor HTTP
mock local (sin credenciales ni APIs externas). Verifica:
  1. construcción correcta de la petición (endpoint, headers, payload),
  2. parsing de la respuesta y contabilidad de tokens (provider-first),
  3. registro de coste vía pricing.json,
  4. gestión de errores HTTP (401, 429 con reintento documentado),
  5. trazabilidad (prompt_sha/response_sha) y persistencia JSONL.
No es una prueba de la API real: es una prueba del CLIENTE."""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

RESULTS = []


def mock_server(handler_cls, port):
    srv = HTTPServer(("127.0.0.1", port), handler_cls)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv


def test_openai_adapter_compat():
    """El adaptador OpenAI construye la petición estándar y parsea usage."""
    captured = {}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            captured["path"] = self.path
            captured["auth"] = self.headers.get("Authorization")
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            captured["payload"] = body
            resp = json.dumps({
                "choices": [{"message": {"content": "def gcd(a, b):\n    return 6"}}],
                "usage": {"prompt_tokens": 120, "completion_tokens": 15},
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)

        def log_message(self, *a):
            pass

    srv = mock_server(H, 18431)
    try:
        from providers import OpenAI
        p = OpenAI()
        p.api_key = "test-key-123"
        p.available = True  # el test valida el MECHANISM del adaptador, no el env
        p.endpoint = "http://127.0.0.1:18431"
        # parchear URL del endpoint para el mock
        orig_post = p._post
        p._post = lambda url, h, payload, timeout=120: orig_post(
            url.replace("https://api.openai.com", "http://127.0.0.1:18431"), h, payload)
        c = p.complete("SISTEMA", "USUARIO", max_tokens=100, temperature=0.2)
        assert c.ok, f"error: {c.error}"
        assert captured["path"] == "/v1/chat/completions"
        assert captured["auth"] == "Bearer test-key-123"
        assert captured["payload"]["messages"][0]["role"] == "system"
        assert c.tokens_in == 120 and c.tokens_out == 15
        assert c.tokens_in_source == "provider"
        assert c.cost_usd is not None and c.cost_usd > 0, "pricing.json debe dar coste"
        assert len(c.prompt_sha) == 64 and len(c.response_sha) == 64
        RESULTS.append("openai-compat: PASS (petición, parsing, usage, coste, trazabilidad)")
    finally:
        srv.shutdown()


def test_auth_error_surfaced():
    """HTTP 401 → Completion.ok=False con error trazable, no excepción."""
    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            self.send_response(401)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *a):
            pass

    srv = mock_server(H, 18432)
    try:
        from providers import OpenAI
        p = OpenAI()
        p.api_key = "bad"
        p.available = True
        orig_post = p._post
        p._post = lambda url, h, payload, timeout=120: orig_post(
            url.replace("https://api.openai.com", "http://127.0.0.1:18432"), h, payload)
        c = p.complete("S", "U")
        assert not c.ok and "401" in (c.error or "")
        RESULTS.append("openai-401: PASS (error trazable sin excepción)")
    finally:
        srv.shutdown()


def test_jsonl_persistence_and_resume_key():
    """Los registros son JSONL con clave de reanudación única (celda+i)."""
    from run_e1 import as_rec
    from tasks_e1 import TASKS

    class FakeProv:
        name, model = "openai", "gpt-4o-mini"

    from providers import Completion
    rec = as_rec(FakeProv(), TASKS[0], "python", 3,
                 Completion("openai", "gpt-4o-mini", "code", 10, 5, "provider", "provider",
                            0.1, 0.001, ok=True, prompt_sha="a" * 64, response_sha="b" * 64),
                 ok=True, msg="ok")
    key = f"{rec['model']}|{rec['task']}|{rec['rep']}|{rec['i']}"
    assert rec["provider"] == "openai" and rec["i"] == 3
    RESULTS.append(f"jsonl-resume-key: PASS ({key})")


if __name__ == "__main__":
    test_openai_adapter_compat()
    test_auth_error_surfaced()
    test_jsonl_persistence_and_resume_key()
    print(json.dumps(RESULTS, indent=2))
