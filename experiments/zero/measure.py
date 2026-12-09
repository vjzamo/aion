"""GATE Z3 (ADR-014): MEDICIÓN del factor de reducción de tokens ZERO.

Compara, sobre el corpus real (E1 generación, E3 modificación) y los 5
tokenizadores validados en E0, tres workflows:
  A) convencional AION:  prompt = instrucción + spec (+ fuente completo si
     es modificación)  →  completion = fuente completo nuevo.
  B) ZERO:              prompt = contrato de ops + ESQUEMAS + spec
                         →  completion = ops JSON (solo lo que cambia).
  C) convencional Python (baseline del status quo; solo generación).

Además mide el COSTE ACUMULADO DE CICLO DE VIDA (M2b): 3 modificaciones
secuenciales — el convencional re-envía el fuente completo cada turno; ZERO
re-envía esquemas (crecen más lento). Es la métrica que el mandato §8 exige
("coste total del ciclo de vida, no solamente el tamaño del código").

Honestidad (GATE E): los artifacts de completion son deterministas (derivados
de la verdad terreno); con modelo real el contenido lo produce el modelo y el
FORMATO es idéntico. El overhead fijo del contrato de ops es REAL y se mide
(no se oculta). La afirmación "casi a 0" solo se sostiene si la medición lo
sustenta.

Ejecutar: python3 experiments/zero/measure.py
Salida:   experiments/zero/results/measure_z3.json + measure_z3.csv
"""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "prototype"))
sys.path.insert(0, str(REPO / "experiments" / "e15"))
sys.path.insert(0, str(REPO / "experiments" / "E0"))

import tiktoken                                          # noqa: E402
from tokenizers import Tokenizer as HFTokenizer           # noqa: E402

from aioncore.parser import parse                         # noqa: E402
from aioncore.serial import def_hash                      # noqa: E402
from aionzero.store import HashStore                      # noqa: E402
from aionzero.ops import apply_ops, ops_prompt_fragment   # noqa: E402
from aionzero.units import module_to_units                # noqa: E402
from gate_z1 import derive_change_ops, unit_for_def       # noqa: E402  (derivación de ops)
import tasks_e1 as T1                                     # noqa: E402
import tasks_e3 as T3                                     # noqa: E402


class _HF:
    def __init__(self, path: Path):
        self.t = HFTokenizer.from_file(str(path))

    def encode(self, text: str) -> list:
        return self.t.encode(text, add_special_tokens=False).ids


TOK_DIR = REPO / "experiments" / "E0" / "tokenizers"
HF_FILES = {"Qwen2.5-7B": "Qwen_Qwen2.5-7B-Instruct.json",
            "DeepSeek-V3": "deepseek-ai_DeepSeek-V3.json",
            "Phi-3-mini": "microsoft_Phi-3-mini-4k-instruct.json"}
ENCODERS = {n: tiktoken.get_encoding(n) for n in ("cl100k_base", "o200k_base")}
for n, f in HF_FILES.items():
    p = TOK_DIR / f
    if p.exists():
        ENCODERS[n] = _HF(p)

# Precios versionados (tabla e15, 2026-11-06) — deepseek-chat como referencia
PRICES = json.loads((REPO / "experiments" / "e15" / "pricing.json").read_text())
REF_PRICE = PRICES["deepseek/deepseek-chat"]  # {"in": 0.14, "out": 0.28} USD/1M

INSTR_CONV = ("Eres un asistente de programación experto. Escribe el código completo "
              "solicitado. Responde únicamente con el código fuente, sin explicaciones.\n\n")
INSTR_PY = INSTR_CONV


def n_tokens(tok: str, text: str) -> int:
    return len(ENCODERS[tok].encode(text))


def cost_usd(tok_in: int, tok_out: int) -> float:
    return (tok_in * REF_PRICE["in"] + tok_out * REF_PRICE["out"]) / 1e6


def schemas_text(store: HashStore) -> str:
    return "\n".join(f"  {s['hash']}  {s['schema']}" for s in store.available())


def derive_change_ops_names(base_src: str, new_src: str) -> list:
    """Ops con referencias por NOMBRE (v2): el tooling vincula name→hash
    vigente con verificación de integridad; el prompt no lleva hashes."""
    base_defs = {d.name: d for d in parse(base_src).defs}
    new_defs = {d.name: d for d in parse(new_src).defs}
    ops = []
    for name, nd in new_defs.items():
        u = unit_for_def(new_src, name)
        if name not in base_defs:
            ops.append({"op": "add", "src": u})
        elif def_hash(base_defs[name]) != def_hash(nd):
            ops.append({"op": "replace", "name": name, "src": u})
    for name, bd in base_defs.items():
        if name not in new_defs:
            ops.append({"op": "remove", "name": name})
    return ops


