"""Auto-reanudación de E1–E5 (mandato del promotor: "prepara el proyecto para
reanudar E1–E5 automáticamente cuando se configure una credencial válida").

Uso:
  python3 auto_resume.py --check     # informe de disponibilidad (sin ejecutar nada)
  python3 auto_resume.py --watch     # bucle: lanza la campaña en cuanto haya credencial
  python3 auto_resume.py --run       # intenta la campaña ahora (sale limpio si no hay credencial)

Garantías:
- El LENGUAJE evaluado NO se toca (aion-v0.4.0-exp → a5cd854). Solo evoluciona el harness.
- Ningún resultado simulado: sin credencial no hay corrida, solo informe.
- Estado de campaña persistido en experiments/e15/results/campaign_state.json.
- Prevalidación: si la suite de conformance o los mocks del adaptador fallan,
  NO se lanza la campaña (integridad experimental primero).
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

E15 = Path(__file__).parent
PY = sys.executable
FROZEN_TAG = "aion-v0.4.0-exp"
FROZEN_COMMIT = "a5cd85415d3e7ea1003a8f95a2b53ed735cb9b14"


def preflight() -> dict:
    """Integridad experimental: lenguaje intacto + conformance + mocks del adaptador."""
    out = {}
    tag = subprocess.run(["git", "rev-parse", f"{FROZEN_TAG}^{{commit}}"],
                         capture_output=True, text=True, cwd=str(E15.parents[1]))
    out["frozen_tag_ok"] = tag.stdout.strip() == FROZEN_COMMIT
    diff = subprocess.run(["git", "diff", FROZEN_TAG, "--stat", "--",
                           "prototype/aioncore", "prototype-rs/src"],
                          capture_output=True, text=True, cwd=str(E15.parents[1]))
    out["language_untouched"] = diff.stdout.strip() == ""
    pytest = subprocess.run(["python3", "-m", "pytest", "tests/", "-q"],
                            capture_output=True, text=True, cwd=str(E15.parents[1] / "prototype"))
    out["conformance_suite"] = pytest.stdout.strip().splitlines()[-1] if pytest.stdout else "error"
    mock = subprocess.run([PY, "test_providers_mock.py"], capture_output=True, text=True, cwd=str(E15))
    out["adapter_mocks"] = "PASS" if mock.returncode == 0 else f"FAIL: {mock.stdout[-200:]}"
    out["launch_ok"] = (out["frozen_tag_ok"] and out["language_untouched"]
                        and "144 passed" in out["conformance_suite"]
                        and out["adapter_mocks"] == "PASS")
    return out


def availability() -> dict:
    return json.loads(subprocess.run(
        [PY, "providers.py"], capture_output=True, text=True, cwd=str(E15)).stdout)


def run_available_campaign():
    avail = availability()
    ready = [n for n, i in avail.items() if i["available"]]
    if not ready:
        print(json.dumps({"state": "WAITING_CREDENTIAL",
                          "missing": {n: i for n, i in avail.items() if not i["available"]}}, indent=2))
        return 1
    print(f"[auto-resume] credencial detectada: {ready} → lanzando campaña E1")
    r1 = subprocess.run([PY, "run_e1.py", "--models", *ready, "--reps", "5", "--out", "e1"],
                        capture_output=True, text=True, cwd=str(E15))
    state = {"campaign_started": True, "providers": ready,
             "e1_returncode": r1.returncode, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    # E3/E4/E5 con los mismos proveedores
    r3 = subprocess.run([PY, "run_e3.py", "--model", *ready, "--reps", "3"],
                        capture_output=True, text=True, cwd=str(E15))
    state["e3_returncode"] = r3.returncode
    r4 = subprocess.run([PY, "run_e4.py", "--model", *ready, "--reps", "3"],
                        capture_output=True, text=True, cwd=str(E15))
    state["e4_returncode"] = r4.returncode
    r2 = subprocess.run([PY, "run_e2.py", "--model", *ready, "--reps", "3"],
                        capture_output=True, text=True, cwd=str(E15))
    state["e2_returncode"] = r2.returncode
    # E5-real queda bloqueado por diseño hasta E1: requiere aplicar deltas por el
    # modelo (aplicador tooling ya verificado en delta_apply.py).
    state["e5"] = "pendiente de E1 (GATE D)"
    sp = E15 / "results" / "campaign_state.json"
    sp.parent.mkdir(exist_ok=True)
    sp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(json.dumps(state, indent=2))
    return 0 if r1.returncode == 0 else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--watch", action="store_true", help="reintenta cada 5 min hasta credencial")
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    pf = preflight()
    print("[preflight]", json.dumps(pf, indent=2))
    if a.check:
        print(json.dumps(availability(), indent=2))
        return 0
    if not pf["launch_ok"]:
        print("[auto-resume] preflight FALLIDO: no se lanza nada (integridad experimental)")
        return 2
    if a.run:
        return run_available_campaign()
    if a.watch:
        while True:
            avail = availability()
            if any(i["available"] for i in avail.values()):
                return run_available_campaign()
            print("[auto-resume] sin credencial; reintentando en 5 min")
            time.sleep(300)
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
