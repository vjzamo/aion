"""AION std/core@1 — operaciones nativas con esquemas tipados y efectos.

Los efectos de cada builtin son también capacidades (ADR-001): el runtime
exige que el módulo consumidor las declare en @cap.
Los callbacks de las HOFs deben ser puros (restricción v0.1 documentada).
"""
from . import ast as A
from .typesys import Scheme, I64_MIN, I64_MAX


def _sch(qvars, params, ret, effs=()):
    return Scheme(qvars, A.TFun(tuple(params), ret, frozenset(effs)))


_a, _b, _e = A.TVar("a"), A.TVar("b"), A.TVar("e")
_RES = lambda x, y: A.TAdt("Result", (x, y))

STD_MODULE, STD_VER = "std/core", 1

BUILTIN_TYPES = {
    "add": _sch((), (A.I64, A.I64), A.I64),
    "sub": _sch((), (A.I64, A.I64), A.I64),
    "mul": _sch((), (A.I64, A.I64), A.I64),
    "div": _sch((), (A.I64, A.I64), A.I64),
    "rem": _sch((), (A.I64, A.I64), A.I64),
    "neg": _sch((), (A.I64,), A.I64),
    "lt": _sch((), (A.I64, A.I64), A.BOOL),
    "lte": _sch((), (A.I64, A.I64), A.BOOL),
    "gt": _sch((), (A.I64, A.I64), A.BOOL),
    "gte": _sch((), (A.I64, A.I64), A.BOOL),
    "fadd": _sch((), (A.F64, A.F64), A.F64),
    "fsub": _sch((), (A.F64, A.F64), A.F64),
    "fmul": _sch((), (A.F64, A.F64), A.F64),
    "fdiv": _sch((), (A.F64, A.F64), A.F64),
    "not": _sch((), (A.BOOL,), A.BOOL),
    "b_and": _sch((), (A.BOOL, A.BOOL), A.BOOL),
    "b_or": _sch((), (A.BOOL, A.BOOL), A.BOOL),
    "eq": _sch(("a",), (_a, _a), A.BOOL),
    "neq": _sch(("a",), (_a, _a), A.BOOL),
    "len": _sch(("a",), (A.TList(_a),), A.I64),
    "concat": _sch(("a",), (A.TList(_a), A.TList(_a)), A.TList(_a)),
    "map": _sch(("a", "b"), (A.TList(_a), A.TFun((_a,), _b)), A.TList(_b)),
    "filter": _sch(("a",), (A.TList(_a), A.TFun((_a,), A.BOOL)), A.TList(_a)),
    "fold": _sch(("a", "b"), (A.TList(_a), _b, A.TFun((_b, _a), _b)), _b),
    "range": _sch((), (A.I64, A.I64), A.TList(A.I64)),
    "nth": _sch(("a",), (A.TList(_a), A.I64), _RES(_a, A.STR)),
    "tail": _sch(("a",), (A.TList(_a),), A.TList(_a)),
    "itos": _sch((), (A.I64,), A.STR),
    "cat": _sch((), (A.STR, A.STR), A.STR),
    "print": _sch((), (A.STR,), A.UNIT, ("io",)),
    "now": _sch((), (A.UNIT,), A.I64, ("time",)),
    "rand": _sch((), (A.I64,), A.I64, ("rand",)),
    "agent_eval": _sch((), (A.STR, A.TList(A.I64), A.I64), _RES(A.I64, A.STR), ("agent",)),
}

# ADT estándar: Result<a, e> = Err(e) | Ok(a)  (orden canónico por constructor)
STD_TYPES = (("Result", ("a", "e"), (("Err", (_e,)), ("Ok", (_a,)))),)


def _chk(v):
    if not (I64_MIN <= v <= I64_MAX):
        raise ValueError("int_overflow")
    return v


def _trunc_div(a, b):
    if b == 0:
        raise ValueError("div_by_zero")
    q = abs(a) // abs(b)
    return -q if (a < 0) != (b < 0) else q


# impl(ev, store, args) -> valor
IMPLS = {
    "add": lambda ev, st, xs: _chk(xs[0] + xs[1]),
    "sub": lambda ev, st, xs: _chk(xs[0] - xs[1]),
    "mul": lambda ev, st, xs: _chk(xs[0] * xs[1]),
    "div": lambda ev, st, xs: _chk(_trunc_div(xs[0], xs[1])),
    "rem": lambda ev, st, xs: _chk(xs[0] - _trunc_div(xs[0], xs[1]) * xs[1]),
    "neg": lambda ev, st, xs: _chk(-xs[0]),
    "lt": lambda ev, st, xs: xs[0] < xs[1],
    "lte": lambda ev, st, xs: xs[0] <= xs[1],
    "gt": lambda ev, st, xs: xs[0] > xs[1],
    "gte": lambda ev, st, xs: xs[0] >= xs[1],
    "fadd": lambda ev, st, xs: xs[0] + xs[1],
    "fsub": lambda ev, st, xs: xs[0] - xs[1],
    "fmul": lambda ev, st, xs: xs[0] * xs[1],
    "fdiv": lambda ev, st, xs: xs[0] / xs[1] if xs[1] != 0.0 else (float("inf") if xs[0] >= 0 else float("-inf")),  # IEEE (auditoría: alineado con Rust)
    "not": lambda ev, st, xs: not xs[0],
    "b_and": lambda ev, st, xs: xs[0] and xs[1],
    "b_or": lambda ev, st, xs: xs[0] or xs[1],
    "eq": lambda ev, st, xs: ev.values_eq(xs[0], xs[1]),
    "neq": lambda ev, st, xs: not ev.values_eq(xs[0], xs[1]),
    "len": lambda ev, st, xs: len(xs[0]),
    "concat": lambda ev, st, xs: list(xs[0]) + list(xs[1]),
    "map": lambda ev, st, xs: [ev.call_value(xs[1], [x]) for x in xs[0]],
    "filter": lambda ev, st, xs: [x for x in xs[0] if ev.call_value(xs[1], [x])],
    "fold": lambda ev, st, xs: _fold(ev, xs),
    "range": lambda ev, st, xs: _range(xs),
    "nth": lambda ev, st, xs: _nth(ev, xs),
    "tail": lambda ev, st, xs: list(xs[0][1:]),
    "itos": lambda ev, st, xs: str(xs[0]),
    "cat": lambda ev, st, xs: xs[0] + xs[1],
    "print": lambda ev, st, xs: ev.output.append(xs[0]),
    "now": lambda ev, st, xs: _now(),
    "rand": lambda ev, st, xs: _rand(xs[0]),
}

BUILTIN_EFFECTS = {n: BUILTIN_TYPES[n].type.effs for n in BUILTIN_TYPES}


def _fold(ev, xs):
    lst, acc, cb = xs
    for x in lst:
        acc = ev.call_value(cb, [acc, x])
    return acc


def _range(xs):
    s, e = xs
    if e - s > 10_000_000:
        raise ValueError("resource_limit")
    return list(range(s, e))


def _nth(ev, xs):
    lst, i = xs
    if i < 0 or i >= len(lst):
        from .interp import VAdt
        return VAdt("Err", ("out_of_range",))
    from .interp import VAdt
    return VAdt("Ok", (lst[i],))


def _now():
    import time
    return time.time_ns() // 1_000_000


def _rand(seed):
    return (seed * 6364136223846793005 + 1442695040888963407) & (2**63 - 1)
