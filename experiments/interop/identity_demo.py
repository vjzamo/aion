"""Demo reproducible de FASE 8 (ADR-017 / changelog XXX): qué obtiene cualquier IA de AION INTEROP.

Reproducible en 2 minutos, CERO API, cero dependencias (stdlib + aionzero),
sin reloj — salida determinista. Los 4 pasos (criterio AA2, pre-registrados):

  1. Artefacto AION real (ex_arith) → veredicto canónico cuyo hash reproduce la
     identidad PUBLICADA `2d566bee…`. Es un ancla de regresión: comprueba que
     Python sigue dando esa identidad. NO calcula nada en Rust aquí — la
     igualdad entre implementaciones se mide en los tests de paridad
     (docs/PARITY_PYTHON_RUST.md) y en la auditoría de `prototype-rs` (XXIII).
  2. Artefacto inválido (el hábito Z5 `->` medido en campaña) → rechazo
     estructurado con código y guía (la capa detecta, NUNCA repara).
  3. Identidad por transporte MCP: el MISMO veredicto vía servidor real en
     subprocess (JSON-RPC stdio, sin red) que `intake.verify` directo.
  4. Determinismo: verify×2 → veredictos idénticos.

Ejecutar: python3 experiments/interop/identity_demo.py   (exit 0 = los 4 PASS)

Revisión XLIII: antes se llamaba `f8_demo.py` (se leía como la puerta de
adopción F8, que es otra cosa y sigue abierta), el paso 1 se etiquetaba
«cross-impl» sin invocar Rust, y el resumen imprimía «4/4» aunque un paso
fallara.
"""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from aionzero.intake import verify  # noqa: E402

AION_ARTIFACT = (REPO / "prototype" / "examples" / "ex_arith.aion").read_text()
BAD_ARTIFACT = "fn broken : ( -> &{} = "  # hábito Z5 real (campaña E1/E5)
EXPECTED_HASH_PREFIX = "2d566bee"  # identidad publicada (XXIII/XXVI/XXVII/XXVIII)


def mcp_verdict(text):
    """Veredicto vía servidor MCP REAL en subprocess (JSON-RPC stdio, sin red)."""
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-11-25"}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
         "params": {"name": "verify_artifact",
                    "arguments": {"text": text}}},
    ]
    stdin_data = "".join(json.dumps(m, ensure_ascii=False) + "\n"
                         for m in requests)
    proc = subprocess.run(
        [sys.executable, "-m", "aionzero.mcp_server"],
        input=stdin_data, capture_output=True, text=True, cwd=str(REPO),
    )
    lines = [json.loads(l) for l in proc.stdout.strip().splitlines()]
    call_result = lines[-1]["result"]
    return json.loads(call_result["content"][0]["text"])


def main():
    steps = []

    # 1) Artefacto AION real → hash que reproduce la identidad publicada
    v1 = verify(AION_ARTIFACT)
    pin_ok = v1["hash"].startswith(EXPECTED_HASH_PREFIX)
    print(f"1) artefacto AION (ex_arith) → class={v1['class']} ok={v1['ok']} "
          f"hash={v1['hash'][:16]}… (reproduce la identidad publicada: {pin_ok})")
    steps.append(bool(v1["ok"]) and pin_ok)

    # 2) Artefacto inválido → rechazo estructurado con guía (nunca repara)
    v2 = verify(BAD_ARTIFACT)
    err = v2.get("error") or {}
    guide = err.get("repair") or err.get("message") or ""
    rej_ok = v2["ok"] is False and bool(err.get("code")) and bool(guide)
    print(f"2) artefacto inválido (hábito Z5 '->') → ok={v2['ok']} "
          f"code={err.get('code')} | guía: {str(guide)[:70]}…")
    steps.append(rej_ok)

    # 3) Identidad por transporte MCP (mismo veredicto que la biblioteca)
    v3 = mcp_verdict(AION_ARTIFACT)
    ident = v3 == v1
    print(f"3) identidad MCP transporte↔biblioteca (subprocess, sin red): {ident}")
    steps.append(ident)

    # 4) Determinismo
    det = verify(AION_ARTIFACT) == v1
    print(f"4) determinismo verify×2 (mismo veredicto exacto): {det}")
    steps.append(det)

    ok = all(steps)
    print(f"DEMO {'PASS' if ok else 'FAIL'} — {sum(steps)}/{len(steps)} propiedades: "
          f"identidad publicada, rechazo estructurado, identidad MCP, determinismo · "
          f"0 llamadas API · 0 dependencias · salida determinista")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
