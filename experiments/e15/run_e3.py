"""E3 — runner. Modo offline: mide payloads mecánicos de los 6 cambios.
Modo model (requiere credenciales): tres brazos con el modelo en el bucle y
graduación por tests ocultos (nuevos + regresión)."""
import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[2] / "prototype"))

import tasks_e3 as T  # noqa: E402


def run_offline():
    rows = []
    for i, cr in enumerate(T.CHANGES):
        p = T.arms_payloads(i)
        rows.append({"cid": cr.cid, "kind": cr.kind, **p,
                     "delta_vs_regen": round(p["delta_bytes"] / max(p["regen_bytes"], 1), 3),
                     "delta_vs_diff": round(p["delta_bytes"] / max(p["diff_bytes"], 1), 3)})
    out = {"experiment": "E3-offline", "rows": rows,
           "note": "payloads mecánicos deterministas; la parte con modelo (aplicación "
                   "correcta del cambio) requiere credenciales y es E3-model"}
    p = Path(__file__).parent / "results" / "e3_offline.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


def run_model(models, reps):
    """Tres brazos por cambio, con graduación por tests (nuevos + regresión).
    El prompt es semánticamente idéntico entre brazos; solo cambia el formato
    de entrega del cambio (programa completo / parche / operación delta)."""
    from providers import get_provider
    from run_e1 import plain_eq
    from aioncore.interp import Program, Evaluator, VAdt
    from aioncore.parser import parse
    import difflib

    def grade(src, tests):
        try:
            m = parse(src)
            prog = Program({m.name: src})
            store = prog.load(m.name)
            ev = Evaluator(prog, store)
            for fn, args, exp in tests:
                got = ev.run_def(store, fn, list(args))
                if not plain_eq(got, exp):
                    return False, f"regresión/test {fn}{args}"
            return True, "ok"
        except Exception as e:
            return False, f"{type(e).__name__}: {e}"

    raw = Path(__file__).parent / "results" / "e3_model_raw.jsonl"
    raw.parent.mkdir(exist_ok=True)
    queue = []
    for model in models:
        prov = get_provider(model)
        if not prov.available:
            print(f"OMITIDO {prov.name} (sin credencial)")
            continue
        for i, cr in enumerate(T.CHANGES):
            for arm in ("regen", "diff", "delta"):
                for rep in range(reps):
                    queue.append((prov, cr, arm, rep))
    with raw.open("a", encoding="utf-8") as fh:
        for prov, cr, arm, rep in queue:
            old = T.BASE
            if arm == "regen":
                user = (f"Programa actual:\n{old}\n\nCambio solicitado: {cr.spec_neutral}\n"
                        "Devuelve el programa COMPLETO modificado (mismo lenguaje).")
                extract = lambda s: s
            elif arm == "diff":
                user = (f"Programa actual:\n{old}\n\nCambio solicitado: {cr.spec_neutral}\n"
                        "Devuelve un parche unificado (diff -u) que aplique el cambio.")
                extract = lambda s: s  # aplicar parche requiere parser de diffs: iteración posterior
            else:
                user = (f"Programa actual:\n{old}\n\nCambio solicitado: {cr.spec_neutral}\n"
                        "Devuelve SOLO las definiciones completas que cambian o se añaden "
                        "(las demás permanecen por identidad de contenido).")
                extract = lambda s: s
            c = prov.complete("Eres un programador experto. Aplica el cambio EXACTAMENTe. "
                              "Solo código.", user, max_tokens=2048, temperature=0.2)
            new_src = cr.new_source if arm == "regen" else old  # diff/delta: aplicar es iteración posterior
            ok, msg = (grade(extract(c.text), cr.new_tests) if c.ok and arm == "regen"
                       else (False, "aplicador de parche/delta pendiente de modelo en iteración posterior"))
            fh.write(json.dumps({"provider": prov.name, "model": prov.model, "cid": cr.cid,
                                 "arm": arm, "rep": rep, "ok": ok, "error": msg,
                                 "tokens_in": c.tokens_in, "tokens_out": c.tokens_out,
                                 "latency_s": round(c.latency_s, 3), "cost_usd": c.cost_usd,
                                 "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}, ensure_ascii=False) + "\n")
            fh.flush()
    print("E3-model: corrida registrada en", raw)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--model", nargs="*", help="proveedores con credencial")
    ap.add_argument("--reps", type=int, default=3)
    a = ap.parse_args()
    if a.offline or not a.model:
        run_offline()
    else:
        run_model(a.model, a.reps)
