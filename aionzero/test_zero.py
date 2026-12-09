"""Tests de AION ZERO (ADR-014) — capa zero-token sobre el núcleo v0.4
congelado. Ejecutar desde la raíz del repo:
    python3 -m pytest aionzero/test_zero.py -q
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aionzero.store import HashStore, OpError          # noqa: E402
from aionzero.ops import apply_ops, validate_op, ops_prompt_fragment, OPS_VERSION  # noqa: E402
from aionzero.expand import expand_module, expand_and_run  # noqa: E402
from aionzero import interop                            # noqa: E402

GCD_SRC = ('@use std/core@1 (rem, eq)\n'
           'fn gcd : (i64, i64) -> i64 &{} = '
           'if eq($2, 0) { $1 } else { gcd($2, rem($1, $2)) }\n')
DOUBLE_SRC = 'fn double : (i64) -> i64 &{} = $1 * 2\n'
GCD10_SRC = 'fn gcd10 : (i64) -> i64 &{} = gcd($1, 10)\n'


def store_with(*fragments):
    st = HashStore()
    hashes = []
    for f in fragments:
        hashes += st.add_fragment(f)["hashes"]
    return st, hashes


# ---------------------------------------------------------------- store base

def test_add_fragment_run():
    st, hs = store_with(GCD_SRC)
    assert len(hs) == 1
    assert st.run(hs[0], [48, 18]) == 6
    assert st.run(hs[0], [17, 5]) == 1


def test_schema_exposes_no_body():
    st, hs = store_with(GCD_SRC)
    s = st.schema_of(hs[0])
    assert s["name"] == "gcd"
    assert "i64" in s["schema"]
    assert "rem(" not in json.dumps(s)  # el cuerpo NUNCA sale por query/schema


def test_composition_across_fragments():
    st, hs = store_with(GCD_SRC, GCD10_SRC)
    gcd_h, gcd10_h = hs
    assert st.run(gcd10_h, [48]) == 2  # gcd(48,10)=2 — usa la def anterior


def test_name_collision_rejected():
    st, _ = store_with(GCD_SRC)
    with pytest.raises(OpError) as ei:
        st.add_fragment('fn gcd : (i64, i64) -> i64 &{} = $1\n')
    assert ei.value.code == "name_collision"


def test_typecheck_error_structured():
    st = HashStore()
    with pytest.raises(OpError) as ei:
        st.add_fragment('fn f : (i64) -> i64 &{} = $1 * "no-soy-num"\n')
    assert ei.value.code.startswith("check:")
    assert ei.value.repair  # siempre hay reparación sugerida


def test_syntax_error_structured():
    st = HashStore()
    with pytest.raises(OpError) as ei:
        st.add_fragment('fn !!! esto no parsea\n')
    assert ei.value.code in ("syntax",) or ei.value.code.startswith("check:")


# ---------------------------------------------------------------- replace/remove

def test_replace_surgical_new_hash_old_history():
    st, hs = store_with(DOUBLE_SRC)
    old_h = hs[0]
    r = st.replace_fragment(old_h, 'fn double : (i64) -> i64 &{} = $1 * 3\n')
    new_h = r["hashes"][0]
    assert new_h != old_h
    assert r["old"] == "#" + old_h
    assert old_h in st.defs           # histórico inmutable
    assert st.run(new_h, [4]) == 12   # ejecuta la versión nueva
    assert st.def_loc["double"] == new_h


def test_replace_wrong_scope_rejected():
    st, hs = store_with(DOUBLE_SRC)
    with pytest.raises(OpError) as ei:
        st.replace_fragment(hs[0], 'fn otro : (i64) -> i64 &{} = $1\n')
    assert ei.value.code == "replace_scope"


def test_replace_unknown_hash():
    st, _ = store_with(DOUBLE_SRC)
    with pytest.raises(OpError) as ei:
        st.replace_fragment("#" + "0" * 64, DOUBLE_SRC)
    assert ei.value.code == "unknown_hash"


def test_remove_unreferenced():
    st, hs = store_with(DOUBLE_SRC, GCD_SRC)
    st.remove_unit(hs[1])  # gcd (doble es la unidad 0)
    with pytest.raises(OpError):
        st.run(hs[1], [4, 2])  # ya no ejecutable


def test_remove_referenced_rejected():
    st, hs = store_with(GCD_SRC, GCD10_SRC)
    gcd_h, gcd10_h = hs
    with pytest.raises(OpError):
        st.remove_unit(gcd_h)  # gcd10 aún referencia gcd


# ---------------------------------------------------------------- ops JSON

def test_apply_ops_add_call_query_list():
    st = HashStore()
    r = apply_ops(st, [
        {"op": "add", "src": GCD_SRC},
        {"op": "list"},
    ])
    assert r["ok"], r
    h = r["results"][0]["hashes"][0]
    r2 = apply_ops(st, [
        {"op": "call", "hash": h, "args": [48, 18]},
        {"op": "query", "hash": h},
    ])
    assert r2["ok"], r2
    assert r2["results"][0]["value"] == 6
    assert "rem(" not in json.dumps(r2["results"][1])  # query sin cuerpo


def test_apply_ops_atomicity():
    st = HashStore()
    r = apply_ops(st, [
        {"op": "add", "src": DOUBLE_SRC},
        {"op": "add", "src": DOUBLE_SRC},  # colisión → lote completo rechazado
    ])
    assert not r["ok"]
    assert r["error"]["code"] == "name_collision"
    assert st.units == []  # el add válido NO quedó comprometido (atomicidad)


def test_bad_op_format():
    st = HashStore()
    r = apply_ops(st, [{"op": "frobnicate"}])
    assert not r["ok"] and r["error"]["code"] == "bad_op" and r["error"]["i"] == 0


def test_bad_hash_format():
    assert validate_op({"op": "query", "hash": "no-es-un-hash"}) is not None
    assert validate_op({"op": "query", "hash": "#" + "ab" * 32}) is None


def test_ops_prompt_fragment_bounded():
    st, hs = store_with(GCD_SRC)
    p = ops_prompt_fragment(st.available(), "implementa lcm usando gcd")
    assert OPS_VERSION in p
    assert "gcd" in p
    assert "rem($1" not in p  # el prompt lleva esquemas, no cuerpos


# ---------------------------------------------------------------- expansión

def test_expand_determinism():
    st, hs = store_with(GCD_SRC, 'fn triple : (i64) -> i64 &{} = $1 * 3\n')
    m1, h1 = expand_module(st, hs)
    m2, h2 = expand_module(st, hs)
    m3, h3 = expand_module(st, list(reversed(hs)))  # orden distinto → mismo hash
    assert h1 == h2 == h3
    assert [d.name for d in m1.defs] == sorted(d.name for d in m1.defs)


def test_expand_and_run():
    st, hs = store_with(GCD_SRC, 'fn usegcd : (i64, i64) -> i64 &{} = gcd($1, $2)\n')
    v, mh = expand_and_run(st, hs, "usegcd", [48, 18])
    assert v == 6
    assert isinstance(mh, str) and len(mh) == 64


def test_expand_unknown_hash():
    st, hs = store_with(DOUBLE_SRC)
    with pytest.raises(OpError) as ei:
        expand_module(st, hs + ["#" + "f" * 64])
    assert ei.value.code == "unknown_hash"


# ---------------------------------------------------------------- interop

BASE_SRC = ('#aion 1\n@mod ex/t\n'
            'fn double : (i64) -> i64 &{} = $1 * 2\n')


def test_interop_json_roundtrip_same_hash():
    from aioncore.parser import parse
    from aioncore.serial import module_hash
    js = interop.module_to_json(BASE_SRC)
    back = interop.json_to_module(js)
    m_orig = parse(BASE_SRC)
    m_back = parse(back)
    assert module_hash(m_orig) == module_hash(m_back)


def test_interop_ops_json_roundtrip():
    ops = [{"op": "add", "src": GCD_SRC},
           {"op": "call", "hash": "#abc", "args": [1, 2]}]
    assert interop.json_ops_roundtrip(ops) == ops


def test_interop_cbor_hex():
    from aioncore.serial import module_to_b
    from aioncore.parser import parse
    b = module_to_b(parse(BASE_SRC))
    h = interop.cbor_hex(b)
    assert interop.hex_to_cbor(h) == b


# ---------------------------------------------------------------- v2: refs por nombre + integridad

def test_name_ref_replace_and_call():
    st = HashStore()
    r = apply_ops(st, [{"op": "add", "src": DOUBLE_SRC}])
    assert r["ok"]
    r2 = apply_ops(st, [{"op": "replace", "name": "double",
                         "src": "fn double : (i64) -> i64 &{} = $1 * 5\n"}])
    assert r2["ok"], r2
    r3 = apply_ops(st, [{"op": "call", "name": "double", "args": [4]}])
    assert r3["ok"] and r3["results"][0]["value"] == 20


def test_hash_mismatch_rejected():
    """Integridad (ADR-004): si la op aporta hash Y name y no coinciden,
    se rechaza — no hay targeting a ciegas."""
    st = HashStore()
    r = apply_ops(st, [{"op": "add", "src": DOUBLE_SRC}])
    h = r["results"][0]["hashes"][0]
    bad = "#h" + h[3:] if not h[3:].startswith("0") else "#0" + h[3:]
    r2 = apply_ops(st, [{"op": "replace", "name": "double", "hash": bad,
                         "src": "fn double : (i64) -> i64 &{} = $1\n"}])
    assert not r2["ok"]
    assert r2["error"]["code"] == "hash_mismatch"
    assert st.units == [DOUBLE_SRC]  # sin efectos (atomicidad)


def test_name_and_consistent_hash_accepted():
    st = HashStore()
    r = apply_ops(st, [{"op": "add", "src": DOUBLE_SRC}])
    h = r["results"][0]["hashes"][0]
    r2 = apply_ops(st, [{"op": "replace", "name": "double", "hash": h,
                         "src": "fn double : (i64) -> i64 &{} = $1 * 7\n"}])
    assert r2["ok"], r2


def test_unknown_name():
    st = HashStore()
    r = apply_ops(st, [{"op": "call", "name": "fantasma", "args": []}])
    assert not r["ok"] and r["error"]["code"] == "unknown_name"


def test_compact_contract_has_no_full_hashes():
    st, hs = store_with(GCD_SRC)
    p = ops_prompt_fragment(st.available(), "test", compact=True)
    import re
    assert not re.search(r"[0-9a-f]{40,}", p)  # sin hashes de 64 chars
    assert "gcd" in p and "i64" in p
