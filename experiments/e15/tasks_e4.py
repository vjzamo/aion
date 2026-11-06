"""E4 — corpus de defectos controlados (pares good/bad verificados por tests).
Clases: lógica, runtime, regresión. (Tipo: el typechecker ya lo atrapa estáticamente;
concurrencia: sin concurrencia real en v0.4; permisos: el gate ya lo atrapa —
documentado en el alcance del experimento.)

Brazos de diagnóstico:
  (a) texto: traceback/crash del lenguaje anfitrión
  (b) estructurado: Error AION {code, path, cause, repairs}
El modelo recibe (programa defectuoso, diagnóstico del brazo) y produce la
corrección. Graduación: test set completo tras el fix (sin regresiones)."""
from dataclasses import dataclass


@dataclass
class Defect:
    did: str
    cls: str
    bad_src: str       # fuente con el defecto (parseable y typecheck-limpio)
    fix_hint: str      # descripción del síntoma (igual para ambos brazos)
    tests: list        # [(fn, args, expect)] tras corregir
    trigger: list      # args que disparan el defecto


# E4-1: lógica — comparador invertido en clamp_hi
_D1_TESTS = [("clamp_hi", [10, 3], 3), ("clamp_hi", [3, 10], 3), ("clamp_hi", [5, 5], 5)]
DEFECTS = [
    Defect(
        did="E4-logic-clamp",
        cls="lógica",
        bad_src=('#aion 1\n@mod ex/e4a\n@use std/core@1 (lte)\n@cap {}\n\n'
                 'fn clamp_hi : (i64, i64) -> i64 &{} = if lte($2, $1) { $1 } else { $2 }\n'),
        fix_hint="clamp_hi(limit, x) debe devolver x si x <= limit, y limit en caso contrario.",
        tests=_D1_TESTS,
        trigger=[10, 3],
    ),
    # E4-2: runtime — división por cero en una rama
    Defect(
        did="E4-runtime-div",
        cls="runtime",
        bad_src=('#aion 1\n@mod ex/e4b\n@use std/core@1 (add, div)\n@cap {}\n\n'
                 'fn ratio : (i64, i64) -> i64 &{} = div($1, $2)\n'),
        fix_hint="ratio(a, b) debe devolver 0 cuando b == 0, y div(a, b) en caso contrario.",
        tests=[("ratio", [10, 2], 5), ("ratio", [7, 0], 0), ("ratio", [9, 3], 3)],
        trigger=[7, 0],
    ),
    # E4-3: regresión — un cambio rompe un caso extremo
    Defect(
        did="E4-regresion-abs",
        cls="regresión",
        bad_src=('#aion 1\n@mod ex/e4c\n@use std/core@1 (sub, lt)\n@cap {}\n\n'
                 'fn absx : (i64) -> i64 &{} = sub(0, $1)\n'),
        fix_hint="absx(x) debe devolver |x|: x si x >= 0, -x si x < 0. La versión actual rompe los positivos.",
        tests=[("absx", [5], 5), ("absx", [-5], 5), ("absx", [0], 0)],
        trigger=[5],
    ),
]
