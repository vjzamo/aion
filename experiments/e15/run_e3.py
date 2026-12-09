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
sys.path.insert(0, str(Path(__file__).parents[2]))  # raíz del repo (aionzero)

import tasks_e3 as T  # noqa: E402


def grade_source(src, tests):
    """Gradúa por ejecución: parse + typecheck + ejecuta cada test
    (nuevos + regresión). Devuelve (ok, msg)."""
    from aioncore.interp import Program, Evaluator
    from aioncore.parser import parse
    from run_e1 import plain_eq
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
    except Exception as e:  # noqa: BLE001
        return False, f"{type(e).__name__}: {e}"


def _parse_ops_json(text):
    """Extrae el payload ops de la respuesta (tolera fences/markdown)."""
    txt = text.strip()
    if txt.startswith("```"):
        parts = txt.split("```")
        txt = parts[1] if len(parts) > 1 else txt.strip("`")
        if txt.lstrip().lower().startswith("json"):
            txt = txt.lstrip()[4:]
    payload = json.loads(txt)
    return payload["ops"] if isinstance(payload, dict) else payload


def _derive_delta_ops(text, base_schemas):
    """Brazo delta: el modelo devuelve defs completas (sin envelope JSON).
    Deriva ops por nombre: replace si el nombre ya existe, add si es nueva.
    Los @use/@cap del texto del modelo se PRESERVAN en cada unidad (el cambio
    puede requerir imports que el base no tiene — p.ej. Ok/Err en C5)."""
    from aioncore import ast as A
    from aioncore.parser import parse
    from aionzero.units import module_to_units
    wrapped = "#aion 1\n@mod z/model\n" + text
    m = parse(wrapped)
    existing = {s["name"] for s in base_schemas}
    ops = []
    for d in m.defs:
        # los efectos de cada def (TFun.effs) se UNIONAN al @cap de la unidad:
        # un cambio que introduzca un efecto (p.ej. io en C6) no exige que el
        # modelo declare @cap — el cumulativo lo deriva determinísticamente.
        effs = d.ttype.effs if d.ttype else frozenset()
        one = A.module(A.Module(lang=1, name="z/one", ver=None, imports=m.imports,
                                caps=frozenset(m.caps) | effs, meta=m.meta,
                                types=m.types, defs=(d,)))
        u = module_to_units(one)[0]
        if d.name in existing:
            ops.append({"op": "replace", "name": d.name, "src": u})
        else:
            ops.append({"op": "add", "src": u})
    return ops