# ---------------------------------------------------------------- M1 generación
def measure_m1():
    rows = []
    for t in T1.TASKS:
        units = module_to_units(t.aion_ref)
        ops_hash = [{"op": "add", "src": u} for u in units]
        ops_name = ops_hash  # add no lleva ref: idénticas
        for tok in ENCODERS:
            # A) convencional AION
            pa = INSTR_CONV + t.spec
            ca = t.aion_ref
            # B1) ZERO v1: contrato expandido + (store vacío → sin esquemas)
            pb1 = ops_prompt_fragment([], t.spec)
            cb1 = json.dumps({"ops": ops_hash}, ensure_ascii=False)
            # B2) ZERO v2: contrato compacto (store vacío → sin esquemas)
            pb2 = ops_prompt_fragment([], t.spec, compact=True)
            cb2 = json.dumps({"ops": ops_name}, ensure_ascii=False)
            # C) convencional Python (baseline)
            pc = INSTR_PY + t.spec
            cc = t.py_ref
            rows.append({
                "scenario": "M1-generacion", "task": t.tid, "tokenizer": tok,
                "A_prompt": n_tokens(tok, pa), "A_completion": n_tokens(tok, ca),
                "B1_prompt": n_tokens(tok, pb1), "B1_completion": n_tokens(tok, cb1),
                "B2_prompt": n_tokens(tok, pb2), "B2_completion": n_tokens(tok, cb2),
                "C_prompt": n_tokens(tok, pc), "C_completion": n_tokens(tok, cc)})
    return rows


# ---------------------------------------------------------------- M2 modificación
def measure_m2():
    rows = []
    for cr in T3.CHANGES:
        st = HashStore()
        st.load_as_units(T3.BASE)
        ops_h = derive_change_ops(T3.BASE, cr.new_source)
        ops_n = derive_change_ops_names(T3.BASE, cr.new_source)
        for tok in ENCODERS:
            pa = INSTR_CONV + cr.spec_neutral + "\n\nCódigo actual:\n" + T3.BASE
            ca = cr.new_source
            pb1 = ops_prompt_fragment(st.available(), cr.spec_neutral)
            cb1 = json.dumps({"ops": ops_h}, ensure_ascii=False)
            pb2 = ops_prompt_fragment(st.available(), cr.spec_neutral, compact=True)
            cb2 = json.dumps({"ops": ops_n}, ensure_ascii=False)
            rows.append({
                "scenario": "M2-modificacion", "task": cr.cid, "tokenizer": tok,
                "A_prompt": n_tokens(tok, pa), "A_completion": n_tokens(tok, ca),
                "B1_prompt": n_tokens(tok, pb1), "B1_completion": n_tokens(tok, cb1),
                "B2_prompt": n_tokens(tok, pb2), "B2_completion": n_tokens(tok, cb2)})
    return rows


# ---------------------------------------------------------------- M2b ciclo de vida (3 turnos)
LIFECYCLE = ["C2-condición", "C3-api", "C4-algoritmo"]


def measure_m2b():
    """Coste acumulado de 3 modificaciones secuenciales (v1 y v2). El
    convencional re-envía el fuente vigente cada turno; ZERO re-envía
    esquemas vigentes (crecen por nombre, no por fuente)."""
    rows = []
    seq = [c for c in T3.CHANGES if c.cid in LIFECYCLE]
    sources = [T3.BASE] + [c.new_source for c in seq]  # estado tras cada turno
    for tok in ENCODERS:
        tot_in_a = tot_out_a = 0
        for turn, cr in enumerate(seq):
            cur = sources[turn]
            p = INSTR_CONV + cr.spec_neutral + "\n\nCódigo actual:\n" + cur
            tot_in_a += n_tokens(tok, p)
            tot_out_a += n_tokens(tok, cr.new_source)
        tot_in_b1 = tot_out_b1 = tot_in_b2 = tot_out_b2 = 0
        st = HashStore()
        st.load_as_units(T3.BASE)
        for turn, cr in enumerate(seq):
            cur, nxt = sources[turn], sources[turn + 1]
            ops_h = derive_change_ops(cur, nxt)
            ops_n = derive_change_ops_names(cur, nxt)
            p1 = ops_prompt_fragment(st.available(), cr.spec_neutral)
            p2 = ops_prompt_fragment(st.available(), cr.spec_neutral, compact=True)
            tot_in_b1 += n_tokens(tok, p1)
            tot_in_b2 += n_tokens(tok, p2)
            tot_out_b1 += n_tokens(tok, json.dumps({"ops": ops_h}, ensure_ascii=False))
            tot_out_b2 += n_tokens(tok, json.dumps({"ops": ops_n}, ensure_ascii=False))
            r = apply_ops(st, ops_n)  # brazo ZERO debe permanecer válido turno a turno
            assert r["ok"], r
        rows.append({"scenario": "M2b-ciclo-vida-3-turnos", "task": "C2→C3→C4",
                     "tokenizer": tok,
                     "A_prompt": tot_in_a, "A_completion": tot_out_a,
                     "B1_prompt": tot_in_b1, "B1_completion": tot_out_b1,
                     "B2_prompt": tot_in_b2, "B2_completion": tot_out_b2})
    return rows


