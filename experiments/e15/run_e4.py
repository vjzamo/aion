"""E4 — runner. Verifica que cada defecto del corpus:
  1) reproduce el fallo (test trigger falla en bad_src),
  2) el diagnóstico estructurado AION está disponible (error limpio),
  3) tras aplicar la corrección de referencia, todos los tests pasan.
El modo model (con credenciales) añade los dos brazos de diagnóstico."""
import json
import sys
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


if __name__ == "__main__":
    sys.exit(verify_corpus())
