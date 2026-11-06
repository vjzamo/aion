"""AION/S — núcleo semántico v0.1 (AST, tipos y impresor canónico T).

Normalización: al parsear, defs/imports/caps/types se ordenan por nombre,
por lo que la igualdad estructural de S implica igualdad semántica.
"""
from dataclasses import dataclass, field

# ---------------------------------------------------------------- tipos


@dataclass(frozen=True)
class Type:
    pass


@dataclass(frozen=True)
class TInt(Type):
    pass


@dataclass(frozen=True)
class TFloat(Type):
    pass


@dataclass(frozen=True)
class TBool(Type):
    pass


@dataclass(frozen=True)
class TStr(Type):
    pass


@dataclass(frozen=True)
class TUnit(Type):
    pass


@dataclass(frozen=True)
class TVar(Type):
    name: str


@dataclass(frozen=True)
class TList(Type):
    elem: Type


@dataclass(frozen=True)
class TTuple(Type):
    items: tuple


@dataclass(frozen=True)
class TAdt(Type):
    name: str
    args: tuple


@dataclass(frozen=True)
class TFun(Type):
    params: tuple
    ret: Type
    effs: frozenset = field(default=frozenset())


I64, F64, BOOL, STR, UNIT = TInt(), TFloat(), TBool(), TStr(), TUnit()

# ---------------------------------------------------------------- términos


@dataclass(frozen=True)
class Term:
    pass


@dataclass(frozen=True)
class EInt(Term):
    v: int


@dataclass(frozen=True)
class EFloat(Term):
    v: float


@dataclass(frozen=True)
class EStr(Term):
    v: str


@dataclass(frozen=True)
class EBool(Term):
    v: bool


@dataclass(frozen=True)
class EUnit(Term):
    pass


@dataclass(frozen=True)
class EVar(Term):
    name: str  # incluye dedup refs "%1"


@dataclass(frozen=True)
class ETuple(Term):
    items: tuple


@dataclass(frozen=True)
class EList(Term):
    items: tuple


@dataclass(frozen=True)
class ECall(Term):
    fn: Term
    args: tuple


@dataclass(frozen=True)
class ELambda(Term):
    params: tuple
    body: Term


@dataclass(frozen=True)
class ELet(Term):
    name: str
    init: Term
    body: Term


@dataclass(frozen=True)
class EIf(Term):
    c: Term
    t: Term
    e: Term


@dataclass(frozen=True)
class EMatch(Term):
    scrut: Term
    cases: tuple  # ((pat, expr), ...)


@dataclass(frozen=True)
class EBin(Term):
    op: str
    l: Term
    r: Term


@dataclass(frozen=True)
class EUn(Term):
    op: str
    e: Term


@dataclass(frozen=True)
class EPos(Term):
    n: int  # $n


@dataclass(frozen=True)
class EHash(Term):
    h: str  # #h8, resuelto por tooling contra la tabla de imports


# ---------------------------------------------------------------- patrones


@dataclass(frozen=True)
class Pat:
    pass


@dataclass(frozen=True)
class PInt(Pat):
    v: int


@dataclass(frozen=True)
class PFloat(Pat):
    v: float


@dataclass(frozen=True)
class PStr(Pat):
    v: str


@dataclass(frozen=True)
class PBool(Pat):
    v: bool


@dataclass(frozen=True)
class PWild(Pat):
    pass


@dataclass(frozen=True)
class PVar(Pat):
    name: str


@dataclass(frozen=True)
class PConstr(Pat):
    name: str
    pats: tuple


@dataclass(frozen=True)
class PTuple(Pat):
    pats: tuple


# ---------------------------------------------------------------- módulo


@dataclass(frozen=True)
class Import:
    mod: str
    ver: int | None
    names: tuple
    hash: str | None = None


@dataclass(frozen=True)
class TypeDecl:
    name: str
    tparams: tuple
    variants: tuple  # ((ctor, (argtypes...)), ...) — orden canónico: por ctor


@dataclass(frozen=True)
class Def:
    name: str
    ttype: TFun | None  # None = sin anotación (v0.3, ADR-012): se infiere y verifica por hash
    body: Term


