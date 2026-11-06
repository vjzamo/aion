"""AION/D v0.1 — protocolo de deltas semánticos.

Un delta es un valor CBOR-serializable con ops add/replace/deprecate sobre
definiciones referenciadas por hash. El receptor verifica (typecheck local)
antes de aceptar. Propiedad objetivo: coste ~ O(cambio), no O(programa).
"""
from . import ast as A
from . import cbor
from . import serial


def diff_modules(old: A.Module, new: A.Module) -> tuple[list, dict]:
    oh = {d.name: serial.def_hash(d) for d in old.defs}
    nh = {d.name: serial.def_hash(d) for d in new.defs}
    new_by = {d.name: d for d in new.defs}
    deltas = []
    n_add = n_rep = n_dep = n_same = 0
    for name in sorted(set(oh) | set(nh)):
        if name not in oh:
            deltas.append({"op": "add", "name": name, "to": nh[name],
                           "def": serial.def_to_b(new_by[name])})
            n_add += 1
        elif name not in nh:
            deltas.append({"op": "deprecate", "name": name, "from": oh[name]})
            n_dep += 1
        elif oh[name] != nh[name]:
            deltas.append({"op": "replace", "name": name, "from": oh[name], "to": nh[name],
                           "def": serial.def_to_b(new_by[name])})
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
        "defs_deprecated": n_dep,
    }
    return deltas, stats


def apply_deltas(old: A.Module, deltas: list) -> A.Module:
    """Aplica deltas al AST antiguo (sin verificar; el llamador re-comprueba)."""
    defs = {d.name: d for d in old.defs}
    for d in deltas:
        op = d["op"]
        if op in ("add", "replace"):
            defs[d["name"]] = serial.b_to_def(d["def"])
        elif op == "deprecate":
            defs.pop(d["name"], None)
        else:
            raise ValueError(f"op desconocida: {op}")
    return A.Module(old.lang, old.name, old.ver, old.imports, old.caps, old.meta,
                    old.types, tuple(defs[n] for n in sorted(defs)))
