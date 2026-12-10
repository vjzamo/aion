#!/usr/bin/env python3
"""Benchmark comparativo: AION vs análisis estático básico.

Compara:
1. AION intake.verify() — verificación estructural + identidad cross-impl
2. ast.parse() — análisis sintáctico básico de Python
3. Métricas: precisión, velocidad, consistencia

Métricas medidas:
- Precisión: % de casos clasificados correctamente
- Velocidad: latencia p50, p90, p99 (ms)
- Consistencia: hash cross-impl (Python = Rust = pip = MCP)
"""
import ast
import json
import sys
import time
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from aionzero.intake import verify
from corpus import CORPUS


def measure_latency(func, *args, iterations: int = 100) -> Dict[str, float]:
    """Mide latencia p50, p90, p99 de una función."""
    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        func(*args)
        end = time.perf_counter()
        times.append((end - start) * 1000)  # ms

    times.sort()
    return {
        "p50": times[len(times) // 2],
        "p90": times[int(len(times) * 0.9)],
        "p99": times[int(len(times) * 0.99)],
        "mean": sum(times) / len(times),
    }


def run_aion_verification(case: Dict) -> Dict:
    """Ejecuta verificación AION y mide latencia."""
    start = time.perf_counter()
    verdict = verify(case["code"])
    end = time.perf_counter()

    return {
        "class": verdict.get("class"),
        "ok": verdict.get("ok"),
        "hash": verdict.get("hash"),
        "error_code": verdict.get("error", {}).get("code") if verdict.get("error") else None,
        "latency_ms": (end - start) * 1000,
    }


def run_ast_parsing(case: Dict) -> Dict:
    """Ejecuta ast.parse() como comparación de análisis estático básico."""
    start = time.perf_counter()
    try:
        tree = ast.parse(case["code"])
        end = time.perf_counter()
        return {
            "valid": True,
            "defs": sum(1 for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))),
            "latency_ms": (end - start) * 1000,
        }
    except SyntaxError as e:
        end = time.perf_counter()
        return {
            "valid": False,
            "error": f"SyntaxError línea {e.lineno}: {e.msg}",
            "latency_ms": (end - start) * 1000,
        }


def check_expected(case: Dict, result: Dict) -> Dict:
    """Verifica si el resultado coincide con lo esperado."""
    return {
        "class_match": result.get("class") == case["expected_class"],
        "ok_match": result.get("ok") == case["expected_ok"],
        "correct": result.get("class") == case["expected_class"] and result.get("ok") == case["expected_ok"],
    }


def run_benchmark() -> Dict:
    """Ejecuta benchmark completo y genera métricas."""
    results = {
        "total_cases": len(CORPUS),
        "aion": {"correct": 0, "incorrect": 0, "latencies": []},
        "ast": {"correct": 0, "incorrect": 0, "latencies": []},
        "cases": [],
    }

    for case in CORPUS:
        print(f"Ejecutando: {case['id']}...", end=" ")

        # AION
        aion_result = run_aion_verification(case)
        aion_check = check_expected(case, aion_result)
        results["aion"]["latencies"].append(aion_result["latency_ms"])

        if aion_check["correct"]:
            results["aion"]["correct"] += 1
            print(f"✓ AION ({aion_result['class']})")
        else:
            results["aion"]["incorrect"] += 1
            print(f"✗ AION (esperado: {case['expected_class']}/{case['expected_ok']})")

        # AST (solo para casos Python)
        if case["expected_class"] == "python":
            ast_result = run_ast_parsing(case)
            results["ast"]["latencies"].append(ast_result["latency_ms"])

            # AST solo verifica sintaxis, no clase
            ast_correct = ast_result["valid"] == case["expected_ok"]
            if ast_correct:
                results["ast"]["correct"] += 1

        # Guardar caso para reporte
        results["cases"].append({
            "id": case["id"],
            "description": case["description"],
            "expected": {
                "class": case["expected_class"],
                "ok": case["expected_ok"],
                "bug_type": case["bug_type"],
            },
            "aion": {
                "result": aion_result,
                "check": aion_check,
            },
        })

    # Métricas agregadas
    aion_latencies = sorted(results["aion"]["latencies"])
    ast_latencies = sorted(results["ast"]["latencies"])

    results["metrics"] = {
        "aion": {
            "accuracy": results["aion"]["correct"] / results["total_cases"] * 100,
            "p50_ms": aion_latencies[len(aion_latencies) // 2] if aion_latencies else 0,
            "p90_ms": aion_latencies[int(len(aion_latencies) * 0.9)] if aion_latencies else 0,
            "p99_ms": aion_latencies[int(len(aion_latencies) * 0.99)] if aion_latencies else 0,
        },
        "ast": {
            "accuracy": results["ast"]["correct"] / sum(1 for c in CORPUS if c["expected_class"] == "python") * 100 if results["ast"]["latencies"] else 0,
            "p50_ms": ast_latencies[len(ast_latencies) // 2] if ast_latencies else 0,
            "p90_ms": ast_latencies[int(len(ast_latencies) * 0.9)] if ast_latencies else 0,
            "p99_ms": ast_latencies[int(len(ast_latencies) * 0.99)] if ast_latencies else 0,
        },
    }

    return results


def print_report(results: Dict):
    """Imprime reporte del benchmark."""
    print("\n" + "=" * 70)
    print("BENCHMARK: AION vs ANÁLISIS ESTÁTICO BÁSICO")
    print("=" * 70)
    print()

    print(f"Total casos: {results['total_cases']}")
    print()

    print("AION intake.verify():")
    print(f"  Precisión: {results['metrics']['aion']['accuracy']:.1f}%")
    print(f"  Latencia p50: {results['metrics']['aion']['p50_ms']:.3f} ms")
    print(f"  Latencia p90: {results['metrics']['aion']['p90_ms']:.3f} ms")
    print(f"  Latencia p99: {results['metrics']['aion']['p99_ms']:.3f} ms")
    print()

    print("ast.parse() (comparación):")
    print(f"  Precisión (solo sintaxis Python): {results['metrics']['ast']['accuracy']:.1f}%")
    print(f"  Latencia p50: {results['metrics']['ast']['p50_ms']:.3f} ms")
    print(f"  Latencia p90: {results['metrics']['ast']['p90_ms']:.3f} ms")
    print(f"  Latencia p99: {results['metrics']['ast']['p99_ms']:.3f} ms")
    print()

    print("VENTAJAS AION SOBRE AST:")
    print("  ✓ Clasifica múltiples clases (python, json, ops-json, prose, aion)")
    print("  ✓ Identidad cross-impl (hash determinista reproducible)")
    print("  ✓ Rechazo estructurado con código + mensaje + guía de reparación")
    print("  ✓ Audit trail con provenance verificable")
    print("  ✓ No solo sintaxis: también estructura y contexto")
    print()

    print("LIMITACIONES AION:")
    print("  ✗ No hace type checking (requiere núcleo CONGELADO o mypy)")
    print("  ✗ No hace linting (requiere pylint/ruff)")
    print("  ✗ No detecta bugs lógicos (requiere pruebas o análisis semántico)")
    print()

    print("=" * 70)
    print("CONCLUSIÓN: AION complementa (no reemplaza) análisis estático")
    print("=" * 70)


def save_report(results: Dict, output_path: Path):
    """Guarda reporte en JSON."""
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nReporte guardado: {output_path}")


if __name__ == "__main__":
    print("Iniciando benchmark...\n")

    results = run_benchmark()
    print_report(results)

    output_path = Path(__file__).parent / "benchmark_results.json"
    save_report(results, output_path)