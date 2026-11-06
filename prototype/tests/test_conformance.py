"""Suite de conformance v0.1 — M3: parseo, tipos, ejecución, round-trip T↔B,
deltas, capacidades y direccionamiento por hash."""
import json
from pathlib import Path

import pytest

from aioncore import ast as A
from aioncore import cbor, serial
from aioncore.interp import Evaluator, Program, VAdt, AionError, DEFAULT_STEPS
from aioncore.parser import parse
from aioncore.typesys import CheckError

EX = Path(__file__).parents[1] / "examples"


def src(name: str) -> str:
    return (EX / name).read_text(encoding="utf-8")


EXAMPLES = ["ex_arith.aion", "ex_arith_v2.aion", "ex_adts.aion", "ex_collections.aion", "ex_agents.aion"]
S1 = sorted(str(p.relative_to(EX)) for p in (EX / "s1").glob("*.aion"))
S2 = sorted(str(p.relative_to(EX)) for p in (EX / "s2").glob("*.aion"))
ALL = EXAMPLES + S1 + S2


def src_rel(rel: str) -> str:
    return (EX / rel).read_text(encoding="utf-8")


@pytest.mark.parametrize("name", S1)
def test_s1_task_parses_typechecks_and_meta_passes(name):
    assert run_meta_tests(src_rel(name)) >= 2


@pytest.mark.parametrize("name", S2)
def test_s2_task_parses_typechecks_and_meta_passes(name):
    assert run_meta_tests(src_rel(name)) >= 2


def j2v(j):
    if isinstance(j, dict):
        if "$c" in j:
            return VAdt(j["$c"][0], tuple(j2v(x) for x in j["$c"][1]))
        raise ValueError(f"dict @meta no soportado: {j}")
    if isinstance(j, list):
        return [j2v(x) for x in j]
    return j


def run_meta_tests(source: str):
    m = parse(source)
    prog = Program({m.name: source})
    store = prog.load(m.name)
    ev = Evaluator(prog, store)
    ran = 0
    for meta in m.meta:
        for t in meta.get("tests", []):
            v = ev.run_def(store, t["call"], [j2v(a) for a in t["args"]])
            exp = j2v(t["expect"])
            assert ev.values_eq(v, exp), f"{m.name}/{t['call']}: {v!r} != {exp!r}"
            ran += 1
    return ran


# ---------------------------------------------------------------- ejemplos

@pytest.mark.parametrize("name", EXAMPLES)
def test_example_parses_typechecks_and_meta_passes(name):
    n = run_meta_tests(src(name))
    assert n > 0


def test_all_meta_tests_total():
    total = sum(run_meta_tests(src(n)) for n in EXAMPLES)
    assert total >= 13


# ---------------------------------------------------------------- round-trip

@pytest.mark.parametrize("name", EXAMPLES)
def test_roundtrip_B(name):
    m = parse(src(name))
    assert serial.roundtrip_check(m)


@pytest.mark.parametrize("name", S1)
def test_roundtrip_B_s1(name):
    assert serial.roundtrip_check(parse(src_rel(name)))


@pytest.mark.parametrize("name", EXAMPLES)
def test_roundtrip_T(name):
    m1 = parse(src(name))
    m2 = parse(A.module(m1))
    assert m1 == m2


@pytest.mark.parametrize("name", ALL)
def test_profiles_roundtrip(name):
    """ADR-006: los perfiles 'kw' y 'r' re-serializan a la misma S."""
    m = parse(src_rel(name))
    base = A.module(m)
    for prof in ("c", "kw", "r"):
        t = base if prof == "c" else A.transcode(base, prof)
        assert parse(t) == m, f"perfil {prof} rompió {name}"


def test_module_B_is_deterministic():
    m = parse(src("ex_collections.aion"))
    b1 = cbor.encode(serial.module_to_b(m))
    b2 = cbor.encode(serial.module_to_b(m))
    assert b1 == b2


def test_def_hashes_stable_across_definition_order():
    import dataclasses
    m1 = parse(src("ex_arith.aion"))
    h1 = {d.name: serial.def_hash(d) for d in m1.defs}
    m2 = dataclasses.replace(m1, defs=tuple(reversed(m1.defs)))
    h2 = {d.name: serial.def_hash(d) for d in m2.defs}
    assert h1 == h2
    assert serial.module_hash(m1) == serial.module_hash(m2)  # B canónico ordena defs


# ---------------------------------------------------------------- errores estructurados

def test_unknown_api_name_is_structured_error():
    bad = src("ex_arith.aion").replace("mul($1, $1)", "mulExotico($1, $1)")
    with pytest.raises(CheckError) as e:
        Program({}).load("ex/arith")
    # comprobar sobre fuente rota con nombre de módulo propio
    srcs = {"ex/bad": bad.replace("@mod ex/arith", "@mod ex/bad")}
    with pytest.raises(CheckError) as e2:
        Program(srcs).load("ex/bad")
    v = e2.value.to_value()
    assert v["code"] == "unbound_var" and "mulExotico" in v["cause"] and v["repairs"]


def test_missing_capability():
    bad = src("ex_agents.aion").replace("@cap {agent}", "@cap {}")
    srcs = {"ex/agents2": bad.replace("@mod ex/agents", "@mod ex/agents2")}
    with pytest.raises(CheckError) as e:
        Program(srcs).load("ex/agents2")
    assert e.value.code == "missing_capability"


def test_runtime_capability_denied():
    srcs = {"ex/io1": '#aion 1\n@mod ex/io1\n@use std/core@1 (print)\n@cap {io}\n\nfn shout : () -> unit &{io} = print("hi")\n'}
    prog = Program(srcs)
    store = prog.load("ex/io1")
    ev = Evaluator(prog, store)
    ev.caps = frozenset()  # simulamos un runtime sin la capacidad concedida
    with pytest.raises(AionError) as e:
        ev.run_def(store, "shout", [])
    assert e.value.code == "capability_denied"


