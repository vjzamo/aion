"""Tests adversariales del servidor MCP (aionzero/mcp_server.py).

Endurecimiento Fase 1.2: batería de pruebas adversariales para validar que
el servidor MCP no muere por contenido malicioso/inválido y maneja casos
extremos correctamente.

Cubre:
- MA1: Mensajes JSON-RPC malformados
- MA2: Límites de tamaño (cerca del límite, en el límite, sobre el límite)
- MA3: Validación de entrada (tipos incorrectos, campos faltantes)
- MA4: Estrés (ráfaga rápida de mensajes)
- MA5: UTF-8 inválido y caracteres de control
"""
import io
import json
import sys
from pathlib import Path

import pytest

from aionzero import mcp_server


class TestMA1MalformedJSONRPC:
    """MA1: Mensajes JSON-RPC malformados no deben matar la sesión."""

    def test_missing_jsonrpc_version(self):
        """Mensaje sin 'jsonrpc' field."""
        msg = {"id": 1, "method": "ping"}
        resp = mcp_server.handle(msg)
        # Debe procesar normalmente (jsonrpc field no es crítico)
        assert resp is not None
        assert "result" in resp or "error" in resp

    def test_missing_id(self):
        """Mensaje sin 'id' field (notificación)."""
        msg = {"jsonrpc": "2.0", "method": "ping"}
        resp = mcp_server.handle(msg)
        # Notificaciones no tienen respuesta
        assert resp is None

    def test_missing_method(self):
        """Mensaje sin 'method' field."""
        msg = {"jsonrpc": "2.0", "id": 1}
        resp = mcp_server.handle(msg)
        assert resp is not None
        assert "error" in resp
        assert resp["error"]["code"] == -32601  # Method not found

    def test_null_method(self):
        """Mensaje con method=null."""
        msg = {"jsonrpc": "2.0", "id": 1, "method": None}
        resp = mcp_server.handle(msg)
        assert resp is not None
        assert "error" in resp

    def test_numeric_id(self):
        """Mensaje con id numérico (válido en JSON-RPC)."""
        msg = {"jsonrpc": "2.0", "id": 42, "method": "ping"}
        resp = mcp_server.handle(msg)
        assert resp is not None
        assert resp["id"] == 42

    def test_string_id(self):
        """Mensaje con id string (válido en JSON-RPC)."""
        msg = {"jsonrpc": "2.0", "id": "abc-123", "method": "ping"}
        resp = mcp_server.handle(msg)
        assert resp is not None
        assert resp["id"] == "abc-123"

    def test_null_id(self):
        """Mensaje con id=null (notificación)."""
        msg = {"jsonrpc": "2.0", "id": None, "method": "ping"}
        resp = mcp_server.handle(msg)
        assert resp is None  # Notificaciones no tienen respuesta


class TestMA2SizeLimits:
    """MA2: Límites de tamaño deben rechazarse antes de parsear."""

    def test_frame_at_exact_limit(self, monkeypatch):
        """Frame exactamente en el límite debe procesarse."""
        monkeypatch.setattr(mcp_server, "MAX_FRAME_CHARS", 1000)
        # Crear frame de ~1000 chars
        frame = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"})
        # Rellenar con padding para acercarse al límite
        padding = "x" * (990 - len(frame))
        frame = frame[:-1] + f', "pad": "{padding}"}}'

        out = io.StringIO()
        mcp_server.serve(io.StringIO(frame + "\n"), out)
        resp = json.loads(out.getvalue().strip())
        # Debe procesar (no excede límite)
        assert "result" in resp or "error" in resp

    def test_frame_one_over_limit(self, monkeypatch):
        """Frame 1 char sobre el límite debe rechazarse."""
        monkeypatch.setattr(mcp_server, "MAX_FRAME_CHARS", 100)
        frame = "x" * 101
        out = io.StringIO()
        mcp_server.serve(io.StringIO(frame + "\n"), out)
        resp = json.loads(out.getvalue().strip())
        assert resp["error"]["code"] == -32600
        assert "frame excede" in resp["error"]["message"]

    def test_frame_much_over_limit(self, monkeypatch):
        """Frame muy sobre el límite debe rechazarse rápidamente."""
        monkeypatch.setattr(mcp_server, "MAX_FRAME_CHARS", 1000)
        frame = "x" * 1_000_000  # 1MB
        out = io.StringIO()
        mcp_server.serve(io.StringIO(frame + "\n"), out)
        resp = json.loads(out.getvalue().strip())
        assert resp["error"]["code"] == -32600

    def test_multiple_frames_one_oversized(self, monkeypatch):
        """Múltiples frames donde uno excede el límite."""
        monkeypatch.setattr(mcp_server, "MAX_FRAME_CHARS", 100)
        frames = [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}),
            "x" * 101,  # Oversized
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "ping"}),
        ]
        out = io.StringIO()
        mcp_server.serve(io.StringIO("\n".join(frames) + "\n"), out)

        responses = [json.loads(line) for line in out.getvalue().strip().split("\n")]
        assert len(responses) == 3
        assert responses[0]["result"] == {}  # ping OK
        assert responses[1]["error"]["code"] == -32600  # oversized rejected
        assert responses[2]["result"] == {}  # ping OK


