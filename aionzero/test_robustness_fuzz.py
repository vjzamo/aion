"""AH2 (changelog XXXVII) — smoke acotado del fuzzer determinista en CI.

Reutiliza `run()` del fuzzer de experimentos (mismos generadores, misma seed
42) con N=2_000: gate AH2 acotado — 0 excepciones NO controladas desde
`verify`/`canonicalize`/`handle` (criterio I1 bajo fuzzing). El run completo
(N=50_000) es medición de experimento (resultados commiteados en
`experiments/robustness/results/ah2_fuzz.json`), no test de CI.
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "experiments" / "robustness"))

from fuzz_aionzero import run  # noqa: E402


def test_fuzz_smoke_2k_zero_unhandled_exceptions(tmp_path):
    stats = run(seed=42, n=2000, out_path=tmp_path / "smoke.json")
    assert stats["crashes_count"] == 0, stats["crashes_sample"][:5]