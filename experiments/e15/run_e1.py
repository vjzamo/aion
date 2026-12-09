"""E1 — orquestación de generación con controles científicos (§10).

Registros: experiments/e15/results/e1_raw.jsonl (trazable por intento)
Agregados: experiments/e15/results/e1_agg.json (bootstrap IC 95% por celda)

Sin credenciales NO produce resultados de modelos: --validate ejecuta la
graduación sobre las soluciones de referencia y reporta disponibilidad.
"""
import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[2] / "prototype"))
sys.path.insert(0, str(Path(__file__).parents[2]))  # raíz del repo (aionzero)

from providers import get_provider, availability  # noqa: E402
from tasks_e1 import TASKS, REPRESENTATIONS  # noqa: E402

RESULTS = Path(__file__).parent / "results"

NEUTRAL_PREAMBLE = (
    "Eres un programador experto. Implementa EXACTAMENTE la siguiente "
    "especificación. Devuelve únicamente el código, sin explicaciones, en un "
    "único bloque de código.\n\nESPECIFICACIÓN:\n"
)

REPS = 5  # repeticiones por celda (predefinidas en la congelación)
TEMP = 0.2
MAX_TOKENS = 2048


ZERO_SYSTEM = (
    "Eres un programador experto operando sobre un store de definiciones "
    "direccionadas por hash (protocolo ZERO zero-ops/v1). El runtime ejecuta "
    "tus operaciones localmente: NO recibes ni devuelves módulos completos, "
    "solo ops JSON. Responde SOLO con JSON válido: {\"ops\": [...]}.\n"
    'Op add: {"op":"add","src":"<def AION completa con anotación>"}\n'
    # CORRECCIÓN DE SPEC (autorizada por el promotor 2026-12-09, ver changelog):
    # la versión pre-registrada no daba la sintaxis AION → ops inválidas por
    # construcción en los pilotos. Patrones siguientes verificados localmente
    # contra apply_ops (op add con @use+fn → call OK) antes de incluirlos.
    "Sintaxis de cada def en src: fn <nombre> : (<tipos args>) -> <ret> &{} = <cuerpo>; "
    "args posicionales $1,$2; if <c> { <a> } else { <b> }; "
    "match <e> { case Ok(y) -> <a>, case Err(x) -> <b> }; lambda (x) -> <e>. "
    "Builtins std/core@1: add,sub,mul,div,rem,neg,lt,lte,gt,gte,eq,neq,not,b_and,b_or,"
    "len,concat,map,filter,fold,range,nth,tail,itos,cat — y los constructores Ok,Err; "
    "los usados se declaran en @use dentro del src.\n"
    'Ejemplo de op add válida: {"op":"add","src":"@use std/core@1 (add)\\nfn add1 : (i64) -> i64 &{} = add($1, 1)"}\n'
    "Reglas: anotación de tipo completa en cada def; builtins vía "
    "@use std/core@1 (nombres) DENTRO del src; una definición por op; sin "
    "prosa ni fences.\n\nESPECIFICACIÓN:\n")


def build_prompt(task, rep: str) -> tuple[str, str]:
    lines = [f"- {task.entry}({', '.join(map(str, a))}) == {exp}" for a, exp in task.hidden_tests]
    user = (f"{task.spec}\n\nFunción de entrada: {task.entry}\n"
            f"Comportamiento esperado (se verificará con pruebas):\n" + "\n".join(lines) +
            f"\n\nFORMATO DE SALIDA: {REPRESENTATIONS[rep]}")
    if rep == "zero":
        # brazo ZERO: contrato + store vacío (generación) — sin fuente alguno
        return ZERO_SYSTEM, user
    return NEUTRAL_PREAMBLE, user


