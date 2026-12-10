"""Memoria con provenance demo (FASE 9 / changelog XXXIV, criterio AE4).

Memoria de agente que se puede PERSISTIR, RESTAURAR y AUDITAR: lo que entra al
store pasa por ops verificadas (zero-ops/v1.1 + núcleo congelado); lo que sale
pasa por snapshots deterministas (`aionzero-snapshot/v1`) que RE-VERIFICAN todo
al restaurar — nada se acepta por confianza.

Alcance honesto (changelog XIII, declarado — no se afirma más):
  - integridad = re-parseo + verificación cruzada (unit_defs re-computadas) +
    re-typecheck del cumulativo — SIN firma criptográfica (tamper-EVIDENT ≠
    firmado);
  - captura el estado VIVO, no el histórico de defs reemplazadas.

Pasos (todos reales, 0 llamadas API, salida determinista):
  1. add de unidad AION verificada (ground truth de `test_zero_v11.py`) → hashes.
  2. call `area(Circle(3.0))` vía apply_ops → 9.0 (ground truth medido).
  3. save_snapshot → determinismo byte-idéntico ×2.
  4. Restauración intacta (fichero temporal) → call verificado de nuevo = 9.0 +
     snapshot del store restaurado byte-idéntico al original.
  5. Tamper #1 (manipulación de hash): flip de un carácter en unit_defs →
     `snapshot:tampered` (detección REAL por verificación cruzada).
  6. Tamper #2 (manipulación de contenido): edición parseable del texto de la
     unidad → `snapshot:tampered` (hash re-computado ≠ almacenado).
  7. Alcance honesto impreso (sin firmas; estado vivo).

Ejecutar: python3 experiments/interop/memory_provenance_demo.py   (exit 0 = 7/7)
"""
import json
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from aionzero.ops import apply_ops  # noqa: E402
from aionzero.snapshot import (  # noqa: E402
    load_snapshot, load_snapshot_file, save_snapshot, save_snapshot_file,
    validate_snapshot,
)
from aionzero.store import HashStore, OpError  # noqa: E402

# Ground truth verificado (fixture real de `aionzero/test_zero_v11.py`, ex_adts)
_SRC_SHAPE = """@use std/core@1 (fadd, fmul)
typ Shape = Circle(f64) | Rect(f64, f64)
fn area : (Shape) -> f64 &{} = match $1 { case Circle(r) -> fmul(r, r), case Rect(w, h) -> fmul(w, h) }
fn total : (Shape, Shape) -> f64 &{} = fadd(area($1), area($2))
fn id_shape : (Shape) -> Shape &{} = $1
"""
_CALL = [{"op": "call", "name": "area", "args": [{"$c": ["Circle", [3.0]]}]}]
GROUND_TRUTH = 9.0


def main():
    ok = True

    # 1) add verificado → store cumulativo con ground truth
    st = HashStore()
    r1 = apply_ops(st, [{"op": "add", "src": _SRC_SHAPE}])
    hashes = (r1.get("results") or [{}])[0].get("hashes", [])
    step1 = bool(r1.get("ok")) and len(hashes) > 0
    print(f"1) add verificado → ok={r1.get('ok')} defs={len(hashes)} "
          f"hashes={[h[:10] + '…' for h in hashes]}")
    ok &= step1

    # 2) call real vía ops (args JSON $c → valor del intérprete → JSON)
    r2 = apply_ops(st, _CALL)
    val = (r2.get("results") or [{}])[-1].get("value")
    step2 = bool(r2.get("ok")) and val == GROUND_TRUTH
    print(f"2) call area(Circle(3.0)) → value={val} (ground truth {GROUND_TRUTH}: {step2})")
    ok &= step2

    # 3) snapshot determinista (byte-idéntico ×2)
    snap1 = save_snapshot(st)
    snap2 = save_snapshot(st)
    step3 = snap1 == snap2
    print(f"3) save_snapshot determinista: byte-idéntico ×2 ({len(snap1)} bytes): {step3}")
    ok &= step3

    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "snapshot.json"
        # 4) persistir → restaurar intacto → re-verificar TODO → call de nuevo
        save_snapshot_file(p, st)
        st2 = load_snapshot_file(p)
        r3 = apply_ops(st2, _CALL)
        v3 = (r3.get("results") or [{}])[-1].get("value")
        restore_ok = bool(r3.get("ok")) and v3 == GROUND_TRUTH
        det_restore = save_snapshot(st2) == snap1
        step4 = restore_ok and det_restore
        print(f"4) restauración intacta → call verificado de nuevo: value={v3} "
              f"({restore_ok}) · snapshot del restaurado ≡ original (byte-idéntico): {det_restore}")
        ok &= step4

        # 4b) validate_snapshot: verificación sin restauración completa
        validation = validate_snapshot(snap1)
        step4b = validation["valid"] is True
        print(f"4b) validate_snapshot (sin restaurar): valid={validation['valid']} "
              f"units={validation['units_count']} modules={validation['modules_count']} ({step4b})")
        ok &= step4b

        # 5) Tamper #1: manipulación del hash almacenado (flip de un carácter)
        bad1 = json.loads(snap1)
        ud = bad1["unit_defs"][0]
        k = sorted(ud)[0]
        h = ud[k]
        ud[k] = h[:-1] + ("0" if h[-1] != "0" else "1")
        # validate_snapshot detecta sin restaurar
        val1 = validate_snapshot(json.dumps(bad1))
        try:
            load_snapshot(json.dumps(bad1))
            print("5) tamper de hash → NO detectado (DEFECTO REAL)")
            ok = False
        except OpError as e:
            step5 = e.code == "snapshot:tampered" and val1["valid"] is False
            print(f"5) tamper de hash (flip en unit_defs['{k}']) → detectado: "
                  f"code={e.code} + validate_snapshot valid={val1['valid']} ({step5})")
            ok &= step5

        # 6) Tamper #2: edición de contenido parseable (fmul anidado) — el hash
        # re-computado desde units diverge del almacenado
        bad2 = json.loads(snap1)
        bad2["units"][0] = bad2["units"][0].replace("fmul(r, r)", "fmul(r, fmul(r, r))")
        # validate_snapshot detecta sin restaurar
        val2 = validate_snapshot(json.dumps(bad2))
        try:
            load_snapshot(json.dumps(bad2))
            print("6) tamper de contenido → NO detectado (DEFECTO REAL)")
            ok = False
        except OpError as e:
            step6 = e.code == "snapshot:tampered" and val2["valid"] is False
            print(f"6) tamper de contenido (fmul anidado, parseable) → detectado: "
                  f"code={e.code} + validate_snapshot valid={val2['valid']} ({step6})")
            ok &= step6

    # 7) Alcance honesto (no se afirma más de lo verificado)
    print("7) alcance honesto: integridad = re-parseo + verificación cruzada + "
          "re-typecheck · SIN firma criptográfica (tamper-evident ≠ firmado — "
          "declarado XIII) · estado vivo, no histórico de defs reemplazadas")

    print(f"PROVENANCE {'PASS' if ok else 'FAIL'} — store verificado → snapshot "
          f"determinista → validación sin restaurar → restauración re-verificada → "
          f"2/2 tampering detectado · 0 llamadas API · 0 dependencias · salida determinista")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())