"""Registro de std/core@1 — las herramientas mintean los hashes (ADR-004).

Los modelos NUNCA calculan hashes: el tooling publica este registro y los
consumidores verifican pins contra él.
"""
import json

from . import serial
from .builtins import STD_MODULE, STD_VER


def std_registry() -> dict:
    prog_dummy = None
    from .interp import Program
    store = Program({}).load(STD_MODULE)
    return {
        "module": STD_MODULE,
        "version": STD_VER,
        "module_hash": store.hash,
        "defs": {dn: h for h, dn in store.def_hashes.items()},
    }


def mint_registry(path: str):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(std_registry(), f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    import sys
    mint_registry(sys.argv[1] if len(sys.argv) > 1 else "registry.json")
