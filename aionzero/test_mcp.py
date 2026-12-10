"""Tests del servidor MCP de AION INTEROP (aionzero/mcp_server.py) — F7 slice 1.

E2E MCP REAL vía subprocess (stdio JSON-RPC line-delimited, sin red).
Divulgado (criterio de honestidad de XXV): se prueba contra un cliente propio
que habla el protocolo estándar MCP — el entorno no tiene cliente MCP de
escritorio real; la compatibilidad con clientes de terceros queda NO probada
aquí y se declara como tal.

Cubre: M1 (handshake/tools/call/ping), M2 (identidad transporte↔biblioteca en
los 39 corpus reales de E5), M4 (cero dependencias externas por inspección de
fuente).
"""
import ast as _ast
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from aionzero import mcp_server
from aionzero.intake import verify

REPO = Path(__file__).resolve().parents[1]
E5_RAW = REPO / "experiments" / "e15" / "results" / "e5_real_raw.jsonl"


class McpSession:
    """Cliente mínimo del protocolo MCP estándar sobre stdio."""

    def __init__(self, seed=None):
        """`seed` fija PYTHONHASHSEED del servidor: permite comparar dos
        servidores con semillas de hash DISTINTAS (revisión XLIII)."""
        env = dict(os.environ, PYTHONHASHSEED=seed) if seed is not None else None
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "aionzero.mcp_server"],
            cwd=str(REPO), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", env=env)
        self._id = 0

    def call(self, method, params=None):
        self._id += 1
        msg = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            msg["params"] = params
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        assert line, "el servidor cerró el stream inesperadamente"
        return json.loads(line)

    def notify(self, method):
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method}) + "\n")
        self.proc.stdin.flush()

    def raw(self, line):
        self.proc.stdin.write(line + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            self.proc.wait(timeout=5)
        except Exception:  # noqa: BLE001
            self.proc.kill()


@pytest.fixture()
def session():
    s = McpSession(seed="0")  # semilla fija: comparaciones deterministas (XLIII)
    init = s.call("initialize", {"protocolVersion": "2024-11-05",
                                 "capabilities": {},
                                 "clientInfo": {"name": "aion-test", "version": "0"}})
    yield s, init
    s.close()


# ------------------------------------------------------------- M1: protocolo

def test_m1_handshake_tools_call_ping(session):
    s, init = session
    res = init["result"]
    assert res["protocolVersion"] == "2024-11-05"  # negociación: eco del cliente
    assert res["serverInfo"]["name"] == "aion-interop"
    assert res["capabilities"]["tools"]
    s.notify("notifications/initialized")  # notificación: sin respuesta

    tl = s.call("tools/list")["result"]["tools"]
    assert {t["name"] for t in tl} == {"verify_artifact", "canonicalize_artifact"}
    for t in tl:
        assert t["inputSchema"]["type"] == "object"
        assert "text" in t["inputSchema"]["properties"]
        assert t["inputSchema"]["required"] == ["text"]

    tc = s.call("tools/call", {"name": "verify_artifact",
                               "arguments": {"text": "def f():\n    return 1"}})
    assert tc["result"]["isError"] is False
    payload = json.loads(tc["result"]["content"][0]["text"])
    assert payload["class"] == "python" and payload["ok"] is True
    assert len(payload["hash"]) == 64

    tc2 = s.call("tools/call", {"name": "canonicalize_artifact",
                                "arguments": {"text": '{"b": 1, "a": 2}'}})
    p2 = json.loads(tc2["result"]["content"][0]["text"])
    assert p2["ok"] is True and p2["canonical"] == '{"a":2,"b":1}'

    assert s.call("ping")["result"] == {}  # la sesión sigue íntegra


# ------------------------------------------------- M2: identidad corpus real

def _served(s, text):
    r = s.call("tools/call", {"name": "verify_artifact", "arguments": {"text": text}})
    return json.loads(r["result"]["content"][0]["text"])


def _seeded_session(seed):
    s = McpSession(seed=seed)
    s.call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                          "clientInfo": {"name": "aion-test", "version": "0"}})
    return s


