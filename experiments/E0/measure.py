"""E0 (parcial) — línea base estática: bytes, caracteres y tokens reales
(cl100k_base, o200k_base) de los artefactos AION-T vs sus referencias Python.

Límites honestos (se registran en results.json):
- Mide ARTEFACTOS escritos a mano, no generación por modelos (eso es E1/E3).
- La delegación Python no es 1:1 (no hay primitivas agentivas nativas).
- Tokens con tiktoken (OpenAI); otros tokenizadores en la FASE 5 completa.
"""
import json
import time
from pathlib import Path

import tiktoken

ROOT = Path(__file__).parents[2]
AION = ROOT / "prototype" / "examples"
REFS = Path(__file__).parent / "python_refs"

PAIRS = [
    ("ex_arith.aion", "arith.py"),
    ("ex_adts.aion", "adts.py"),
    ("ex_collections.aion", "lists_ref.py"),
    ("ex_agents.aion", "agents.py"),
]

ENCODERS = {name: tiktoken.get_encoding(name) for name in ("cl100k_base", "o200k_base")}


def measure(text: str) -> dict:
    return {
        "bytes": len(text.encode("utf-8")),
        "chars": len(text),
        **{f"tokens_{name}": len(enc.encode(text)) for name, enc in ENCODERS.items()},
    }


def main():
    rows = []
    for aion_name, py_name in PAIRS:
        a = measure((AION / aion_name).read_text(encoding="utf-8"))
        p = measure((REFS / py_name).read_text(encoding="utf-8"))
        rows.append({
            "task": aion_name.replace(".aion", "").replace("ex_", ""),
            "aion": a,
            "python": p,
            "aion_bytes_vs_python": round(a["bytes"] / p["bytes"], 3),
            "aion_tokens_cl100k_vs_python": round(a["tokens_cl100k_base"] / p["tokens_cl100k_base"], 3),
            "aion_tokens_o200k_vs_python": round(a["tokens_o200k_base"] / p["tokens_o200k_base"], 3),
        })
    tot_a_b = sum(r["aion"]["bytes"] for r in rows)
    tot_p_b = sum(r["python"]["bytes"] for r in rows)
    tot_a_cl = sum(r["aion"]["tokens_cl100k_base"] for r in rows)
    tot_p_cl = sum(r["python"]["tokens_cl100k_base"] for r in rows)
    tot_a_o2 = sum(r["aion"]["tokens_o200k_base"] for r in rows)
    tot_p_o2 = sum(r["python"]["tokens_o200k_base"] for r in rows)
    results = {
        "experiment": "E0-parcial",
        "date": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "tokenizers": list(ENCODERS),
        "n_tasks": len(rows),
        "rows": rows,
        "totals": {
            "bytes": {"aion": tot_a_b, "python": tot_p_b, "ratio": round(tot_a_b / tot_p_b, 3)},
            "tokens_cl100k": {"aion": tot_a_cl, "python": tot_p_cl, "ratio": round(tot_a_cl / tot_p_cl, 3)},
            "tokens_o200k": {"aion": tot_a_o2, "python": tot_p_o2, "ratio": round(tot_a_o2 / tot_p_o2, 3)},
        },
        "limitations": [
            "artefactos estáticos escritos a mano; no mide generación ni fiabilidad (E1/E2/E3)",
            "4 tareas pequeñas (suite S1-like); sin S2/S3 multi-módulo todavía",
            "los tests/meta de AION están incluidos en su conteo; los asserts de Python también",
            "solo tokenizadores OpenAI en esta corrida parcial",
        ],
        "verdict": "MEASURED",
    }
    out = Path(__file__).parent / "results.json"
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(results["totals"], indent=2))
    for r in rows:
        print(f"{r['task']:12s} bytes {r['aion_bytes_vs_python']:>6}  tok(cl) {r['aion_tokens_cl100k_vs_python']:>6}  tok(o2k) {r['aion_tokens_o200k_vs_python']:>6}")


if __name__ == "__main__":
    main()
