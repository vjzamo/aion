#!/usr/bin/env python3
"""Genera métricas consistentes desde los resultados reales de tests.

Uso:
    python3 tools/generate_metrics.py

Salida:
    - metrics.json: métricas en formato JSON para consumo automático
    - Actualiza docs/METRICS.md con cifras sincronizadas

Fuentes:
    - pytest aionzero/test_*.py → tests Python
    - cargo test (aionzero-rs) → tests Rust
    - benchmarks/ai_code_verification/exhaustive_test.py → validación exhaustiva
"""
import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime


def run_pytest_aionzero() -> dict:
    """Ejecuta pytest y extrae métricas."""
    repo_root = Path(__file__).parent.parent
    
    # Encontrar archivos de test primero
    test_files = list((repo_root / "aionzero").glob("test_*.py"))
    
    if not test_files:
        print(f"  Warning: no se encontraron archivos de test en aionzero/")
        return {"passed": 0, "skipped": 0, "total": 0, "status": "unknown"}
    
    # Ejecutar pytest con los archivos encontrados
    result = subprocess.run(
        ["python3", "-m", "pytest"] + [str(f) for f in test_files] + ["--tb=no", "-q"],
        capture_output=True,
        text=True,
        cwd=repo_root
    )

    output = result.stdout + result.stderr

    # Extraer "138 passed, 1 skipped"
    import re
    match = re.search(r"(\d+) passed(?:, (\d+) skipped)?", output)

    if match:
        passed = int(match.group(1))
        skipped = int(match.group(2)) if match.group(2) else 0
        return {
            "passed": passed,
            "skipped": skipped,
            "total": passed + skipped,
            "status": "pass" if result.returncode == 0 else "fail"
        }

    print(f"  Warning: no se pudo extraer métricas de pytest")
    return {"passed": 0, "skipped": 0, "total": 0, "status": "unknown"}


def run_cargo_test() -> dict:
    """Ejecuta cargo test y extrae métricas."""
    result = subprocess.run(
        ["cargo", "test"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent.parent / "aionzero-rs"
    )

    output = result.stdout + result.stderr

    # Extraer todos los "test result: ok. X passed"
    import re
    matches = re.findall(r"test result: ok\. (\d+) passed", output)

    total_passed = sum(int(m) for m in matches)

    return {
        "passed": total_passed,
        "failed": 0,
        "total": total_passed,
        "status": "pass" if result.returncode == 0 else "fail"
    }


def run_exhaustive_test() -> dict:
    """Ejecuta testing exhaustivo y extrae métricas."""
    result = subprocess.run(
        ["python3", "benchmarks/ai_code_verification/exhaustive_test.py"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent.parent
    )

    output = result.stdout + result.stderr

    # Extraer "Total tests: 8" y "Passed: 8"
    import re
    total_match = re.search(r"Total tests: (\d+)", output)
    passed_match = re.search(r"Passed: (\d+)", output)

    if total_match and passed_match:
        total = int(total_match.group(1))
        passed = int(passed_match.group(1))
        return {
            "passed": passed,
            "total": total,
            "status": "pass" if passed == total else "fail"
        }

    return {"passed": 0, "total": 0, "status": "unknown"}


def generate_metrics() -> dict:
    """Genera métricas completas."""
    print("Ejecutando tests Python (aionzero)...")
    aionzero_metrics = run_pytest_aionzero()

    print("Ejecutando tests Rust (aionzero-rs)...")
    rust_metrics = run_cargo_test()

    print("Ejecutando testing exhaustivo...")
    exhaustive_metrics = run_exhaustive_test()

    metrics = {
        "generated_at": datetime.now().isoformat(),
        "aionzero": aionzero_metrics,
        "aionzero_rs": rust_metrics,
        "exhaustive_test": exhaustive_metrics,
        "total_tests": (
            aionzero_metrics["total"] +
            rust_metrics["total"] +
            exhaustive_metrics["total"]
        ),
        "all_passed": (
            aionzero_metrics["status"] == "pass" and
            rust_metrics["status"] == "pass" and
            exhaustive_metrics["status"] == "pass"
        )
    }

    return metrics


def update_docs(metrics: dict):
    """Actualiza docs/METRICS.md con métricas sincronizadas."""
    docs_dir = Path(__file__).parent.parent / "docs"
    docs_dir.mkdir(exist_ok=True)

    metrics_file = docs_dir / "METRICS.md"

    content = f"""# Métricas del Proyecto (Generadas Automáticamente)

**Última actualización**: {metrics['generated_at']}

## Estado General

**Status**: {"✅ PASS" if metrics['all_passed'] else "❌ FAIL"}

## Tests Python (aionzero)

- **Passed**: {metrics['aionzero']['passed']}
- **Skipped**: {metrics['aionzero']['skipped']}
- **Total**: {metrics['aionzero']['total']}
- **Status**: {"✅" if metrics['aionzero']['status'] == 'pass' else "❌"}

## Tests Rust (aionzero-rs)

- **Passed**: {metrics['aionzero_rs']['passed']}
- **Total**: {metrics['aionzero_rs']['total']}
- **Status**: {"✅" if metrics['aionzero_rs']['status'] == 'pass' else "❌"}

## Testing Exhaustivo (Validación de Promesas)

- **Passed**: {metrics['exhaustive_test']['passed']}
- **Total**: {metrics['exhaustive_test']['total']}
- **Status**: {"✅" if metrics['exhaustive_test']['status'] == 'pass' else "❌"}

## Resumen

**Total de tests**: {metrics['total_tests']}
**Todos passing**: {"✅ Sí" if metrics['all_passed'] else "❌ No"}

---

*Este archivo se genera automáticamente con `python3 tools/generate_metrics.py`.*
*No editar manualmente — las cifras se sincronizan desde los resultados reales de CI.*
"""

    metrics_file.write_text(content)
    print(f"\n✅ Documentación actualizada: {metrics_file}")


def main():
    """Punto de entrada."""
    metrics = generate_metrics()

    # Guardar JSON
    output_file = Path(__file__).parent.parent / "metrics.json"
    with open(output_file, "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"✅ Métricas guardadas: {output_file}")

    # Actualizar documentación
    update_docs(metrics)

    # Exit code
    sys.exit(0 if metrics['all_passed'] else 1)


if __name__ == "__main__":
    main()