def test_m2_verdict_is_independent_of_process_hash_seed():
    """El mismo texto, servido por dos procesos con PYTHONHASHSEED distinto y
    verificado en este proceso, debe dar el MISMO veredicto byte a byte.

    Medido antes del arreglo (XLIII): el núcleo congelado daba «[t2] ~ i64» con
    semilla 0 y «[t3] ~ i64» con semilla 7 para esta sonda; en el corpus E5,
    «[t137]» frente a «[t138]». Comparar contra UN servidor con semilla aleatoria
    solo habría detectado el defecto la mitad de las veces: aquí las semillas
    están fijadas y son distintas, así que el test es determinista también al
    fallar (verificado por mutación: con intake._stable_ids desactivado, falla).
    """
    from aionzero.test_intake import PROBE_TVAR_SRC
    a, b = _seeded_session("0"), _seeded_session("7")
    try:
        expected = verify(PROBE_TVAR_SRC)
        assert "[t1] ~" in expected["error"]["message"]  # la sonda llegó
        assert _served(a, PROBE_TVAR_SRC) == _served(b, PROBE_TVAR_SRC) == expected
    finally:
        a.close()
        b.close()


@pytest.mark.skipif(not E5_RAW.exists(), reason="corpus E5 no disponible")
def test_m2_corpus_identity_transport_vs_library(session):
    s, _ = session
    rows = [json.loads(l) for l in E5_RAW.read_text(encoding="utf-8").splitlines()
            if l.strip()]
    texts = [r["response_text"] for r in rows if r.get("response_text")]
    assert len(texts) == 39  # corpus real pre-registrado (XXIV/XXV)
    other = _seeded_session("7")
    try:
        for t in texts:
            expected = verify(t)
            # Comparación EXACTA, sin normalizar. Hasta la revisión XLIII este
            # test reescribía los IDs «[tNNN]» antes de comparar y su docstring
            # afirmaba que, a historial igual, el veredicto era determinista
            # entre procesos: FALSO medido. La capa operativa renumera esos IDs
            # (intake._stable_ids); el segundo servidor fuerza otra semilla.
            # Primero servidor(0) contra servidor(7): con el defecto presente
            # difieren SIEMPRE (semillas fijas y distintas), no la mitad de las veces.
            assert _served(s, t) == _served(other, t), "el veredicto depende de la semilla"
            assert _served(s, t) == expected, "transporte ≠ biblioteca"
    finally:
        other.close()


# ------------------------------------------------------- errores sin crash

def test_mcp_error_paths_never_kill_session(session):
    s, _ = session
    r1 = s.call("tools/call", {"name": "no_existe", "arguments": {"text": "x"}})
    assert r1["error"]["code"] == -32602
    r2 = s.call("tools/call", {"name": "verify_artifact", "arguments": {}})
    assert r2["error"]["code"] == -32602
    r3 = s.call("metodo_inexistente")
    assert r3["error"]["code"] == -32601
    r4 = s.raw("esto no es json {{{")
    assert r4["error"]["code"] == -32700 and r4["id"] is None
    assert s.call("ping")["result"] == {}  # sesión íntegra tras los 4 errores


# ------------------------------------------------------------- M4: cero deps

def test_m4_server_only_stdlib_and_aionzero_imports():
    src = (REPO / "aionzero" / "mcp_server.py").read_text(encoding="utf-8")
    tree = _ast.parse(src)
    roots = set()
    for node in _ast.walk(tree):
        if isinstance(node, _ast.Import):
            roots.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, _ast.ImportFrom):
            if node.level == 0 and node.module:
                roots.add(node.module.split(".")[0])
    assert roots <= {"json", "sys", "aionzero"}, f"dependencia externa: {roots}"


# ------------------------------------------------- AH1 guarda de frame (XXXVII)

def test_frame_guard_rejects_oversized_before_parse(monkeypatch):
    """AH1: frame > MAX_FRAME_CHARS → error de transporte (-32600) ANTES de
    json.loads. Mecanismo exacto vía serve() directo; el límite real (32M)
    no se materializa en CI — lo que se testea es la guarda."""
    monkeypatch.setattr(mcp_server, "MAX_FRAME_CHARS", 100)
    frame = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                        "params": {"name": "verify_artifact",
                                   "arguments": {"text": "x" * 200}}})
    assert len(frame) > 100
    out = io.StringIO()
    mcp_server.serve(io.StringIO(frame + "\n"), out)
    resp = json.loads(out.getvalue().strip())
    assert resp["error"]["code"] == -32600
    assert "frame excede" in resp["error"]["message"]


def test_normal_frame_under_limit_still_served(monkeypatch):
    """AH1 regresión: frames normales (≤ límite) siguen sirviéndose igual."""
    monkeypatch.setattr(mcp_server, "MAX_FRAME_CHARS", 100_000)
    frame = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"})
    out = io.StringIO()
    mcp_server.serve(io.StringIO(frame + "\n"), out)
    resp = json.loads(out.getvalue().strip())
    assert resp["result"] == {}