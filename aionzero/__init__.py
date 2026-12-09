"""AION ZERO (v0.5) — capa de consumo de tokens casi-cero (ADR-014).

Capa SUPERIOR al núcleo v0.4 congelado: importa `prototype/aioncore` sin
modificarlo. El modelo emite operaciones JSON sobre definiciones
direccionadas por hash; la expansión hash→código es local y determinista
(coste de API cero).
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO / "prototype") not in sys.path:
    sys.path.insert(0, str(REPO / "prototype"))

from .store import HashStore, OpError  # noqa: E402,F401
from .ops import apply_ops, OPS_VERSION  # noqa: E402,F401
from .expand import expand_and_run  # noqa: E402,F401
