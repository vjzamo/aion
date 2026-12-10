"""Trust oracle demo (FASE 9 / changelog XXXIV, criterio AE3): verify→gate.

Capa de decisión honesta en tres vías sobre artefactos REALES — el oráculo
NO ejecuta código, NO repara y NO alucina: clasifica, hashea (canónico +
domain-separated), verifica contra el núcleo congelado y emite una decisión:

  ACCEPT         → artefacto estructural verificado (ok=True) + hash
  REJECT         → error estructurado con código + guía de reparación (ok=False)
  NON_STRUCTURAL → texto libre: hash honesto, sin semántica fingida (prosa)

FRONTERA HONESTA del executor: la capa emite veredictos; la ejecución
(`HashStore.run` / ops `call`) es un paso SEPARADO y explícito. Verificar
≠ ejecutar.

Casos (todos reales, 0 llamadas API, salida determinista):
  1. AION ex_arith (fichero real del repo) → ACCEPT + hash cross-impl `2d566bee…`
  2. Python válido → ACCEPT + hash
  3. Hábito Z5 medido en campaña ('->') → REJECT + código + guía
  4. Prosa libre → NON_STRUCTURAL (honesto)
  5. ops-json válida (add de ground truth verificado) → ACCEPT + hash
  6. ops-json inválida (hábito Z5 dentro de src) → REJECT + código estructurado

Ejecutar: python3 experiments/interop/trust_oracle_demo.py   (exit 0 = 6/6)
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from aionzero.intake import verify  # noqa: E402

AION_ARTIFACT = (REPO / "prototype" / "examples" / "ex_arith.aion").read_text()
PYTHON_ARTIFACT = "def f(x):\n    return x + 1\n"
Z5_HABIT = "fn broken : ( -> &{} = "  # hábito real medido en campaña (Z5/E1/E5)
PROSE_ARTIFACT = ("Este párrafo es prosa libre: la capa lo hashea de forma "
                  "determinista y emite una clasificación non_structural "
                  "honesta, sin fingir comprenderlo.")
# Ground truth verificado (fixture real de aionzero/test_zero_v11.py, ex_adts)
_SRC_SHAPE = """@use std/core@1 (fadd, fmul)
typ Shape = Circle(f64) | Rect(f64, f64)
fn area : (Shape) -> f64 &{} = match $1 { case Circle(r) -> fmul(r, r), case Rect(w, h) -> fmul(w, h) }
fn total : (Shape, Shape) -> f64 &{} = fadd(area($1), area($2))
fn id_shape : (Shape) -> Shape &{} = $1
"""
OPS_GOOD = json.dumps({"ops": [{"op": "add", "src": _SRC_SHAPE}]})
OPS_BAD = json.dumps({"ops": [{"op": "add", "src": Z5_HABIT}]})
EXPECTED_HASH_PREFIX = "2d566bee"  # identidad cross-impl XXIII/XXVI/XXVII/XXVIII


def gate(v):
    """Capa de decisión en tres vías — jamás ejecuta ni repara el artefacto."""
    if v.get("class") == "prose" and v.get("verdict") == "non_structural":
        return "NON_STRUCTURAL"
    return "ACCEPT" if v.get("ok") else "REJECT"


def main():
    ok = True
    cases = [
        ("1 AION ex_arith (fichero real)", AION_ARTIFACT, "ACCEPT", EXPECTED_HASH_PREFIX),
        ("2 Python válido", PYTHON_ARTIFACT, "ACCEPT", None),
        ("3 hábito Z5 '->' (campaña real)", Z5_HABIT, "REJECT", None),
        ("4 prosa libre", PROSE_ARTIFACT, "NON_STRUCTURAL", None),
        ("5 ops-json válida (add ground truth)", OPS_GOOD, "ACCEPT", None),
        ("6 ops-json inválida (Z5 en src)", OPS_BAD, "REJECT", None),
    ]
    for label, text, want_decision, want_hash_prefix in cases:
        v = verify(text)
        decision = gate(v)
        err = v.get("error") or {}
        line = f"{label} → class={v.get('class')} decisión={decision}"
        good = decision == want_decision
        if v.get("hash"):
            line += f" hash={v['hash'][:16]}…"
            if want_hash_prefix:
                good &= v["hash"].startswith(want_hash_prefix)
                line += f" (identidad cross-impl {want_hash_prefix}…: {v['hash'].startswith(want_hash_prefix)})"
        if decision == "REJECT":
            good &= bool(err.get("code")) and bool(err.get("repair") or err.get("message"))
            line += f" code={err.get('code')} | guía: {str(err.get('repair') or err.get('message'))[:60]}…"
        if decision == "NON_STRUCTURAL":
            good &= v.get("verdict") == "non_structural" and bool(v.get("note"))
        print(line + ("" if good else "  ← NO CUMPLE"))
        ok &= good

    print("FRONTERA HONESTA: esta capa emite VEREDICTOS — no ejecuta artefactos "
          "(ejecución = HashStore.run / ops call, paso separado y explícito) · "
          "nunca repara · nunca alucina")
    print(f"TRUST ORACLE {'PASS' if ok else 'FAIL'} — 6/6 decisiones reales · "
          f"0 llamadas API · 0 dependencias · salida determinista")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())