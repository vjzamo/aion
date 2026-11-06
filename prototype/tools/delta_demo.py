"""Demo D — actualización incremental de ex/arith v1 → v2 vía delta.

Muestra: (1) solo la definición cambiada se retransmite (los hashes estables
se referencian); (2) el receptor verifica localmente (typecheck + meta tests)
antes de aceptar; (3) estadísticas de bytes.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from aioncore import delta, serial
from aioncore.parser import parse

EX = Path(__file__).parents[1] / "examples"


def main():
    v1 = parse((EX / "ex_arith.aion").read_text(encoding="utf-8"))
    v2 = parse((EX / "ex_arith_v2.aion").read_text(encoding="utf-8"))
    deltas, stats = delta.diff_modules(v1, v2)
    print("== delta ==")
    for d in deltas:
        print(f"  {d['op']:9s} {d['name']}: {d.get('from', '-')[:12]}… → {d.get('to', '-')[:12]}…")
    print("== stats ==")
    for k, v in stats.items():
        print(f"  {k}: {v}")
    ratio = stats["bytes_delta"] / stats["bytes_new_module"]
    print(f"  ratio delta/módulo: {ratio:.3f}")
    m3 = delta.apply_deltas(v1, deltas)
    assert m3.defs == v2.defs, "delta aplicado != defs de v2"
    h1 = {d.name: serial.def_hash(d) for d in v1.defs}
    h3 = {d.name: serial.def_hash(d) for d in m3.defs}
    assert h1["sumsq"] == h3["sumsq"], "sumsq debía conservar hash"
    print("OK: delta verificado por el receptor (estructura + hash estable de defs no cambiadas)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
