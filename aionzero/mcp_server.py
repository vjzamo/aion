"""AION INTEROP — servidor MCP (FASE 7 slice 1, ADR-016 / changelog XXV).

Servidor MCP REAL por stdio (JSON-RPC 2.0 line-delimited — transporte estándar
de MCP), con CERO dependencias externas (solo stdlib + aionzero.intake).
Expone las capacidades verificadas de AION como herramientas que cualquier
cliente MCP (cualquier IA) puede llamar:

  - verify_artifact(text)        → veredicto estructurado de intake.verify
                                   {class, ok, hash, metadata, error{repair}}
  - canonicalize_artifact(text)  → texto canónico determinista (intake.canonicalize)

Coste de API cero: toda la computación es local y determinista, sin red.
La sesión nunca muere por contenido malicioso/inválido: los errores son
datos (JSON-RPC error / isError), nunca crashes.

Ejecutar: python3 -m aionzero.mcp_server
Quickstart y SLA medido: docs/AION_F7_MCP.md
"""
import json
import sys

from aionzero.intake import INTAKE_VERSION, canonicalize, verify

SERVER_NAME = "aion-interop"
PROTOCOL_FALLBACK = "2024-11-05"

# AH1 (changelog XXXVII): límite de frame de transporte PRE-REGISTRADO —
# acota la amplificación de json.loads ANTES de parsear. El límite de
# artefacto (intake.MAX_INPUT_CHARS) se aplica sobre el texto ya parseado.
MAX_FRAME_CHARS = 32_000_000

_TOOLS = [
    {"name": "verify_artifact",
     "description": "Verifica un artefacto real generado por IA (AION, Python, "
                    "ops-JSON zero-ops/v1.1, JSON o prosa) y devuelve un veredicto "
                    "estructurado {class, ok, hash, metadata, error{code,message,"
                    "repair}}. Determinista, coste de API cero. NUNCA modifica ni "
                    "repara el artefacto: los rechazos son estructurados.",
     "inputSchema": {"type": "object",
                     "properties": {"text": {"type": "string",
                                             "description": "Texto del artefacto a "
                                                            "verificar"}},
                     "required": ["text"]}},
    {"name": "canonicalize_artifact",
     "description": "Devuelve el texto canónico determinista de un artefacto "
                    "(Python: ast.unparse · JSON/ops: compacto con claves ordenadas · "
                    "AION: módulo canónico del núcleo congelado · prosa: null honesto "
                    "· fences: por bloque). Coste de API cero.",
     "inputSchema": {"type": "object",
                     "properties": {"text": {"type": "string",
                                             "description": "Texto del artefacto a "
                                                            "canonicalizar"}},
                     "required": ["text"]}},
]

_TOOL_IMPLS = {"verify_artifact": verify, "canonicalize_artifact": canonicalize}


def _result(id_, result):
    return {"jsonrpc": "2.0", "id": id_, "result": result}


def _error(id_, code, message):
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}}


def handle(msg):
    """Procesa UN mensaje JSON-RPC; devuelve la respuesta o None (notificación).

    Nunca lanza: todo error de protocolo/datos es una respuesta de error.
    """
    if not isinstance(msg, dict):
        return _error(None, -32600, "mensaje JSON-RPC inválido (se esperaba objeto)")
    method = msg.get("method")
    id_ = msg.get("id")
    params = msg.get("params") or {}
    if not isinstance(params, dict):
        params = {}
    if id_ is None:
        # Notificación (p.ej. notifications/initialized): sin respuesta.
        return None
    if method == "initialize":
        version = params.get("protocolVersion") or PROTOCOL_FALLBACK
        return _result(id_, {
            "protocolVersion": version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": INTAKE_VERSION},
        })
    if method == "ping":
        return _result(id_, {})
    if method == "tools/list":
        return _result(id_, {"tools": _TOOLS})
    if method == "tools/call":
        name = params.get("name")
        if name not in _TOOL_IMPLS:
            return _error(id_, -32602, f"herramienta desconocida: {name!r}")
        args = params.get("arguments")
        if not isinstance(args, dict) or not isinstance(args.get("text"), str):
            return _error(id_, -32602, "argumento 'text' (string) requerido")
        try:
            payload = _TOOL_IMPLS[name](args["text"])
        except Exception as e:  # noqa: BLE001 — la sesión MCP no muere por contenido
            return _result(id_, {
                "content": [{"type": "text", "text": json.dumps(
                    {"class": None, "ok": False,
                     "error": {"code": "internal",
                               "message": f"{type(e).__name__}: {e}"[:200],
                               "repair": "informar del fallo al operador del servidor"}},
                    ensure_ascii=False)}],
                "isError": True})
        return _result(id_, {"content": [{"type": "text",
                                          "text": json.dumps(payload, ensure_ascii=False)}],
                             "isError": False})
    return _error(id_, -32601, f"método no encontrado: {method!r}")


def serve(stdin=None, stdout=None):
    """Bucle stdio: JSON-RPC line-delimited; termina con EOF de stdin."""
    stdin = stdin if stdin is not None else sys.stdin
    stdout = stdout if stdout is not None else sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        if len(line) > MAX_FRAME_CHARS:      # AH1 (XXXVII): antes de parsear
            resp = _error(None, -32600,
                          f"frame excede MAX_FRAME_CHARS={MAX_FRAME_CHARS} "
                          "(límite de transporte pre-registrado)")
        else:
            try:
                msg = json.loads(line)
            except ValueError:
                resp = _error(None, -32700, "parse error: JSON inválido")
            else:
                try:
                    resp = handle(msg)
                except Exception as e:  # noqa: BLE001 — defensa en profundidad
                    resp = _error(msg.get("id") if isinstance(msg, dict) else None,
                                  -32603, f"error interno: {e}")
        if resp is not None:
            stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            stdout.flush()


def main():
    sys.stderr.write(f"AION INTEROP MCP server (stdio, cero deps, coste API cero; "
                     f"{INTAKE_VERSION})\n")
    serve()


if __name__ == "__main__":
    main()