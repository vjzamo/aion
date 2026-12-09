"""Runner de medición SLA — F7 slice 1 (ADR-016 / changelog XXV, criterio M3).

Latencia MEDIDA del round-trip JSON-RPC por llamada contra el servidor MCP
REAL (subprocess stdio, sin red) sobre los 39 artefactos reales de E5.
Salida: results/f7_latency.json (medición con reloj — excluida por diseño de
la determinidad de F6; disclose: la primera llamada calienta el proceso del
servidor y NO se mide).

Ejecutar: python3 experiments/interop/f7_sla.py
Sin llamadas API: todo local y determinista en contenido (coste cero).
"""
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))

E5_RAW = REPO / "experiments" / "e15" / "results" / "e5_real_raw.jsonl"
RESULTS = HERE / "results"


def main() -> int:
    rows = [json.loads(ln) for ln in E5_RAW.read_text(encoding="utf-8").splitlines() if ln.strip()]
    texts = [r["response_text"] for r in rows if r.get("response_text")]

    proc = subprocess.Popen(
        [sys.executable, "-m", "aionzero.mcp_server"],
        cwd=str(REPO), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, text=True, encoding="utf-8")

    def rpc(method, params=None):
        msg = {"jsonrpc": "2.0", "id": 1, "method": method}
        if params is not None:
            msg["params"] = params
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()
        return json.loads(proc.stdout.readline())

    rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                       "clientInfo": {"name": "f7-sla", "version": "0"}})
    # calentamiento (divulgado): absorbe coste de primer contacto, NO se mide
    rpc("tools/call", {"name": "verify_artifact", "arguments": {"text": "x = 1"}})

    lats = []
    oks = 0
    crashes = 0
    for t in texts:
        t0 = time.perf_counter()
        try:
            r = rpc("tools/call", {"name": "verify_artifact", "arguments": {"text": t}})
            payload = json.loads(r["result"]["content"][0]["text"])
            oks += 1 if payload.get("ok") else 0
        except Exception as e:  # noqa: BLE001 — un crash en transporte ES evidencia
            crashes += 1
            print(f"  crash de transporte: {type(e).__name__}: {e}")
        lats.append((time.perf_counter() - t0) * 1000)

    proc.stdin.close()
    try:
        proc.wait(timeout=5)
    except Exception:  # noqa: BLE001
        proc.kill()

    s = sorted(lats)

    def pct(p):
        return s[min(int(round(p * (len(s) - 1))), len(s) - 1)] if s else None

    out = {
        "gate": "F7-SLA",
        "adr": "ADR-016",
        "changelog": "XXV",
        "criterion": "M3",
        "transport": "MCP stdio (JSON-RPC line-delimited) — subprocess REAL, sin red",
        "n": len(lats),
        "artifacts": "39 textos reales de E5 (0 dry-run)",
        "ok_via_transport": oks,
        "transport_crashes": crashes,
        "latency_ms": {
            "p50": round(pct(0.50), 3), "p95": round(pct(0.95), 3),
            "max": round(s[-1], 3) if s else None,
            "mean": round(statistics.mean(lats), 3) if lats else None,
        },
        "note": "wall-clock medido (round-trip stdio + parse JSON + verificación "
                "local); primera llamada calentada y excluida (divulgado); "
                "coste de API: 0 llamadas externas",
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "f7_latency.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    lm = out["latency_ms"]
    print(f"F7 SLA: {len(lats)} llamadas · ok={oks} · crashes={crashes}")
    print(f"latencia: p50={lm['p50']}ms p95={lm['p95']}ms max={lm['max']}ms mean={lm['mean']}ms")
    print(f"escrito: {RESULTS / 'f7_latency.json'}")
    return 0 if crashes == 0 else 1


if __name__ == "__main__":
    sys.exit(main())