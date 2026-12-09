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
"""
from pathlib import Path

import pytest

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