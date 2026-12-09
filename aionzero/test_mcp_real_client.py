"""Compatibilidad con cliente MCP REAL del ecosistema — SDK oficial (changelog XXVI).

Usa el SDK MCP oficial (`mcp` en PyPI) como cliente tercero REAL: la misma pila
de protocolo que emplean los clientes de escritorio. Skipif honesto cuando el
SDK no está instalado (patrón sandbox/wasmtime) — el resto de la suite no
depende de este test. Para ejecutarlo (venv externo, fuera del repo):

    python3 -m venv ~/.cache/aion-mcp/venv
    ~/.cache/aion-mcp/venv/bin/pip install mcp pytest
    cd <repo> && ~/.cache/aion-mcp/venv/bin/python -m pytest aionzero/test_mcp_real_client.py -q

Medido con SDK mcp 2.3.0 (protocolVersion negociado `2025-11-25`): PASS.
El servidor bajo prueba NO se modifica: sigue cero-deps (M4/XXV).
"""
import asyncio
import json
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("mcp",
                    reason="SDK MCP oficial ausente — venv externo opcional (changelog XXVI)")

REPO = Path(__file__).resolve().parents[1]

from aionzero.intake import canonicalize, verify  # noqa: E402

_TV_RE = re.compile(r"\[t\d+\]")


def _norm(v):
    """Normaliza los IDs [tNNN] de TVars — mismo criterio divulgado que
    test_mcp.py: el núcleo congelado numera TVars con contador global por
    proceso (`typesys._fresh`), así que esos IDs dependen del historial del
    proceso; class/ok/hash/código/metadata se comparan INTACTOS."""
    v = json.loads(json.dumps(v))
    err = v.get("error")
    if isinstance(err, dict) and isinstance(err.get("message"), str):
        err["message"] = _TV_RE.sub("[tN]", err["message"])
    return v


AION_SRC = (REPO / "prototype" / "examples" / "ex_arith.aion").read_text()
PY_SRC = "def add(a, b):\n    return a + b\n"
BAD = "fn broken : ( -> &{} = "  # hábito Z5 — rechazo estructurado (F6/XXIV)


def _attr(obj, *names):
    """Acceso tolerante a snake_case/camelCase entre versiones del SDK."""
    for n in names:
        if hasattr(obj, n):
            return getattr(obj, n)
    raise AssertionError(f"sin atributo {names} en {type(obj).__name__}")


def test_real_sdk_client_compatibility():
    """Cliente SDK real ↔ servidor subprocess: handshake, tools, identidades
    SDK↔biblioteca y rechazo estructurado — evidencia V1/V2 del XXVI."""
    from mcp import ClientSession
    from mcp.client.stdio import stdio_client, StdioServerParameters

    async def scenario():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "aionzero.mcp_server"],
            cwd=str(REPO),
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                # Handshake: el SDK valida InitializeResult con sus modelos
                # pydantic — si esto pasa, la negociación es compatible.
                init = await session.initialize()
                assert _attr(init, "server_info", "serverInfo").name == "aion-interop"

                tools = await session.list_tools()
                assert {t.name for t in tools.tools} == {"verify_artifact",
                                                         "canonicalize_artifact"}
                for t in tools.tools:
                    schema = _attr(t, "input_schema", "inputSchema")
                    assert schema.get("type") == "object"

                res = await session.call_tool("verify_artifact", {"text": AION_SRC})
                got = json.loads(res.content[0].text)
                assert _norm(got) == _norm(verify(AION_SRC))  # identidad V2
                assert got["class"] == "aion" and got["ok"] is True

                res2 = await session.call_tool("canonicalize_artifact",
                                               {"text": PY_SRC})
                got2 = json.loads(res2.content[0].text)
                assert _norm(got2) == _norm(canonicalize(PY_SRC))
                assert got2["ok"] is True

                res3 = await session.call_tool("verify_artifact", {"text": BAD})
                got3 = json.loads(res3.content[0].text)
                assert got3["ok"] is False
                assert got3["error"]["code"] == "aion-syntax"

    asyncio.run(asyncio.wait_for(scenario(), timeout=60))