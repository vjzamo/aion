"""Genera el corpus de verificación diferencial Python↔Rust:
- los 29 ficheros .aion reales
- 2.000 módulos aleatorios (generador de fuzz_e6) volcados como T canónica
Además produce expected.jsonl (Python) para que el harness compare con Rust.
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "prototype"))
sys.path.insert(0, str(ROOT / "prototype" / "tests"))

from aioncore import ast as A, serial  # noqa: E402
from aioncore.parser import parse  # noqa: E402
from fuzz_e6 import rnd_module  # noqa: E402

OUT = Path(__file__).parent / "corpus"


def main(n_fuzz=2000, seed=77):
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted((ROOT / "prototype" / "examples").rglob("*.aion"))
    corpus_files = [str(p) for p in files]
    r = random.Random(seed)
    for i in range(n_fuzz):
        m = rnd_module(r, i)
        text = A.module(m)  # T canónica
        (OUT / f"fuzz_{i:05d}.aion").write_text(text, encoding="utf-8")
        corpus_files.append(str(OUT / f"fuzz_{i:05d}.aion"))
    # expected: Python
    expected = []
    for f in corpus_files:
        m = parse(Path(f).read_text(encoding="utf-8"))
        expected.append({
            "file": f,
            "canonical": A.module(m),
            "module_hash": serial.module_hash(m),
            "def_hashes": {d.name: serial.def_hash(d) for d in m.defs},
        })
    (Path(__file__).parent / "expected.jsonl").write_text(
        "\n".join(json.dumps(e, ensure_ascii=False) for e in expected), encoding="utf-8")
    (Path(__file__).parent / "corpus_files.json").write_text(
        json.dumps(corpus_files), encoding="utf-8")
    print(f"corpus: {len(corpus_files)} ficheros (29 reales + {n_fuzz} fuzz); expected.jsonl listo")


if __name__ == "__main__":
    main()