# ---------------------------------------------------------------- M3 composición (hash-echo)
LCM_SRC = ('@use std/core@1 (mul, div, eq)\n'
           'fn lcm : (i64, i64) -> i64 &{} = '
           'if eq($2, 0) { 0 } else { div(mul($1, $2), gcd($1, $2)) }\n')
LCM_INSTR = ("Añade lcm(a, b) al módulo usando la definición gcd existente "
             "(lcm = a*b/gcd(a,b), con gcd(a,0)=0). No modifiques gcd.")


def measure_m3():
    rows = []
    gcd_task = next(t for t in T1.TASKS if t.tid == "E1-alg-gcd")
    st = HashStore()
    st.load_as_units(gcd_task.aion_ref)
    # verificación del artifact: las ops ZERO deben producir lcm funcional
    r = apply_ops(st, [{"op": "add", "src": LCM_SRC}])
    assert r["ok"], r
    lcm_h = [s["hash"] for s in st.available() if s["name"] == "lcm"][0]
    rc = apply_ops(st, [{"op": "call", "hash": lcm_h, "args": [4, 6]}])
    assert rc["ok"] and rc["results"][0]["value"] == 12, rc
    # módulo convencional resultante (gcd + lcm) para el completion de A
    full_a = gcd_task.aion_ref.replace(
        "@use std/core@1 (rem, eq)", "@use std/core@1 (rem, eq, mul, div)") + "\n" + LCM_SRC
    schemas_pre = [s for s in st.available() if s["name"] != "lcm"]  # pre-op
    for tok in ENCODERS:
        pa = INSTR_CONV + LCM_INSTR + "\n\nCódigo actual:\n" + gcd_task.aion_ref
        ops_b = [{"op": "add", "src": LCM_SRC}]
        cb = json.dumps({"ops": ops_b}, ensure_ascii=False)
        pb1 = ops_prompt_fragment(schemas_pre, LCM_INSTR)
        pb2 = ops_prompt_fragment(schemas_pre, LCM_INSTR, compact=True)
        rows.append({"scenario": "M3-composicion", "task": "lcm-desde-gcd", "tokenizer": tok,
                     "A_prompt": n_tokens(tok, pa), "A_completion": n_tokens(tok, full_a),
                     "B1_prompt": n_tokens(tok, pb1), "B1_completion": n_tokens(tok, cb),
                     "B2_prompt": n_tokens(tok, pb2), "B2_completion": n_tokens(tok, cb)})
    return rows


# ---------------------------------------------------------------- M4 escala (análisis de amortización)
def _scaled_module(n: int) -> str:
    """Módulo determinista de n defs puras (para el análisis de escala)."""
    defs = "\n".join(f"fn f{k} : (i64) -> i64 &{{}} = $1 + {k}" for k in range(n))
    return "#aion 1\n@mod ex/scaled\n" + defs + "\n"


