"""Onboarding: módulo AION completo → unidades por def (ADR-014).

Una "unidad" es el fragmento que el modelo aporta/reemplaza en el store ZERO.
Para cargar un proyecto base, se divide en unidades por definición (cada una
con los @use del módulo, deduplicados por el hoisting del cumulativo), de
forma que cada def queda direccionada por hash y reemplazable quirúrgicamente.

Alcance documentado: los @meta de módulo (tests inline) no viajan en las
unidades — la graduación de contrato usa los tests del harness, no los meta.
Las declarations `typ` SÍ viajan en cada unidad (el hoisting del cumulativo
las deduplica): sin ellas un def que use un alias/ADT fallaba con
unknown_type — defecto reproducible con el ejemplo congelado ex_adts.aion.
"""
from aioncore import ast as A
from aioncore.parser import parse


def module_to_units(src: str) -> list:
    """Divide un módulo fuente en unidades por def. Determinista: el orden
    de defs es el del módulo (el núcleo las mantiene ordenadas por nombre)."""
    m = parse(src)
    uses = []
    for im in m.imports:
        s = f"@use {im.mod}"
        if im.ver is not None:
            s += f"@{im.ver}"
        s += " (" + ", ".join(im.names) + ")"
        uses.append(s)
    # @cap del módulo viaja en cada unidad (el hoisting del cumulativo las
    # une como unión — determinista; un def con efecto io exige @cap {io})
    if m.caps:
        uses.append("@cap {" + ", ".join(sorted(m.caps)) + "}")
    # typ del módulo viaja en cada unidad (hoisting deduplica por línea)
    typs = []
    if m.types:
        tmod = A.module(A.Module(lang=1, name="u", ver=None, imports=(),
                                 caps=frozenset(), meta=(), types=m.types,
                                 defs=()))
        typs = [l for l in tmod.split("\n") if l.startswith("typ ")]
    units = []
    for d in m.defs:
        one = A.module(A.Module(lang=1, name="u", ver=None, imports=(),
                                caps=frozenset(), meta=(), types=(), defs=(d,)))
        body = [l for l in one.split("\n")
                if not l.startswith("#aion") and not l.startswith("@mod")]
        text = "\n".join(uses + typs) + "\n" + "\n".join(body).strip("\n") + "\n"
        units.append(text)
    return units
