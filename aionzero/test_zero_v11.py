"""Tests de zero-ops v1.1 — criterios C1–C6 (changelog XII).

Valores ADT en el contrato de ops: args `$c` en `call` (semántica idéntica
al j2v del harness de conformidad congelado) + salida estructurada de
VAdt. Runner estándar: python3 -m pytest aionzero/ -q
"""
import json

import pytest

from aionzero.ops import OPS_VERSION, apply_ops, ops_prompt_fragment
from aionzero.store import HashStore

# Ground truth: prototype/examples/ex_adts.aion (@meta expect:
# area(Circle(3.0))=9.0 ; total(Circle(3.0), Rect(2.0,5.0))=19.0).
_SRC_SHAPE = """@use std/core@1 (fadd, fmul)
typ Shape = Circle(f64) | Rect(f64, f64)
fn area : (Shape) -> f64 &{} = match $1 { case Circle(r) -> fmul(r, r), case Rect(w, h) -> fmul(w, h) }
fn total : (Shape, Shape) -> f64 &{} = fadd(area($1), area($2))
fn id_shape : (Shape) -> Shape &{} = $1
"""

# Anidado (criterio C6): ADT dentro de ADT — recursión del decodificador.
_SRC_NEST = """@use std/core@1 (fmul)
typ Shape = Circle(f64) | Rect(f64, f64)
typ Wrapper = Wrapped(Shape)
fn area : (Shape) -> f64 &{} = match $1 { case Circle(r) -> fmul(r, r), case Rect(w, h) -> fmul(w, h) }
fn unwrap_area : (Wrapper) -> f64 &{} = match $1 { case Wrapped(x) -> area(x) }
"""


def _store_with(src: str) -> HashStore:
    st = HashStore()
    r = apply_ops(st, [{"op": "add", "src": src}])
    assert r["ok"], r
    return st


def test_c0_version_y_contrato():
    assert OPS_VERSION == "zero-ops/v1.1"
    # el contrato de prompt documenta el encoding $c (v1.1)
    assert "$c" in ops_prompt_fragment([], "x")
    assert "$c" in ops_prompt_fragment([], "x", compact=True)


def test_c1_adt_args_ground_truth():
    st = _store_with(_SRC_SHAPE)
    r = apply_ops(st, [
        {"op": "call", "name": "area", "args": [{"$c": ["Circle", [3.0]]}]},
        {"op": "call", "name": "total",
         "args": [{"$c": ["Circle", [3.0]]},
                  {"$c": ["Rect", [2.0, 5.0]]}]},
    ])
    assert r["ok"] and r["version"] == "zero-ops/v1.1", r
    assert [x["value"] for x in r["results"]] == [9.0, 19.0]


def test_c2_adt_result_estructurado():
    st = _store_with(_SRC_SHAPE)
    r = apply_ops(st, [{"op": "call", "name": "id_shape",
                        "args": [{"$c": ["Rect", [2.0, 5.0]]}]}])
    assert r["ok"], r
    v = r["results"][0]["value"]
    assert v == {"$c": ["Rect", [2.0, 5.0]]}
    assert "$repr" not in json.dumps(v)


def test_c3_retrocompatibilidad_v1():
    # args escalares v1: comportamiento idéntico (criterio C3)
    st = _store_with(
        "@use std/core@1 (add)\n"
        "fn d : (i64, i64) -> i64 &{} = add($1, $2)\n")
    r = apply_ops(st, [{"op": "call", "name": "d", "args": [2, 3]}])
    assert r["ok"] and r["results"][0]["value"] == 5, r


@pytest.mark.parametrize("args", [
    [{"$c": ["Circle"]}],                    # lista de campos ausente
    [{"$c": [3, []]}],                       # tag no-string
    [{"$c": "Circle"}],                      # $c no-lista
    [{"oops": 1}],                           # dict sin $c
    [[{"$c": ["Circle"]}]],                  # anidado malformado
    [{"$c": ["Circle", [3.0, {"x": 1}]]}],   # dict sin $c dentro de $c
])
def test_c4_malformado_estructurado(args):
    r = apply_ops(HashStore(),
                  [{"op": "call", "name": "area", "args": args}])
    assert not r["ok"], (args, r)
    assert r["error"]["code"] == "bad_op", (args, r)
    assert "repair" in r["error"], (args, r)


def test_c5_constructor_desconocido_error_nucleo():
    st = _store_with(_SRC_SHAPE)
    r = apply_ops(st, [{"op": "call", "name": "area",
                        "args": [{"$c": ["Square", [1.0]]}]}])
    assert not r["ok"], r
    # error ESTRUCTURADO del núcleo (trap de match / typecheck), como
    # cualquier otro fallo del núcleo — nunca una excepción no controlada.
    assert r["error"]["code"].startswith(("check:", "core:")), r


def test_c6_anidado_y_determinismo():
    batch = [
        {"op": "add", "src": _SRC_NEST},
        {"op": "call", "name": "unwrap_area",
         "args": [{"$c": ["Wrapped", [{"$c": ["Circle", [3.0]]}]]}]},
    ]
    a = apply_ops(HashStore(), batch)
    b = apply_ops(HashStore(), batch)
    assert a["ok"], a
    assert a == b  # determinismo: mismo lote → mismos resultados (hashes incl.)
    assert a["results"][1]["value"] == 9.0