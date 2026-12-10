#!/usr/bin/env python3
"""Example 04 — Verify AI-generated artifacts, and read the verdict correctly.

A deterministic generate → verify → fix → re-verify loop with FIXED artifacts:
no model is called and there is no network access. It shows what an AION
verdict looks like and one trap to avoid when you gate on it.

  1. `v1` has a syntax error. AION rejects it with a structured error
     (code, message, repair hint). AION never edits the artifact.
  2. `v2` is valid. AION verifies it and returns a canonical hash: the same
     text always yields the same hash, in every implementation.
  3. A JSON config with a trailing comma is NOT valid JSON, so AION does not
     classify it as `json`: it falls back to the honest `prose` class with
     ok=true. A gate must therefore check `class`, not only `ok`.

Exit code: 0 if every expectation holds, 1 otherwise (the example is falsifiable).

Run:
    python3 examples/04_ai_code_verification/verify_loop.py
    python3 examples/04_ai_code_verification/verify_loop.py --trail   # writes the audit trail

The audit trail contains only real verdict fields. It carries no timestamp by
default so that two runs produce byte-identical output; pass `--timestamp` to
record the actual UTC time of the run.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from aionzero.intake import INTAKE_VERSION, verify  # noqa: E402

# --- artefactos fijos (ninguno es generado por un modelo en este ejemplo) ---
PY_V1 = (
    "def calculate_total(items):\n"
    "    total = 0\n"
    "    for item in items\n"          # <- falta ':'
    "        total += item['price']\n"
    "    return total\n"
)
PY_V2 = (
    "def calculate_total(items):\n"
    "    total = 0\n"
    "    for item in items:\n"
    "        total += item['price']\n"
    "    return total\n"
)
JSON_TRAILING_COMMA = '{"name": "svc", "replicas": 2,}'   # JSON inválido


def describe(verdict):
    """Línea legible con los campos reales del veredicto."""
    if verdict["ok"]:
        return f"class={verdict['class']} ok=True hash={verdict['hash'][:16]}…"
    error = verdict.get("error") or {}
    return f"class={verdict['class']} ok=False error={error.get('code')}"


def record(name, verdict):
    """Entrada de auditoría: SOLO campos reales del veredicto (nada afirmado a mano)."""
    row = {"artifact": name, "class": verdict.get("class"), "ok": verdict.get("ok")}
    if verdict.get("hash"):
        row["hash"] = verdict["hash"]
    if verdict.get("verdict"):
        row["verdict"] = verdict["verdict"]
    if verdict.get("error"):
        row["error"] = {k: verdict["error"].get(k) for k in ("code", "message", "repair")}
    return row


def main():
    ap = argparse.ArgumentParser(description="Verify AI-generated artifacts (fixed examples).")
    ap.add_argument("--trail", action="store_true", help="write audit_trail.jsonl next to this script")
    ap.add_argument("--timestamp", action="store_true", help="record the real UTC time in the trail")
    args = ap.parse_args()

    print(f"AION INTEROP · intake {INTAKE_VERSION} · example 04\n")

    checks = []
    trail = []

    print("[1] v1 — syntax error")
    v1 = verify(PY_V1)
    print(f"    {describe(v1)}")
    err = v1.get("error") or {}
    print(f"    repair hint: {err.get('repair')}")
    checks.append(("v1 is rejected as python-syntax with a repair hint",
                   v1["class"] == "python" and v1["ok"] is False
                   and err.get("code") == "python-syntax" and bool(err.get("repair")) and "hash" not in v1))
    trail.append(record("calculate_total.py v1", v1))

    print("\n[2] v2 — fixed")
    v2 = verify(PY_V2)
    print(f"    {describe(v2)}")
    again = verify(PY_V2)
    checks.append(("v2 is verified with a 64-hex canonical hash",
                   v2["class"] == "python" and v2["ok"] is True
                   and isinstance(v2.get("hash"), str) and len(v2["hash"]) == 64))
    checks.append(("the same text gives the same hash", v2 == again))
    checks.append(("v1 and v2 have different identities", v2["hash"] != v1.get("hash")))
    trail.append(record("calculate_total.py v2", v2))

    print("\n[3] JSON config with a trailing comma — the trap")
    v3 = verify(JSON_TRAILING_COMMA)
    print(f"    {describe(v3)}")
    checks.append(("invalid JSON is NOT classified as json (no false JSON verdict)",
                   v3["class"] != "json"))
    checks.append(("...it falls back to the honest prose class, and ok is True",
                   v3["class"] == "prose" and v3["ok"] is True
                   and v3.get("verdict") == "non_structural"))
    print("    -> gate on `class` (and on an expected hash), never on `ok` alone")
    trail.append(record("config.json", v3))

    print()
    failed = 0
    for label, ok in checks:
        print(f"    {'PASS' if ok else 'FAIL'}  {label}")
        failed += 0 if ok else 1

    if args.trail:
        path = Path(__file__).with_name("audit_trail.jsonl")
        with open(path, "w", encoding="utf-8") as fh:
            for row in trail:
                if args.timestamp:
                    row["verified_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        print(f"\nAudit trail written to {path}"
              f"{'' if args.timestamp else ' (no timestamp: byte-identical between runs)'}")

    print(f"\n{len(checks) - failed}/{len(checks)} expectations hold.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
