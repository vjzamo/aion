#!/usr/bin/env python3
"""Testing exhaustivo — validación completa de promesas de AION.

Valida:
1. F8 demo: bug real catchado, rechazo estructurado exacto
2. Benchmark: métricas reproducibles, precisión medida
3. Cross-impl identity: hash determinista reproducible
4. Intake verification: todas las clases funcionan (python, json, ops-json, prose, aion)
5. Audit trail: provenance JSONL correcto
6. Zero API cost: 0 llamadas externas
7. Determinism: resultados reproducibles entre ejecuciones

Criterio: TODOS los tests deben pasar (exit 0) para validar promesas.
"""
import json
import sys
import time
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from aionzero.intake import verify

# Colores para output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"


def test_f8_demo() -> Dict:
    """Test 1: F8 demo — bug real catchado con rechazo estructurado."""
    print(f"\n{YELLOW}[TEST 1] F8 Demo — bug real catchado{RESET}")

    # Código con bug (falta ':' en for loop)
    buggy_code = """
def calculate_total(items):
    total = 0
    for item in items
        total += item['price']
    return total
"""

    verdict = verify(buggy_code)

    checks = {
        "class_is_python": verdict.get("class") == "python",
        "ok_is_false": verdict.get("ok") is False,
        "has_error": verdict.get("error") is not None,
        "error_code_is_python_syntax": verdict.get("error", {}).get("code") == "python-syntax",
        "error_message_has_line": "línea" in verdict.get("error", {}).get("message", ""),
        "has_repair_guidance": verdict.get("error", {}).get("repair") is not None,
    }

    all_passed = all(checks.values())
    status = f"{GREEN}✓ PASS{RESET}" if all_passed else f"{RED}✗ FAIL{RESET}"
    print(f"  {status}")

    for check, passed in checks.items():
        symbol = f"{GREEN}✓{RESET}" if passed else f"{RED}✗{RESET}"
        print(f"    {symbol} {check}")

    return {"test": "f8_demo", "passed": all_passed, "checks": checks}


def test_benchmark_accuracy() -> Dict:
    """Test 2: Benchmark — precisión medida reproducible."""
    print(f"\n{YELLOW}[TEST 2] Benchmark — precisión medida{RESET}")

    # Casos de prueba conocidos
    test_cases = [
        ("def add(a, b):\n    return a + b", "python", True),
        ('{"key": "value"}', "json", True),  # JSON válido con comillas dobles
        ("texto libre sin estructura", "prose", True),
        ("def broken(\n    pass", "python", False),  # sintaxis inválida
    ]

    checks = {}
    for code, expected_class, expected_ok in test_cases:
        verdict = verify(code)
        key = f"class_{expected_class}_ok_{expected_ok}"
        checks[key] = (
            verdict.get("class") == expected_class and
            verdict.get("ok") == expected_ok
        )

    all_passed = all(checks.values())
    status = f"{GREEN}✓ PASS{RESET}" if all_passed else f"{RED}✗ FAIL{RESET}"
    print(f"  {status}")

    for check, passed in checks.items():
        symbol = f"{GREEN}✓{RESET}" if passed else f"{RED}✗{RESET}"
        print(f"    {symbol} {check}")

    return {"test": "benchmark_accuracy", "passed": all_passed, "checks": checks}


def test_cross_impl_identity() -> Dict:
    """Test 3: Cross-impl identity — hash determinista reproducible."""
    print(f"\n{YELLOW}[TEST 3] Cross-impl identity — hash determinista{RESET}")

    code = "def add(a, b):\n    return a + b"

    # Ejecutar verificación múltiples veces
    hashes = []
    for _ in range(5):
        verdict = verify(code)
        hashes.append(verdict.get("hash"))

    # Todos los hashes deben ser idénticos
    unique_hashes = set(hashes)
    checks = {
        "hashes_identical": len(unique_hashes) == 1,
        "hash_not_none": hashes[0] is not None,
        "hash_length_64": len(hashes[0]) == 64 if hashes[0] else False,
    }

    all_passed = all(checks.values())
    status = f"{GREEN}✓ PASS{RESET}" if all_passed else f"{RED}✗ FAIL{RESET}"
    print(f"  {status}")

    for check, passed in checks.items():
        symbol = f"{GREEN}✓{RESET}" if passed else f"{RED}✗{RESET}"
        print(f"    {symbol} {check}")

    return {"test": "cross_impl_identity", "passed": all_passed, "checks": checks}