def grade_zero(code: str, task) -> tuple[bool, str, bool]:
    """Gradúa la respuesta ZERO del modelo: parsea ops JSON → apply_ops en
    store nuevo → call por nombre → hidden tests (plain_eq). Devuelve
    (ok, msg, ops_valid): ops_valid = el lote aplicó sin errores estructurados
    (métrica GATE Z5: ops válidas sin reparación). Un intento, sin reparación
    (condiciones equivalentes a los demás brazos)."""
    from aionzero.store import HashStore
    from aionzero.ops import apply_ops
    txt = code.strip()
    if txt.startswith("```"):
        txt = txt.split("```")[1] if "```" in txt[3:] else txt.strip("`")
        if txt.lstrip().startswith("json"):
            txt = txt.lstrip()[4:]
    try:
        payload = json.loads(txt)
        ops = payload["ops"] if isinstance(payload, dict) else payload
    except Exception as e:  # noqa: BLE001
        return False, f"ops-json: {type(e).__name__}: {str(e)[:120]}", False
    st = HashStore()
    r = apply_ops(st, ops)
    if not r["ok"]:
        err = r["error"]
        return False, f"ops-invalidas: {err.get('code')}: {err.get('message', '')[:150]}", False
    rc = apply_ops(st, [{"op": "call", "name": task.entry,
                         "args": task.hidden_tests[0][0]}])
    # call de validación inicial (formato/name); la graduación real es por test
    for args, exp in task.hidden_tests:
        rc = apply_ops(st, [{"op": "call", "name": task.entry, "args": args}])
        if not rc["ok"]:
            return False, f"call: {rc['error'].get('code')}: {rc['error'].get('message', '')[:120]}", True
        got = rc["results"][0]["value"]
        if not plain_eq(got, exp):
            return False, f"test {task.entry}{args}: got {got!r} want {exp!r}", True
    return True, "ok", True


