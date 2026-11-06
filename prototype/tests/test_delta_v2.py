"""D v0.2 — diff de subárboles, conmutabilidad (P3) y firmas ed25519."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

from aioncore import ast as A
from aioncore import delta, serial
from aioncore.parser import parse

EX = Path(__file__).parents[1] / "examples"


def src(name: str) -> str:
    return (EX / name).read_text(encoding="utf-8")


# ---------------------------------------------------------------- subárboles

def test_subtree_diff_small_edit():
    v1 = parse(src("ex_arith.aion"))
    v2 = parse(src("ex_arith_v2.aion"))
    d1 = {d.name: d for d in v1.defs}
    d2 = {d.name: d for d in v2.defs}
    edits = delta.diff_terms(d1["square"].body, d2["square"].body)
    assert 0 < len(edits) <= 3  # cambio mínimo, no árbol entero
    rebuilt = delta.apply_edits(d1["square"].body, edits)
    assert rebuilt == d2["square"].body
    assert serial.def_hash(A.Def("square", d1["square"].ttype, rebuilt)) == serial.def_hash(d2["square"])


def test_delta_edits_for_deep_change():
    """Cambio PROFUNDO (semilla 0→1 en sumsq) viaja como edit mínimo.
    El cambio de RAÍZ (square v1→v2) cae correctamente al reemplazo completo."""
    v1 = parse(src("ex_arith.aion"))
    v2_txt = src("ex_arith.aion").replace(
        "fold(range(1, add($1, 1)), 0,", "fold(range(1, add($1, 1)), 1,")
    deltas, stats = delta.diff_modules(v1, parse(v2_txt))
    rep = [d for d in deltas if d["op"] == "replace" and d["name"] == "sumsq"][0]
    assert "edits" in rep and len(rep["edits"]) == 1  # un solo escalar: la semilla
    assert stats["defs_replaced_with_edits"] == 1
    # caso de raíz: square cambia de operador y estructura → def completa, sin edits
    deltas2, _ = delta.diff_modules(v1, parse(src("ex_arith_v2.aion")))
    sq = [d for d in deltas2 if d["op"] == "replace" and d["name"] == "square"][0]
    assert "def" in sq and "edits" not in sq


def test_delta_rejects_bad_edits():
    v1 = parse(src("ex_arith.aion"))
    v2_txt = src("ex_arith.aion").replace(
        "fold(range(1, add($1, 1)), 0,", "fold(range(1, add($1, 1)), 1,")
    deltas, _ = delta.diff_modules(v1, parse(v2_txt))
    rep = [d for d in deltas if d.get("edits")][0]
    bad = {"op": "replace", "name": rep["name"], "from": rep["from"], "to": rep["to"],
           "edits": [[list(p), e[0], e[1]] for p, *e in rep["edits"]]}
    bad["edits"][0][2] = 999  # saboteado: la semilla ya no reconstruye el hash
    with pytest.raises(ValueError):
        delta.apply_deltas(v1, [bad])


def _mutate(t: A.Term, r, gen):
    paths = delta.term_paths(t)
    p = r.choice(paths)
    sub = gen()
    return delta.apply_edits(t, [(p, sub)]), p


def test_subtree_diff_fuzz_2000():
    sys.path.insert(0, str(Path(__file__).parent))
    from fuzz_e6 import norm, rnd_term
    import random

    r = random.Random(99)
    for i in range(2000):
        old = norm(rnd_term(r))
        new, _ = _mutate(old, r, lambda: norm(rnd_term(r)))
        edits = delta.diff_terms(old, new)
        assert delta.apply_edits(old, edits) == new, f"iter {i}"


# ---------------------------------------------------------------- conmutabilidad (P3)

def test_delta_commutativity():
    """Ops disjuntas (una por nombre) aplicadas en cualquier orden → mismo módulo."""
    v1 = parse(src("ex_collections.aion"))
    # v2: cambia square, añade double, elimina upto
    v2_txt = src("ex_collections.aion").replace(
        "fn square : (i64) -> i64 &{} = mul($1, $1)",
        "fn square : (i64) -> i64 &{} = add(mul($1, $1), $1)"
    ).replace(
        "fn upto : (i64) -> [i64] &{} = range(0, $1)",
        "fn double : (i64) -> i64 &{} = add($1, $1)"
    )
    v2 = parse(v2_txt)
    deltas, _ = delta.diff_modules(v1, v2)
    import itertools
    results = []
    for order in itertools.islice(itertools.permutations(deltas), 0, 24):
        results.append(delta.apply_deltas(v1, list(order)))
    assert all(m == results[0] for m in results)
    assert results[0].defs == v2.defs


# ---------------------------------------------------------------- firmas ed25519

CRYPTO = True
try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa
except ImportError:
    CRYPTO = False


@pytest.mark.skipif(not CRYPTO, reason="cryptography no instalada")
def test_delta_signatures():
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    v1 = parse(src("ex_arith.aion"))
    deltas, _ = delta.diff_modules(v1, parse(src("ex_arith_v2.aion")))
    key = Ed25519PrivateKey.generate()
    priv = key.private_bytes(serialization.Encoding.PEM,
                             serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    pub = key.public_key().public_bytes(serialization.Encoding.PEM,
                                        serialization.PublicFormat.SubjectPublicKeyInfo)
    signed = delta.sign({"module": "ex/arith", "deltas": deltas}, priv)
    assert delta.verify(signed, pub)
    tampered = {"alg": signed["alg"], "payload": {"module": "ex/evil", "deltas": deltas},
                "sig": signed["sig"]}
    assert not delta.verify(tampered, pub)
