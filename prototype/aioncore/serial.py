"""Serialización AION/S ↔ AION/B (CBOR canónico) y hashing de contenido.

- def_hash = SHA-256 de cbor([type_b, term_b]) — excluye el nombre (ligadura
  por manifiesto, estilo Unison) y los metadatos de herramienta.
- module_hash = SHA-256 de cbor(module_to_b(m)) — pin de importación.
- Equivalencia T↔B verificada por conformance (E6).
"""
import hashlib

from . import ast as A
from . import cbor


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- tipos

def type_to_b(t: A.Type, _ren: dict | None = None):
    """ADR-013: los nombres de TVar se renombran canónicamente por primera
    aparición (a, b, c…) → el hash de un esquema no depende del nombre
    interno de la variable, solo de su estructura."""
    ren = {} if _ren is None else _ren
    if t is A.I64:
        return [0]
    if t is A.F64:
        return [1]
    if t is A.BOOL:
        return [2]
    if t is A.STR:
        return [3]
    if t is A.UNIT:
        return [4]
    if isinstance(t, A.TVar):
        if t.name not in ren:
            ren[t.name] = "abcdefghijklmnopqrstuvwxyz"[len(ren)]
        return [5, ren[t.name]]
    if isinstance(t, A.TList):
        return [6, type_to_b(t.elem, ren)]
    if isinstance(t, A.TTuple):
        return [7, [type_to_b(x, ren) for x in t.items]]
    if isinstance(t, A.TAdt):
        return [8, t.name, [type_to_b(x, ren) for x in t.args]]
    if isinstance(t, A.TFun):
        return [9, [type_to_b(x, ren) for x in t.params], type_to_b(t.ret, ren), sorted(t.effs)]
    raise ValueError(t)


def b_to_type(b):
    tag = b[0]
    if tag == 0:
        return A.I64
    if tag == 1:
        return A.F64
    if tag == 2:
        return A.BOOL
    if tag == 3:
        return A.STR
    if tag == 4:
        return A.UNIT
    if tag == 5:
        return A.TVar(b[1])
    if tag == 6:
        return A.TList(b_to_type(b[1]))
    if tag == 7:
        return A.TTuple(tuple(b_to_type(x) for x in b[1]))
    if tag == 8:
        return A.TAdt(b[1], tuple(b_to_type(x) for x in b[2]))
    if tag == 9:
        return A.TFun(tuple(b_to_type(x) for x in b[1]), b_to_type(b[2]), frozenset(b[3]))
    raise ValueError(b)


# ---------------------------------------------------------------- términos

def term_to_b(t: A.Term):
    if isinstance(t, A.EInt):
        return [0, t.v]
    if isinstance(t, A.EFloat):
        return [1, t.v]
    if isinstance(t, A.EStr):
        return [2, t.v]
    if isinstance(t, A.EBool):
        return [3, t.v]
    if isinstance(t, A.EUnit):
        return [4]
    if isinstance(t, A.EVar):
        return [5, t.name]
    if isinstance(t, A.ETuple):
        return [6, [term_to_b(x) for x in t.items]]
    if isinstance(t, A.EList):
        return [7, [term_to_b(x) for x in t.items]]
    if isinstance(t, A.ECall):
        return [8, term_to_b(t.fn), [term_to_b(a) for a in t.args]]
    if isinstance(t, A.ELambda):
        return [9, list(t.params), term_to_b(t.body)]
    if isinstance(t, A.ELet):
        return [10, t.name, term_to_b(t.init), term_to_b(t.body)]
    if isinstance(t, A.EIf):
        return [11, term_to_b(t.c), term_to_b(t.t), term_to_b(t.e)]
    if isinstance(t, A.EMatch):
        return [12, term_to_b(t.scrut), [[pat_to_b(p), term_to_b(e)] for p, e in t.cases]]
    if isinstance(t, A.EBin):
        return [13, t.op, term_to_b(t.l), term_to_b(t.r)]
    if isinstance(t, A.EUn):
        return [14, t.op, term_to_b(t.e)]
    if isinstance(t, A.EPos):
        return [15, t.n]
    if isinstance(t, A.EHash):
        return [16, t.h]
    raise ValueError(t)