@dataclass(frozen=True)
class Module:
    lang: int
    name: str
    ver: int | None
    imports: tuple
    caps: frozenset
    meta: tuple  # literales (dicts) @meta
    types: tuple  # TypeDecl ordenados por nombre
    defs: tuple  # Def ordenados por nombre


# ---------------------------------------------------------------- impresor canónico T

PREC = {"||": 1, "&&": 2, "==": 3, "!=": 3, "<": 4, ">": 4, "<=": 4, ">=": 4, "+": 5, "-": 5, "*": 6, "/": 6}
_NONATOMIC = (ELet, EIf, EMatch, ELambda)


def _esc(s: str) -> str:
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
    return '"' + out + '"'


def _atom(t: Term) -> str:
    if isinstance(t, _NONATOMIC):
        return "(" + expr(t) + ")"
    return expr(t)


def expr(t: Term) -> str:
    if isinstance(t, EInt):
        return str(t.v)
    if isinstance(t, EFloat):
        return repr(t.v)
    if isinstance(t, EStr):
        return _esc(t.v)
    if isinstance(t, EBool):
        return "true" if t.v else "false"
    if isinstance(t, EUnit):
        return "()"
    if isinstance(t, EVar):
        return t.name
    if isinstance(t, ETuple):
        return "(" + ", ".join(expr(x) for x in t.items) + ")"
    if isinstance(t, EList):
        return "[" + ", ".join(expr(x) for x in t.items) + "]"
    if isinstance(t, ECall):
        return f"{_atom(t.fn)}({', '.join(expr(a) for a in t.args)})"
    if isinstance(t, ELambda):
        return "(" + ", ".join(t.params) + ") -> " + expr(t.body)
    if isinstance(t, ELet):
        return f"let {t.name} = {_atom(t.init)} in {expr(t.body)}"
    if isinstance(t, EIf):
        return f"if {expr(t.c)} {{{expr(t.t)}}} else {{{expr(t.e)}}}"
    if isinstance(t, EMatch):
        cases = ", ".join(f"case {pat(p)} -> {expr(e)}" for p, e in t.cases)
        return f"match {expr(t.scrut)} {{{cases}}}"
    if isinstance(t, EBin):
        p = PREC[t.op]
        return f"{_bin(t.l, p)} {t.op} {_bin(t.r, p + 1)}"
    if isinstance(t, EUn):
        # el operando unario requiere atomicidad: paréntesis si no lo es
        op = t.e
        if isinstance(op, (EBin, EUn, ELet, EIf, EMatch, ELambda)):
            return "-(" + expr(op) + ")"
        return "-" + expr(op)
    if isinstance(t, EPos):
        return f"${t.n}"
    if isinstance(t, EHash):
        return f"#{t.h}"
    raise ValueError(t)


def _bin(t: Term, minp: int) -> str:
    s = _atom(t)
    if isinstance(t, EBin) and PREC[t.op] < minp:
        return "(" + s + ")"
    return s


def pat(p: Pat) -> str:
    if isinstance(p, (PInt, PFloat)):
        return repr(p.v) if isinstance(p.v, float) else str(p.v)
    if isinstance(p, PStr):
        return _esc(p.v)
    if isinstance(p, PBool):
        return "true" if p.v else "false"
    if isinstance(p, PWild):
        return "_"
    if isinstance(p, PVar):
        return p.name
    if isinstance(p, PConstr):
        # paréntesis siempre: distingue patrón constructor de ligadura de variable
        return p.name + "(" + ", ".join(pat(x) for x in p.pats) + ")"
    if isinstance(p, PTuple):
        return "(" + ", ".join(pat(x) for x in p.pats) + ")"
    raise ValueError(p)


def type_(t: Type, paren: bool = False) -> str:
    if t is I64:
        return "i64"
    if t is F64:
        return "f64"
    if t is BOOL:
        return "bool"
    if t is STR:
        return "str"
    if t is UNIT:
        return "unit"
    if isinstance(t, TVar):
        return t.name
    if isinstance(t, TList):
        return "[" + type_(t.elem) + "]"
    if isinstance(t, TTuple):
        return "(" + ", ".join(type_(x) for x in t.items) + ")"
    if isinstance(t, TAdt):
        return t.name + ("<" + ", ".join(type_(a) for a in t.args) + ">" if t.args else "")
    if isinstance(t, TFun):
        # ADR-011: el conjunto vacío de efectos se omite (defecto = puro)
        effs = "" if not t.effs else " &{" + ", ".join(sorted(t.effs)) + "}"
        s = "(" + ", ".join(type_(p, True) for p in t.params) + ") -> " + type_(t.ret, True) + effs
        return "(" + s + ")" if paren else s
    raise ValueError(t)


