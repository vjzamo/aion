#!/usr/bin/env python3
"""AH3 (changelog XXXVII) — medición de escala de la capa operativa (0 API).

Activo de evidencia nuevo: percentiles de latencia + throughput medidos
localmente, reproducibles por un tercero (script + resultados commiteados).

  Brazo 1 (in-process): N=10_000 verificaciones `intake.verify` sobre corpus
  mixto determinista (python/aion/ops-json/json/prose — 5 clases cíclicas).
  Brazo 2 (MCP stdio real): N=1_000 llamadas `tools/call verify_artifact`
  vía subprocess con cliente JSON-RPC line-delimited hecho a mano (stdlib
  puro, sin SDK) — request-response secuencial, latencia lado cliente
  (pipe + parse incluidos).

Expectativa direccional PRE-REGISTRADA (NO tunable, sin reintentos hasta
pasar): p50 in-process ≤ 1 ms (consistente con 0.324 ms medido a escala de
39 llamadas). Si se viola → divulgar + investigar, NUNCA tunar.
MCP stdio: SIN umbral — latencia de transporte NO comparable con latencia de
veredicto in-process (sin contaminación de claims; el p50 0.324 ms publicado
conserva su procedencia).

Uso:  python3 experiments/robustness/scale_measure.py [--n-in 10000] [--n-mcp 1000]
Resultado: experiments/robustness/results/ah3_scale.json
"""
import argparse
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "prototype"))  # aioncore — núcleo CONGELADO (solo lectura)

from aionzero.intake import verify  # noqa: E402

EX_ARITH = REPO / "prototype" / "examples" / "ex_arith.aion"

# Corpus mixto determinista (clase None en índice 1 → EX_ARITH al cargar).
_CORPUS = [
    "def square(i):\n    return i * i\n",                                    # python
    None,                                                                    # aion
    json.dumps({"ops": [{"op": "add",
                         "src": "@use std/core@1 (add)\n"
                                "fn inc : (i64) -> i64 &{} = add($1, 100)"}]}),
    '{"b": 1, "a": [1, 2, {"c": null}]}',                                    # json
    "Hola, esto es prosa libre sin ningún código fuente.",                   # prose
]


def _pct(sorted_xs, q):
    """Percentil nearest-rank sobre latencias ordenadas (método divulgado)."""
    if not sorted_xs:
        return None
    k = max(0, min(len(sorted_xs) - 1, int(round(q * (len(sorted_xs) - 1)))))
    return sorted_xs[k]


def _stats(lat, t_total):
    s = sorted(lat)
    return {
        "p50_ms": round(_pct(s, 0.50) * 1000, 4),
        "p95_ms": round(_pct(s, 0.95) * 1000, 4),
        "p99_ms": round(_pct(s, 0.99) * 1000, 4),
        "max_ms": round(s[-1] * 1000, 4),
        "mean_ms": round(sum(lat) / len(lat) * 1000, 4),
        "throughput_ops_s": round(len(lat) / t_total, 1),
        "total_s": round(t_total, 2),
    }


def _corpus():
    c = list(_CORPUS)
    c[1] = EX_ARITH.read_text(encoding="utf-8")
    return c


def measure_in_process(n):
    corpus = _corpus()
    lat = []
    t0 = time.perf_counter()
    for i in range(n):
        s = corpus[i % len(corpus)]
        t1 = time.perf_counter()
        verify(s)
        lat.append(time.perf_counter() - t1)
    return _stats(lat, time.perf_counter() - t0)


class _StdioClient:
    """Cliente JSON-RPC line-delimited mínimo (stdlib puro) — MCP real."""

    def __init__(self):
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "aionzero.mcp_server"],
            cwd=str(REPO), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        self._id = 0

    def call(self, method, params=None):
        self._id += 1
        msg = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            msg["params"] = params
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            self.proc.wait(timeout=5)
        except Exception:  # noqa: BLE001
            self.proc.kill()


def measure_mcp_stdio(n):
    c = _StdioClient()
    try:
        c.call("initialize", {"protocolVersion": "2024-11-05",
                              "capabilities": {},
                              "clientInfo": {"name": "ah3-scale", "version": "0"}})
        corpus = _corpus()
        lat = []
        t0 = time.perf_counter()
        for i in range(n):
            s = corpus[i % len(corpus)]
            t1 = time.perf_counter()
            r = c.call("tools/call", {"name": "verify_artifact",
                                      "arguments": {"text": s}})
            assert r["result"]["isError"] is False
            lat.append(time.perf_counter() - t1)
        return _stats(lat, time.perf_counter() - t0)
    finally:
        c.close()


def main():
    ap = argparse.ArgumentParser(description="AH3 — medición de escala (0 API)")
    ap.add_argument("--n-in", type=int, default=10000)
    ap.add_argument("--n-mcp", type=int, default=1000)
    ap.add_argument("--out", default=str(REPO / "experiments" / "robustness"
                                         / "results" / "ah3_scale.json"))
    a = ap.parse_args()

    ip = measure_in_process(a.n_in)
    mcp = measure_mcp_stdio(a.n_mcp)
    expectation_met = ip["p50_ms"] <= 1.0

    stats = {
        "gate": "AH3 (changelog XXXVII) — expectativa direccional p50 in-process "
                "≤ 1 ms (NO tunable; si se viola → divulgar + investigar)",
        "api_calls": 0,
        "n_in_process": a.n_in,
        "n_mcp_stdio": a.n_mcp,
        "corpus": "5 clases deterministas cíclicas (python/aion EX_ARITH/"
                  "ops-json/json/prose)",
        "in_process": ip,
        "mcp_stdio": mcp,
        "mcp_metodologia": "cliente JSON-RPC line-delimited stdlib (subprocess, "
                           "request-response secuencial); latencia lado cliente "
                           "(pipe+parse incluidos) — NO comparable con el p50 "
                           "0.324 ms publicado (procedencia: 39 llamadas del test "
                           "de compatibilidad); SIN umbral (medición, no gate)",
        "percentile_method": "nearest-rank sobre latencias ordenadas",
        "expectation_met": expectation_met,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "reproducibilidad": "determinista: re-ejecutar obtiene el mismo orden de "
                            "magnitud (hardware-dependiente)",
    }
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(json.dumps({"in_process": ip,
                      "mcp_stdio": {k: mcp[k] for k in
                                    ("p50_ms", "p95_ms", "p99_ms",
                                     "throughput_ops_s")},
                      "expectation_met": expectation_met},
                     ensure_ascii=False, indent=2))
    sys.exit(0)


if __name__ == "__main__":
    main()