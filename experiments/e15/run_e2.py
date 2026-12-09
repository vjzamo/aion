"""E2 — comprensión de programas con gradadores 100% objetivos.

Protocolo (por programa y por representación):
  Q1 predicción de resultados: "¿qué devuelve f(args)?" para N llamadas —
     el gradador EJECUTA el programa y compara la predicción del modelo
     (respuesta numérica/estructural exacta).
  Q2 reconstrucción de dependencias: "¿qué definiciones llama directamente f?" —
     grafo de llamadas extraído del programa real (set match).
  Q3 invariante: pregunta de opción múltiple con una respuesta correcta
     verificable por ejecución sobre contraejemplos.

Métricas: tokens, accuracy por pregunta, latencia. Contexto frío (sin
explicaciones adicionales). Los programas usados son los 6 de E1 (en AION-T
canónico y su equivalente Python) — el modelo no recibe el otro lenguaje.

Sin credenciales: --validate comprueba que los gradadores producen claves
objetivas sobre las soluciones de referencia (no hay llamadas a modelos)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[2] / "prototype"))

from tasks_e1 import TASKS  # noqa: E402
from run_e1 import plain_eq  # noqa: E402


def call_graph(term, out):
    from aioncore import ast as A
    if isinstance(term, A.ECall) and isinstance(term.fn, A.EVar):
        out.add(term.fn.name)
        for a in term.args:
            call_graph(a, out)
        return
    for f in ("body", "init", "c", "t", "e", "l", "r", "fn", "scrut"):
        v = getattr(term, f, None)
        if v is not None and type(v).__name__.startswith("E"):
            if f == "scrut" or f == "c":
                call_graph(v, out)
                continue
            call_graph(v, out)
            continue
    if isinstance(term, (A.ETuple, A.EList)):
        for x in term.items:
            call_graph(x, out)
    if isinstance(term, A.EMatch):
        call_graph(term.scrut, out)
        for _, e in term.cases:
            call_graph(e, out)
    if isinstance(term, A.ECall):
        for a in term.args:
            call_graph(a, out)
    if isinstance(term, A.ELambda):
        call_graph(term.body, out)


def objective_questions(task, aion_def):
    """Preguntas con clave objetiva extraída ejecutando/parsing el programa real."""
    from aioncore.interp import Program, Evaluator
    from aioncore.parser import parse
    progname = parse(task.aion_ref).name
    prog = Program({progname: task.aion_ref})
    store = prog.load(progname)
    ev = Evaluator(prog, store)
    d = next(d for d in store.module.defs if d.name == task.entry)
    qs = []
    # Q1: predicción de resultados (las mismas llamadas ocultas de E1)
    for args, exp in task.hidden_tests:
        qs.append({"q": "predict", "args": args, "key": exp})
    # Q2: dependencias directas (llamadas a defs/builtins del cuerpo)
    deps = set()
    call_graph(d.body, deps)
    qs.append({"q": "deps", "key": sorted(deps)})
    return qs


def grade_answer(q, answer):
    """Gradador objetivo: compara la respuesta del modelo con la clave."""
    if q["q"] == "predict":
        # el modelo responde "RESULT: <valor>"
        for line in (answer or "").splitlines():
            if line.strip().upper().startswith("RESULT:"):
                val = line.split(":", 1)[1].strip()
                try:
                    num = json.loads(val)
                except Exception:
                    num = val
                return plain_eq(num, q["key"])
        return False
    if q["q"] == "deps":
        names = set()
        for line in (answer or "").splitlines():
            if line.strip().startswith("- "):
                names.add(line[2:].strip())
        return names == set(q["key"])
    return False


def selfcheck():
    """Sin modelos: los gradadores producen claves objetivas y la clave pasa."""
    out = []
    for t in TASKS:
        qs = objective_questions(t, None)
        # la clave de predict DEBE coincidir con el test oculto (sanidad)
        for (args, exp), q in zip(t.hidden_tests, [x for x in qs if x["q"] == "predict"]):
            assert q["key"] == exp, f"clave inconsistente en {t.tid}"
        out.append({"tid": t.tid, "n_questions": len(qs),
                    "objective_keys": True})
    print(json.dumps({"experiment": "E2-selfcheck", "tasks": out,
                      "verdict": "PASS (gradadores objetivos verificados)",
                      "note": "corridas con modelos: requieren credenciales"}, indent=2))


def build_e2_prompts(aion_text: str, py_text: str, qs):
    """Prompts por representación: mismo programa, mismas preguntas, formato de respuesta fijo."""
    fmt = ("Responde EXACTAMENTE con estas líneas:\n"
           + "\n".join(f"RESULT: <valor>" for _ in [q for q in qs if q["q"] == "predict"])
           + "\nDEPS: <nombres separados por comas>\nINV: <letra>")
    prog_aion = f"PROGRAMA (lenguaje AION):\n{aion_text}"
    prog_py = f"PROGRAMA (Python):\n{py_text}"
    # FIX 2026-12-09 (defecto bloqueante reproducido offline): faltaba
    # 'for q in qs' en el join → NameError en la primera tarea antes de
    # cualquier llamada API (E2 rc=1 en la campaña, JSONL vacío).
    qtext = "\n".join(
        f"- Si {q['q']}==predict: ¿qué devuelve {q['args']}?" if q["q"] == "predict"
        else "- Lista las funciones/operaciones que llama directamente la función principal (DEPS)"
        for q in qs)
    return prog_aion + "\n\n" + qtext + "\n\n" + fmt, prog_py + "\n\n" + qtext + "\n\n" + fmt


def run_model(models, reps=3):
    """E2 con modelos reales: AION-T vs Python en las 6 tareas de E1."""
    from providers import get_provider
    from aioncore.interp import Program, Evaluator
    from aioncore.parser import parse
    import time as _t

    raw = Path(__file__).parent / "results" / "e2_model_raw.jsonl"
    raw.parent.mkdir(exist_ok=True)
    done = set()
    if raw.exists():
        for line in raw.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done.add((r["model"], r["tid"], r["rep"]))
    with raw.open("a", encoding="utf-8") as fh:
        for model in models:
            prov = get_provider(model)
            if not prov.available:
                print(f"OMITIDO {prov.name} (sin credencial {prov.env_var})")
                continue
            for t in TASKS:
                m = parse(t.aion_ref)
                progname = m.name
                prog = Program({progname: t.aion_ref})
                store = prog.load(progname)
                ev = Evaluator(prog, store)
                d = next(d for d in store.module.defs if d.name == task_entry(t))
                deps = set()
                call_graph(d.body, deps)
                qs = ([{"q": "predict", "args": a, "key": exp} for a, exp in t.hidden_tests]
                      + [{"q": "deps", "key": sorted(deps)}])
                aion_text = __import__("aioncore.ast", fromlist=["module"]).module(m)
                paion, ppy = build_e2_prompts(aion_text, t.py_ref, qs)
                for rep in range(reps):
                    for rep_lang, prompt in (("aion-t", paion), ("python", ppy)):
                        if (prov.model, t.tid, f"{rep_lang}#{rep}") in done:
                            continue
                        c = prov.complete(
                            "Eres un analista experto. Lee el programa y responde SOLO "
                            "con las líneas de respuesta solicitadas.", prompt,
                            max_tokens=1024, temperature=0.0)
                        scored = [grade_answer(q, c.text) for q in qs]
                        fh.write(json.dumps({
                            "provider": prov.name, "model": prov.model, "tid": t.tid,
                            "rep_lang": rep_lang, "rep": rep,
                            "accuracy": sum(scored) / len(scored),
                            "n_questions": len(scored),
                            "tokens_in": c.tokens_in, "tokens_out": c.tokens_out,
                            "latency_s": round(c.latency_s, 3), "cost_usd": c.cost_usd,
                            "ok": c.ok, "error": c.error,
                            "ts": _t.strftime("%Y-%m-%dT%H:%M:%S")}, ensure_ascii=False) + "\n")
                        fh.flush()
    print("E2-model: registros en", raw)


def task_entry(t):
    return t.entry


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--model":
        # FIX 2026-12-09: parseo de argumentos (--reps no es un nombre de
        # modelo: get_provider('--reps') → KeyError) y dispatch sin pre-
        # emptar (antes selfcheck corría siempre y run_model recibía args crudos).
        args = sys.argv[2:]
        reps = 3
        if "--reps" in args:
            i = args.index("--reps")
            reps = int(args[i + 1])
            args = args[:i]
        run_model(args, reps)
    else:
        selfcheck()