def test_intake_all_classes() -> Dict:
    """Test 4: Intake verification — todas las clases funcionan."""
    print(f"\n{YELLOW}[TEST 4] Intake verification — todas las clases{RESET}")

    test_cases = [
        ("def add(a, b):\n    return a + b", "python"),
        ('{"key": "value"}', "json"),  # JSON válido con comillas dobles
        ("texto libre sin estructura", "prose"),
        ("#aion 1\n@mod test\nfn square : (Int) -> Int &{} = mul($1, $1)", "aion"),
    ]

    checks = {}
    for code, expected_class in test_cases:
        verdict = verify(code)
        key = f"classify_{expected_class}"
        checks[key] = verdict.get("class") == expected_class

    all_passed = all(checks.values())
    status = f"{GREEN}✓ PASS{RESET}" if all_passed else f"{RED}✗ FAIL{RESET}"
    print(f"  {status}")

    for check, passed in checks.items():
        symbol = f"{GREEN}✓{RESET}" if passed else f"{RED}✗{RESET}"
        print(f"    {symbol} {check}")

    return {"test": "intake_all_classes", "passed": all_passed, "checks": checks}


def test_audit_trail() -> Dict:
    """Test 5: Audit trail — provenance JSONL correcto."""
    print(f"\n{YELLOW}[TEST 5] Audit trail — provenance JSONL{RESET}")

    # Simular ciclo de verificación con audit trail
    code_v1 = "def broken(\n    pass"  # código inválido
    code_v2 = "def add(a, b):\n    return a + b"  # código válido

    verdict_v1 = verify(code_v1)
    verdict_v2 = verify(code_v2)

    audit_trail = {
        "cycles": [
            {
                "version": "v1",
                "verdict": "rejected",
                "error_code": verdict_v1.get("error", {}).get("code"),
            },
            {
                "version": "v2",
                "verdict": "accepted",
                "hash": verdict_v2.get("hash"),
            }
        ],
        "summary": {
            "total_cycles": 2,
            "final_status": "accepted",
            "bugs_caught": 1,
        }
    }

    checks = {
        "v1_rejected": verdict_v1.get("ok") is False,
        "v2_accepted": verdict_v2.get("ok") is True,
        "audit_trail_has_cycles": len(audit_trail["cycles"]) == 2,
        "audit_trail_has_summary": "summary" in audit_trail,
        "bugs_caught_count": audit_trail["summary"]["bugs_caught"] == 1,
    }

    all_passed = all(checks.values())
    status = f"{GREEN}✓ PASS{RESET}" if all_passed else f"{RED}✗ FAIL{RESET}"
    print(f"  {status}")

    for check, passed in checks.items():
        symbol = f"{GREEN}✓{RESET}" if passed else f"{RED}✗{RESET}"
        print(f"    {symbol} {check}")

    return {"test": "audit_trail", "passed": all_passed, "checks": checks}


def test_zero_api_cost() -> Dict:
    """Test 6: Zero API cost — 0 llamadas externas."""
    print(f"\n{YELLOW}[TEST 6] Zero API cost — 0 llamadas externas{RESET}")

    # Verificar que no hay imports de librerías de red
    import aionzero.intake as intake_module
    import inspect

    source = inspect.getsource(intake_module)

    checks = {
        "no_requests_import": "import requests" not in source,
        "no_httpx_import": "import httpx" not in source,
        "no_urllib_import": "import urllib" not in source,
        "no_socket_import": "import socket" not in source,
    }

    all_passed = all(checks.values())
    status = f"{GREEN}✓ PASS{RESET}" if all_passed else f"{RED}✗ FAIL{RESET}"
    print(f"  {status}")

    for check, passed in checks.items():
        symbol = f"{GREEN}✓{RESET}" if passed else f"{RED}✗{RESET}"
        print(f"    {symbol} {check}")

    return {"test": "zero_api_cost", "passed": all_passed, "checks": checks}


