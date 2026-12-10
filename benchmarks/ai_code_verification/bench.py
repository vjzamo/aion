#!/usr/bin/env python3
"""Latencia de `intake.verify` con metodología explícita (revisión XLIII).

Esto NO mide «precisión». La exactitud de la capa la verifican tests
(`aionzero/test_intake.py` y los goldens diferenciales de `aionzero-rs`). Aquí
se mide TIEMPO, siempre contra la línea base más barata de la biblioteca
estándar que hace el trabajo mínimo equivalente, para que se vea cuánto cuesta
el veredicto de AION y cuánto cuesta «solo lo básico».

Uso:
    python3 benchmarks/ai_code_verification/bench.py           # solo Python
    python3 benchmarks/ai_code_verification/bench.py --rust    # + puerto Rust

Metodología
-----------
- Cargas deterministas: el mismo texto que `aionzero-rs/tests/bench_verify.rs`.
- Calentamiento y luego N iteraciones por carga (N según el tamaño).
- p50 / p90 / p99 sobre las iteraciones; la mediana se usa para comparar.
- Se imprime intérprete, versión y CPU: los números son de ESTA máquina.
  `results/` guarda salidas fechadas TAL COMO SALIERON (redirección de stdout,
  nunca editadas a mano); no se regeneran solas y no son una puerta de CI.
- Una sola ejecución: en una máquina de escritorio compartida las medianas
  varían de una corrida a otra (≈ ±30 % observado en las cargas de Python y
  JSON grandes). Comparar órdenes de magnitud y razones, no el último dígito.
"""
import argparse
import ast
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from aionzero.intake import verify  # noqa: E402

PROSE_LINE = "La capa no finge entender texto libre. Cada artefacto recibe un hash. "
PY_LINE = "def f(x):\n    return x + 1  # comentario\n\n"
JSON_ITEM = ('{"id": 12345, "name": "elementoñ", "score": 0.815, '
             '"tags": ["a", "b"], "ok": true, "meta": null},')


def prose(n):
    return (PROSE_LINE * (n // len(PROSE_LINE) + 1))[:n]


def python_source(n):
    return (PY_LINE * (n // len(PY_LINE) + 1))[:n]


def json_doc(n):
    s = '{"items": ['
    while len(s) < n:
        s += JSON_ITEM
    return s + "{}]}"


# (nombre, texto, línea base «trabajo mínimo» con stdlib, qué hace la línea base)
WORKLOADS = [
    ("prose_39B", "una frase corta de prosa sin estructura",
     lambda t: hashlib.sha256(t.encode("utf-8")).hexdigest(), "sha256 de los bytes"),
    ("json_35B", '{"key": "value", "n": 42, "f": 1.5}', json.loads, "json.loads"),
    ("prose_2KB", prose(2_000),
     lambda t: hashlib.sha256(t.encode("utf-8")).hexdigest(), "sha256 de los bytes"),
    ("prose_20KB", prose(20_000),
     lambda t: hashlib.sha256(t.encode("utf-8")).hexdigest(), "sha256 de los bytes"),
    ("prose_100KB", prose(100_000),
     lambda t: hashlib.sha256(t.encode("utf-8")).hexdigest(), "sha256 de los bytes"),
    ("prose_1MB", prose(1_000_000),
     lambda t: hashlib.sha256(t.encode("utf-8")).hexdigest(), "sha256 de los bytes"),
    ("python_100KB", python_source(100_000), ast.parse, "ast.parse"),
    ("json_100KB", json_doc(100_000), json.loads, "json.loads"),
    ("json_1MB", json_doc(1_000_000), json.loads, "json.loads"),
]


def measure(fn, arg):
    for _ in range(5):
        fn(arg)
    t = time.perf_counter()
    fn(arg)
    one = max(time.perf_counter() - t, 1e-9)
    iters = int(min(200_000, max(20, 0.2 / one)))
    samples = []
    for _ in range(iters):
        t = time.perf_counter()
        fn(arg)
        samples.append((time.perf_counter() - t) * 1e6)
    samples.sort()
    return {"p50": samples[len(samples) // 2], "p90": samples[int(len(samples) * 0.9)],
            "p99": samples[min(len(samples) - 1, int(len(samples) * 0.99))],
            "iters": iters}


def cpu_model():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "desconocida"


def rust_results():
    if not shutil.which("cargo"):
        return None, "cargo no disponible"
    proc = subprocess.run(
        ["cargo", "test", "--release", "--test", "bench_verify", "--", "--ignored",
         "--nocapture"],
        cwd=REPO / "aionzero-rs", capture_output=True, text=True)
    if proc.returncode != 0:
        return None, f"cargo terminó con código {proc.returncode}"
    out = {}
    for line in (proc.stdout + proc.stderr).splitlines():
        parts = line.split("\t")
        if len(parts) == 5 and parts[0] == "BENCH":
            out[parts[1]] = {"bytes": int(parts[2]), "p50": float(parts[3]),
                            "status": parts[4]}
    return out, None if out else "cargo no imprimió medidas"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rust", action="store_true", help="incluye el puerto Rust (requiere cargo)")
    args = ap.parse_args()

    print(f"Python {platform.python_version()} · {cpu_model()} · mediana en µs "
          f"(p50/p90/p99 entre paréntesis)")
    print(f"{'carga':<14}{'bytes':>9}  {'AION verify':>34}  {'línea base (stdlib)':>34}  razón")
    results = {}
    for name, text, baseline, baseline_desc in WORKLOADS:
        a = measure(verify, text)
        b = measure(baseline, text)
        results[name] = {"bytes": len(text.encode("utf-8")), "aion": a, "baseline": b}
        print(f"{name:<14}{len(text.encode('utf-8')):>9}  "
              f"{a['p50']:>10.2f} ({a['p90']:>9.2f}/{a['p99']:>9.2f})  "
              f"{b['p50']:>10.2f} ({b['p90']:>9.2f}/{b['p99']:>9.2f})  "
              f"{a['p50'] / b['p50']:>5.1f}×  [{baseline_desc}]")

    if not args.rust:
        return
    print()
    rust, reason = rust_results()
    if rust is None:
        print(f"Rust: NO MEDIDO ({reason})")
        return
    print(f"{'carga':<14}{'bytes':>9}  {'Rust verify':>12}  {'Python verify':>14}  "
          f"{'Python / Rust':>14}")
    for name, text, _baseline, _desc in WORKLOADS:
        r = rust.get(name)
        py = results[name]["aion"]["p50"]
        if r is None:
            print(f"{name:<14}{'':>9}  {'—':>12}  {py:>14.2f}  (el banco Rust no mide esta carga)")
            continue
        if r["status"] != "verified":
            # Sin hash no hay verificación: el tiempo NO es comparable con Python.
            print(f"{name:<14}{r['bytes']:>9}  {r['p50']:>12.2f}  {py:>14.2f}  "
                  f"no comparable: el puerto Rust devuelve {r['status']} (no verifica)")
            continue
        print(f"{name:<14}{r['bytes']:>9}  {r['p50']:>12.2f}  {py:>14.2f}  {py / r['p50']:>13.1f}×")


if __name__ == "__main__":
    main()
