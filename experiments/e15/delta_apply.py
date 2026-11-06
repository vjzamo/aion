"""E5 — aplicador de deltas producido por un agente (sin memoria compartida).

Flujo del protocolo (§14 del mandato):
  1. El agente EMISOR envía {delta_b64, from_hash, to_hash} — nada más.
  2. El RECEPTOR: decodifica → verifica que su estado está en `from_hash` →
     aplica → verifica que el resultado está en `to_hash` → typecheck local →
     test set del contrato → acepta o rechaza.
Cero retransmisión de definiciones estables. Sin servidor central.
"""
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parents[2] / "prototype"))

from aioncore import cbor, delta, serial  # noqa: E402
from aioncore.interp import Program, Evaluator  # noqa: E402
from aioncore.parser import parse  # noqa: E402


def receive_and_apply(old_src: str, delta_b64: str, from_hash: str, to_hash: str,
                      tests: list) -> dict:
    """Rol RECEPTOR: aplica el delta de un agente emisor y lo verifica todo."""
    log = []
    old = parse(old_src)
    # 1. estado del receptor en from_hash
    h_old = serial.module_hash(old)
    if h_old != from_hash:
        return {"accepted": False, "reason": f"estado del receptor {h_old[:12]} ≠ from {from_hash[:12]}"}
    log.append("estado del receptor verificado (from_hash)")
    # 2. decodificar y aplicar
    deltas = cbor.decode(base64.b64decode(delta_b64))
    patched = delta.apply_deltas(old, deltas)  # rechaza si los edits no reconstruyen
    log.append(f"delta aplicado ({len(deltas)} ops)")
    # 3. hash destino verificado
    h_new = serial.module_hash(patched)
    if h_new != to_hash:
        return {"accepted": False, "reason": f"resultado {h_new[:12]} ≠ to {to_hash[:12]}", "log": log}
    log.append("hash destino verificado (to_hash)")
    # 4. typecheck + contrato (tests) localmente
    src_canon = serial and __import__("aioncore.ast", fromlist=["module"]).module(patched)
    prog = Program({patched.name: src_canon})
    store = prog.load(patched.name)
    ev = Evaluator(prog, store)
    for fn, args, exp in tests:
        got = ev.run_def(store, fn, list(args))
        if not (got == exp or (isinstance(got, bool) and got == exp)):
            return {"accepted": False, "reason": f"contrato falla en {fn}", "log": log}
    log.append(f"contrato verificado ({len(tests)} tests)")
    return {"accepted": True, "new_source": src_canon, "log": log}


if __name__ == "__main__":
    # Validación con el cambio C2 (condición) del escenario E3 — sin modelos
    sys.path.insert(0, str(Path(__file__).parent))
    import tasks_e3 as T
    from aioncore import delta as D
    old = parse(T.BASE)
    new = parse(T.CHANGES[1].new_source)
    deltas, stats = D.diff_modules(old, new)
    pkg = {"delta_b64": base64.b64encode(cbor.encode(deltas)).decode(),
           "from_hash": serial.module_hash(old),
           "to_hash": serial.module_hash(new)}
    print("EMISOR envía:", json.dumps({k: (v[:40] + '…' if isinstance(v, str) and len(v) > 40 else v)
                                        for k, v in pkg.items()}, indent=2))
    res = receive_and_apply(T.BASE, pkg["delta_b64"], pkg["from_hash"], pkg["to_hash"],
                            T.CHANGES[1].new_tests)
    print("RECEPTOR:", json.dumps(res, indent=2, ensure_ascii=False)[:400])
    assert res["accepted"], "el aplicador rechazó un delta legítimo"
    print("E5-delta-apply: PASS (emisor→receptor sin contexto compartido, verificación completa)")