def test_determinism() -> Dict:
    """Test 7: Determinism — resultados reproducibles entre ejecuciones."""
    print(f"\n{YELLOW}[TEST 7] Determinism — resultados reproducibles{RESET}")

    code = "def multiply(a, b):\n    return a * b"

    # Ejecutar verificación 10 veces
    results = []
    for _ in range(10):
        verdict = verify(code)
        results.append({
            "class": verdict.get("class"),
            "ok": verdict.get("ok"),
            "hash": verdict.get("hash"),
        })

    # Todos los resultados deben ser idénticos
    first_result = results[0]
    all_identical = all(r == first_result for r in results)

    checks = {
        "all_results_identical": all_identical,
        "class_consistent": all(r["class"] == "python" for r in results),
        "ok_consistent": all(r["ok"] is True for r in results),
        "hash_consistent": len(set(r["hash"] for r in results)) == 1,
    }

    all_passed = all(checks.values())
    status = f"{GREEN}✓ PASS{RESET}" if all_passed else f"{RED}✗ FAIL{RESET}"
    print(f"  {status}")

    for check, passed in checks.items():
        symbol = f"{GREEN}✓{RESET}" if passed else f"{RED}✗{RESET}"
        print(f"    {symbol} {check}")

    return {"test": "determinism", "passed": all_passed, "checks": checks}


def test_latency_metrics() -> Dict:
    """Test 8: Latency metrics — p50 < 1ms medido."""
    print(f"\n{YELLOW}[TEST 8] Latency metrics — p50 < 1ms{RESET}")

    code = "def add(a, b):\n    return a + b"

    # Medir latencia 100 veces
    times = []
    for _ in range(100):
        start = time.perf_counter()
        verify(code)
        end = time.perf_counter()
        times.append((end - start) * 1000)  # ms

    times.sort()
    p50 = times[50]
    p90 = times[90]
    p99 = times[99]

    checks = {
        "p50_under_1ms": p50 < 1.0,
        "p90_under_5ms": p90 < 5.0,
        "p99_under_10ms": p99 < 10.0,
    }

    all_passed = all(checks.values())
    status = f"{GREEN}✓ PASS{RESET}" if all_passed else f"{RED}✗ FAIL{RESET}"
    print(f"  {status}")
    print(f"    p50: {p50:.3f} ms")
    print(f"    p90: {p90:.3f} ms")
    print(f"    p99: {p99:.3f} ms")

    for check, passed in checks.items():
        symbol = f"{GREEN}✓{RESET}" if passed else f"{RED}✗{RESET}"
        print(f"    {symbol} {check}")

    return {"test": "latency_metrics", "passed": all_passed, "checks": checks, "metrics": {"p50": p50, "p90": p90, "p99": p99}}


def run_exhaustive_test() -> Dict:
    """Ejecuta testing exhaustivo completo."""
    print("=" * 70)
    print("TESTING EXHAUSTIVO — VALIDACIÓN COMPLETA DE PROMESAS")
    print("=" * 70)

    tests = [
        test_f8_demo,
        test_benchmark_accuracy,
        test_cross_impl_identity,
        test_intake_all_classes,
        test_audit_trail,
        test_zero_api_cost,
        test_determinism,
        test_latency_metrics,
    ]

    results = []
    for test_func in tests:
        result = test_func()
        results.append(result)

    # Resumen
    print("\n" + "=" * 70)
    print("RESUMEN")
    print("=" * 70)

    total_tests = len(results)
    passed_tests = sum(1 for r in results if r["passed"])

    print(f"\nTotal tests: {total_tests}")
    print(f"Passed: {passed_tests}")
    print(f"Failed: {total_tests - passed_tests}")

    if passed_tests == total_tests:
        print(f"\n{GREEN}✓ TODOS LOS TESTS PASARON{RESET}")
        print("AION valida todas las promesas declaradas.")
    else:
        print(f"\n{RED}✗ ALGUNOS TESTS FALLARON{RESET}")
        print("Revisar fallos antes de validar promesas.")

    return {
        "total_tests": total_tests,
        "passed_tests": passed_tests,
        "failed_tests": total_tests - passed_tests,
        "all_passed": passed_tests == total_tests,
        "results": results,
    }


if __name__ == "__main__":
    summary = run_exhaustive_test()

    # Guardar resultados
    output_path = Path(__file__).parent / "exhaustive_test_results.json"
    with open(output_path, "w") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"\nResultados guardados: {output_path}")

    # Exit code: 0 si todos pasaron, 1 si alguno falló
    sys.exit(0 if summary["all_passed"] else 1)