def grade_via_store(text, cr, ops_mode, base_schemas):
    """Gradúa brazo delta/zero: aplica las defs/ops del modelo al store
    base y ejecuta new_tests (nuevos + regresión). Devuelve (ok, msg, ops_valid).
    ops_valid = el batch se aplicó sin errores estructurados (métrica GATE Z5)."""
    from aionzero.store import HashStore
    from aionzero.ops import apply_ops
    from run_e1 import plain_eq
    try:
        ops = _parse_ops_json(text) if ops_mode == "zero" else None
    except Exception as e:  # noqa: BLE001
        return False, f"ops-json: {type(e).__name__}: {str(e)[:120]}", False
    if ops_mode == "delta":
        try:
            ops = _derive_delta_ops(text, base_schemas)
        except Exception as e:  # noqa: BLE001
            return False, f"defs-json: {type(e).__name__}: {str(e)[:120]}", False
    st = HashStore()
    st.load_as_units(T.BASE)
    r = apply_ops(st, ops)
    if not r["ok"]:
        err = r["error"]
        return False, f"ops: {err.get('code')}: {err.get('message', '')[:150]}", False
    for fn, args, exp in cr.new_tests:
        rc = apply_ops(st, [{"op": "call", "name": fn, "args": args}])
        if not rc["ok"]:
            return False, f"call {fn}: {rc['error'].get('code')}", True
        if not plain_eq(rc["results"][0]["value"], exp):
            return False, f"test {fn}{args}: got {rc['results'][0]['value']!r} want {exp!r}", True
    return True, "ok", True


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
    """Cuatro brazos por cambio, con graduación por tests (nuevos + regresión).
    El prompt es semánticamente idéntico entre brazos; solo cambia el formato
    de entrega del cambio (programa completo / parche / defs delta / ops JSON)."""
    from providers import get_provider

    raw = Path(__file__).parent / "results" / "e3_model_raw.jsonl"
    raw.parent.mkdir(exist_ok=True)
    queue = []
    for model in models:
        prov = get_provider(model)
        if not prov.available:
            print(f"OMITIDO {prov.name} (sin credencial)")
            continue
        for i, cr in enumerate(T.CHANGES):
            for arm in ("regen", "diff", "delta", "zero"):
                for rep in range(reps):
                    queue.append((prov, cr, arm, rep))
    # store base para brazos zero/delta (esquemas visibles, sin cuerpos)
    from aionzero.store import HashStore
    from aionzero.ops import ops_prompt_fragment
    base_store = HashStore()
    base_store.load_as_units(T.BASE)
    base_schemas = base_store.available()

    with raw.open("a", encoding="utf-8") as fh:
        for prov, cr, arm, rep in queue:
            old = T.BASE
            ops_valid = None
            if arm == "regen":
                user = (f"Programa actual:\n{old}\n\nCambio solicitado: {cr.spec_neutral}\n"
                        "Devuelve el programa COMPLETO modificado (mismo lenguaje).")
            elif arm == "diff":
                user = (f"Programa actual:\n{old}\n\nCambio solicitado: {cr.spec_neutral}\n"
                        "Devuelve un parche unificado (diff -u) que aplique el cambio.")
            elif arm == "zero":
                # CORRECCIÓN DE SPEC (autorizada por el promotor 2026-12-09, ver
                # changelog): el brazo zero recibía el contrato compacto + esquemas
                # pero NO la sintaxis AION de los cuerpos (hueco estructural idéntico al
                # de E1; pilotos 0 % por construcción). aionzero/ops.py NO se toca
                # (COMPACT_CONTRACT y las mediciones Z3/E5 siguen vigentes) — la
                # enseñanza va del lado del harness.
                user = (ops_prompt_fragment(base_schemas, cr.spec_neutral, compact=True) +
                        "\n\nSintaxis AION de los src (los esquemas dan nombre y tipo): "
                        "fn <nombre> : (<tipos>) -> <ret> &{} = <cuerpo>; args posicionales "
                        "$1,$2; if <c> { <a> } else { <b> }; match <e> { case Ok(y) -> <a>, "
                        "case Err(x) -> <b> }; lambda (x) -> <e>; builtins std/core@1 y "
                        "constructores Ok,Err en @use dentro del src (add,sub,mul,div,rem,eq,"
                        "neq,lt,lte,gt,gte,not,b_and,b_or,len,concat,map,filter,fold,range,"
                        "nth,tail).\n"
                        'Ejemplo: {"op":"replace","name":"square","src":"@use std/core@1 (mul)\\nfn square : (i64) -> i64 &{} = mul($1, $1)"}'
                        "\nResponde SOLO con JSON válido: {\"ops\": [...]}.")
            else:  # delta
                user = (f"Programa actual:\n{old}\n\nCambio solicitado: {cr.spec_neutral}\n"
                        "Devuelve SOLO las definiciones completas que cambian o se añaden "
                        "(las demás permanecen por identidad de contenido).")
            c = prov.complete("Eres un programador experto. Aplica el cambio EXACTAMENTE. "
                              "Solo código." if arm != "zero" else
                              "Operas sobre un store ZERO. Responde SOLO JSON.",
                              user, max_tokens=2048, temperature=0.2)
            if arm == "regen":
                ok, msg = grade_source(c.text, cr.new_tests) if c.ok else (False, c.error)
            elif arm == "diff":
                if not c.ok:
                    ok, msg = False, c.error
                else:
                    try:
                        import diffutil
                        applied = diffutil.apply_unified_diff(old, c.text)
                        ok, msg = grade_source(applied, cr.new_tests)
                    except ValueError as e:
                        ok, msg = False, f"patch: {e}"
                    except Exception as e:  # noqa: BLE001
                        ok, msg = False, f"patch:{type(e).__name__}: {e}"
            else:  # delta | zero
                if not c.ok:
                    ok, msg = False, c.error
                else:
                    ok, msg, ops_valid = grade_via_store(c.text, cr, arm, base_schemas)
            rec = {"provider": prov.name, "model": prov.model, "cid": cr.cid,
                   "arm": arm, "rep": rep, "ok": ok, "error": msg,
                   "tokens_in": c.tokens_in, "tokens_out": c.tokens_out,
                   "latency_s": round(c.latency_s, 3), "cost_usd": c.cost_usd,
                   "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
            if ops_valid is not None:
                rec["ops_valid"] = ops_valid
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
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
