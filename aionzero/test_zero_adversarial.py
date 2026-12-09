"""Batería adversarial del protocolo zero-ops/v1.

Precedente del proyecto: la batería adversarial del núcleo congelado destapó
defectos reales en la auditoría independiente. La superficie aquí es lo que
un modelo REAL y sucio puede emitir (mensajes malformados, inyección de
cabeceras, payloads gigantes, profundidad de recursión, lotes conflictivos).

Contrato verificado: TODA entrada inválida produce un error ESTRUCTURADO
{code, message, repair} — nunca una excepción que escape, nunca una
corrupción silenciosa del store (integridad tras cada fallo: esquemas y
ejecución previas intactos).
"""
import pytest

from aionzero.store import HashStore, OpError
from aionzero.ops import apply_ops

BASE = """#aion 1
@mod t/adv
@use std/core@1 (add, mul)

fn base1 : (i64) -> i64 &{} = add($1, 1)

fn base2 : (i64) -> i64 &{} = mul($1, 2)
"""


@pytest.fixture()
def store():
    st = HashStore()
    st.load_as_units(BASE)
    return st


def _assert_structured(r):
    """apply_ops fallido ⇒ dict ok=False + error estructurado con código."""
    assert r["ok"] is False
    err = r["error"]
    assert isinstance(err, dict), f"error no estructurado: {err!r}"
    assert err.get("code"), "error sin código"
    assert err.get("repair") is not None


def _store_intact(store):
    """El store sigue siendo usable: esquemas estables y defs base ejecutables."""
    names = {s["name"] for s in store.available()}
    assert {"base1", "base2"} <= names
    r = apply_ops(store, [{"op": "call", "name": "base1", "args": [41]}])
    assert r["ok"] and r["results"][0]["value"] == 42


# ---------------------------------------------------------------- inyección

def test_src_with_injected_use_is_hoisted_deterministically(store):
    """Un @use válido dentro del src se eleva al cumulativo (superficie
    conocida del protocolo): aceptado y determinista, sin romper nada."""
    unit = "@use std/core@1 (add)\n\nfn inj : (i64) -> i64 &{} = add($1, 10)"
    r = apply_ops(store, [{"op": "add", "src": unit}])
    assert r["ok"], r.get("error")
    rc = apply_ops(store, [{"op": "call", "name": "inj", "args": [5]}])
    assert rc["ok"] and rc["results"][0]["value"] == 15
    _store_intact(store)


def test_src_with_module_header_is_rejected_structurally(store):
    """Inyección de cabecera completa (#aion/@mod) en el src: error
    estructurado, store intacto — jamás corrupción silenciosa."""
    bad = "#aion 1\n@mod evil/x\n\nfn h : (i64) -> i64 &{} = add($1, 1)"
    r = apply_ops(store, [{"op": "add", "src": bad}])
    _assert_structured(r)
    _store_intact(store)


# ---------------------------------------------------------------- shapes

def test_ops_not_a_list(store):
    _assert_structured(apply_ops(store, {"op": "add"}))
    _assert_structured(apply_ops(store, "add"))
    _assert_structured(apply_ops(store, None))
    _store_intact(store)


def test_empty_batch_is_noop(store):
    r = apply_ops(store, [])
    assert r["ok"] is True
    _store_intact(store)


def test_missing_op_key(store):
    _assert_structured(apply_ops(store, [{"src": "fn q : (i64) -> i64 &{} = $1"}]))
    _store_intact(store)


def test_unknown_op_type(store):
    _assert_structured(apply_ops(store, [{"op": "launch_missiles"}]))
    _store_intact(store)


def test_unknown_name_ref(store):
    _assert_structured(apply_ops(store, [{"op": "call", "name": "nope", "args": []}]))
    _assert_structured(apply_ops(store, [{"op": "replace", "name": "nope",
                                          "src": "fn nope : (i64) -> i64 &{} = $1"}]))
    _store_intact(store)


# ---------------------------------------------------------------- lotes

def test_batch_duplicate_add_name_is_atomic(store):
    """Dos ops del mismo lote añaden el mismo nombre: conflicto estructurado
    y NINGUNA de las dos aplicadas."""
    unit = "fn dup : (i64) -> i64 &{} = add($1, 7)"
    r = apply_ops(store, [{"op": "add", "src": unit}, {"op": "add", "src": unit}])
    _assert_structured(r)
    names = {s["name"] for s in store.available()}
    assert "dup" not in names
    _store_intact(store)


