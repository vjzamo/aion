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
from tokenizers import Tokenizer as HFTokenizer

ROOT = Path(__file__).parents[2]
AION = ROOT / "prototype" / "examples"
REFS = Path(__file__).parent / "python_refs"

PAIRS = [
    ("ex_arith.aion", "arith.py"),
    ("ex_adts.aion", "adts.py"),
    ("ex_collections.aion", "lists_ref.py"),
    ("ex_agents.aion", "agents.py"),
]
# S1 y S2: examples/sX/<t>.aion ↔ python_refs/sX/<t>.py
S1_DIR_AION = ROOT / "prototype" / "examples" / "s1"
S2_DIR_AION = ROOT / "prototype" / "examples" / "s2"
S1_DIR_PY = REFS / "s1"
S2_DIR_PY = REFS / "s2"
PAIRS += [(f"s1/{p.stem}.aion", f"{p.stem}.py") for p in sorted(S1_DIR_AION.glob("*.aion"))]
PAIRS += [(f"s2/{p.stem}.aion", f"{p.stem}.py") for p in sorted(S2_DIR_AION.glob("*.aion"))]


class _HF:
    """Adaptador tokenizers (HF) a la interfaz .encode(text) → nº tokens."""

    def __init__(self, path: Path):
        self.t = HFTokenizer.from_file(str(path))

    def encode(self, text: str) -> list:
        return self.t.encode(text, add_special_tokens=False).ids


TOK_DIR = Path(__file__).parent / "tokenizers"
HF_NAMES = ["Qwen2.5-7B", "DeepSeek-V3", "Phi-3-mini"]
HF_FILES = {
    "Qwen2.5-7B": "Qwen_Qwen2.5-7B-Instruct.json",
    "DeepSeek-V3": "deepseek-ai_DeepSeek-V3.json",
    "Phi-3-mini": "microsoft_Phi-3-mini-4k-instruct.json",
}
ENCODERS = {name: tiktoken.get_encoding(name) for name in ("cl100k_base", "o200k_base")}
for n in HF_NAMES:
    p = TOK_DIR / HF_FILES[n]
    if p.exists():
        ENCODERS[n] = _HF(p)


def measure(text: str) -> dict:
    return {
        "bytes": len(text.encode("utf-8")),
        "chars": len(text),
        **{f"tokens_{name}": len(enc.encode(text)) for name, enc in ENCODERS.items()},
    }


def main():
    import sys
    sys.path.insert(0, str(ROOT / "prototype"))
    from aioncore.parser import parse
    from aioncore import ast as A

    rows = []
    for aion_name, py_name in PAIRS:
        raw = (AION / aion_name).read_text(encoding="utf-8")
        m_ast = parse(raw)
        canonical = A.module(m_ast)  # artefacto canónico v0.2 (ADR-011)
        lite = A.module(m_ast, schema=False)  # perfil sin esquema (ADR-012)
        a = measure(canonical)
        a_lite = measure(lite)
        # coste fijo: cabecera (#aion..@use/@cap) antes de la primera definición
        head = canonical.split("\nfn ", 1)[0]
        a["header_tok_cl100k_base"] = len(ENCODERS["cl100k_base"].encode(head))
        py_path = (S2_DIR_PY / py_name) if aion_name.startswith("s2/") else (
            (S1_DIR_PY / py_name) if aion_name.startswith("s1/") else (REFS / py_name))
        p = measure(py_path.read_text(encoding="utf-8"))
        rows.append({
            "task": aion_name.replace(".aion", "").replace("ex_", ""),
            "group": "main" if "/" not in aion_name else aion_name.split("/")[0],
            "aion": a,
            "python": p,
            "aion_bytes_vs_python": round(a["bytes"] / p["bytes"], 3),
            "aion_tokens_cl100k_vs_python": round(a["tokens_cl100k_base"] / p["tokens_cl100k_base"], 3),
            "aion_tokens_o200k_vs_python": round(a["tokens_o200k_base"] / p["tokens_o200k_base"], 3),
            "lite_tokens_cl100k_vs_python": round(a_lite["tokens_cl100k_base"] / p["tokens_cl100k_base"], 3),
            "lite_vs_canonical": round(a_lite["tokens_cl100k_base"] / a["tokens_cl100k_base"], 3),
        })
    def tots(rs):
        return {
            "bytes": {"aion": sum(r["aion"]["bytes"] for r in rs), "python": sum(r["python"]["bytes"] for r in rs)},
            "tokens_cl100k": {"aion": sum(r["aion"]["tokens_cl100k_base"] for r in rs), "python": sum(r["python"]["tokens_cl100k_base"] for r in rs)},
            "tokens_o200k": {"aion": sum(r["aion"]["tokens_o200k_base"] for r in rs), "python": sum(r["python"]["tokens_o200k_base"] for r in rs)},
        }

    def lite_total(rs):
        # estimación honesta: tokens del perfil sin esquema = canonical × ratio por tarea
        return round(sum(r["aion"]["tokens_cl100k_base"] * r["lite_vs_canonical"] for r in rs), 1)
    def with_ratio(t):
        return {k: {**v, "ratio": round(v["aion"] / v["python"], 3)} for k, v in t.items()}

    def atu(rs, field):
        """ATU (prompt §4): media sobre TODOS los tokenizadores de referencia + peor caso."""
        vals = [round(sum(r[field][f"tokens_{n}"] for n in ENCODERS) / len(ENCODERS), 1) for r in rs]
        worst = [max(r[field][f"tokens_{n}"] for n in ENCODERS) for r in rs]
        return {"atu": round(sum(vals) / len(vals), 1), "worst_case_sum": sum(worst)}
    results = {
        "experiment": "E0-parcial",
        "date": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "tokenizers": list(ENCODERS),
        "n_tasks": len(rows),
        "rows": rows,
        "totals_main": with_ratio(tots([r for r in rows if r["group"] == "main"])),
        "totals_s1": with_ratio(tots([r for r in rows if r["group"] == "s1"])),
        "totals_s2": with_ratio(tots([r for r in rows if r["group"] == "s2"])),
        "totals_all": with_ratio(tots(rows)),
        "totals_all_lite_cl100k": lite_total(rows),
        "atu_all": {"aion": atu(rows, "aion"), "python": atu(rows, "python")},
        "tokenizers_used": list(ENCODERS),
        "limitations": [
            "artefactos estáticos; no mide generación ni fiabilidad (E1/E2/E3)",
            "25 tareas (4 main + 17 s1 + 4 s2); sin generación por modelos todavía",
            "AION medido sobre el ARTEFACTO CANÓNICO impreso (v0.2, ADR-011: omite &{} y @cap{} vacíos)",
            "los tests/meta de AION están incluidos en su conteo; los asserts de Python también",
            "tokenizadores multi-fabricante reales: OpenAI (tiktoken) + Qwen/DeepSeek/Phi (tokenizers HF, ficheros tokenizer.json públicos)",
        ],
        "verdict": "MEASURED",
    }
    out = Path(__file__).parent / "results.json"
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(results["totals_all"], indent=2))
    print("main:", json.dumps(results["totals_main"]["tokens_cl100k"]))
    print("s1:  ", json.dumps(results["totals_s1"]["tokens_cl100k"]))
    for r in rows:
        print(f"{r['task']:16s} bytes {r['aion_bytes_vs_python']:>6}  tok(cl) {r['aion_tokens_cl100k_vs_python']:>6}  tok(o2k) {r['aion_tokens_o200k_vs_python']:>6}")


if __name__ == "__main__":
    main()