def fn_decl(d: Def, schema: bool = True) -> str:
    if d.ttype is None:
        return f"fn {d.name} = {expr(d.body)}"
    # ADR-012: en el perfil sin esquema solo las RECURSIVAS mantienen anotación
    return f"fn {d.name}" + (f" : {type_(d.ttype)}" if schema else "") + f" = {expr(d.body)}"


def is_recursive(d: Def, m: Module) -> bool:
    """¿d alcanza a sí misma (directa o mutuamente) a través de las llamadas?"""
    names = {x.name for x in m.defs}
    seen, work = set(), [c for c in _calls(d.body) if c in names]
    while work:
        n = work.pop()
        if n == d.name:
            return True
        if n in seen:
            continue
        seen.add(n)
        dd = next((x for x in m.defs if x.name == n), None)
        if dd is not None:
            work.extend(c for c in _calls(dd.body) if c in names)
    return False


def _calls(t: Term):
    if isinstance(t, ECall) and isinstance(t.fn, EVar):
        yield t.fn.name
    if isinstance(t, ECall):
        for x in t.args:
            yield from _calls(x)
        return
    for c in (t.items if isinstance(t, (ETuple, EList)) else
              (t.body,) if isinstance(t, ELambda) else
              (t.init, t.body) if isinstance(t, ELet) else
              (t.c, t.t, t.e) if isinstance(t, EIf) else
              (t.scrut, *[e for _, e in t.cases]) if isinstance(t, EMatch) else
              (t.l, t.r) if isinstance(t, EBin) else
              (t.e,) if isinstance(t, EUn) else ()):
        yield from _calls(c)


def module(m: Module, schema: bool = True) -> str:
    parts = [f"#aion {m.lang}", f"@mod {m.name}"]
    if m.ver is not None:
        parts[-1] += f"@{m.ver}"
    for im in m.imports:
        s = f"@use {im.mod}"
        if im.ver is not None:
            s += f"@{im.ver}"
        if im.hash:
            s += f" #{im.hash}"
        s += " (" + ", ".join(im.names) + ")"
        parts.append(s)
    # ADR-011: @cap vacío se omite (defecto = sin capacidades)
    if m.caps:
        parts.append("@cap {" + ", ".join(sorted(m.caps)) + "}")
    for meta in m.meta:
        parts.append("@meta " + _meta_lit(meta))
    for td in m.types:
        tps = "<" + ", ".join(td.tparams) + ">" if td.tparams else ""
        vs = " | ".join(c + ("(" + ", ".join(type_(a) for a in args) + ")" if args else "") for c, args in td.variants)
        parts.append(f"typ {td.name}{tps} = {vs}")
    for d in m.defs:
        needs_schema = schema or d.ttype is None or is_recursive(d, m)
        parts.append(fn_decl(d, schema=needs_schema))
    return "\n".join(parts) + "\n"


def _meta_lit(v) -> str:
    """Literal JSON-ish canónico para @meta (subconjunto del modelo de datos B)."""
    import json

    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def transcode(text: str, profile: str) -> str:
    """ADR-006 — perfiles de presentación v0: re-serialización a nivel de TOKEN
    que parsea a la MISMA S. 'c' = canónico (identidad); 'kw' = operadores
    verbales (and/or), preservando separadores; 'r' = formato espaciado para
    lectura. El dial fino de redundancia (perfiles por modelo) queda para FASE 6."""
    from .lexer import tokenize

    if profile == "c":
        return text
    if profile == "r":
        return " ".join(t.raw for t in tokenize(text)[:-1]) + "\n"
    out, prev_end = [], 0
    for t in tokenize(text)[:-1]:
        out.append(text[prev_end:t.pos])  # separadores originales
        if t.kind == "OP" and t.val in ("&&", "||"):
            out.append("and" if t.val == "&&" else "or")
        else:
            out.append(t.raw)
        prev_end = t.pos + len(t.raw)
    out.append(text[prev_end:])
    return "".join(out)
