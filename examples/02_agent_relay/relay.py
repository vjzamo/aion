#!/usr/bin/env python3
"""Relevo de agente con provenance — cadena de hashes por salto.

Patrón 02 (changelog XXXVIII). 0 llamadas API, 0 red, determinista.

Divulgación: los "agentes" son fixtures DETERMINISTAS — artefactos reales del
repo (`prototype/examples/ex_arith.aion` y `ex_arith_v2.aion`, una edición
quirúrgica de la primera) + una edición inválida incluida aquí. Lo que se
demuestra es el MECANISMO de relevo/identidad (verify + canonicalize + hash
por salto), NO la calidad de los modelos.

Cada salto: verificar el artefacto → canonicalizar → registrar su hash en la
cadena. Invariantes comprobadas (exit 0 solo si todas se cumplen):
  1. ambos saltos verifican (ok) y registran hash;
  2. el hash del salto 1 == identidad publicada (prefijo `2d566bee` —
     cross-impl Python = Rust = pip = MCP; precedente identity_demo.py);
  3. el hash del salto 2 difiere del salto 1 (la edición quirúrgica cambia
     la identidad);
  4. canonicalizar dos veces el mismo artefacto → byte-idéntico;
  5. la edición inválida se RECHAZA con error estructurado (la cadena no
     continúa tras un rechazo).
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

# Identidad publicada de prototype/examples/ex_arith.aion (identity_demo.py).
EXPECTED_FIRST_HASH_PREFIX = "2d566bee"

HOPS = [
    ("agent_1", REPO_ROOT / "prototype" / "examples" / "ex_arith.aion"),
    ("agent_2", REPO_ROOT / "prototype" / "examples" / "ex_arith_v2.aion"),
]
REJECTED_ARTIFACT = HERE / "hop_bad.aion"


def _hop_record(agent: str, path: Path) -> dict:
    """Verifica + canonicaliza un salto; devuelve su registro de cadena."""
    text = path.read_text(encoding="utf-8")
    verdict = intake.verify(text)
    canon = intake.canonicalize(text)
    return {
        "agent": agent,
        "artifact": path.name,
        "class": verdict.get("class"),
        "ok": verdict["ok"],
        "hash": verdict.get("hash"),
        "canonical_deterministic": canon["canonical"] == intake.canonicalize(text)["canonical"],
    }


def main() -> int:
    chain = []
    for agent, path in HOPS:
        record = _hop_record(agent, path)
        chain.append(record)
        print(json.dumps(record, ensure_ascii=False, sort_keys=True))

    rejected = intake.verify(REJECTED_ARTIFACT.read_text(encoding="utf-8"))
    print(json.dumps({"agent": "agent_3", "artifact": REJECTED_ARTIFACT.name,
                      "ok": rejected["ok"],
                      "error": rejected.get("error")},
                     ensure_ascii=False, sort_keys=True))

    checks = [
        ("ambos saltos verificados con hash",
         all(r["ok"] and r["hash"] for r in chain)),
        (f"identidad publicada en salto 1 ({EXPECTED_FIRST_HASH_PREFIX}…)",
         str(chain[0]["hash"]).startswith(EXPECTED_FIRST_HASH_PREFIX)),
        ("edición quirúrgica cambia la identidad",
         chain[0]["hash"] != chain[1]["hash"]),
        ("canonicalización byte-determinista",
         all(r["canonical_deterministic"] for r in chain)),
        ("edición inválida → rechazo estructurado (cadena no continúa)",
         (not rejected["ok"]) and "code" in rejected.get("error", {})),
    ]
    failures = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}")
    print(f"RELAY {'PASS' if not failures else 'FAIL'} "
          f"({len(checks) - len(failures)}/{len(checks)})")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())