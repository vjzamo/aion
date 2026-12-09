"""Verificación OFFLINE de los 4 brazos de E3 (regen/diff/delta/zero).

La verdad terreno (referencias validadas + cambios de tasks_e3) se deriva
determinísticamente y se ejecuta por las funciones REALES del harness
(run_e3.grade_source, run_e3.grade_via_store, diffutil.apply_unified_diff),
sin modelo ni red. Evidencia de que los brazos ZERO están cableados
correctamente ANTES de la corrida con credencial (GATE Z5 mide la calidad
del modelo; este script mide la calidad del harness).

Incluye controles negativos: basura/ops inválidas deben ser RECHAZADAS con
error estructurado (nunca graduadas como válidas).

Ejecutar: python3 experiments/e15/verify_arms.py
Resultado: experiments/e15/results/arms_offline.json
"""
import difflib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "prototype"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "experiments" / "zero"))

import tasks_e3 as T                                    # noqa: E402
import diffutil                                         # noqa: E402
import run_e3                                           # noqa: E402
from aioncore.parser import parse                       # noqa: E402
from aioncore.serial import def_hash                    # noqa: E402
from aionzero.store import HashStore                    # noqa: E402
from gate_z1 import unit_for_def                        # noqa: E402

BASE_DEFS = {d.name: def_hash(d) for d in parse(T.BASE).defs}


def changed_blocks(cr):
    """Bloques de texto EN BRUTO de las defs cambiadas/nuevas + los @use del
    fichero — lo que un modelo correcto devolvería en el brazo delta
    (sin envelope JSON). Independiente del código bajo verificación."""
    lines = cr.new_source.split("\n")
    uses = [l for l in lines if l.startswith("@use")]
    blocks = []
    for d in parse(cr.new_source).defs:
        if d.name in BASE_DEFS and def_hash(d) == BASE_DEFS[d.name]:
            continue  # def sin cambios: el brazo delta no la re-emite
        pat = re.compile(rf"^(fn|typ)\s+{re.escape(d.name)}\b")
        start = next(i for i, l in enumerate(lines) if pat.match(l))
        end = len(lines)
        for j in range(start + 1, len(lines)):
            if re.match(r"^(fn|typ)\s", lines[j]):
                end = j
                break
        blocks.append("\n".join(lines[start:end]).rstrip())
    return uses, blocks


def derive_zero_ops(cr):
    """Ops JSON (refs por nombre) que un modelo correcto emitiría: solo las
    defs cambiadas/nuevas, unidad completa con sus @use/@cap."""
    ops = []
    for d in parse(cr.new_source).defs:
        u = unit_for_def(cr.new_source, d.name)
        if d.name in BASE_DEFS:
            if def_hash(d) != BASE_DEFS[d.name]:
                ops.append({"op": "replace", "name": d.name, "src": u})
        else:
            ops.append({"op": "add", "src": u})
    return ops


def main():
    st0 = HashStore()
    st0.load_as_units(T.BASE)
    base_schemas = st0.available()

    rows = []
    for cr in T.CHANGES:
        row = {"cid": cr.cid, "kind": cr.kind}
        last_msg = ""

        # brazo regen: programa completo
        ok, last_msg = run_e3.grade_source(cr.new_source, cr.new_tests)
        row["regen"] = bool(ok)

        # brazo diff: parche unificado derivado → diffutil → graduar
        patch = "".join(difflib.unified_diff(T.BASE.splitlines(keepends=True),
                                             cr.new_source.splitlines(keepends=True), n=3))
        try:
            applied = diffutil.apply_unified_diff(T.BASE, patch)
            ok, last_msg = run_e3.grade_source(applied, cr.new_tests)
            row["diff"] = bool(ok)
        except ValueError as e:
            row["diff"] = False
            last_msg = f"patch: {e}"

        # brazo zero: ops JSON (refs por nombre) con fences, como el contrato
        ops = derive_zero_ops(cr)
        text = "```json\n" + json.dumps({"ops": ops}, ensure_ascii=False) + "\n```"
        ok, last_msg, ops_valid = run_e3.grade_via_store(text, cr, "zero", base_schemas)
        row["zero"] = {"ok": bool(ok), "ops_valid": bool(ops_valid), "n_ops": len(ops)}

        # brazo delta: defs en bruto + @use, sin envelope
        uses, blocks = changed_blocks(cr)
        dtext = (("\n".join(uses) + "\n\n") if uses else "") + "\n\n".join(blocks)
        ok, last_msg, ops_valid = run_e3.grade_via_store(dtext, cr, "delta", base_schemas)
        row["delta"] = {"ok": bool(ok), "ops_valid": bool(ops_valid), "n_blocks": len(blocks)}

        rows.append(row)
        if not all([row["regen"], row["diff"], row["zero"]["ok"], row["delta"]["ok"]]):
            print(f"FALLO {cr.cid}: {json.dumps(row)} — último msg: {last_msg}")

    # controles negativos: el harness debe RECHAZAR salida inválida
    neg = []
    ok, m, v = run_e3.grade_via_store("hola mundo", cr, "zero", base_schemas)
    neg.append({"case": "zero_garbage", "rejected": (not ok) and (not v), "msg": m[:80]})
    ok, m, v = run_e3.grade_via_store(
        '{"ops":[{"op":"call","name":"nope","args":[]}]}', cr, "zero", base_schemas)
    neg.append({"case": "zero_unknown_call", "rejected": not ok, "msg": m[:80]})
    ok, m, v = run_e3.grade_via_store("fn broken : ( -> &{ = ", cr, "delta", base_schemas)
    neg.append({"case": "delta_syntax_error", "rejected": not ok, "msg": m[:80]})
    ok, m = run_e3.grade_source("fn x : (i64) -> i64 &{} = 1",
                                [("x", [2], 999)])
    neg.append({"case": "grade_mismatch_detects", "rejected": not ok, "msg": m[:80]})

    all_ok = (all(r["regen"] and r["diff"] and r["zero"]["ok"] and r["delta"]["ok"]
                  for r in rows)
              and all(n["rejected"] for n in neg))
    out = {"verdict": "PASS" if all_ok else "FAIL",
           "note": ("verificación offline de los 4 brazos de E3 con verdad terreno "
                    "determinista; las funciones ejecutadas son las reales del "
                    "harness (grade_source/grade_via_store/diffutil). No mide la "
                    "calidad del modelo (eso es E3-model + GATE Z5, con credencial)."),
           "arms": rows, "negative_controls": neg}
    p = HERE / "results" / "arms_offline.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"verdict": out["verdict"],
                      "arms": [{k: r[k] for k in ("cid", "regen", "diff")} |
                               {"zero": r["zero"]["ok"], "delta": r["delta"]["ok"]}
                               for r in rows],
                      "neg": [n["case"] + (":" if n["rejected"] else "!FAIL") for n in neg]},
                     indent=2, ensure_ascii=False))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())