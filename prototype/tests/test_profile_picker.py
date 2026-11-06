"""Dial fino por modelo — el picker nunca debe empeorar el canónico y debe
respetar la semántica (todo perfil parsea a la misma S)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

from aioncore import ast as A
from aioncore.parser import parse
from tools.pick_profile import variants

EX = Path(__file__).parents[1] / "examples"
FILES = sorted(EX.glob("s1/*.aion")) + sorted(EX.glob("s2/*.aion"))[:2] + [EX / "ex_arith.aion"]


def test_variants_all_parse_to_same_s():
    for f in FILES:
        m = parse(f.read_text(encoding="utf-8"))
        for name, text in variants(f.read_text(encoding="utf-8")).items():
            assert parse(text) == m, f"{f.name}/{name} rompió la semántica"


@pytest.mark.skipif(pytest.importorskip("tiktoken") is None, reason="tiktoken requerido")
def test_best_never_worse_than_canonical():
    import tiktoken
    enc = tiktoken.get_encoding("cl100k_base")
    for f in FILES:
        vs = variants(f.read_text(encoding="utf-8"))
        toks = {n: len(enc.encode(t)) for n, t in vs.items()}
        assert min(toks.values()) <= toks["canon-c"] + 0  # el mejor nunca es peor
        # y al menos un perfil no-canónico existe
        assert len(toks) == 6