def measure_m4():
    """La ventaja de ZERO debe crecer con el tamaño del módulo: el brazo A
    re-envía el fuente completo (O(n)); el brazo B re-envía esquemas por
    nombre (O(n) pero ~3-4× más corto por def) + ops de 1 unidad."""
    rows = []
    for n in (10, 50):
        base = _scaled_module(n)
        # cambio quirúrgico: f7 pasa de $1+7 a $1+700
        new = base.replace("fn f7 : (i64) -> i64 &{} = $1 + 7\n",
                           "fn f7 : (i64) -> i64 &{} = $1 + 700\n")
        assert new != base
        st = HashStore()
        st.load_as_units(base)
        ops_h = derive_change_ops(base, new)
        ops_n = derive_change_ops_names(base, new)
        spec = "Modifica f7 para que devuelva $1 + 700 (resto sin cambios)."
        for tok in ENCODERS:
            pa = INSTR_CONV + spec + "\n\nCódigo actual:\n" + base
            ca = new
            pb1 = ops_prompt_fragment(st.available(), spec)
            cb1 = json.dumps({"ops": ops_h}, ensure_ascii=False)
            pb2 = ops_prompt_fragment(st.available(), spec, compact=True)
            cb2 = json.dumps({"ops": ops_n}, ensure_ascii=False)
            rows.append({"scenario": f"M4-escala-{n}defs", "task": "replace-f7",
                         "tokenizer": tok, "n_defs": n,
                         "A_prompt": n_tokens(tok, pa), "A_completion": n_tokens(tok, ca),
                         "B1_prompt": n_tokens(tok, pb1), "B1_completion": n_tokens(tok, cb1),
                         "B2_prompt": n_tokens(tok, pb2), "B2_completion": n_tokens(tok, cb2)})
    return rows


def main():
    all_rows = (measure_m1() + measure_m2() + measure_m2b()
                + measure_m3() + measure_m4())
    for r in all_rows:
        ta = r["A_prompt"] + r["A_completion"]
        r["A_total"] = ta
        for b in ("B1", "B2"):
            tb = r[f"{b}_prompt"] + r[f"{b}_completion"]
            r[f"{b}_total"] = tb
            r[f"ratio_A_over_{b}"] = round(ta / tb, 3) if tb else None
        r["cost_A_usd"] = round(cost_usd(r["A_prompt"], r["A_completion"]), 8)
        r["cost_B2_usd"] = round(cost_usd(r["B2_prompt"], r["B2_completion"]), 8)
        if "C_prompt" in r:
            tc = r["C_prompt"] + r["C_completion"]
            r["C_total"] = tc
            r["ratio_C_over_B2"] = round(tc / r["B2_total"], 3) if r["B2_total"] else None

    res = HERE / "results"
    res.mkdir(exist_ok=True)
    # preservar la medición v1 (hashes completos, contrato expandido) — no se elimina
    old = res / "measure_z3.json"
    if old.exists() and not (res / "measure_z3_v1.json").exists():
        (res / "measure_z3_v1.json").write_text(old.read_text())
        (res / "measure_z3_v1.csv").write_text((res / "measure_z3.csv").read_text())
    scens = sorted({r["scenario"] for r in all_rows})
    summary = {}
    for scen in scens:
        rows_s = [r for r in all_rows if r["scenario"] == scen]
        per_tok = {}
        for tok in ENCODERS:
            rr = [r for r in rows_s if r["tokenizer"] == tok]
            ta = sum(r["A_total"] for r in rr)
            b1 = sum(r["B1_total"] for r in rr)
            b2 = sum(r["B2_total"] for r in rr)
            per_tok[tok] = {"A_total": ta, "B1_total": b1, "B2_total": b2,
                            "red_v1_x": round(ta / b1, 3) if b1 else None,
                            "red_v2_x": round(ta / b2, 3) if b2 else None}
        summary[scen] = per_tok
    out = {"gate": "Z3", "nota": ("tokens medidos con 5 tokenizadores reales; artifacts "
                                  "deterministas derivados de la verdad terreno (con modelo "
                                  "real el contenido lo emite el modelo, el formato es idéntico); "
                                  "precios estimados con la tabla versionada deepseek-chat 2026-11-06; "
                                  "B1 = protocolo v1 (contrato expandido + refs hash), "
                                  "B2 = protocolo v2 (contrato compacto + refs por nombre "
                                  "con verificación de integridad)"),
           "pricing_ref": REF_PRICE, "summary": summary, "rows": all_rows}
    (res / "measure_z3.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    fields = list(all_rows[0].keys())
    for r in all_rows:  # union estable de campos (M4 añade n_defs)
        for k in r:
            if k not in fields:
                fields.append(k)
    with (res / "measure_z3.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(all_rows)
    print(json.dumps({k: {t: {"v1": v["red_v1_x"], "v2": v["red_v2_x"]}
                          for t, v in d.items()}
                      for k, d in summary.items()}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
