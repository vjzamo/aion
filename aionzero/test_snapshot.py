"""Tests de snapshots del store cumulativo — criterios S1–S7 (changelog XIII).

Runner estándar: python3 -m pytest aionzero/ -q
"""
import json

import pytest

from aioncore.parser import parse
from aioncore.serial import module_hash

from aionzero.ops import apply_ops
from aionzero.snapshot import (SNAPSHOT_FORMAT, load_snapshot,
                               load_snapshot_file, save_snapshot,
                               save_snapshot_file, validate_snapshot)
from aionzero.store import HashStore, OpError

_SRC_F = ("@use std/core@1 (add)\n"
          "fn f : (i64, i64) -> i64 &{} = add($1, $2)\n")
_SRC_SHAPE = """@use std/core@1 (fadd, fmul)
typ Shape = Circle(f64) | Rect(f64, f64)
fn area : (Shape) -> f64 &{} = match $1 { case Circle(r) -> fmul(r, r), case Rect(w, h) -> fmul(w, h) }
fn id_shape : (Shape) -> Shape &{} = $1
"""
_SRC_MOD = ("#aion 1\n@mod ex/triple\n@use std/core@1 (mul)\n"
            "fn triple : (i64) -> i64 &{} = mul($1, mul($1, $1))\n")


def _store() -> HashStore:
    """Store con módulos explícitos + fragmentos cumulativos (ADT incl.)."""
    st = HashStore()
    st.add_module("ex/triple", _SRC_MOD)
    st.add_fragment(_SRC_F)
    st.add_fragment(_SRC_SHAPE)
    return st


def _cum_hash(st: HashStore):
    return module_hash(parse(st._cum_text))


# --------------------------------------------------------------------- S1
def test_s1_ida_y_vuelta_byte_identica():
    st = _store()
    snap1 = save_snapshot(st)
    st2 = load_snapshot(snap1)
    assert save_snapshot(st2) == snap1  # determinismo de serialización


def test_s1_file_roundtrip(tmp_path):
    st = _store()
    p = tmp_path / "snap.json"
    save_snapshot_file(p, st)
    st2 = load_snapshot_file(p)
    assert save_snapshot(st2) == save_snapshot(st)
    # store vacío también round-trip
    empty = HashStore()
    p2 = tmp_path / "empty.json"
    save_snapshot_file(p2, empty)
    e2 = load_snapshot_file(p2)
    assert e2.available() == [] and e2.units == []


# --------------------------------------------------------------------- S2
def test_s2_identidad_hashes():
    st = _store()
    st2 = load_snapshot(save_snapshot(st))
    assert st2.available_hashes() == st.available_hashes()
    assert _cum_hash(st2) == _cum_hash(st)
    assert st2._cum_text == st._cum_text


# --------------------------------------------------------------------- S3
def test_s3_identidad_ejecucion():
    st = _store()
    st2 = load_snapshot(save_snapshot(st))
    # ruta cumulativa (scalar)
    h_f = st.def_loc["f"]
    assert st.run(h_f, [2, 3]) == 5
    assert st2.run(h_f, [2, 3]) == 5
    # ruta de módulo explícito
    h_t = st.def_loc["triple"]
    assert st.run(h_t, [3]) == 27
    assert st2.run(h_t, [3]) == 27
    # ops v1.1 sobre el store restaurado (ground truth ex_adts)
    r = apply_ops(st2, [{"op": "call", "name": "area",
                         "args": [{"$c": ["Circle", [3.0]]}]}])
    assert r["ok"] and r["results"][0]["value"] == 9.0, r


