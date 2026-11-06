"""AION/D v0.2 — deltas semánticos con dos granularidades y firmas.

- diff a nivel de DEFINICIÓN: add/replace/deprecate por hash.
- diff a nivel de SUBÁRBOL: edits [(path, término)] reconstruidos por el
  receptor y VERIFICADOS contra el hash de la definición resultante (si el
  hash no cuadra, el delta se rechaza — seguridad por contenido, no por fe).
- Conmutabilidad: una op por nombre ⇒ cualquier orden produce el mismo módulo
  (propiedad testeada; enunciado formal P3 en docs/AION_FORMAL_SEMANTICS.md).
- Firmas ed25519 (cryptography, dependencia opcional) sobre CBOR del payload.
"""
import base64
import hashlib

from . import ast as A
from . import cbor
from . import serial


# ---------------------------------------------------------------- diff de definiciones

def diff_modules(old: A.Module, new: A.Module) -> tuple[list, dict]:
    oh = {d.name: serial.def_hash(d) for d in old.defs}
    nh = {d.name: serial.def_hash(d) for d in new.defs}
    old_by = {d.name: d for d in old.defs}
    new_by = {d.name: d for d in new.defs}
    deltas = []
    n_add = n_rep = n_dep = n_same = n_edits = 0
    bytes_full = bytes_edits = 0
    for name in sorted(set(oh) | set(nh)):
        if name not in oh:
            deltas.append({"op": "add", "name": name, "to": nh[name],
                           "def": serial.def_to_b(new_by[name])})
            n_add += 1
            bytes_full += len(cbor.encode(serial.def_to_b(new_by[name])))
        elif name not in nh:
            deltas.append({"op": "deprecate", "name": name, "from": oh[name]})
            n_dep += 1
        elif oh[name] != nh[name]:
            d_new = new_by[name]
            full = serial.def_to_b(d_new)
            entry = {"op": "replace", "name": name, "from": oh[name], "to": nh[name]}
            use_edits = False
            if old_by[name].ttype == d_new.ttype:
                edits = diff_terms(old_by[name].body, d_new.body)
                edits_b = [[[list(x) if isinstance(x, tuple) else x for x in p]] + _enc_edit_val(v)
                           for p, v in edits]
                if edits_b and len(cbor.encode(edits_b)) < len(cbor.encode(full["term"])):
                    entry["edits"] = edits_b
                    use_edits = True
                    n_edits += 1
                    bytes_edits += len(cbor.encode(edits_b))
            if not use_edits:
                entry["def"] = full
                bytes_full += len(cbor.encode(full))
            deltas.append(entry)
            n_rep += 1
        else:
            n_same += 1
    stats = {
        "bytes_old_module": len(cbor.encode(serial.module_to_b(old))),
        "bytes_new_module": len(cbor.encode(serial.module_to_b(new))),
        "bytes_delta": len(cbor.encode(deltas)),
        "defs_unchanged": n_same,
        "defs_added": n_add,
        "defs_replaced": n_rep,
        "defs_replaced_with_edits": n_edits,
        "defs_deprecated": n_dep,
        "bytes_full_defs": bytes_full,
        "bytes_edits": bytes_edits,
    }
    return deltas, stats


def apply_deltas(old: A.Module, deltas: list) -> A.Module:
    """Aplica deltas al AST antiguo. Verifica por hash cada reconstrucción."""
    defs = {d.name: d for d in old.defs}
    for d in deltas:
        op = d["op"]
        if op == "add":
            defs[d["name"]] = serial.b_to_def(d["def"])
        elif op == "replace":
            if d["name"] in defs and serial.def_hash(defs[d["name"]]) != d["from"]:
                raise ValueError(f"delta_mismatch: {d['name']} no está en {d['from'][:12]}…")
            if "edits" in d:
                old_def = defs.get(d["name"])
                if old_def is None:
                    raise ValueError("delta_edits_sin_base")
                edits = [(tuple(p), _dec_edit_val(e)) for p, *e in d["edits"]]
                body = apply_edits(old_def.body, edits)
                new_def = A.Def(d["name"], old_def.ttype, body)
                if serial.def_hash(new_def) != d["to"]:
                    raise ValueError(f"delta_hash_mismatch en {d['name']} (edits no reconstruyen el hash)")
                defs[d["name"]] = new_def
            else:
                defs[d["name"]] = serial.b_to_def(d["def"])
        elif op == "deprecate":
            defs.pop(d["name"], None)
        else:
            raise ValueError(f"op desconocida: {op}")
    return A.Module(old.lang, old.name, old.ver, old.imports, old.caps, old.meta,
                    old.types, tuple(defs[n] for n in sorted(defs)))


