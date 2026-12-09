"""Expansión determinista local (ADR-014, principio 4): dado un spec de
hashes, construye el módulo ejecutable SIN llamadas de API — coste cero.

Determinismo: el mismo conjunto de hashes produce el mismo módulo (las defs
se ordenan por nombre en el impresor canónico del núcleo) y por tanto el
mismo module_hash. Verificación completa: parse + typecheck + ejecución.
"""
from aioncore import ast as A
from aioncore.parser import parse
from aioncore.serial import module_hash
from aioncore.interp import Program, Evaluator
from aioncore.typesys import CheckError

from .store import HashStore, OpError, CUM_NAME


def expand_module(store: HashStore, hashes: list, mod_name: str = "zero/exp"):
    """Construye y verifica un módulo a partir de defs seleccionadas por hash.
    Devuelve (Module, module_hash). Lanza OpError si un hash no existe o hay
    colisión de nombres."""
    defs = []
    seen = set()
    for ref in hashes:
        d = store.resolve(ref)
        if d is None:
            raise OpError("unknown_hash", f"hash {ref} no existe en el store",
                          "usa list/query para ver los hashes vigentes")
        if d.name in seen:
            raise OpError("expand_collision",
                          f"nombre duplicado en el spec: {d.name}",
                          "selecciona un hash por definición")
        seen.add(d.name)
        defs.append(d)
    if not defs:
        raise OpError("empty_spec", "el spec de expansión está vacío",
                      "selecciona al menos una def")
    defs = sorted(defs, key=lambda d: d.name)  # orden canónico → determinismo
    # imports del cumulativo (superconjunto necesario de las defs seleccionadas)
    imports = ()
    if store._cum_mod:
        imports = store._cum_mod[0].imports
    m = A.Module(lang=1, name=mod_name, ver=None, imports=imports,
                caps=frozenset(), meta=(), types=(), defs=tuple(defs))
    src = A.module(m)
    try:
        m2 = parse(src)  # round-trip: el impresor canónico debe re-parsear exacto
        prog = Program({mod_name: src})
        prog.load(mod_name)  # typecheck completo de la expansión
    except CheckError as e:
        code = getattr(e, "code", "error")
        raise OpError("expand:" + str(code), str(e),
                      "las defs seleccionadas no compilan juntas; ajusta el spec") from None
    except Exception as e:  # noqa: BLE001
        raise OpError("expand:error", f"{type(e).__name__}: {e}",
                      "ajusta el spec de expansión") from None
    return m2, module_hash(m2)


def expand_and_run(store: HashStore, hashes: list, entry: str, args: list):
    """Expansión + ejecución local (coste de API cero). Devuelve (valor, hash_módulo)."""
    m, mh = expand_module(store, hashes)
    try:
        prog = Program({m.name: A.module(m)})
        pstore = prog.load(m.name)
        ev = Evaluator(prog, pstore)
        return ev.run_def(pstore, entry, list(args)), mh
    except CheckError as e:
        raise OpError("run:" + str(getattr(e, "code", "error")), str(e),
                      "revisa el entry point y los args") from None
    except Exception as e:  # noqa: BLE001
        raise OpError("run:error", f"{type(e).__name__}: {e}",
                      "revisa el entry point y los args") from None