def plain_eq(a, b) -> bool:
    """Igualdad estructural con la semántica del runtime (bool antes que int)."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return type(a) is type(b) and a == b
    if isinstance(a, str) or isinstance(b, str):
        return isinstance(a, str) and isinstance(b, str) and a == b
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(plain_eq(x, y) for x, y in zip(a, b))
    if hasattr(a, "tag") and hasattr(b, "tag"):
        return (a.tag == b.tag and len(a.fields) == len(b.fields)
                and all(plain_eq(x, y) for x, y in zip(a.fields, b.fields)))
    return False


def grade_aion(code: str, task) -> tuple[bool, str]:
    from aioncore.interp import Program, Evaluator
    from aioncore.parser import parse
    if "```" in code:
        blocks = [b.split("\n", 1)[1] if "\n" in b else "" for b in code.split("```")]
        code = next((b for b in blocks if b.strip().startswith("#aion")), code)
    try:
        m = parse(code)
    except Exception as e:
        return False, f"parse: {e}"
    try:
        prog = Program({m.name: code})
        store = prog.load(m.name)
        ev = Evaluator(prog, store)
        for args, exp in task.hidden_tests:
            got = ev.run_def(store, task.entry, list(args))
            if not plain_eq(got, exp):
                return False, f"test {args}: {got!r} != {exp!r}"
        return True, "ok"
    except Exception as e:
        return False, f"runtime: {type(e).__name__}: {e}"


def grade_python(code: str, task) -> tuple[bool, str]:
    if "```" in code:
        blocks = [b.split("\n", 1)[1] if "\n" in b else "" for b in code.split("```")]
        code = next((b for b in blocks if "def " in b), code)
    ns = {}
    try:
        exec(code, ns)
    except Exception as e:
        return False, f"exec: {type(e).__name__}: {e}"
    fn = ns.get(task.entry)
    if not callable(fn):
        return False, "entry no encontrada"
    for args, exp in task.hidden_tests:
        try:
            got = fn(*args)
        except Exception as e:
            return False, f"runtime {args}: {type(e).__name__}: {e}"
        if not plain_eq(got, exp):
            return False, f"test {args}: {got!r} != {exp!r}"
    return True, "ok"


def selfcheck():
    """--validate: el harness gradúa las SOLUCIONES DE REFERENCIA (sin modelos)."""
    report = {"tasks": [], "providers": availability(), "mode": "selfcheck"}
    from aionzero.units import module_to_units
    for t in TASKS:
        ok_a, msg_a = grade_aion(t.aion_ref, t)
        ok_p, msg_p = grade_python(t.py_ref, t)
        # brazo zero: ops derivadas determinísticamente de la referencia
        zero_ops = json.dumps({"ops": [{"op": "add", "src": u}
                                       for u in module_to_units(t.aion_ref)]})
        ok_z, msg_z, ov = grade_zero(zero_ops, t)
        report["tasks"].append({"tid": t.tid, "category": t.category,
                                "aion_ref_grades": ok_a, "aion_msg": msg_a,
                                "python_ref_grades": ok_p, "python_msg": msg_p,
                                "zero_ref_grades": ok_z, "zero_msg": msg_z,
                                "zero_ops_valid": ov})
    ok_all = all(t["aion_ref_grades"] and t["python_ref_grades"] and t["zero_ref_grades"]
                 for t in report["tasks"])
    report["verdict"] = "PASS" if ok_all else "FAIL"
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if ok_all else 1


def run_campaign(models: list[str], reps: int, out_prefix: str):
    """Campaña real: requiere credenciales. Orden aleatorizado por corrida."""
    queue = []
    for model in models:
        prov = get_provider(*model.split(":", 1)) if ":" in model else get_provider(model)
        if not prov.available:
            print(f"OMITIDO {prov.name} (sin credencial {prov.env_var})")
            continue
        for t in TASKS:
            for rep in REPRESENTATIONS:
                for i in range(reps):
                    queue.append((prov, t, rep, i))
    random.Random(2026).shuffle(queue)  # aleatorización del orden (§10)
    raw = RESULTS / f"{out_prefix}_raw.jsonl"
    raw.parent.mkdir(exist_ok=True)
    # Reanudación (§2 del mandato): celdas ya completadas se saltan
    done = set()
    if raw.exists():
        for line in raw.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done.add((r["model"], r["task"], r["rep"], r["i"]))
    with raw.open("a", encoding="utf-8") as fh:
        for prov, t, rep, i in queue:
            if (prov.model, t.tid, rep, i) in done:
                continue
            system, user = build_prompt(t, rep)
            c = prov.complete(system, user, max_tokens=MAX_TOKENS, temperature=TEMP)
            ops_valid = None
            if rep == "python":
                ok, msg = grade_python(c.text, t) if c.ok else (False, c.error)
            elif rep == "zero":
                ok, msg, ops_valid = grade_zero(c.text, t) if c.ok else (False, c.error, False)
            else:
                ok, msg = grade_aion(c.text, t) if c.ok else (False, c.error)
            rec = as_rec(prov, t, rep, i, c, ok, msg)
            if ops_valid is not None:
                rec["ops_valid"] = ops_valid  # métrica GATE Z5 (solo brazo zero)
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"{prov.name}/{t.tid}/{rep}#{i}: {'OK' if ok else 'FAIL'} "
                  f"({c.tokens_in}+{c.tokens_out} tok, {c.latency_s:.1f}s)")
    return aggregate(raw)


def as_rec(prov, t, rep, i, c, ok, msg):
    return {"provider": prov.name, "model": prov.model, "task": t.tid,
            "category": t.category, "rep": rep, "i": i,
            "ok": ok, "error": msg, "tokens_in": c.tokens_in, "tokens_out": c.tokens_out,
            "tokens_in_source": c.tokens_in_source, "latency_s": round(c.latency_s, 3),
            "cost_usd": c.cost_usd, "dry_run": c.dry_run,
            "prompt_sha": c.prompt_sha, "response_sha": c.response_sha,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}


def aggregate(raw_path: Path) -> dict:
    """Agregado por celda (modelo×tarea×rep) + IC 95% bootstrap de tokens totales."""
    rows = [json.loads(l) for l in raw_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    cells: dict = {}
    for r in rows:
        key = (r["model"], r["task"], r["rep"])
        cells.setdefault(key, []).append(r)
    agg = []
    for (model, task, rep), rs in sorted(cells.items()):
        totals = [r["tokens_in"] + r["tokens_out"] for r in rs]
        oks = [r["ok"] for r in rs]
        agg.append({
            "model": model, "task": task, "rep": rep, "n": len(rs),
            "pass_rate": sum(oks) / len(oks),
            "tokens_total_mean": statistics.mean(totals),
            "tokens_total_ci95": bootstrap_ci(totals),
            "attempts_to_correct": attempts_to_correct(rs),
            "latency_mean_s": round(statistics.mean(r["latency_s"] for r in rs), 3),
        })
    out = {"n_runs": len(rows), "cells": agg,
           "note": "modelos NO mezclados en agregados (§10)"}
    p = raw_path.with_name(raw_path.stem.replace("_raw", "_agg") + ".json")
    p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def attempts_to_correct(rs) -> int | None:
    """Nº de intentos hasta el primer éxito dentro de la celda (None si nunca)."""
    for i, r in enumerate(sorted(rs, key=lambda x: x["i"]), 1):
        if r["ok"]:
            return i
    return None


def bootstrap_ci(vals, n=2000, alpha=0.05):
    if len(vals) < 2:
        return None
    rng = random.Random(7)
    means = [statistics.mean(rng.choices(vals, k=len(vals))) for _ in range(n)]
    means.sort()
    lo = means[int(alpha / 2 * n)]
    hi = means[int((1 - alpha / 2) * n) - 1]
    return [round(lo, 1), round(hi, 1)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--models", nargs="*", help="p.ej. openai openai:gpt-4o anthropic")
    ap.add_argument("--reps", type=int, default=REPS)
    ap.add_argument("--out", default="e1")
    a = ap.parse_args()
    if a.validate or not a.models:
        sys.exit(selfcheck())
    print(json.dumps(run_campaign(a.models, a.reps, a.out), indent=2, ensure_ascii=False))
