#!/usr/bin/env python3
"""Audit trail — veredictos como datos JSONL deterministas.

Patrón 03 (changelog XXXVIII). 0 llamadas API, determinista, stdlib puro.

Procesa un directorio de artefactos y emite un registro estructurado por
fichero (ordenado por nombre de fichero, SIN timestamp de reloj → salida
byte-idéntica entre ejecuciones). El audit NO gatea (eso es el patrón 01):
registra veredictos para análisis posterior; exit 0 = trail generado.

Uso:
  audit.py                    # escanea examples/03_audit_trail/artifacts/
  audit.py --dir DIR          # escanea otro directorio
  audit.py --out trail.jsonl  # además escribe el trail a fichero
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aionzero import intake  # noqa: E402

HERE = Path(__file__).resolve().parent


def _record(path: Path) -> dict:
    """Un registro de audit determinista por artefacto."""
    base: dict = {"file": path.name}
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        base.update({"ok": False,
                     "error": {"code": "audit:unreadable", "message": str(exc)}})
        return base
    verdict = intake.verify(text)
    base["class"] = verdict.get("class")
    base["ok"] = verdict["ok"]
    if verdict["ok"]:
        base["hash"] = verdict["hash"]
    else:
        base["error"] = verdict.get("error")
    return base


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit trail JSONL determinista de artefactos AION.")
    parser.add_argument("--dir", default=str(HERE / "artifacts"),
                        help="directorio a escanear (default: artifacts/ incluidos)")
    parser.add_argument("--out", default=None,
                        help="escribir además el trail JSONL a FILE")
    args = parser.parse_args(argv)

    directory = Path(args.dir)
    if not directory.is_dir():
        print(f"error: directorio no existe: {directory}", file=sys.stderr)
        return 2

    records = [_record(p) for p in sorted(directory.iterdir()) if p.is_file()]
    trail = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                    for r in records)
    print(trail, end="")
    if args.out:
        Path(args.out).write_text(trail, encoding="utf-8")

    ok = sum(1 for r in records if r["ok"])
    print(f"AUDIT {len(records)} artefactos · {ok} verificados · "
          f"{len(records) - ok} rechazados/no-leíbles", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())