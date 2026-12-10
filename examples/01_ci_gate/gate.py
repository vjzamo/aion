#!/usr/bin/env python3
"""AION CI gate — verificar código generado por IA antes de merge.

Patrón 01 (changelog XXXVIII). 0 llamadas API, determinista, stdlib puro.

Modos:
  gate.py <artefacto>   Gatea un fichero: exit 0 = verificado (veredicto con
                        `hash`) · exit 1 = rechazo estructurado (`error.code` +
                        `error.repair` — el gate NUNCA repara, F6/ADR-016).
  gate.py               Self-test con samples incluidos: el válido debe dar
                        exit 0 y el inválido exit 1; exit 0 solo si ambos se
                        comportan como se espera.

Lee el artefacto como entrada NO confiable: nunca crashea por contenido
(criterio I1 — `intake.verify` no lanza excepciones por contenido del
artefacto); fallos de lectura/decode se reportan como rechazo estructurado.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aionzero import intake  # noqa: E402

HERE = Path(__file__).resolve().parent


def _emit(verdict: dict) -> None:
    """Imprime el veredicto como JSON determinista (claves ordenadas)."""
    print(json.dumps(verdict, ensure_ascii=False, indent=2, sort_keys=True))


def gate_file(path: Path) -> int:
    """Gatea un artefacto. 0 = verificado; 1 = rechazo o entrada no legible."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        _emit({"ok": False, "error": {"code": "audit:unreadable",
                                      "message": f"no se pudo leer {path}: {exc}"}})
        return 1
    verdict = intake.verify(text)
    _emit(verdict)
    return 0 if verdict["ok"] else 1


def selftest() -> int:
    """Self-test: el gate debe APROBAR el sample válido y RECHAZAR el inválido."""
    valid = gate_file(HERE / "sample_valid.py")
    invalid = gate_file(HERE / "sample_invalid.aion")
    passed = valid == 0 and invalid == 1
    print(f"SELFTEST {'PASS' if passed else 'FAIL'} "
          f"(valido→exit {valid} esperado 0 · invalido→exit {invalid} esperado 1)")
    return 0 if passed else 1


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        return gate_file(Path(argv[1]))
    return selftest()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))