def test_two_defs_in_one_add_op(store):
    """Un op add con dos defs en el src es válido (ambas entran).
    (Contenidos DISTINTOS de las vigentes: la colisión de contenido se
    verifica en su propio test — def_hash excluye el nombre.)"""
    src = ("fn p1 : (i64) -> i64 &{} = add($1, 100)\n\n"
           "fn p2 : (i64) -> i64 &{} = mul($1, 3)")
    r = apply_ops(store, [{"op": "add", "src": src}])
    assert r["ok"], r.get("error")
    rc = apply_ops(store, [{"op": "call", "name": "p2", "args": [4]}])
    assert rc["ok"] and rc["results"][0]["value"] == 12
    rc2 = apply_ops(store, [{"op": "call", "name": "p1", "args": [5]}])
    assert rc2["ok"] and rc2["results"][0]["value"] == 105
    _store_intact(store)


def test_content_collision_rejected_structured(store):
    """DEFECTO REAL destapado por esta batería: def_hash EXCLUYE el nombre
    (núcleo congelado) — 'clone' con el mismo tipo+cuerpo que base1 colisiona
    en hash. Sin verificación, base1 desaparecía de available() y el
    direccionado por hash quedaba ambiguo. Ahora: error estructurado
    content_collision + store intacto + reparación."""
    clone = "fn clone : (i64) -> i64 &{} = add($1, 1)"  # mismo contenido que base1
    r = apply_ops(store, [{"op": "add", "src": clone}])
    _assert_structured(r)
    assert r["error"]["code"] == "content_collision"
    names = {s["name"] for s in store.available()}
    assert {"base1", "base2"} <= names and "clone" not in names
    _store_intact(store)


def test_content_collision_batch_is_atomic(store):
    """Lote [clone colisionante, add válido] → rechazo completo: NINGUNA op
    aplicada (atomicidad sombra→replay preservada con el nuevo check)."""
    ops = [{"op": "add", "src": "fn clone : (i64) -> i64 &{} = add($1, 1)"},
           {"op": "add", "src": "fn fresh : (i64) -> i64 &{} = mul($1, 9)"}]
    r = apply_ops(store, ops)
    _assert_structured(r)
    names = {s["name"] for s in store.available()}
    assert "clone" not in names and "fresh" not in names
    _store_intact(store)


def test_replace_into_existing_content_rejected(store):
    """Reemplazar base1 por contenido idéntico al de base2 (mul($1,2)) →
    content_collision (el nuevo contenido duplicaría a base2)."""
    r = apply_ops(store, [{"op": "replace", "name": "base1",
                           "src": "fn base1 : (i64) -> i64 &{} = mul($1, 2)"}])
    _assert_structured(r)
    assert r["error"]["code"] == "content_collision"
    _store_intact(store)


def test_replace_wrong_scope_structural(store):
    _assert_structured(apply_ops(store, [
        {"op": "replace", "name": "base1", "src": "fn other : (i64) -> i64 &{} = $1"}]))
    _store_intact(store)


def test_remove_then_call_is_structured(store):
    h = store.def_loc["base2"]
    r = apply_ops(store, [{"op": "remove", "hash": "#" + h}])
    assert r["ok"], r.get("error")
    _assert_structured(apply_ops(store, [{"op": "call", "name": "base2", "args": [1]}]))
    # base1 sigue viva
    rc = apply_ops(store, [{"op": "call", "name": "base1", "args": [0]}])
    assert rc["ok"] and rc["results"][0]["value"] == 1


# ---------------------------------------------------------------- core errors

def test_call_arity_and_type_errors_structured(store):
    _assert_structured(apply_ops(store, [{"op": "call", "name": "base1", "args": []}]))
    _assert_structured(apply_ops(store, [{"op": "call", "name": "base1",
                                          "args": ["texto"]}]))
    _store_intact(store)


def test_deep_nesting_does_not_crash_tooling(store):
    """Profundidad recursiva extrema (salida patológica de modelo): error
    estructurado o aceptación — pero JAMÁS una excepción que escape."""
    deep = "fn deep : (i64) -> i64 &{} = " + "add(1, " * 3000 + "1" + ")" * 3000
    try:
        r = apply_ops(store, [{"op": "add", "src": deep}])
    except Exception as e:  # noqa: BLE001  (fuga = defecto del harness)
        pytest.fail(f"excepción que escapa de apply_ops: {type(e).__name__}: {e}")
    if not r["ok"]:
        _assert_structured(r)
    _store_intact(store)


def test_garbage_types_in_fields(store):
    """Campos con tipos absurdos (no-str, no-dict, anidados): estructurados."""
    for op in ({"op": "add", "src": 42},
               {"op": "add", "src": None},
               {"op": "call", "name": 7, "args": [1]},
               {"op": "call", "name": "base1", "args": "no-listo"},
               {"op": "remove", "hash": 123},
               {"op": "query", "name": ["lista"]},
               "no-soy-dict",
               42):
        try:
            r = apply_ops(store, [op] if not isinstance(op, list) else op)
        except OpError:
            continue  # OpError estructurado en la entrada: aceptable
        except Exception as e:  # noqa: BLE001
            pytest.fail(f"excepción no estructurada con op={op!r}: {type(e).__name__}: {e}")
        _assert_structured(r)
    _store_intact(store)