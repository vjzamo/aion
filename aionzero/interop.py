"""Compatibilidad universal (ADR-014, principio 6) — capa interop:

1. CBOR↔JSON: conversión canónica usando el serializador del núcleo
   congelado. Un módulo AION viaja como JSON portable y vuelve con el MISMO
   hash (round-trip verificado).
2. Contrato de ops: JSON puro (`zero-ops/v1.1`) — cualquier LLM que emita JSON
   participated (OpenAI, Anthropic, Google, DeepSeek, Z.ai, vLLM, Ollama,
   locales): no requiere adapter específico del proveedor.

Nota de alcance: el bridge de funciones Python EXISTENTES como defs AION
requiere el mecanismo de host-defs del núcleo (cambio al lenguaje → queda
fuera del mandato de congelación). Documentado en KNOWN_LIMITATIONS.
"""
import json

from aioncore import cbor
from aioncore.parser import parse
from aioncore.serial import module_to_b, b_to_module, module_hash


def module_to_json(src: str) -> str:
    """Módulo AION (fuente) → JSON portable (representación B canónica)."""
    m = parse(src)
    return json.dumps(module_to_b(m), sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"))


def json_to_module(js: str) -> str:
    """JSON portable → módulo AION (fuente canónica T)."""
    b = json.loads(js)
    m = b_to_module(b)
    from aioncore import ast as A
    return A.module(m)


def json_ops_roundtrip(ops) -> list:
    """Las ops cruzan JSON sin pérdida: dump → load idéntico (contrato neutro)."""
    return json.loads(json.dumps(ops, ensure_ascii=False))


def cbor_hex(b) -> str:
    """Representación B → hex (transporte mínimo, p.ej. para refs en prompts)."""
    return cbor.encode(b).hex()


def hex_to_cbor(h: str):
    return cbor.decode(bytes.fromhex(h))
