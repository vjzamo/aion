"""E5-real (GATE D) — runner multiagente con modelos en el bucle.

Protocolo PRE-REGISTRADO en docs/AION_CHANGELOG.md, sección "Sesión 17
cont. (V)" (2026-12-09), ANTES de cualquier llamada. Resumen:

- Escenario: módulo ex_collections evoluciona en 3 pasos (crear → evens a
  múltiplos de 3 → añadir cube/cubes). Ground truth verificado offline.
- Modos acotados (autorización del promotor): A-prose, B-python-refs,
  D-aion-t, G-aion-zero.
- Cadena por modo×rep: 3 llamadas de relevo (una por paso; el arquitecto
  queda incorporado en la spec S1) + integrador SOLO en A (la prosa no es
  ejecutable: el integrador la re-instanta en AION). En G el receptor es el
  HashStore local (verificación de coste cero API).
- Graduación 100% local y objetiva: por paso (cuando el artefacto es
  verificable: B exec+tests, D parse+tests, G apply_ops+calls+tests) y
  final (suite v3 completa). Intento único SIN reparación.
- Artefacto inválido en el paso k → el paso k+1 recibe el último estado
  VÁLIDO + nota de fallo (regla de degradación pre-registrada).
- Reanudación por (modo, rep, paso): las llamadas completadas se saltan y
  la cadena se reconstruye desde response_text; cada rep completada escribe
  un registro summary (total_tokens, final_correct); las reps sin summary
  quedan excluidas de agregados y se reportan como incompletas.
- Criterio GATE D (pre-registrado, NO tunable post-hoc): un modo demuestra
  ventaja si su media de tokens totales por rep es MENOR que ambas baselines
  (A-prose y B-python-refs) Y su corrección final es ≥ 2/3 de las reps.
  GATE D CUMPLE si algún modo AION (D o G) lo cumple.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[2] / "prototype"))
sys.path.insert(0, str(Path(__file__).parents[2]))  # raíz del repo (aionzero)

# Pool de registros (a nivel de módulo para ser redirigible en tests offline
# — lección de la contaminación del pool E2 por test stub, sesión 17 IV).
E5_RAW = Path(__file__).parent / "results" / "e5_real_raw.jsonl"

E5_REAL_MODES = ["A-prose", "B-python-refs", "D-aion-t", "G-aion-zero"]

# Specs semánticamente idénticas para todos los modos (neutralidad como en E1).
E5_SPECS = [
    "Crear el módulo ex/collections con: square(i64)->i64 (n al cuadrado), "
    "squares([i64])->[i64] (el cuadrado de cada elemento), "
    "evens([i64])->[i64] (los elementos divisibles por 2), "
    "total([i64])->i64 (la suma de los elementos), "
    "upto(i64)->[i64] (la lista [0, 1, ..., n-1]).",
    "Cambiar evens para que devuelva los elementos divisibles por 3 en vez "
    "de los divisibles por 2. Nada más cambia.",
    "Añadir cube(i64)->i64 (n al cubo) y cubes([i64])->[i64] (el cubo de "
    "cada elemento).",
]

# Tests de comportamiento por paso (nuevos + regresión), del relay G
# verificado offline (zero_relay_pass). La suite final es la del paso 3.
E5_STEP_TESTS = {
    1: [("square", [5], 25), ("squares", [[1, 2, 3]], [1, 4, 9]),
        ("evens", [[1, 2, 3, 4]], [2, 4]), ("total", [[1, 2, 3]], 6),
        ("upto", [3], [0, 1, 2])],
    2: [("evens", [[1, 2, 3, 4, 5, 6]], [3, 6]), ("square", [5], 25),
        ("squares", [[1, 2, 3]], [1, 4, 9]), ("total", [[1, 2, 3]], 6),
        ("upto", [3], [0, 1, 2])],
    3: [("cube", [3], 27), ("cubes", [[1, 2, 3]], [1, 8, 27]),
        ("evens", [[1, 2, 3, 4, 5, 6]], [3, 6]), ("square", [5], 25),
        ("squares", [[1, 2, 3]], [1, 4, 9]), ("total", [[1, 2, 3]], 6),
        ("upto", [3], [0, 1, 2])],
}
E5_SUITE_V3 = E5_STEP_TESTS[3]

E5_SYSTEM_BASE = ("Eres un programador experto en un relevo multiagente. "
                  "Aplica el cambio EXACTAMENTE. Responde SOLO en el formato "
                  "solicitado.")


# ---------------------------------------------------------------- graduadores

def e5_grade_aion(src, tests):
    """Gradúa un módulo AION multi-función por ejecución. Misma semántica que
    el graduador congelado de E1 (tolera fences seleccionando el bloque
    '#aion', parsea, carga, ejecuta cada test con plain_eq) — pero multi-
    función: grade_aion de E1 gradúa UNA entrada (task.entry), insuficiente
    aquí (bug detectado por el test stub offline ANTES de la corrida real)."""
    from aioncore.interp import Program, Evaluator
    from aioncore.parser import parse
    from run_e1 import plain_eq
    txt = src.strip()
    if "```" in txt:
        blocks = [b.split("\n", 1)[1] if "\n" in b else "" for b in txt.split("```")]
        txt = next((b for b in blocks if b.strip().startswith("#aion")), txt)
    try:
        m = parse(txt)
    except Exception as e:  # noqa: BLE001
        return False, f"parse: {e}"
    try:
        prog = Program({m.name: txt})
        store = prog.load(m.name)
        ev = Evaluator(prog, store)
        for fn, args, exp in tests:
            got = ev.run_def(store, fn, list(args))
            if not plain_eq(got, exp):
                return False, f"test {fn}{args}: got {got!r} want {exp!r}"
        return True, "ok"
    except Exception as e:  # noqa: BLE001
        return False, f"runtime: {type(e).__name__}: {e}"


def e5_grade_python(src, tests):
    """Gradúa código Python multi-función por ejecución (misma semántica de
    igualdad que los demás brazos: plain_eq)."""
    from run_e1 import plain_eq
    if "```" in src:
        blocks = [b.split("\n", 1)[1] if "\n" in b else "" for b in src.split("```")]
        src = next((b for b in blocks if "def " in b), src)
    ns = {}
    try:
        exec(src, ns)  # noqa: S102 — gradador offline sobre salida de modelo
    except Exception as e:  # noqa: BLE001
        return False, f"exec: {type(e).__name__}: {e}"
    for fn, args, exp in tests:
        f = ns.get(fn)
        if not callable(f):
            return False, f"función {fn} no encontrada"
        try:
            got = f(*args)
        except Exception as e:  # noqa: BLE001
            return False, f"runtime {fn}{args}: {type(e).__name__}: {e}"
        if not plain_eq(got, exp):
            return False, f"test {fn}{args}: got {got!r} want {exp!r}"
    return True, "ok"


def e5_parse_ops(text):
    """Extrae el payload ops de la respuesta (tolera fences/markdown, igual
    que el graduador zero de E1). Devuelve la lista de ops."""
    txt = text.strip()
    if txt.startswith("```"):
        parts = txt.split("```")
        txt = parts[1] if len(parts) > 1 else txt.strip("`")
        if txt.lstrip().lower().startswith("json"):
            txt = txt.lstrip()[4:]
    payload = json.loads(txt)
    return payload["ops"] if isinstance(payload, dict) else payload


def e5_store_from_batches(batches):
    """Reconstruye un HashStore reproduciendo deterministicamente las tandas
    de ops comprometidas (local, coste cero API; sin riesgo de corrupción:
    cada validación ocurre sobre un store nuevo)."""
    from aionzero.store import HashStore
    from aionzero.ops import apply_ops
    st = HashStore()
    for batch in batches:
        apply_ops(st, batch)
    return st


def e5_schema_snapshot(batches):
    """Snapshot JSON de esquemas visibles (lo que recibe el agente G)."""
    return json.dumps([s["schema"] for s in e5_store_from_batches(batches).available()])


# ------------------------------------------------------------------- la cadena

def e5_run_chain(mode, rep, prov, done, fh):
    """Ejecuta la cadena de relevo de un modo×rep.

    done: {(modo, rep, paso): (response_text, step_valid)} — llamadas ya
    registradas (reanudación). Escribe un registro por llamada (flush
    inmediato) y un registro summary al completar la rep. Devuelve
    (total_tokens, final_correct)."""
    from run_e1 import ZERO_SYSTEM
    from tasks_e1 import REPRESENTATIONS
    from aionzero.ops import apply_ops
    from run_e1 import plain_eq

    fmt_a = ("Responde SOLO con la descripción en lenguaje natural del ESTADO "
             "COMPLETO del módulo tras aplicar el cambio (todas las funciones, "
             "sus firmas y su comportamiento exacto). Sin código.")
    fmt_b = ("Responde SOLO con el código Python COMPLETO actualizado; en la "
             "última línea: DEPS: <nombres de función separados por comas>.")
    fmt_d = REPRESENTATIONS["aion-t"]  # enseñanza de sintaxis verificada (sesión III)
    total_tokens = 0
    state = ""        # último artefacto (prose/python/aion) para el siguiente paso
    valid = False     # ¿el estado actual es válido? (degradación pre-registrada)
    g_batches = []    # G: tandas de ops comprometidas (store cumulativo)
    steps_valid = {}

    def record(step, role, c, step_valid, step_msg):
        nonlocal total_tokens
        total_tokens += c.tokens_in + c.tokens_out
        rec = {"mode": mode, "rep": rep, "step": step, "role": role,
               "provider": prov.name, "model": prov.model,
               "ok": c.ok, "error": c.error,
               "tokens_in": c.tokens_in, "tokens_out": c.tokens_out,
               "tokens_in_source": c.tokens_in_source,
               "latency_s": round(c.latency_s, 3), "cost_usd": c.cost_usd,
               "prompt_sha": getattr(c, "prompt_sha", None),
               "response_sha": getattr(c, "response_sha", None),
               "response_text": c.text, "step_valid": step_valid,
               "step_msg": step_msg, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        fh.flush()

    def degrade_note(step):
        prev_ok = steps_valid.get(step - 1, True)
        if step > 1 and prev_ok is False:
            return (f"AVISO: el artefacto del paso {step - 1} era inválido. "
                    "El estado válido sigue siendo el anterior. Aplica el "
                    "cambio sobre ESE estado.")
        return ""

    for step in (1, 2, 3):
        key = (mode, rep, step)
        spec = E5_SPECS[step - 1]
        if key in done:
            # reanudación: reconstruir estado desde el registro guardado
            text, svalid = done[key]
            if mode == "G-aion-zero":
                if svalid:
                    g_batches.append(e5_parse_ops(text))
            elif svalid or mode == "A-prose":
                state = text
                valid = svalid if mode != "A-prose" else True
            steps_valid[step] = svalid
            continue
        # construir prompt del paso
        if mode == "A-prose":
            prev = ("Estado inicial: proyecto vacío." if step == 1
                    else f"Estado actual (descripción):\n{state}")
            user = f"{prev}\n\nTarea del paso {step}: {spec}\n\n{fmt_a}"
        elif mode == "B-python-refs":
            prev = ("Estado inicial: módulo vacío (sin definiciones)." if step == 1
                    else f"Estado actual (código Python):\n{state}")
            user = f"{prev}\n\nTarea del paso {step}: {spec}\n\n{degrade_note(step)}\n\n{fmt_b}"
        elif mode == "D-aion-t":
            prev = ("Estado inicial: módulo vacío (sin definiciones)." if step == 1
                    else f"Estado actual (módulo AION):\n{state}")
            user = f"{prev}\n\nTarea del paso {step}: {spec}\n\n{degrade_note(step)}\n\nFORMATO DE SALIDA: {fmt_d}"
        else:  # G-aion-zero
            snap = e5_schema_snapshot(g_batches)
            user = (f"Esquemas disponibles en el store:\n{snap}\n\n"
                    f"Tarea del paso {step}: {spec}\n\n{degrade_note(step)}\n\n"
                    'Responde SOLO con JSON válido: {"ops": [...]}. Una '
                    "definición por op add/replace.")
        system = ZERO_SYSTEM if mode == "G-aion-zero" else E5_SYSTEM_BASE
        c = prov.complete(system, user, max_tokens=2048, temperature=0.2)
        # graduación local del paso (intento único, sin reparación)
        if not c.ok:
            record(step, "relevo", c, False, c.error)
            steps_valid[step] = False
            continue
        if mode == "A-prose":
            state = c.text
            steps_valid[step] = None  # prosa no graduable por paso (pre-registrado)
            record(step, "relevo", c, None, "prosa: no graduable por paso")
            continue
        if mode == "B-python-refs":
            ok, msg = e5_grade_python(c.text, E5_STEP_TESTS[step])
        elif mode == "D-aion-t":
            ok, msg = e5_grade_aion(c.text, E5_STEP_TESTS[step])
        else:  # G: validar sobre store nuevo (committed + candidato); commit sólo si OK
            try:
                cand = e5_parse_ops(c.text)
            except Exception as e:  # noqa: BLE001
                cand, ok, msg = None, False, f"ops-json: {type(e).__name__}: {str(e)[:120]}"
            if cand is not None:
                st = e5_store_from_batches(g_batches)
                r = apply_ops(st, cand)
                if not r["ok"]:
                    ok, msg = False, f"ops: {r['error'].get('code')}: {str(r['error'].get('message', ''))[:120]}"
                else:
                    ok, msg, failed = True, "ok", []
                    for fn, args, exp in E5_STEP_TESTS[step]:
                        rc = apply_ops(st, [{"op": "call", "name": fn, "args": args}])
                        if not (rc["ok"] and plain_eq(rc["results"][0]["value"], exp)):
                            failed.append(fn)
                    if failed:
                        ok, msg = False, f"tests: fallan {failed}"
            record(step, "relevo", c, ok, msg)
            steps_valid[step] = ok
            if ok:
                g_batches.append(cand)
            continue
        record(step, "relevo", c, ok, msg)
        steps_valid[step] = ok
        if ok:
            state = c.text
            valid = True
        # si no es válido: el estado queda en el último válido (degradación)

    # integrador SOLO en A (la prosa se re-instanta en AION — coste de conversión intrínseco)
    integ_ok = None
    if mode == "A-prose":
        key = (mode, rep, "integrator")
        if key in done:
            integ_ok = done[key][1]
        else:
            user = (f"Descripción del estado final del módulo:\n{state}\n\n"
                    "Escribe el módulo AION completo que cumple exactamente "
                    f"esta descripción.\n\nFORMATO DE SALIDA: {fmt_d}")
            c = prov.complete(E5_SYSTEM_BASE, user, max_tokens=2048, temperature=0.2)
            if c.ok:
                ok, msg = e5_grade_aion(c.text, E5_SUITE_V3)
            else:
                ok, msg = False, c.error
            record("integrator", "integrador", c, ok, msg)
            steps_valid["integrator"] = ok
            integ_ok = ok

    # corrección final uniforme: estado comprometido vs suite v3
    if mode == "A-prose":
        final_ok = bool(integ_ok)
    elif mode == "G-aion-zero":
        st = e5_store_from_batches(g_batches)
        final_ok = True
        for fn, args, exp in E5_SUITE_V3:
            rc = apply_ops(st, [{"op": "call", "name": fn, "args": args}])
            if not (rc["ok"] and plain_eq(rc["results"][0]["value"], exp)):
                final_ok = False
                break
    else:  # B / D
        ok, _ = (e5_grade_python if mode == "B-python-refs" else e5_grade_aion)(state, E5_SUITE_V3)
        final_ok = ok

    summary = {"mode": mode, "rep": rep, "summary": True,
               "total_tokens": total_tokens, "final_correct": final_ok,
               "steps_valid": {str(k): v for k, v in steps_valid.items()},
               "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    fh.write(json.dumps(summary, ensure_ascii=False) + "\n")
    fh.flush()
    return total_tokens, final_ok


# ---------------------------------------------------------------- agregación

def e5_real_aggregate(raw_path):
    """Agrega e5_real_raw.jsonl: stats por modo + veredicto GATE D
    (criterio pre-registrado en el docstring del módulo y changelog V)."""
    rows = [json.loads(l) for l in raw_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    calls = {}
    summaries = {}
    for r in rows:
        if r.get("summary"):
            summaries[(r["mode"], r["rep"])] = r
        else:
            calls.setdefault((r["mode"], r["rep"]), []).append(r)
    per_mode = {}
    for mode in E5_REAL_MODES:
        reps = [s for (m, _), s in summaries.items() if m == mode]
        incomplete = sorted({rp for (m, rp) in calls if m == mode} - {s["rep"] for s in reps})
        stats = {"reps_completas": len(reps), "reps_incompletas": incomplete,
                 "final_correctas": sum(1 for s in reps if s["final_correct"]),
                 "tokens_media": (round(sum(s["total_tokens"] for s in reps) / len(reps), 1)
                                  if reps else None),
                 "tokens_por_rep": sorted(s["total_tokens"] for s in reps)}
        per_mode[mode] = stats
    # GATE D: media < ambas baselines Y corrección ≥ 2/3 de las reps completas
    verdict = {"gate": "D", "criterio": ("tokens_media < media(A-prose) y < media(B-python-refs) "
                                          "y final_correctas ≥ 2/3 de reps completas"),
               "modos": {}}
    # FIX 2026-12-09 (defecto de integridad del informe, reproducido con
    # 'run_e5.py --agg' sobre los datos reales): el flag per-modo
    # 'demuestra_ventaja' se calculaba solo con (tokens_media no nula Y
    # corrección ≥2), SIN comparar contra las baselines → D-aion-t marcaba
    # true pese a costar 1.40× la baseline B, y las propias baselines A/B
    # también lo marcaban (semántica sin sentido para un baseline). El
    # veredicto GATE D (winners) era correcto y NO cambia; solo se corrige
    # el informe per-modo: el criterio completo aplica solo a los modos AION.
    AION_MODES = ("D-aion-t", "G-aion-zero")
    winners = []
    for mode in AION_MODES:
        s = per_mode[mode]
        a, b = per_mode["A-prose"], per_mode["B-python-refs"]
        if (s["tokens_media"] is not None and a["tokens_media"] is not None
                and b["tokens_media"] is not None
                and s["tokens_media"] < a["tokens_media"]
                and s["tokens_media"] < b["tokens_media"]
                and s["final_correctas"] >= 2):
            winners.append(mode)
    for mode in E5_REAL_MODES:
        st = per_mode[mode]
        # None (null) para las baselines: el criterio GATE D no aplica
        flag = (mode in winners) if mode in AION_MODES else None
        verdict["modos"][mode] = {"tokens_media": st["tokens_media"],
                                  "final_correctas": st["final_correctas"],
                                  "reps_completas": st["reps_completas"],
                                  "demuestra_ventaja": flag}
    if not any(per_mode[m]["reps_completas"] for m in E5_REAL_MODES):
        verdict["verdict"] = "INCONCLUSO (sin reps completas — no se fabrica)"
    elif winners:
        verdict["verdict"] = f"CUMPLE ({', '.join(winners)})"
    else:
        verdict["verdict"] = "NO CUMPLE (ningún modo AION bate ambas baselines con corrección ≥2/3)"
    out = {"experiment": "E5-real", "per_mode": per_mode, "gate_d": verdict,
           "note": ("criterio GATE D pre-registrado (changelog sesión 17 V); "
                    "sin resultados simulados; reps incompletas excluidas y "
                    "reportadas")}
    p = raw_path.with_name(raw_path.stem.replace("_raw", "_agg") + ".json")
    p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


# -------------------------------------------------------------------- driver

def run_real(models, reps=3):
    """Ejecuta E5-real para los proveedores dados (reanudable por llamada)."""
    from providers import get_provider
    E5_RAW.parent.mkdir(exist_ok=True)
    done = {}
    if E5_RAW.exists():
        for line in E5_RAW.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if not r.get("summary"):
                    done[(r["mode"], r["rep"], r["step"])] = (r.get("response_text", ""),
                                                              r.get("step_valid"))
    summaries_done = set()
    if E5_RAW.exists():
        for line in E5_RAW.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("summary"):
                    summaries_done.add((r["mode"], r["rep"]))
    with E5_RAW.open("a", encoding="utf-8") as fh:
        for model in models:
            prov = get_provider(model)
            if not prov.available:
                print(f"OMITIDO {prov.name} (sin credencial {prov.env_var})")
                continue
            for mode in E5_REAL_MODES:
                for rep in range(reps):
                    if (mode, rep) in summaries_done:
                        continue
                    # rep completa sólo si faltan <=0 llamadas (todas las pasos hechas)
                    steps = ["integrator"] if mode == "A-prose" else []
                    expected = {1, 2, 3} | set(steps)
                    missing = [s for s in expected if (mode, rep, s) not in done]
                    if missing:
                        print(f"[e5-real] {mode} rep{rep}: llamada(s) pendientes {missing}")
                    else:
                        print(f"[e5-real] {mode} rep{rep}: replay — llamadas "
                              "completas, summary local sin llamadas API")
                    e5_run_chain(mode, rep, prov, done, fh)
    out = e5_real_aggregate(E5_RAW)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", nargs="*", help="modelos con credencial")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--agg", action="store_true", help="re-agregar sin llamadas")
    a = ap.parse_args()
    if a.agg:
        print(json.dumps(e5_real_aggregate(E5_RAW), indent=2, ensure_ascii=False))
    elif a.real:
        run_real(a.real, a.reps)
    else:
        ap.print_help()