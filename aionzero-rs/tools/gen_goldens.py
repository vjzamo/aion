"""Genera los goldens diferenciales de aionzero-rs (changelog XV, slice 1).

La verdad terreno del contrato es la implementación Python CONGELADA
(`aionzero.ops.validate_op` y `aionzero.store._build_cum`): los goldens se
generan DESDE ella, no se escriben a mano. Si el contrato evoluciona
(p.ej. zero-ops v1.2), regenerar con:

    python3 aionzero-rs/tools/gen_goldens.py > aionzero-rs/tests/goldens.json

(ejecutable desde cualquier CWD: la raíz del repo se resuelve por sí misma
desde __file__; el redirect es relativo a la raíz del repo)

Los goldens cubren: TODAS las ramas de validate_op/_require_ref/_validate_c
(incl. $c v1.1 malformado/anidado, dicts sin $c, refs hash/name, campos
inesperados, op no-objeto) y la construcción determinista del cumulativo
(dedupe de @use, hoisting de typ, unión+orden de @cap, unit vacía).
"""
import json
import sys
from pathlib import Path

# Raíz del repo derivada de la ubicación de este fichero (portable entre
# máquinas; antes era una ruta absoluta local — auditada en changelog XX).
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from aionzero.ops import validate_op          # noqa: E402
from aionzero.store import _build_cum         # noqa: E402

# --------------------------------------------------------------- casos ops
# Cada caso: input JSON (cualquier valor) → validate_op(input) del Python
# congelado. Cubre las ramas: no-dict, op desconocida (str/None/int),
# campos requeridos ausentes, campos inesperados, _require_ref (sin ref,
# hash #hex, hash malformado, hash no-str, name no-str, hash+name ambos),
# args no-lista, $c válido, $c malformado (todos los sub-casos), dicts sin
# $c, recursión en listas y anidados, validación estructural-only (src no
# typecheckeado en validate_op).
OPS_CASES = [
    # válidas
    {"op": "add", "src": "fn f : (i64) -> i64 &{} = $1"},
    {"op": "list"},
    {"op": "remove", "hash": "#0123abcd"},
    {"op": "replace", "hash": "#0123abcd", "name": "f", "src": "x"},
    {"op": "call", "name": "f", "args": []},
    {"op": "call", "name": "f", "args": [2, 3]},
    {"op": "call", "name": "f", "args": [{"$c": ["Circle", [3.0]]}]},
    {"op": "call", "name": "f",
     "args": [{"$c": ["W", [{"$c": ["Circle", [3.0]]}, 1, "s", None, True]]}]},
    {"op": "query", "hash": "#0123456789abcdef"},
    {"op": "query", "name": "f"},
    # validación estructural-only (tipos de src NO se chequean aquí)
    {"op": "add", "src": 5},
    {"op": "remove", "hash": "#zz"},   # '#' prefija → pasa (lo resuelve el store)
    # op inválida / ausente / no-string
    {"op": "explode"},
    {},
    {"op": None},
    {"op": 5},
    5,
    "no soy un objeto",
    [1, 2],
    None,
    # campos requeridos ausentes
    {"op": "add"},
    {"op": "replace"},
    {"op": "call", "name": "f"},
    # campos inesperados
    {"op": "add", "src": "x", "bogus": 1},
    {"op": "list", "extra": True},
    # _require_ref
    {"op": "replace", "src": "x"},
    {"op": "query"},
    {"op": "replace", "hash": "zzz", "src": "x"},
    {"op": "replace", "hash": "0123456789abcdef", "src": "x"},  # hex sin #: OK
    {"op": "call", "hash": 5, "args": []},
    {"op": "call", "name": 5, "args": []},
    # args
    {"op": "call", "name": "f", "args": 5},
    {"op": "call", "name": "f", "args": {"$c": ["Circle", [3.0]]}},
    # $c malformado (todas las ramas de _validate_c)
    {"op": "call", "name": "f", "args": [{"$c": ["Circle"]}]},
    {"op": "call", "name": "f", "args": [{"$c": [3, []]}]},
    {"op": "call", "name": "f", "args": [{"$c": "Circle"}]},
    {"op": "call", "name": "f", "args": [{"$c": ["Circle", 3]}]},
    {"op": "call", "name": "f", "args": [{"$c": ["Circle", [3.0], 1]}]},
    {"op": "call", "name": "f", "args": [{"x": 1}]},
    {"op": "call", "name": "f", "args": [{"$c": ["W", [{"$c": "bad"}]]}]},
    {"op": "call", "name": "f", "args": [[{"$c": ["Circle"]}]]},
    {"op": "call", "name": "f", "args": [5, {"$c": ["C", [{"y": 2}]]}]},
]

# ------------------------------------------------------------- casos cum
# Cada caso: lista de units → _build_cum(units) del Python congelado.
CUM_CASES = [
    # dedupe de @use + cuerpos
    ["@use std/core@1 (add)\nfn f : (i64, i64) -> i64 &{} = add($1, $2)\n",
     "@use std/core@1 (add)\nfn g : (i64) -> i64 &{} = $1\n"],
    # hoisting de typ (dedupe) + unión y orden de @cap
    ["typ Shape = Circle(f64)\ntyp Shape = Circle(f64)\n@cap {io}\n"
     "fn a : (Shape) -> i64 &{io} = $1\n",
     "@cap {net, io}\nfn b : (i64) -> i64 &{net} = $1\n"],
    # lista vacía
    [],
    # unit con @use + @cap
    ["@use std/core@1 (add, mul)\n@cap {io}\n"
     "fn c : (i64) -> i64 &{io} = $1\n"],
    # cuerpo multilínea con líneas en blanco (se preservan tal cual)
    ["fn d : (i64) -> i64 &{} =\n  $1\n"],
    # @cap con espacios internos y orden inverso de inserción
    ["@cap {zeta, alpha}\nfn e : (i64) -> i64 &{zeta} = $1\n",
     "@cap {mid}\nfn h : (i64) -> i64 &{mid} = $1\n"],
]


def main() -> None:
    goldens = {
        "provenance": ("generados desde la implementación Python CONGELADA "
                       "(aionzero.ops.validate_op / aionzero.store._build_cum) "
                       "con aionzero-rs/tools/gen_goldens.py — no editar a mano"),
        "ops": [{"input": case, "expected": validate_op(case)}
                for case in OPS_CASES],
        "cum": [{"units": case, "expected": _build_cum(case)}
                for case in CUM_CASES],
    }
    json.dump(goldens, sys.stdout, ensure_ascii=False, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()