# ---------------------------------------------------------------- diff de subárboles

def _enc_edit_val(v):
    """Serializa el valor de un edit: término, patrón o escalar CBOR-nativo."""
    if isinstance(v, A.Term):
        return ["t", serial.term_to_b(v)]
    if isinstance(v, A.Pat):
        return ["p", serial.pat_to_b(v)]
    if isinstance(v, tuple):
        return ["s", list(v)]
    return ["s", v]


def _dec_edit_val(e):
    kind = e[0]
    if kind == "t":
        return serial.b_to_term(e[1])
    if kind == "p":
        return serial.b_to_pat(e[1])
    if kind == "s":
        v = e[1]
        return tuple(v) if isinstance(v, list) and all(isinstance(x, str) for x in v) else v
    raise ValueError(f"edit desconocido: {kind}")


def term_hash(t: A.Term) -> str:
    return hashlib.sha256(cbor.encode(serial.term_to_b(t))).hexdigest()


def _kids(t: A.Term) -> list:
    """[(clave, valor)…] — clave: int (hijo término) o tupla (attr, tipo) para
    escalares. La etiqueta de tipo en la clave evita que un escalar cruce de
    tipo de nodo (p. ej. EInt.v → EStr.v): claves distintas ⇒ reemplazo de nodo.
    Los valores escalares son CBOR-nativos; los patrones de match son
    conservadores (cambio de casos ⇒ reemplazo del nodo, ver diff_terms)."""
    if isinstance(t, A.ECall):
        return [(0, t.fn)] + [(i + 1, a) for i, a in enumerate(t.args)]
    if isinstance(t, (A.ETuple, A.EList)):
        return list(enumerate(t.items))
    if isinstance(t, A.ELambda):
        return [(("params", "ELambda"), t.params), (0, t.body)]
    if isinstance(t, A.ELet):
        return [(("name", "ELet"), t.name), (0, t.init), (1, t.body)]
    if isinstance(t, A.EIf):
        return [(0, t.c), (1, t.t), (2, t.e)]
    if isinstance(t, A.EMatch):
        return [(0, t.scrut)]
    if isinstance(t, A.EBin):
        return [(("op", "EBin"), t.op), (0, t.l), (1, t.r)]
    if isinstance(t, A.EUn):
        return [(("op", "EUn"), t.op), (0, t.e)]
    if isinstance(t, A.EVar):
        return [(("name", "EVar"), t.name)]
    if isinstance(t, A.EInt):
        return [(("v", "EInt"), t.v)]
    if isinstance(t, A.EFloat):
        return [(("v", "EFloat"), t.v)]
    if isinstance(t, A.EStr):
        return [(("v", "EStr"), t.v)]
    if isinstance(t, A.EBool):
        return [(("v", "EBool"), t.v)]
    if isinstance(t, A.EPos):
        return [(("n", "EPos"), t.n)]
    if isinstance(t, A.EHash):
        return [(("h", "EHash"), t.h)]
    return []


def diff_terms(o: A.Term, n: A.Term) -> list:
    """Edit script greedy top-down: [(path, valor)…] con paths mixtos
    (índices de hijos y nombres de atributo). Disjuntos por construcción.
    Conservador: cambiar los patrones de un match reemplaza el nodo entero."""
    edits = []

    def go(a, b, path):
        if a == b:
            return
        if type(a) is not type(b):
            edits.append((path, b))
            return
        if isinstance(a, A.EMatch) and a.cases != b.cases:
            edits.append((path, b))
            return
        ka, kb = _kids(a), _kids(b)
        if [k for k, _ in ka] == [k for k, _ in kb]:
            for (k, va), (_, vb) in zip(ka, kb):
                if va == vb:
                    continue
                if isinstance(va, A.Term):
                    go(va, vb, path + (k,))
                else:
                    edits.append((path + (k,), vb))
        else:
            edits.append((path, b))

    go(o, n, ())
    return edits


