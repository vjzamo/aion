"""S3 — sistema multi-módulo ex/shop (6 módulos): carga recursiva, ejecución
cross-módulo y delta entre módulos con estabilidad de hashes ajenos."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

from aioncore import delta, serial
from aioncore.interp import Evaluator, Program, VAdt
from aioncore.parser import parse

SHOP = Path(__file__).parents[1] / "examples" / "s3" / "shop"


def sources() -> dict:
    return {p.stem.replace("_", "/") if False else f"ex/shop/{p.stem}": p.read_text(encoding="utf-8")
            for p in sorted(SHOP.glob("*.aion"))}


def j2v(j):
    if isinstance(j, dict):
        if "$c" in j:
            return VAdt(j["$c"][0], tuple(j2v(x) for x in j["$c"][1]))
        raise ValueError(f"dict no soportado: {j}")
    if isinstance(j, list):
        return [j2v(x) for x in j]
    return j


def test_shop_multi_module_loads_and_runs():
    srcs = sources()
    prog = Program(srcs)
    store = prog.load("ex/shop/main")
    ev = Evaluator(prog, store)
    mod = store.module
    ran = 0
    for meta in mod.meta:
        for t in meta.get("tests", []):
            v = ev.run_def(store, t["call"], [j2v(a) for a in t["args"]])
            exp = j2v(t["expect"])
            assert ev.values_eq(v, exp), f"{t['call']}: {v!r} != {exp!r}"
            ran += 1
    assert ran >= 1
    # 6 módulos de la tienda + std/core, cargados recursivamente
    assert len(prog.stores) == 7


def test_shop_cross_module_delta():
    srcs = sources()
    v1 = {k: parse(v) for k, v in srcs.items()}
    # cambio PROFUNDO en tax: IVA 121 → 122 (escalar dentro de un cuerpo grande)
    v2 = dict(srcs)
    v2["ex/shop/tax"] = srcs["ex/shop/tax"].replace("mul($1, 121)", "mul($1, 122)")
    m1t, m2t = v1["ex/shop/tax"], parse(v2["ex/shop/tax"])
    deltas, stats = delta.diff_modules(m1t, m2t)
    names = {d["name"] for d in deltas if d["op"] in ("replace", "add")}
    assert names == {"withTax"}
    assert stats["defs_replaced_with_edits"] == 1
    rep = [d for d in deltas if d["name"] == "withTax"][0]
    assert "edits" in rep and len(rep["edits"]) == 1  # un escalar profundo
    # los demás módulos conservan su hash (no se retransmiten)
    for name in srcs:
        if name != "ex/shop/tax":
            assert serial.module_hash(v1[name]) == serial.module_hash(parse(srcs[name]))
    # el receptor verifica
    patched = delta.apply_deltas(m1t, deltas)
    assert patched.defs == m2t.defs
    assert stats["bytes_delta"] < stats["bytes_new_module"]


def test_shop_def_hashes_stable_when_importer_changes():
    """Cambiar cart NO retransmite base/pricing (direccionamiento por contenido)."""
    srcs = sources()
    srcs2 = dict(srcs)
    srcs2["ex/shop/cart"] = srcs["ex/shop/cart"].replace("fold($1, 0,", "fold($1, 1,")
    for name in ("ex/shop/base", "ex/shop/pricing", "ex/shop/tax", "ex/shop/inventory"):
        h1 = serial.module_hash(parse(srcs[name]))
        h2 = serial.module_hash(parse(srcs2[name]))
        assert h1 == h2
