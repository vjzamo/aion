"""ADR-012 — anotaciones opcionales con verificación diferida.

- Un módulo sin anotaciones (perfil sin esquema) se infiere y su S resuelto
  es IDÉNTICO al del módulo anotado → mismo hash B → verificación por contenido.
- Una def recursiva sin anotación se rechaza (recursive_needs_annotation).
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

from aioncore import ast as A, serial
from aioncore.interp import Program
from aioncore.parser import parse
from aioncore.typesys import CheckError, check_module_resolve

EX = Path(__file__).parents[1] / "examples"

TASKS = sorted(EX.glob("s1/*.aion")) + sorted(EX.glob("s2/*.aion")) + \
    [EX / "ex_arith.aion", EX / "ex_adts.aion", EX / "ex_collections.aion", EX / "ex_agents.aion"]


def _resolve(m, name):
    prog = Program({})
    prog.load("std/core")
    def_types, resolved = check_module_resolve(m, prog)
    return resolved, def_types


def _maxpos(t):
    """Máximo $n usado en un cuerpo (aridad efectiva)."""
    m = [0]

    def go(x):
        if isinstance(x, A.EPos):
            m[0] = max(m[0], x.n)
        for k in (x.args if isinstance(x, A.ECall) else list(x.items) if isinstance(x, (A.ETuple, A.EList)) else []):
            go(k)
        for k in ((x.body,) if isinstance(x, A.ELambda) else
                  (x.init, x.body) if isinstance(x, A.ELet) else
                  (x.c, x.t, x.e) if isinstance(x, A.EIf) else
                  (x.scrut, *[e for _, e in x.cases]) if isinstance(x, A.EMatch) else
                  (x.l, x.r) if isinstance(x, A.EBin) else
                  (x.e,) if isinstance(x, A.EUn) else []):
            go(k)

    go(t)
    return m[0]


def _instance_of(sch, concrete):
    """¿concrete es una INSTANCIA del esquema generalizado? (ADR-013)"""
    from aioncore.typesys import instantiate, prune, unify

    s = {}
    ft = instantiate(s, sch)
    unify(s, ft, concrete)
    return prune(s, ft) == prune(s, concrete)


@pytest.mark.parametrize("path", TASKS, ids=lambda p: p.name)
def test_schemaless_resolves_to_same_s(path):
    """perfil sin esquema → S resuelto: el esquema inferido/generalizado
    (ADR-013) debe tener al anotado+normalizado como INSTANCIA."""
    m = parse(path.read_text(encoding="utf-8"))
    lite_text = A.module(m, schema=False)
    m2 = parse(lite_text)
    r1, schemes1 = _resolve(m, m.name)
    r2, schemes2 = _resolve(m2, m.name)
    # normaliza r1: trunca params declarados no usados (ADR-012)
    import dataclasses
    defs1 = tuple(dataclasses.replace(d, ttype=A.TFun(d.ttype.params[:_maxpos(d.body)],
                                                      d.ttype.ret, d.ttype.effs))
                  for d in r1.defs)
    for d1 in defs1:
        sch2 = schemes2[d1.name]
        if sch2.qvars:
            assert _instance_of(sch2, d1.ttype), f"{d1.name}: {d1.ttype} no es instancia de {sch2.type}"
        else:
            assert d1.ttype == sch2.type, f"{d1.name}: {d1.ttype} != {sch2.type}"
        assert d1.body == next(d.body for d in r2.defs if d.name == d1.name)


def test_polymorphic_id_two_instantiations():
    """id sin anotación se usa en el mismo módulo con i64 y [i64] (ADR-013)."""
    src = ('#aion 1\n@mod ex/poly\n@use std/core@1 (add, len)\n@cap {}\n\n'
           'fn id2 = $1\n\n'
           'fn main2 = add(id2(1), len(id2([1, 2])))\n')
    prog = Program({"ex/poly": src})
    store = prog.load("ex/poly")
    ev = __import__("aioncore.interp", fromlist=["Evaluator"]).Evaluator(prog, store)
    assert ev.run_def(store, "main2", []) == 3
    sch = store.def_types["id2"]
    assert sch.qvars  # generalizado


def test_recursive_without_annotation_rejected():
    src = '#aion 1\n@mod ex/spin1\n@cap {}\n\nfn spin = spin($1)\n'
    m = parse(src)
    with pytest.raises(CheckError) as e:
        _resolve(m, "ex/spin1")
    assert e.value.code == "recursive_needs_annotation"
    # con anotación pasa
    src2 = src.replace("fn spin =", "fn spin : (i64) -> i64 &{} =")
    _resolve(parse(src2), "ex/spin1")


def test_mutual_recursion_without_annotation_rejected():
    src = ('#aion 1\n@mod ex/mut\n@use std/core@1 (sub)\n@cap {}\n\n'
           'fn par = if $1 == 0 { true } else { impar(sub($1, 1)) }\n\n'
           'fn impar = if $1 == 0 { false } else { par(sub($1, 1)) }\n')
    m = parse(src)
    with pytest.raises(CheckError) as e:
        _resolve(m, "ex/mut")
    assert e.value.code == "recursive_needs_annotation"


def test_nonrecursive_runs_schemaless():
    src = '#aion 1\n@mod ex/nos\n@use std/core@1 (add)\n@cap {}\n\nfn f = add($1, $2)\n'
    prog = Program({"ex/nos": src})
    store = prog.load("ex/nos")
    ev = __import__("aioncore.interp", fromlist=["Evaluator"]).Evaluator(prog, store)
    assert ev.run_def(store, "f", [2, 3]) == 5
    assert store.def_types["f"].type.ret == __import__("aioncore.ast", fromlist=["I64"]).I64
