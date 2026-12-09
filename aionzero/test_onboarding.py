"""Regresión de onboarding: unidades por def (aionzero/units.py + store).

Segundo defecto REAL destapado por la batería de intersecciones núcleo
congelado × supuestos aionzero: `module_to_units` construía las unidades con
`types=()` — las declaraciones `typ` del módulo se PERDÍAN y cualquier def
que usara un alias/ADT fallaba el onboarding con `unknown_type`
(reproducible con el ejemplo congelado ex_adts.aion:
`typ Shape = Circle(f64) | Rect(f64, f64)`).

Alcance pinneado aquí:
- Los `typ` viajan en CADA unidad (el hoisting del cumulativo deduplica).
- Todos los ejemplos congelados se dan de alta de forma independiente,
  excepto los 4 ficheros s3/shop con dependencia legítima entre módulos
  (`@use ex/shop/base`) — el onboarding multi-módulo queda fuera del
  alcance de `load_as_units` (un store por módulo base).
- Los valores ADT NO son representables en ops `call` (los args son JSON
  crudo; el codificado `$c` solo lo decodifica el harness de conformidad
  congelado). El comportamiento ADT lo cubre la suite congelada; aquí solo
  onboarding + superficie de esquemas.

También pinea la superficie de ops sobre defs tipadas (batería 3 de
intersecciones, sin defectos nuevos): replace con typ vía ops, remove con
integridad atómica (colgantes rechazados; independientes OK) y conversión
JSON↔AION de args str (las listas las cubre E1/gate_z1).
"""
from pathlib import Path

import pytest

from aionzero.ops import apply_ops
from aionzero.store import HashStore, OpError
from aionzero.units import module_to_units

EXAMPLES = Path(__file__).resolve().parents[1] / "prototype" / "examples"

ADT_SRC = """#aion 1
@mod t/adt
@use std/core@1 (fadd)
@cap {}

typ Pair = P(i64, i64) | Q(i64)

fn first : (Pair) -> i64 &{} =
  match $1 {
    case P(a, b) -> a,
    case Q(x) -> x
  }
"""

# Únicos ejemplos que NO son autocontenidos: dependen de ex/shop/base
# (otro módulo). Onboarding multi-módulo = fuera del alcance de units.
CROSS_MODULE = {"s3/shop/cart.aion", "s3/shop/inventory.aion",
                "s3/shop/main.aion", "s3/shop/pricing.aion"}


def test_typ_travels_in_every_unit():
    """El defecto: sin typ en la unidad, el cumulativo no conocía Pair."""
    units = module_to_units(ADT_SRC)
    assert len(units) == 1
    assert "typ Pair = P(i64, i64) | Q(i64)" in units[0]
    # determinista: misma entrada → mismas unidades
    assert module_to_units(ADT_SRC) == units


def test_adt_module_onboards_and_exposes_schemas():
    """Repro exacto del defecto: ex_adts.aion debe dar de alta sin error
    y exponer area/total con Shape en sus esquemas."""
    src = (EXAMPLES / "ex_adts.aion").read_text(encoding="utf-8")
    st = HashStore()
    st.load_as_units(src)  # antes del fix: OpError unknown_type: Shape
    names = {s["name"] for s in st.available()}
    assert {"area", "total"} <= names
    area = next(s for s in st.available() if s["name"] == "area")
    assert "Shape" in area["schema"]


def test_replace_typ_def_via_ops():
    """El fix tipado también vale en la superficie del modelo (ops): un
    replace sobre una def que usa el ADT debe funcionar (la unidad lleva su
    `typ`) y el store queda consistente."""
    st = HashStore()
    st.load_as_units(ADT_SRC)
    new_unit = module_to_units(
        "#aion 1\n@mod t/adt2\n\n"
        "typ Pair = P(i64, i64) | Q(i64)\n\n"
        "fn first : (Pair) -> i64 &{} =\n"
        "  match $1 {\n"
        "    case P(a, b) -> b,\n"
        "    case Q(x) -> x\n"
        "  }\n")[0]
    r = apply_ops(st, [{"op": "replace", "name": "first", "src": new_unit}])
    assert r["ok"], r.get("error")
    assert {s["name"] for s in st.available()} == {"first"}


