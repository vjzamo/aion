"""E4-parcial (offline) — coste de TRANSFERENCIA en modificación incremental.

Compara el payload que viaja por el cable al parchear un módulo:
  a) Python: unified diff (difflib) del fichero — lo que un agente enviaría hoy
  b) AION-D v0.2: delta CBOR (edits de subárbol cuando convienen)
  c) AION completo (peor caso: módulo B entero re-transmitido)

Límite honesto: NO hay modelo en el bucle (eso es E4 completo); mide tamaño de
carga útil, no fiabilidad de generación ni coste de aplicación.
"""
import base64
import difflib
import json
import time
from pathlib import Path

import tiktoken

ROOT = Path(__file__).parents[2]
AION = ROOT / "prototype" / "examples"
PY = ROOT / "experiments" / "E0" / "python_refs"
ENC = {n: tiktoken.get_encoding(n) for n in ("cl100k_base", "o200k_base")}
import sys  # noqa: E402

sys_path = str(ROOT / "prototype")
if sys_path not in sys.path:
    sys.path.insert(0, sys_path)
from aioncore import cbor, delta, serial  # noqa: E402
from aioncore.parser import parse  # noqa: E402


def m(text: str) -> dict:
    b = text.encode("utf-8")
    return {"bytes": len(b), "chars": len(text), **{f"tok_{n}": len(e.encode(text)) for n, e in ENC.items()}}


def aion_delta_bytes(v1_src: str, v2_src: str) -> tuple[bytes, dict]:
    v1, v2 = parse(v1_src), parse(v2_src)
    deltas, stats = delta.diff_modules(v1, v2)
    return cbor.encode(deltas), stats


def py_diff_bytes(v1_src: str, v2_src: str) -> bytes:
    diff = difflib.unified_diff(v1_src.splitlines(keepends=True), v2_src.splitlines(keepends=True), n=3)
    return "".join(diff).encode("utf-8")


CASES = []
# 1) cambio profundo: semilla 0→1 en sumsq (AION) / acc inicial (Python)
CASES.append(("deep_scalar", "ex_arith.aion", "arith.py",
              ("fold(range(1, add($1, 1)), 0,", "fold(range(1, add($1, 1)), 1,"),
              ("    acc = 0\n", "    acc = 1\n")))
# 2) cambio de raíz: square = add(mul(x,x), x)
CASES.append(("root_change", "ex_arith.aion", "arith.py",
              ("fn square : (i64) -> i64 &{} = mul($1, $1)",
               "fn square : (i64) -> i64 &{} = add(mul($1, $1), $1)"),
              ("def square(x):\n    return x * x", "def square(x):\n    return x * x + x")))
# 3) añadir función double
CASES.append(("add_fn", "ex_arith.aion", "arith.py",
              ("fn square : (i64) -> i64 &{} = mul($1, $1)",
               "fn double : (i64) -> i64 &{} = add($1, $1)\n\nfn square : (i64) -> i64 &{} = mul($1, $1)"),
              ("def square(x):", "def double(x):\n    return x + x\n\n\ndef square(x):")))
# 4) eliminar square (deja sumsq roto en Python real; solo mide el diff)
CASES.append(("remove_fn", "ex_arith.aion", "arith.py",
              ("fn square : (i64) -> i64 &{} = mul($1, $1)\n\n", ""),
              ("def square(x):\n    return x * x\n\n\n", "")))


def main():
    rows = []
    for name, aion_f, py_f, (a_old, a_new), (p_old, p_new) in CASES:
        a1 = (AION / aion_f).read_text(encoding="utf-8")
        a2 = a1.replace(a_old, a_new) if a_old != a_new else a1
        p1 = (PY / py_f).read_text(encoding="utf-8")
        p2 = p1.replace(p_old, p_new)
        d_bytes, stats = aion_delta_bytes(a1, a2)
        d_b64 = base64.b64encode(d_bytes).decode("ascii")  # proxy textual del binario (lo que viajaría en JSON)
        row = {
            "case": name,
            "python_diff": m(py_diff_bytes(p1, p2).decode("utf-8", "replace")),
            "aion_delta_bytes_raw": len(d_bytes),
            "aion_delta_b64": m(d_b64) | {"raw_bytes": len(d_bytes)},
            "aion_full_module_B_bytes": stats["bytes_new_module"],
            "defs_unchanged": stats["defs_unchanged"],
        }
        rows.append(row)
    results = {
        "experiment": "E4-parcial-offline",
        "date": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "tokenizers": list(ENC),
        "n_cases": len(rows),
        "rows": rows,
        "limitations": [
            "sin modelo en el bucle: mide payload de transferencia, no fiabilidad (E4 completo con modelos)",
            "diff Python con contexto n=3 (estándar de parches); deltas AION en CBOR binario",
            "los tokens de CBOR binario son un PROXY (el binario viaja como bytes, no como texto de modelo); se registran por completitud",
        ],
        "verdict": "MEASURED",
    }
    (Path(__file__).parent / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{'caso':14s} {'py_diff_B':>10} {'py_tok_cl':>10} {'aion_dB_raw':>12} {'aion_b64_B':>11} {'aion_b64_tok':>13} {'aion_full_B':>12}")
    for r in rows:
        print(f"{r['case']:14s} {r['python_diff']['bytes']:>10} {r['python_diff']['tok_cl100k_base']:>10} "
              f"{r['aion_delta_bytes_raw']:>12} {r['aion_delta_b64']['bytes']:>11} "
              f"{r['aion_delta_b64']['tok_cl100k_base']:>13} {r['aion_full_module_B_bytes']:>12}")


if __name__ == "__main__":
    main()