# --------------------------------------------------------------------- S4
def _tamper(mutate) -> str:
    st = _store()
    snap = json.loads(save_snapshot(st))
    mutate(snap)
    return json.dumps(snap, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"))


def test_s4_unit_fuente_alterada():
    # mismo nombre, cuerpo distinto → hash divergente → verificación cruzada
    # (units[0] = fragmento de f, que contiene add($1, $2))
    data = _tamper(lambda s: s["units"].__setitem__(
        0, s["units"][0].replace("add($1, $2)", "add($2, $1)")))
    with pytest.raises(OpError) as ei:
        load_snapshot(data)
    assert ei.value.code == "snapshot:tampered"


def test_s4_unit_defs_alteradas():
    data = _tamper(lambda s: s["unit_defs"][1].__setitem__("f", "0" * 64))
    with pytest.raises(OpError) as ei:
        load_snapshot(data)
    assert ei.value.code == "snapshot:tampered"


def test_s4_unit_sintaxis_invalida():
    data = _tamper(lambda s: s["units"].__setitem__(1, "fn roto : ("))
    with pytest.raises(OpError) as ei:
        load_snapshot(data)
    assert ei.value.code == "snapshot:tampered"


def test_s4_cumulativo_roto():
    # unit semánticamente inválida (nombre inexistente) — el store restaurado
    # nunca se acepta: la verificación cruzada detecta la divergencia de hash
    # (o, si las defs coincidieran, el re-typecheck de _commit_cum lo rechaza).
    bad = "fn f : (i64, i64) -> i64 &{} = add($1, inexistente)\n"
    data = _tamper(lambda s: s["units"].__setitem__(1, bad))
    with pytest.raises(OpError) as ei:
        load_snapshot(data)
    assert ei.value.code.startswith("snapshot:") or \
        ei.value.code.startswith("check:")


# --------------------------------------------------------------------- S5
def test_s5_formato_invalido():
    with pytest.raises(OpError) as ei:
        load_snapshot("esto no es json")
    assert ei.value.code == "snapshot:format"
    with pytest.raises(OpError) as ei:
        load_snapshot(json.dumps({"format": "otro-formato", "units": [],
                                  "unit_defs": [], "modules": {}}))
    assert ei.value.code == "snapshot:format"
    with pytest.raises(OpError) as ei:
        load_snapshot(json.dumps([1, 2, 3]))
    assert ei.value.code == "snapshot:format"
    with pytest.raises(OpError) as ei:
        load_snapshot(json.dumps({"format": SNAPSHOT_FORMAT, "units": "x",
                                  "unit_defs": [], "modules": {}}))
    assert ei.value.code == "snapshot:malformed"


# --------------------------------------------------------------------- S6
def test_s6_fidelidad_modulos_explicitos():
    st = _store()
    st2 = load_snapshot(save_snapshot(st))
    assert st2.mod_hashes == st.mod_hashes
    assert st2.mod_def_loc == st.mod_def_loc
    assert st2.available() == st.available()
    assert st2.mod_src == st.mod_src
    # ejecución desde módulo explícito tras restaurar
    h_t = st2.def_loc["triple"]
    assert st2.run(h_t, [3]) == 27


# --------------------------------------------------------------------- S7
def test_s7_formato_documentado():
    assert SNAPSHOT_FORMAT == "aionzero-snapshot/v1"


# --------------------------------------------------------------------- S8
# validate_snapshot: validación sin restauración completa
def test_s8_validate_snapshot_valido():
    st = _store()
    snap = save_snapshot(st)
    result = validate_snapshot(snap)
    assert result["valid"] is True
    assert result["format"] == SNAPSHOT_FORMAT
    assert result["units_count"] == 2  # _SRC_F y _SRC_SHAPE
    assert result["modules_count"] == 1  # ex/triple
    assert result["error"] is None
    assert result["message"] is None


def test_s8_validate_snapshot_json_invalido():
    result = validate_snapshot("{invalid json")
    assert result["valid"] is False
    assert result["error"] == "snapshot:format"
    assert "JSON inválido" in result["message"]


def test_s8_validate_snapshot_formato_desconocido():
    result = validate_snapshot('{"format": "wrong/v999", "units": [], "unit_defs": []}')
    assert result["valid"] is False
    assert result["error"] == "snapshot:format"
    assert result["format"] == "wrong/v999"


def test_s8_validate_snapshot_malformed():
    result = validate_snapshot('{"format": "' + SNAPSHOT_FORMAT + '", "units": [], "unit_defs": [{}]}')
    assert result["valid"] is False
    assert result["error"] == "snapshot:malformed"


def test_s8_validate_snapshot_tampered_hash():
    st = _store()
    snap = save_snapshot(st)
    data = json.loads(snap)
    # Tamper: flip un carácter en un hash de unit_defs
    ud = data["unit_defs"][0]
    k = sorted(ud)[0]
    h = ud[k]
    ud[k] = h[:-1] + ("0" if h[-1] != "0" else "1")
    result = validate_snapshot(json.dumps(data))
    assert result["valid"] is False
    assert result["error"] == "snapshot:tampered"
    assert "no coincide" in result["message"]


def test_s8_validate_snapshot_tampered_content():
    st = _store()
    snap = save_snapshot(st)
    data = json.loads(snap)
    # Tamper: editar contenido parseable (agregar función duplicada)
    data["units"][0] = data["units"][0] + "\nfn g : (i64) -> i64 &{} = $1\n"
    result = validate_snapshot(json.dumps(data))
    assert result["valid"] is False
    assert result["error"] == "snapshot:tampered"


def test_s8_validate_snapshot_no_lanza_excepciones():
    """validate_snapshot nunca lanza excepciones — retorna resultado."""
    # Caso extremo: input None
    result = validate_snapshot(None)
    assert result["valid"] is False
    # Caso extremo: input entero
    result = validate_snapshot(42)
    assert result["valid"] is False