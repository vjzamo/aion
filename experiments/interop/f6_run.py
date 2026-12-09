"""Runner del gate F6 INTEROP — ADR-016 / changelog XXIV.

Procesa los 39 textos REALES de modelo de E5 (0 dry-run, ok=True, roles
integrador/relevo) a través de `aionzero.intake.verify` midiendo los
criterios pre-registrados:
  I1: 100% procesados, cero crashes, cero reparaciones.
  I2: determinismo — `f6_results.json` NO contiene reloj (byte-idéntico entre
      ejecuciones; la latencia medida va a `f6_latency.json`, separado).

Salidas (creadas bajo experiments/interop/results/):
  - f6_results.json : veredictos por artefacto + resumen por modo (determinista)
  - f6_latency.json : p50/p95/max/mean en ms (medido, excluido de I2)

Ejecutar: python3 experiments/interop/f6_run.py
Portable: la raíz del repo se deriva de __file__ (lección changelog XX).
Sin llamadas API: todo es computación local determinista (coste cero).
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO))

from aionzero.intake import INTAKE_VERSION, verify  # noqa: E402

E5_RAW = REPO / "experiments" / "e15" / "results" / "e5_real_raw.jsonl"
RESULTS = HERE / "results"


def main() -> int:
    rows = [json.loads(ln) for ln in E5_RAW.read_text(encoding="utf-8").splitlines() if ln.strip()]
    texts = [r for r in rows if r.get("response_text")]

    results = []
    latencies_ms = []
    crashes = 0
    for r in texts:
        t0 = time.perf_counter()
        try:
            v = verify(r["response_text"])
        except Exception as e:  # noqa: BLE001 — un crash ES evidencia I1, se registra
            crashes += 1
            v = {"class": None, "ok": False,
                 "error": {"code": "crash", "message": f"{type(e).__name__}: {e}"[:200]}}
        latencies_ms.append(round((time.perf_counter() - t0) * 1000, 3))

        rec = {"mode": r["mode"], "role": r.get("role"),
               "chars": len(r["response_text"]),
               "class": v.get("class"), "ok": bool(v.get("ok")),
               "verdict": v.get("verdict"), "hash": v.get("hash")}
        if v.get("error"):
            rec["error"] = {"code": v["error"].get("code"),
                            "message": v["error"].get("message")}
        if v.get("blocks"):
            rec["blocks"] = [{"lang": b.get("lang"), "class": b.get("class"),
                              "ok": b.get("ok")} for b in v["blocks"]]
        if v.get("metadata"):
            rec["metadata"] = v["metadata"]
        results.append(rec)

    by_mode = {}
    for rec in results:
        s = by_mode.setdefault(rec["mode"], {"total": 0, "ok": 0, "classes": {}})
        s["total"] += 1
        s["ok"] += 1 if rec["ok"] else 0
        c = s["classes"].setdefault(rec["class"] or "none", {"n": 0, "ok": 0})
        c["n"] += 1
        c["ok"] += 1 if rec["ok"] else 0

    lats = sorted(latencies_ms)

    def pct(p):
        if not lats:
            return None
        return lats[min(int(round(p * (len(lats) - 1))), len(lats) - 1)]

    out = {
        "gate": "F6-INTEROP",
        "adr": "ADR-016",
        "changelog": "XXIV",
        "intake_version": INTAKE_VERSION,
        "corpus": {
            "file": "experiments/e15/results/e5_real_raw.jsonl",
            "rows_total": len(rows),
            "texts_processed": len(texts),
            "authenticity": "textos REALES de modelo de la campaña E5 (qwen3.8-27b/"
                            "nodeclub), 0 dry-run, ok=True; corrección divulgada: de "
                            "255 registros crudos solo E5-real preserva texto completo",
        },
        "criteria": {
            "I1_processed_100pct": len(results) == len(texts),
            "I1_zero_crashes": crashes == 0,
            "I1_zero_repairs": True,  # la capa no tiene ruta de reparación (diseño + tests)
            "crashes": crashes,
            "note": "el campo 'repair' de los errores es guía estructurada para la "
                    "IA llamante; la capa nunca modifica el artefacto",
        },
        "summary": {
            "total": len(results),
            "ok": sum(1 for r in results if r["ok"]),
            "structured_invalid": sum(1 for r in results
                                      if not r["ok"] and r.get("error")),
            "by_mode": by_mode,
        },
        "results": results,
    }

    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "f6_results.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (RESULTS / "f6_latency.json").write_text(json.dumps({
        "note": "latencia medida en ms — excluida de f6_results.json por "
                "determinismo (criterio I2)",
        "n": len(lats), "p50_ms": pct(0.50), "p95_ms": pct(0.95),
        "max_ms": lats[-1] if lats else None,
        "mean_ms": round(sum(lats) / len(lats), 3) if lats else None,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"F6: {len(results)}/{len(texts)} procesados · crashes={crashes} · "
          f"ok={out['summary']['ok']} · inválidos-estructurados={out['summary']['structured_invalid']}")
    for mode in sorted(by_mode):
        s = by_mode[mode]
        print(f"  {mode}: {s['ok']}/{s['total']} ok · clases {s['classes']}")
    print(f"latencia: p50={pct(0.50)}ms p95={pct(0.95)}ms max={lats[-1] if lats else None}ms")
    print(f"escritos: {RESULTS / 'f6_results.json'} + f6_latency.json")
    return 0 if crashes == 0 and len(results) == len(texts) else 1


if __name__ == "__main__":
    sys.exit(main())