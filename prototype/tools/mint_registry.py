"""Mintea el registro público de std/core@1 — las herramientas calculan los
hashes; los modelos NUNCA (ADR-004). Creado durante la auditoría: era un
artefacto declarado que no existía (hallazgo D-6b del comité).

Uso: python3 tools/mint_registry.py [salida.json]   (por defecto registry.json)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from aioncore.interp import Program
from aioncore.builtins import STD_MODULE, STD_VER


def std_registry() -> dict:
    store = Program({}).load(STD_MODULE)
    return {
        "module": STD_MODULE,
        "version": STD_VER,
        "module_hash": store.hash,
        "defs": {dn: h for h, dn in store.def_hashes.items()},
    }


def mint_registry(path: str):
    Path(path).write_text(
        json.dumps(std_registry(), indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).parent / "registry.json")
    mint_registry(out)
    reg = std_registry()
    print(f"registro minteado en {out}: std/core@{reg['version']}, "
          f"{len(reg['defs'])} defs, module_hash {reg['module_hash'][:16]}…")
