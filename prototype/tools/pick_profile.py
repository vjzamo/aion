"""Dial fino por modelo (ADR-006/ADR-013) — elige el perfil de presentación
que minimiza tokens para UN tokenizador concreto.

Variantes evaluadas: {canónico, sin esquema} × {c, kw, r}.
Uso: python3 tools/pick_profile.py <fichero.aion> [tokenizador]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from aioncore import ast as A
from aioncore.parser import parse


def variants(src: str) -> dict:
    m = parse(src)
    out = {}
    for schema, sname in ((True, "canon"), (False, "lite")):
        base = A.module(m, schema=schema)
        for prof in ("c", "kw", "r"):
            text = base if prof == "c" else A.transcode(base, prof)
            out[f"{sname}-{prof}"] = text
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    src = Path(sys.argv[1]).read_text(encoding="utf-8")
    import tiktoken
    enc_name = sys.argv[2] if len(sys.argv) > 2 else "cl100k_base"
    enc = tiktoken.get_encoding(enc_name)
    rows = sorted(((len(enc.encode(t)), name) for name, t in variants(src).items()))
    best_tok, best = rows[0]
    canon_tok = dict((n, k) for k, n in rows)["canon-c"]
    print(f"tokenizador: {enc_name}")
    for k, n in rows:
        print(f"  {n:12s} {k:>5} tokens")
    print(f"MEJOR: {best} ({best_tok} tokens; canónico {canon_tok} → ahorro {1 - best_tok / canon_tok:.1%})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