TWO_DEFS_SRC = """#aion 1
@mod t/adt3

typ Pair = P(i64, i64) | Q(i64)

fn first : (Pair) -> i64 &{} =
  match $1 {
    case P(a, b) -> a,
    case Q(x) -> x
  }

fn second : (Pair) -> i64 &{} =
  match $1 {
    case P(a, b) -> b,
    case Q(x) -> x
  }
"""


def test_remove_typ_defs_atomicity():
    """Remove de defs independientes con typ → OK y store que vacía limpio
    (la pérdida de typ es estructuralmente imposible: toda unidad lo lleva)."""
    st = HashStore()
    st.load_as_units(TWO_DEFS_SRC)
    h2 = st.def_loc["second"]
    r = apply_ops(st, [{"op": "remove", "hash": "#" + h2}])
    assert r["ok"], r.get("error")
    assert {s["name"] for s in st.available()} == {"first"}
    # remove de first (con typ, sin dependientes) → OK, store vacío
    h1 = st.def_loc["first"]
    r2 = apply_ops(st, [{"op": "remove", "hash": "#" + h1}])
    assert r2["ok"], r2.get("error")
    assert st.available() == []


def test_remove_with_dangling_reference_is_atomic():
    """Remove de una def referenciada por otra → rechazo estructurado y
    cumulativo intacto (integridad: nunca queda un def colgante)."""
    src = ("#aion 1\n@mod t/dang\n@use std/core@1 (add)\n\n"
           "fn base : (i64) -> i64 &{} = add($1, 1)\n\n"
           "fn user : (i64) -> i64 &{} = add(base($1), 0)\n")
    st = HashStore()
    st.load_as_units(src)
    h = st.def_loc["base"]
    r = apply_ops(st, [{"op": "remove", "hash": "#" + h}])
    assert r["ok"] is False
    assert r["error"]["code"]
    assert {s["name"] for s in st.available()} == {"base", "user"}


def test_call_with_str_arg():
    """Conversión JSON↔AION en ops call: str (las listas ya las cubre E1)."""
    st = HashStore()
    st.load_as_units("#aion 1\n@mod t/strs\n@use std/core@1 (add)\n\n"
                     "fn base1 : (i64) -> i64 &{} = add($1, 1)\n")
    r = apply_ops(st, [{"op": "add", "src": "fn greet : (str) -> str &{} = $1"}])
    assert r["ok"], r.get("error")
    rc = apply_ops(st, [{"op": "call", "name": "greet", "args": ["hola"]}])
    assert rc["ok"] and rc["results"][0]["value"] == "hola"


def test_all_frozen_examples_onboard_standalone():
    """Barrido completo del corpus congelado (32 ficheros): todos se dan de
    alta de forma independiente salvo los 4 de s3/shop con dependencia
    entre módulos (pin del alcance actual; si cambia el corpus congelado,
    este test debe fallar en voz alta)."""
    files = sorted(EXAMPLES.rglob("*.aion"))
    assert len(files) == 32, f"corpus congelado inesperado: {len(files)} ficheros"
    ok, failed = [], {}
    for f in files:
        rel = f.relative_to(EXAMPLES).as_posix()
        try:
            HashStore().load_as_units(f.read_text(encoding="utf-8"))
            ok.append(rel)
        except OpError as e:
            failed[rel] = e.code
    assert set(failed) == CROSS_MODULE, (
        f"fallo inesperado: { {k: v for k, v in failed.items() if k not in CROSS_MODULE} }")
    # el typecheck del núcleo envuelve el error con prefijo: check:unknown_module
    assert all(c.endswith("unknown_module") for c in failed.values())
    assert "ex_adts.aion" in ok  # pin del defecto corregido