def b_to_term(b):
    tag = b[0]
    if tag == 0:
        return A.EInt(b[1])
    if tag == 1:
        return A.EFloat(b[1])
    if tag == 2:
        return A.EStr(b[1])
    if tag == 3:
        return A.EBool(b[1])
    if tag == 4:
        return A.EUnit()
    if tag == 5:
        return A.EVar(b[1])
    if tag == 6:
        return A.ETuple(tuple(b_to_term(x) for x in b[1]))
    if tag == 7:
        return A.EList(tuple(b_to_term(x) for x in b[1]))
    if tag == 8:
        return A.ECall(b_to_term(b[1]), tuple(b_to_term(x) for x in b[2]))
    if tag == 9:
        return A.ELambda(tuple(b[1]), b_to_term(b[2]))
    if tag == 10:
        return A.ELet(b[1], b_to_term(b[2]), b_to_term(b[3]))
    if tag == 11:
        return A.EIf(b_to_term(b[1]), b_to_term(b[2]), b_to_term(b[3]))
    if tag == 12:
        return A.EMatch(b_to_term(b[1]), tuple((b_to_pat(p), b_to_term(e)) for p, e in b[2]))
    if tag == 13:
        return A.EBin(b[1], b_to_term(b[2]), b_to_term(b[3]))
    if tag == 14:
        return A.EUn(b[1], b_to_term(b[2]))
    if tag == 15:
        return A.EPos(b[1])
    if tag == 16:
        return A.EHash(b[1])
    raise ValueError(b)


# ---------------------------------------------------------------- patrones

def pat_to_b(p: A.Pat):
    if isinstance(p, A.PInt):
        return [0, p.v]
    if isinstance(p, A.PFloat):
        return [1, p.v]
    if isinstance(p, A.PStr):
        return [2, p.v]
    if isinstance(p, A.PBool):
        return [3, p.v]
    if isinstance(p, A.PWild):
        return [4]
    if isinstance(p, A.PVar):
        return [5, p.name]
    if isinstance(p, A.PConstr):
        return [6, p.name, [pat_to_b(x) for x in p.pats]]
    if isinstance(p, A.PTuple):
        return [7, [pat_to_b(x) for x in p.pats]]
    raise ValueError(p)


def b_to_pat(b):
    tag = b[0]
    if tag == 0:
        return A.PInt(b[1])
    if tag == 1:
        return A.PFloat(b[1])
    if tag == 2:
        return A.PStr(b[1])
    if tag == 3:
        return A.PBool(b[1])
    if tag == 4:
        return A.PWild()
    if tag == 5:
        return A.PVar(b[1])
    if tag == 6:
        return A.PConstr(b[1], tuple(b_to_pat(x) for x in b[2]))
    if tag == 7:
        return A.PTuple(tuple(b_to_pat(x) for x in b[1]))
    raise ValueError(b)


# ---------------------------------------------------------------- defs y módulos

def def_hash(d: A.Def) -> str:
    """Hash de contenido de una definición (excluye nombre y meta).
    Renombrado canónico de TVars por esquema (ADR-013)."""
    return _sha(cbor.encode([type_to_b(d.ttype, {}), term_to_b(d.body)]))


def host_def_hash(ttype: A.TFun) -> str:
    """Hash de una definición implementada en el host (sin cuerpo B)."""
    return _sha(cbor.encode([type_to_b(ttype), "host"]))


def def_to_b(d: A.Def):
    return {"name": d.name, "hash": def_hash(d),
            "type": type_to_b(d.ttype), "term": term_to_b(d.body)}


def b_to_def(b) -> A.Def:
    return A.Def(b["name"], b_to_type(b["type"]), b_to_term(b["term"]))


def module_to_b(m: A.Module):
    """Codificación B canónica: sorts por nombre en defs/types/imports/variants
    (la igualdad de hash no depende del orden del fuente)."""
    imports = sorted(m.imports, key=lambda i: (i.mod, i.ver or 0))
    types = sorted(m.types, key=lambda t: t.name)
    defs = sorted(m.defs, key=lambda d: d.name)
    return {
        "v": 1,
        "lang": m.lang,
        "mod": m.name,
        "ver": m.ver,
        "imports": [[i.mod, i.ver, list(i.names), i.hash] for i in imports],
        "caps": sorted(m.caps),
        "meta": list(m.meta),
        "types": [[td.name, list(td.tparams),
                   sorted([[c, [type_to_b(a) for a in args]] for c, args in td.variants])] for td in types],
        "defs": [[d.name, def_hash(d), type_to_b(d.ttype), term_to_b(d.body)] for d in defs],
    }


def b_to_module(b) -> A.Module:
    return A.Module(
        b["lang"], b["mod"], b["ver"],
        tuple(A.Import(i[0], i[1], tuple(i[2]), i[3]) for i in b["imports"]),
        frozenset(b["caps"]),
        tuple(b["meta"]),
        tuple(A.TypeDecl(t[0], tuple(t[1]), tuple((v[0], tuple(b_to_type(a) for a in v[1])) for v in t[2]))
              for t in b["types"]),
        tuple(A.Def(d[0], b_to_type(d[2]), b_to_term(d[3])) for d in b["defs"]),
    )


def module_hash(m: A.Module) -> str:
    return _sha(cbor.encode(module_to_b(m)))


def roundtrip_check(m: A.Module) -> bool:
    """E6 puntual: S → B → S' con S == S'."""
    return b_to_module(cbor.decode(cbor.encode(module_to_b(m)))) == m