def test_print_with_capability_runs():
    srcs = {"ex/io2": '#aion 1\n@mod ex/io2\n@use std/core@1 (print)\n@cap {io}\n\nfn shout : () -> unit &{io} = print("hi")\n'}
    prog = Program(srcs)
    store = prog.load("ex/io2")
    ev = Evaluator(prog, store)
    assert ev.run_def(store, "shout", []) is None
    assert ev.output == ["hi"]


def test_hash_mismatch_pin():
    bad = src("ex_arith.aion").replace("@use std/core@1", "@use std/core@1 #deadbeefdeadbeef")
    srcs = {"ex/pin": bad.replace("@mod ex/arith", "@mod ex/pin")}
    with pytest.raises(CheckError) as e:
        Program(srcs).load("ex/pin")
    assert e.value.code == "hash_mismatch"


def test_hash_pinning_ok():
    prog0 = Program({})
    s0 = prog0.load("std/core")
    srcs = {"ex/pin2": src("ex_arith.aion").replace(
        "@use std/core@1", f"@use std/core@1 #{s0.hash}").replace("@mod ex/arith", "@mod ex/pin2")}
    Program(srcs).load("ex/pin2")  # no raises: pin completo de 64 hex verificado


def test_unknown_import_name():
    bad = src("ex_arith.aion").replace("(add, mul, fold, range)", "(add, mul, fold, rango_fantasma)")
    srcs = {"ex/imp": bad.replace("@mod ex/arith", "@mod ex/imp")}
    with pytest.raises(CheckError) as e:
        Program(srcs).load("ex/imp")
    assert e.value.code == "unknown_import_name"


def test_int_overflow_and_div_zero():
    srcs = {"ex/ovf": '#aion 1\n@mod ex/ovf\n@use std/core@1 (add, div)\n@cap {}\n\nfn boom : (i64) -> i64 &{} = add($1, 1)\n\nfn zap : (i64) -> i64 &{} = div($1, 0)\n'}
    prog = Program(srcs)
    store = prog.load("ex/ovf")
    ev = Evaluator(prog, store)
    with pytest.raises(AionError) as e1:
        ev.run_def(store, "boom", [2**63 - 1])
    assert e1.value.code == "int_overflow"
    with pytest.raises(AionError) as e2:
        ev.run_def(store, "zap", [5])
    assert e2.value.code == "div_by_zero"


def test_budget_in_top_level_eval():
    srcs = {"ex/spin": '#aion 1\n@mod ex/spin\n@cap {}\n\nfn spin : (i64) -> i64 &{} = spin($1)\n'}
    prog = Program(srcs)
    store = prog.load("ex/spin")
    ev = Evaluator(prog, store, steps_limit=1000)
    from aioncore.interp import BudgetExceeded
    with pytest.raises(BudgetExceeded):
        ev.run_def(store, "spin", [1])


# ---------------------------------------------------------------- deltas (D)

def test_delta_flow_and_savings():
    from aioncore import delta
    v1, v2 = parse(src("ex_arith.aion")), parse(src("ex_arith_v2.aion"))
    deltas, stats = delta.diff_modules(v1, v2)
    assert stats["defs_replaced"] == 1  # solo square cambia
    assert stats["defs_unchanged"] == 1  # sumsq se referencia por hash
    assert stats["bytes_delta"] < stats["bytes_new_module"]
    m3 = delta.apply_deltas(v1, deltas)
    # el protocolo D v0.1 cubre defs; los metadatos de módulo van por aparte
    assert m3.defs == v2.defs
    assert m3.imports == v2.imports and m3.caps == v2.caps and m3.types == v2.types
    # hash del def sin cambios idéntico en v1 y v2 (no se retransmite)
    h1 = {d.name: serial.def_hash(d) for d in v1.defs}
    h2 = {d.name: serial.def_hash(d) for d in v2.defs}
    assert h1["sumsq"] == h2["sumsq"] and h1["square"] != h2["square"]
    # el receptor verifica localmente antes de aceptar: el módulo parcheado
    # (con el contrato/meta de v2) pasa los tests de v2
    import dataclasses
    run_meta_tests(A.module(dataclasses.replace(m3, meta=v2.meta)))


# ---------------------------------------------------------------- hash refs

def test_call_by_content_hash():
    m0 = parse(src("ex_arith.aion"))
    prog0 = Program({})
    prog0.load("std/core")
    sq_hash = serial.def_hash([d for d in m0.defs if d.name == "square"][0])
    harness = (
        "#aion 1\n@mod ex/harness\n@use ex/arith (square, sumsq)\n@cap {}\n\n"
        f"fn viahash : (i64) -> i64 &{{}} = #{sq_hash}($1)\n"
    )
    srcs = {"ex/arith": src("ex_arith.aion"), "ex/harness": harness}
    prog = Program(srcs)
    store = prog.load("ex/harness")
    ev = Evaluator(prog, store)
    assert ev.run_def(store, "viahash", [9]) == 81


def test_hash_unknown_is_rejected():
    harness = '#aion 1\n@mod ex/h9\n@use ex/arith (square)\n@cap {}\n\nfn bad : (i64) -> i64 &{} = #0123abcd($1)\n'
    srcs = {"ex/arith": src("ex_arith.aion"), "ex/h9": harness}
    with pytest.raises(CheckError) as e:
        Program(srcs).load("ex/h9")
    assert e.value.code == "hash_unknown"