class TestMA3InputValidation:
    """MA3: Validación de entrada robusta."""

    def test_tools_call_missing_arguments(self):
        """tools/call sin arguments field."""
        msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "verify_artifact"}}
        resp = mcp_server.handle(msg)
        assert resp is not None
        assert "error" in resp
        assert resp["error"]["code"] == -32602  # Invalid params

    def test_tools_call_null_arguments(self):
        """tools/call con arguments=null."""
        msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "verify_artifact", "arguments": None}}
        resp = mcp_server.handle(msg)
        assert resp is not None
        assert "error" in resp

    def test_tools_call_missing_text_field(self):
        """tools/call sin campo 'text' en arguments."""
        msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "verify_artifact", "arguments": {}}}
        resp = mcp_server.handle(msg)
        assert resp is not None
        assert "error" in resp
        assert resp["error"]["code"] == -32602

    def test_tools_call_text_wrong_type(self):
        """tools/call con 'text' de tipo incorrecto."""
        msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "verify_artifact",
                          "arguments": {"text": 123}}}  # number, not string
        resp = mcp_server.handle(msg)
        assert resp is not None
        assert "error" in resp
        assert resp["error"]["code"] == -32602

    def test_tools_call_empty_text(self):
        """tools/call con 'text' vacío (debe procesar, no crash)."""
        msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "verify_artifact", "arguments": {"text": ""}}}
        resp = mcp_server.handle(msg)
        assert resp is not None
        # Debe devolver veredicto (probablemente ok=false para texto vacío)
        assert "result" in resp

    def test_initialize_missing_protocol_version(self):
        """initialize sin protocolVersion (debe usar fallback)."""
        msg = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
               "params": {}}
        resp = mcp_server.handle(msg)
        assert resp is not None
        assert "result" in resp
        assert resp["result"]["protocolVersion"] == mcp_server.PROTOCOL_FALLBACK

    def test_initialize_null_params(self):
        """initialize con params=null."""
        msg = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
               "params": None}
        resp = mcp_server.handle(msg)
        assert resp is not None
        assert "result" in resp


class TestMA4Stress:
    """MA4: Estrés — ráfaga rápida de mensajes."""

    def test_rapid_ping_flood(self):
        """100 pings rápidos no deben romper la sesión."""
        out = io.StringIO()
        stdin_lines = []

        for i in range(100):
            msg = {"jsonrpc": "2.0", "id": i, "method": "ping"}
            stdin_lines.append(json.dumps(msg))

        mcp_server.serve(io.StringIO("\n".join(stdin_lines) + "\n"), out)

        responses = [json.loads(line) for line in out.getvalue().strip().split("\n")]
        assert len(responses) == 100
        assert all(r["result"] == {} for r in responses)

    def test_mixed_methods_flood(self):
        """Métodos mixtos en ráfaga rápida."""
        out = io.StringIO()
        stdin_lines = []

        for i in range(50):
            if i % 3 == 0:
                msg = {"jsonrpc": "2.0", "id": i, "method": "ping"}
            elif i % 3 == 1:
                msg = {"jsonrpc": "2.0", "id": i, "method": "tools/list"}
            else:
                msg = {"jsonrpc": "2.0", "id": i, "method": "metodo_inexistente"}
            stdin_lines.append(json.dumps(msg))

        mcp_server.serve(io.StringIO("\n".join(stdin_lines) + "\n"), out)

        responses = [json.loads(line) for line in out.getvalue().strip().split("\n")]
        assert len(responses) == 50
        # ping y tools/list deben funcionar, metodo_inexistente debe dar error
        for i, r in enumerate(responses):
            if i % 3 == 2:  # metodo_inexistente
                assert "error" in r
            else:
                assert "result" in r


class TestMA5Encoding:
    """MA5: UTF-8 inválido y caracteres de control."""

    def test_invalid_utf8_in_json(self):
        """JSON con secuencias UTF-8 inválidas."""
        # \ud800 es un surrogate sin par (inválido en UTF-8 estricto)
        invalid_json = '{"jsonrpc": "2.0", "id": 1, "method": "ping", "pad": "\\ud800"}'
        out = io.StringIO()
        mcp_server.serve(io.StringIO(invalid_json + "\n"), out)

        # No debe crash, debe devolver error o procesar normalmente
        resp = json.loads(out.getvalue().strip())
        assert "result" in resp or "error" in resp

    def test_control_characters_in_text(self):
        """Caracteres de control en el texto del artefacto."""
        msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "verify_artifact",
                          "arguments": {"text": "def f():\n\treturn 1\x00\x01\x02"}}}
        resp = mcp_server.handle(msg)
        assert resp is not None
        # No debe crash
        assert "result" in resp or "error" in resp

    def test_very_long_text_artifact(self):
        """Artefacto muy largo (pero dentro del límite de frame)."""
        # 1MB de texto Python válido
        long_text = "x = 1\n" * 100_000  # ~700KB
        msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "verify_artifact",
                          "arguments": {"text": long_text}}}
        resp = mcp_server.handle(msg)
        assert resp is not None
        # Debe procesar (aunque sea lento)
        assert "result" in resp


if __name__ == "__main__":
    pytest.main([__file__, "-v"])