def _replace(t: A.Term, path: tuple, new):
    if not path:
        return new
    k, rest = path[0], path[1:]
    if isinstance(k, (tuple, list)):  # escalar (attr, tipo) — el tipo coincide por clave
        if isinstance(t, A.EBin):
            return A.EBin(new, t.l, t.r) if k[0] == "op" else t
        if isinstance(t, A.EUn):
            return A.EUn(new, t.e) if k[0] == "op" else t
        if isinstance(t, A.EVar):
            return A.EVar(new)
        if isinstance(t, A.EInt):
            return A.EInt(new)
        if isinstance(t, A.EFloat):
            return A.EFloat(new)
        if isinstance(t, A.EStr):
            return A.EStr(new)
        if isinstance(t, A.EBool):
            return A.EBool(new)
        if isinstance(t, A.EPos):
            return A.EPos(new)
        if isinstance(t, A.EHash):
            return A.EHash(new)
        if isinstance(t, A.ELambda):
            return A.ELambda(tuple(new), t.body)
        if isinstance(t, A.ELet):
            return A.ELet(new, t.init, t.body)
        raise ValueError(f"clave escalar inesperada {k!r} en {type(t).__name__}")
    if isinstance(t, A.ECall):
        if k == 0:
            return A.ECall(_replace(t.fn, rest, new), t.args)
        args = list(t.args)
        args[k - 1] = _replace(args[k - 1], rest, new)
        return A.ECall(t.fn, tuple(args))
    if isinstance(t, A.ETuple):
        items = list(t.items)
        items[k] = _replace(items[k], rest, new)
        return A.ETuple(tuple(items))
    if isinstance(t, A.EList):
        items = list(t.items)
        items[k] = _replace(items[k], rest, new)
        return A.EList(tuple(items))
    if isinstance(t, A.ELambda):
        return A.ELambda(t.params, _replace(t.body, rest, new))
    if isinstance(t, A.ELet):
        return (A.ELet(t.name, _replace(t.init, rest, new), t.body) if k == 0
                else A.ELet(t.name, t.init, _replace(t.body, rest, new)))
    if isinstance(t, A.EIf):
        return (A.EIf(_replace(t.c, rest, new), t.t, t.e) if k == 0 else
                A.EIf(t.c, _replace(t.t, rest, new), t.e) if k == 1 else
                A.EIf(t.c, t.t, _replace(t.e, rest, new)))
    if isinstance(t, A.EMatch):
        if k == 0:
            return A.EMatch(_replace(t.scrut, rest, new), t.cases)
        cases = list(t.cases)
        p, e = cases[k - 1]
        cases[k - 1] = (p, _replace(e, rest, new))
        return A.EMatch(t.scrut, tuple(cases))
    if isinstance(t, A.EBin):
        return (A.EBin(t.op, _replace(t.l, rest, new), t.r) if k == 0
                else A.EBin(t.op, t.l, _replace(t.r, rest, new)))
    if isinstance(t, A.EUn):
        return A.EUn(t.op, _replace(t.e, rest, new))
    raise ValueError(f"nodo sin hijos en path {path}: {type(t).__name__}")


def apply_edits(t: A.Term, edits: list) -> A.Term:
    for path, new in edits:
        t = _replace(t, path, new)
    return t


def term_paths(t: A.Term, path=()) -> list:
    out = [path]
    for k, v in _kids(t):
        if isinstance(v, A.Term):
            out.extend(term_paths(v, path + (k,)))
    return out


# ---------------------------------------------------------------- firmas (opcional)

def sign(payload: dict, private_pem: bytes) -> dict:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    key = serialization.load_pem_private_key(private_pem, password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("se requiere clave ed25519")
    sig = key.sign(cbor.encode(payload))
    return {"alg": "ed25519", "payload": payload, "sig": base64.b64encode(sig).decode("ascii")}


def verify(signed: dict, public_pem: bytes) -> bool:
    """Verificación ed25519 del payload canónico CBOR."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    try:
        key = serialization.load_pem_public_key(public_pem)
        if not isinstance(key, Ed25519PublicKey):
            return False
        key.verify(base64.b64decode(signed["sig"]), cbor.encode(signed["payload"]))
        return True
    except Exception:
        return False
