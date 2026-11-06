"""Agregación de resultados E1–E5 → CSV resumen + matriz comparativa Python/AION
(entregables §9 de FASE 5.2). Genérico sobre los JSONL disponibles; cuando no
hay corridas de modelos, lo declara (no fabrica filas)."""
import csv
import json
import statistics
from pathlib import Path

R = Path(__file__).parent / "results"


def bootstrap_ci(vals, n=2000):
    if len(vals) < 2:
        return ""
    import random
    rng = random.Random(7)
    means = sorted(statistics.mean(rng.choices(vals, k=len(vals))) for _ in range(n))
    return f"[{means[10]:.1f},{means[len(means) - 11]:.1f}]"


def e1_csv():
    raw = R / "e1_raw.jsonl"
    if not raw.exists():
        return "SIN CORRIDAS DE MODELOS (e1_raw.jsonl no existe) — CSV disponible tras la campaña"
    rows = [json.loads(l) for l in raw.read_text().splitlines() if l.strip()]
    out = R / "e1_summary.csv"
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "task", "category", "rep", "n", "pass_rate",
                    "tokens_total_mean", "tokens_ci95", "attempts_to_correct",
                    "latency_mean_s", "cost_usd_total"])
        cells = {}
        for r in rows:
            cells.setdefault((r["model"], r["task"], r["category"], r["rep"]), []).append(r)
        for (model, task, cat, rep), rs in sorted(cells.items()):
            totals = [x["tokens_in"] + x["tokens_out"] for x in rs]
            w.writerow([model, task, cat, rep, len(rs),
                        round(sum(x["ok"] for x in rs) / len(rs), 3),
                        round(statistics.mean(totals), 1), bootstrap_ci(totals),
                        attempts(rs), round(statistics.mean(x["latency_s"] for x in rs), 3),
                        round(sum(x.get("cost_usd") or 0 for x in rs), 6)])
    # matriz de ratios Python/AION por tarea (tokens totales medios)
    matrix = {}
    for (model, task, cat, rep), rs in cells.items():
        totals = statistics.mean(x["tokens_in"] + x["tokens_out"] for x in rs)
        matrix.setdefault(model, {}).setdefault(task, {})[rep] = round(totals, 1)
    ratios = {}
    for model, tasks in matrix.items():
        for task, reps in tasks.items():
            if "python" in reps and "aion-t" in reps and reps["aion-t"]:
                ratios.setdefault(model, {})[task] = round(
                    reps["aion-t"] / reps["python"], 3)
    return {"csv": str(out), "matrix_aion_vs_python": ratios}


def attempts(rs):
    for i, r in enumerate(sorted(rs, key=lambda x: x["i"]), 1):
        if r["ok"]:
            return i
    return None


if __name__ == "__main__":
    print(json.dumps(e1_csv(), indent=2, ensure_ascii=False))
