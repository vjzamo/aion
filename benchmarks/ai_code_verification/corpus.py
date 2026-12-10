#!/usr/bin/env python3
"""Corpus de código IA generado con bugs reales para benchmark comparativo.

Cada caso tiene:
- `code`: código generado por IA (con o sin bugs)
- `expected_class`: clase esperada (python, json, ops-json, prose, aion)
- `expected_ok`: si debería pasar verificación
- `bug_type`: tipo de bug (syntax, type, logic, none)
- `description`: descripción del caso

Fuentes: bugs reales observados en código generado por LLMs (GPT-4, Claude, etc.)
"""

CORPUS = [
    # === CASOS PYTHON CON BUGS ===
    {
        "id": "py_syntax_missing_colon",
        "code": """
def calculate_total(items):
    total = 0
    for item in items
        total += item['price']
    return total
""",
        "expected_class": "python",
        "expected_ok": False,
        "bug_type": "syntax",
        "description": "Falta ':' en for loop (bug común en código IA)",
    },
    {
        "id": "py_syntax_unclosed_paren",
        "code": """
def process_data(data):
    result = [x for x in data if x > 0
    return result
""",
        "expected_class": "python",
        "expected_ok": False,
        "bug_type": "syntax",
        "description": "Paréntesis sin cerrar en list comprehension",
    },
    {
        "id": "py_syntax_bad_indent",
        "code": """
def example():
    x = 1
        y = 2
    return x + y
""",
        "expected_class": "python",
        "expected_ok": False,
        "bug_type": "syntax",
        "description": "Indentación inconsistente",
    },
    {
        "id": "py_valid_simple",
        "code": """
def add(a, b):
    return a + b
""",
        "expected_class": "python",
        "expected_ok": True,
        "bug_type": "none",
        "description": "Código Python válido simple",
    },
    {
        "id": "py_valid_complex",
        "code": """
import json
from typing import List, Dict

def process_data(data: List[Dict]) -> Dict[str, int]:
    result = {}
    for item in data:
        key = item.get('key', 'default')
        value = item.get('value', 0)
        result[key] = result.get(key, 0) + value
    return result
""",
        "expected_class": "python",
        "expected_ok": True,
        "bug_type": "none",
        "description": "Código Python válido complejo con type hints",
    },
    # === CASOS JSON ===
    {
        "id": "json_valid_simple",
        "code": '{"key": "value"}',
        "expected_class": "json",
        "expected_ok": True,
        "bug_type": "none",
        "description": "JSON válido simple",
    },
    {
        "id": "json_valid_nested",
        "code": '{"nested": {"a": 1, "b": [1, 2, 3]}}',
        "expected_class": "json",
        "expected_ok": True,
        "bug_type": "none",
        "description": "JSON válido anidado",
    },
    {
        "id": "json_invalid_trailing_comma",
        "code": '{"key": "value",}',
        "expected_class": "json",
        "expected_ok": False,
        "bug_type": "syntax",
        "description": "JSON con coma final (inválido en JSON estricto)",
    },
    # === CASOS OPS-JSON ===
    {
        "id": "ops_valid_add",
        "code": '{"ops": [{"op": "add", "path": "/test", "value": 42}]}',
        "expected_class": "ops-json",
        "expected_ok": True,
        "bug_type": "none",
        "description": "Sobre ops válido con add",
    },
    # === CASOS PROSA ===
    {
        "id": "prose_simple",
        "code": "Esto es texto libre sin estructura código.",
        "expected_class": "prose",
        "expected_ok": True,
        "bug_type": "none",
        "description": "Prosa simple (veredicto non_structural honesto)",
    },
    {
        "id": "prose_multiline",
        "code": """
Este es un texto más largo
que ocupa varias líneas
y no es código estructura.
""",
        "expected_class": "prose",
        "expected_ok": True,
        "bug_type": "none",
        "description": "Prosa multilínea",
    },
    # === CASOS AION ===
    {
        "id": "aion_valid_module",
        "code": """#aion 1
@mod arithmetic

fn square : (Int) -> Int &{} = mul($1, $1)
""",
        "expected_class": "aion",
        "expected_ok": False,  # requiere núcleo CONGELADO para hash nativo
        "bug_type": "none",
        "description": "Módulo AION válido (pero sin hash nativo en slice 2-3)",
    },
]

if __name__ == "__main__":
    print(f"Corpus: {len(CORPUS)} casos")
    print(f"  - Python: {sum(1 for c in CORPUS if c['expected_class'] == 'python')}")
    print(f"  - JSON: {sum(1 for c in CORPUS if c['expected_class'] == 'json')}")
    print(f"  - Ops-JSON: {sum(1 for c in CORPUS if c['expected_class'] == 'ops-json')}")
    print(f"  - Prosa: {sum(1 for c in CORPUS if c['expected_class'] == 'prose')}")
    print(f"  - AION: {sum(1 for c in CORPUS if c['expected_class'] == 'aion')}")
    print()
    print(f"  - Con bugs: {sum(1 for c in CORPUS if c['bug_type'] != 'none')}")
    print(f"  - Sin bugs: {sum(1 for c in CORPUS if c['bug_type'] == 'none')}")