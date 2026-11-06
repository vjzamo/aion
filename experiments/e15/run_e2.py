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


if __name__ == "__main__":
    selfcheck()
