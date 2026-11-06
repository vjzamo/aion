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
    print("== CASO A: cambio en la RAÍZ (square) ==")
    deltas, stats = delta.diff_modules(v1, v2)
    for d in deltas:
        kind = "edit" if "edits" in d else ("def" if "def" in d else "-")
        print(f"  {d['op']:9s} {d['name']}: {d.get('from', '-')[:12]}… → {d.get('to', '-')[:12]}…  [{kind}]")
    print(f"  bytes_delta={stats['bytes_delta']}  ratio={stats['bytes_delta']/stats['bytes_new_module']:.3f}")
    m3 = delta.apply_deltas(v1, deltas)
    assert m3.defs == v2.defs
    h1 = {d.name: serial.def_hash(d) for d in v1.defs}
    h3 = {d.name: serial.def_hash(d) for d in m3.defs}
    assert h1["sumsq"] == h3["sumsq"], "sumsq debía conservar hash"

    print("== CASO B: cambio PROFUNDO (semilla 0→1 en sumsq) ==")
    v2b_txt = (EX / "ex_arith.aion").read_text(encoding="utf-8").replace(
        "fold(range(1, add($1, 1)), 0,", "fold(range(1, add($1, 1)), 1,")
    v2b = parse(v2b_txt)
    deltas_b, stats_b = delta.diff_modules(v1, v2b)
    for d in deltas_b:
        kind = "edit" if "edits" in d else ("def" if "def" in d else "-")
        detail = d.get("edits", "")
        print(f"  {d['op']:9s} {d['name']}:  [{kind}]  edits={detail}")
    print(f"  bytes_delta={stats_b['bytes_delta']}  ratio={stats_b['bytes_delta']/stats_b['bytes_new_module']:.3f}")
    m4 = delta.apply_deltas(v1, deltas_b)
    assert m4.defs == v2b.defs
    print("OK: receptor verifica por hash en ambos casos; defs no cambiadas no se retransmiten")
    return 0


if __name__ == "__main__":
    sys.exit(main())
