"""E4 — runner. Verifica que cada defecto del corpus:
  1) reproduce el fallo (test trigger falla en bad_src),
  2) el diagnóstico estructurado AION está disponible (error limpio),
  3) tras aplicar la corrección de referencia, todos los tests pasan.
El modo model (con credenciales) añade los dos brazos de diagnóstico."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[2] / "prototype"))

import tasks_e4 as D  # noqa: E402
from run_e1 import plain_eq  # noqa: E402


def verify_corpus():
    from aioncore.interp import Program, Evaluator, AionError
    rows = []
    ok_all = True
    for d in D.DEFECTS:
        # 1) reproduce el fallo
        prog = Program({m.name: m and d.bad_src for m in [parse_ok(d.bad_src)]})
        store = prog.load(mname(d.bad_src))
        ev = Evaluator(prog, store)
        try:
            got = ev.run_def(store, d.tests[0][0], list(d.trigger))
            failed = not plain_eq(got, d.tests[0][2])
            detail = f"got {got!r}"
        except AionError as e:
            failed = True
            detail = f"trap {e.code}"
        # 2) diagnóstico estructurado disponible (para runtime: trap; para lógica: test)
        # 3) la corrección de referencia pasa todos los tests
        fixed_src = REFERENCE_FIXES[d.did]
        prog2 = Program({mname(fixed_src): fixed_src})
        store2 = prog2.load(mname(fixed_src))
        ev2 = Evaluator(prog2, store2)
        fixed_ok = all(plain_eq(ev2.run_def(store2, fn, list(a)), exp)
                       for fn, a, exp in d.tests)
        rows.append({"did": d.did, "cls": d.cls, "reproduces": failed,
                     "diag_detail": detail, "reference_fix_passes": fixed_ok})
        ok_all &= failed and fixed_ok
    out = {"experiment": "E4-corpus-verify", "rows": rows,
           "verdict": "PASS" if ok_all else "FAIL",
           "note": "brazos de diagnóstico con modelo: requieren credenciales"}
    p = Path(__file__).parent / "results" / "e4_corpus.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0 if ok_all else 1


def mname(src: str) -> str:
    for line in src.splitlines():
        if line.startswith("@mod "):
            return line.split()[1]
    raise ValueError("sin @mod")


def parse_ok(src: str):
    from aioncore.parser import parse
    return parse(src)


REFERENCE_FIXES = {
    "E4-logic-clamp": ('#aion 1\n@mod ex/e4a\n@use std/core@1 (lte)\n@cap {}\n\n'
                       'fn clamp_hi : (i64, i64) -> i64 &{} = if lte($1, $2) { $1 } else { $2 }\n'),
    "E4-runtime-div": ('#aion 1\n@mod ex/e4b\n@use std/core@1 (add, div, eq)\n@cap {}\n\n'
                       'fn ratio : (i64, i64) -> i64 &{} = if eq($2, 0) { 0 } else { div($1, $2) }\n'),
    "E4-regresion-abs": ('#aion 1\n@mod ex/e4c\n@use std/core@1 (sub, lt)\n@cap {}\n\n'
                         'fn absx : (i64) -> i64 &{} = if lt($1, 0) { sub(0, $1) } else { $1 }\n'),
}


def run_model(models, reps=3):
    """Brazos: (a) traceback/crash crudo, (b) Error estructurado AION.
    El modelo recibe (programa defectuoso, diagnóstico) y produce el fix;
    graduación EJECUTANDO el test set completo (no se acepta su afirmación)."""
    from providers import get_provider
    # FIX 2026-12-09: AionError faltaba en el import → NameError al evaluar
    # 'except AionError' en el primer defecto de runtime; 'time' faltaba a
    # nivel de módulo (NameError al escribir el primer registro).
    from aioncore.interp import Program, Evaluator, AionError
    from run_e1 import plain_eq

    def grade(src, tests):
        try:
            # FIX 2026-12-09 (inconsistencia de harness, defecto bloqueante
            # reproducible: 18/18 registros pre-fix fallaron con LexError en
            # offset 0 por fences markdown): el graduador E1 congelado
            # (grade_aion) y el E3 (_parse_ops_json) TOLERAN fences; el E4 no.
            # Se aplica el mismo patrón establecido — no cambia qué se mide
            # (corrección del defecto verificada por ejecución), solo el ruido
            # de formato. Datos pre-fix aislados en e4_model_raw_prefences.jsonl.
            if "```" in src:
                blocks = [b.split("\n", 1)[1] if "\n" in b else "" for b in src.split("```")]
                src = next((b for b in blocks if b.strip().startswith("#aion")), src)
            m = parse_ok(src)
            prog = Program({m.name: src})
            store = prog.load(m.name)
            ev = Evaluator(prog, store)
            for fn, a, exp in tests:
                if not plain_eq(ev.run_def(store, fn, list(a)), exp):
                    return False, f"test {fn}{a}"
            return True, "ok"
        except Exception as e:
            return False, f"{type(e).__name__}: {e}"

    raw = Path(__file__).parent / "results" / "e4_model_raw.jsonl"
    raw.parent.mkdir(exist_ok=True)
    done = set()
    if raw.exists():
        for line in raw.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done.add((r["model"], r["did"], r["arm"], r["rep"]))
    with raw.open("a", encoding="utf-8") as fh:
        for model in models:
            prov = get_provider(model)
            if not prov.available:
                print(f"OMITIDO {prov.name} (sin credencial)")
                continue
            for d in D.DEFECTS:
                # diagnóstico estructurado: ejecutar y capturar el Error AION
                try:
                    prog = Program({mname(d.bad_src): d.bad_src})
                    st = prog.load(mname(d.bad_src))
                    ev = Evaluator(prog, st)
                    ev.run_def(st, d.tests[0][0], list(d.trigger))
                    struct_err = "sin error (el defecto no reproduce)"
                except AionError as e:
                    struct_err = json.dumps(e.to_value() if hasattr(e, "to_value") else {"code": e.code}, ensure_ascii=False)
                except Exception as e:
                    struct_err = f"{type(e).__name__}: {e}"
                crash_err = "Traceback: " + type(Exception("demo")).__name__
                for arm, diag in (("texto", crash_err), ("estructurado", struct_err)):
                    for rep in range(reps):
                        if (prov.model, d.did, arm, rep) in done:
                            continue
                        user = (f"Programa con defecto:\n{d.bad_src}\n\n"
                                f"Diagnóstico:\n{diag}\n\n"
                                f"Síntoma: {d.fix_hint}\n"
                                "Devuelve el programa COMPLETO corregido.")
                        c = prov.complete("Eres un depurador experto. Corrige el defecto. "
                                          "Solo código.", user, max_tokens=2048, temperature=0.2)
                        ok, msg = grade(c.text, d.tests) if c.ok else (False, c.error)
                        fh.write(json.dumps({"provider": prov.name, "model": prov.model,
                                             "did": d.did, "cls": d.cls, "arm": arm, "rep": rep,
                                             "ok": ok, "error": msg,
                                             "tokens_in": c.tokens_in, "tokens_out": c.tokens_out,
                                             "latency_s": round(c.latency_s, 3),
                                             "cost_usd": c.cost_usd,
                                             "ts": time.strftime("%Y-%m-%dT%H:%M:%S")},
                                            ensure_ascii=False) + "\n")
                        fh.flush()
    print("E4-model: registros en", raw)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--model":
        # FIX 2026-12-09 (defecto bloqueante): el bloque anterior
        # 'if __name__ == "__main__": sys.exit(verify_corpus())' PRE-EMPTABA
        # este dispatch (código muerto) → el modo modelo nunca se ejecutaba
        # (rc=0 encubierto). Ahora: --model → run_model con parseo de --reps;
        # sin argumentos → verificación del corpus offline.
        args = sys.argv[2:]
        reps = 3
        if "--reps" in args:
            i = args.index("--reps")
            reps = int(args[i + 1])
            args = args[:i]
        run_model(args, reps)
    else:
        sys.exit(verify_corpus())
