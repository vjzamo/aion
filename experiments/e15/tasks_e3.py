"""E3 — modificación incremental. Tres brazos:
  A) regen: se retransmite el programa completo (texto) y el modelo lo reescribe.
  B) diff: el modelo produce un parche unificado sobre el texto actual.
  C) delta: el modelo expresa el cambio como operación semántica (AION-D);
     el tooling lo aplica y verifica por hash (sin retransmitir lo estable).
Métrica primaria: tokens del CICLO COMPLETO (prompt + salida) sin regresiones.
Los 6 tipos de cambio del mandato, sobre el programa semilla ex_collections.

La medición MECÁNICA de payloads (deltas vs diffs) es determinista y se ejecuta
offline (run_offline). La parte con modelo (aplicar cambios correctamente) es
run_model, que requiere credenciales.
"""
import difflib
from dataclasses import dataclass, field

BASE = '''#aion 1
@mod ex/collections
@use std/core@1 (add, mul, eq, rem, map, filter, fold, range)
@cap {}

fn square : (i64) -> i64 &{} = mul($1, $1)

fn squares : ([i64]) -> [i64] &{} = map($1, (x) -> square(x))

fn evens : ([i64]) -> [i64] &{} = filter($1, (x) -> eq(rem(x, 2), 0))

fn total : ([i64]) -> i64 &{} = fold($1, 0, (a, x) -> add(a, x))

fn upto : (i64) -> [i64] &{} = range(0, $1)
'''

BASE_TESTS = [
    ("squares", [[1, 2, 3]], [1, 4, 9]),   # un único argumento: la lista
    ("evens", [[1, 2, 3, 4]], [2, 4]),
    ("total", [[1, 2, 3]], 6),
    ("upto", [3], [0, 1, 2]),
]


@dataclass
class ChangeRequest:
    cid: str
    kind: str          # añadir | condición | api | dependencia | algoritmo | permisos
    spec_neutral: str  # idéntico para todos los brazos
    new_source: str    # fuente AION tras el cambio (verdad terreno para tests)
    new_tests: list    # [(fn, args, expect)] — incluye regresión (BASE_TESTS)


def _with(new_defs: str) -> str:
    return BASE + new_defs


CHANGES = [
    ChangeRequest(
        cid="C1-añadir",
        kind="añadir funcionalidad",
        spec_neutral="Añade la función cubes(xs) que devuelva el cubo de cada elemento de xs.",
        new_source=BASE + "\nfn cube : (i64) -> i64 &{} = mul(mul($1, $1), $1)\n\nfn cubes : ([i64]) -> [i64] &{} = map($1, (x) -> cube(x))\n",
        new_tests=BASE_TESTS + [("cubes", [[1, 2, 3]], [1, 8, 27])],
    ),
    ChangeRequest(
        cid="C2-condición",
        kind="cambiar condición",
        spec_neutral="Modifica evens(xs) para que devuelva los múltiplos de 3 en lugar de los pares.",
        new_source=BASE.replace("eq(rem(x, 2), 0)", "eq(rem(x, 3), 0)"),
        new_tests=[("evens", [[1, 2, 3, 4, 5, 6]], [3, 6])] + BASE_TESTS[2:],
    ),
    ChangeRequest(
        cid="C3-api",
        kind="modificar API",
        spec_neutral="Modifica square(x) para que reciba un multiplicador: square(x, k) = x*x*k, y adapta squares(xs) para que aplique square(x, 2) a cada elemento.",
        new_source=BASE.replace(
            "fn square : (i64) -> i64 &{} = mul($1, $1)\n\nfn squares : ([i64]) -> [i64] &{} = map($1, (x) -> square(x))",
            "fn square : (i64, i64) -> i64 &{} = mul(mul($1, $1), $2)\n\nfn squares : ([i64]) -> [i64] &{} = map($1, (x) -> square(x, 2))"),
        new_tests=[("squares", [[1, 2, 3]], [2, 8, 18]), ("evens", [[1, 2, 3, 4]], [2, 4]),
                   ("total", [[1, 2, 3]], 6), ("upto", [3], [0, 1, 2])],
    ),
    ChangeRequest(
        cid="C4-algoritmo",
        kind="cambiar algoritmo",
        spec_neutral="Modifica total(xs) para que sume solo los valores positivos (los negativos se ignoran).",
        new_source=BASE.replace(
            "fn total : ([i64]) -> i64 &{} = fold($1, 0, (a, x) -> add(a, x))",
            "fn total : ([i64]) -> i64 &{} = fold($1, 0, (a, x) -> if x > 0 { add(a, x) } else { a })"),
        new_tests=[("total", [[1, -2, 3]], 4), ("squares", [[1, 2, 3]], [1, 4, 9]),
                   ("evens", [[1, 2, 3, 4]], [2, 4]), ("upto", [3], [0, 1, 2])],
    ),
    ChangeRequest(
        cid="C5-dependencia",
        kind="sustituir dependencia",
        spec_neutral="Sustituye el uso del builtin fold por una recursión directa en total(xs) (sin fold).",
        new_source=BASE.replace(
            "fn total : ([i64]) -> i64 &{} = fold($1, 0, (a, x) -> add(a, x))",
            "fn totalFrom : ([i64]) -> i64 &{} = match nth($1, 0) { case Err(e) -> 0, case Ok(x) -> add(x, totalFrom(tail($1))) }\n\nfn total : ([i64]) -> i64 &{} = totalFrom($1)"
        ).replace("@use std/core@1 (add, mul, eq, rem, map, filter, fold, range)",
                  "@use std/core@1 (add, mul, eq, rem, map, filter, range, nth, tail, Ok, Err)"),
        new_tests=BASE_TESTS,
    ),
    ChangeRequest(
        cid="C6-permisos",
        kind="política de permisos",
        spec_neutral="Añade la función audit_log(msg) que registra un mensaje (efecto io) y devuelve true; declárala con el efecto io correspondiente y añade la capacidad io al manifiesto del módulo.",
        new_source=BASE.replace("@cap {}", "@cap {io}").replace(
            "@use std/core@1 (add, mul, eq, rem, map, filter, fold, range)",
            "@use std/core@1 (add, mul, eq, rem, map, filter, fold, range, print)").replace(
            "fn upto : (i64) -> [i64] &{} = range(0, $1)",
            "fn upto : (i64) -> [i64] &{} = range(0, $1)\n\nfn audit_log : (str) -> bool &{io} = let _u = print($1) in true"),
        new_tests=BASE_TESTS,
    ),
]


def unified_diff(old: str, new: str) -> str:
    return "".join(difflib.unified_diff(
        old.splitlines(keepends=True), new.splitlines(keepends=True), n=3))


def arms_payloads(cid: int):
    """Payloads MECÁNICOS por brazo (medibles offline): (regen_bytes, diff_bytes, delta_stats)."""
    from aioncore import delta, cbor, serial
    from aioncore.parser import parse
    old = parse(BASE)
    new = parse(CHANGES[cid].new_source)
    deltas, stats = delta.diff_modules(old, new)
    delta_bytes = len(cbor.encode(deltas))
    return {
        "regen_bytes": len(CHANGES[cid].new_source.encode()),
        "diff_bytes": len(unified_diff(BASE, CHANGES[cid].new_source).encode()),
        "delta_bytes": delta_bytes,
        "defs_unchanged": stats["defs_unchanged"],
    }
