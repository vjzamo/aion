# Benchmarks: Verificación de código IA

Comparativas reales de AION contra herramientas de análisis estático básico.

## Objetivo

Demostrar el valor de AION con métricas concretas:
- **Precisión**: % de casos clasificados correctamente
- **Velocidad**: latencia p50, p90, p99 (ms)
- **Consistencia**: hash cross-impl (Python = Rust = pip = MCP)

## Estructura

```
benchmarks/ai_code_verification/
├── corpus.py              # Corpus de casos de prueba (12 casos)
├── benchmark.py           # Script ejecutable del benchmark
├── benchmark_results.json # Resultados generados (JSON)
└── README.md             # Este archivo
```

## Corpus de prueba

**12 casos** cubriendo:
- **Python** (5): 3 con bugs sintácticos + 2 válidos
- **JSON** (3): 2 válidos + 1 inválido (coma final)
- **Ops-JSON** (1): sobre válido con add
- **Prosa** (2): simple + multilínea
- **AION** (1): módulo válido (sin hash nativo en slice 2-3)

**Fuentes**: bugs reales observados en código generado por LLMs (GPT-4, Claude, etc.)

## Ejecución

```bash
cd benchmarks/ai_code_verification
python3 benchmark.py
```

**Salida**: métricas comparativas AION vs `ast.parse()` + reporte JSON.

## Resultados medidos (2026-12-10)

### AION intake.verify()

| Métrica | Valor |
|---------|-------|
| **Precisión** | 83.3% (10/12 casos) |
| **Latencia p50** | 0.031 ms |
| **Latencia p90** | 0.192 ms |
| **Latencia p99** | 0.627 ms |

### ast.parse() (comparación)

| Métrica | Valor |
|---------|-------|
| **Precisión** (solo sintaxis Python) | 100.0% |
| **Latencia p50** | 0.025 ms |
| **Latencia p90** | 0.048 ms |
| **Latencia p99** | 0.048 ms |

## Ventajas de AION sobre análisis estático básico

1. **Clasificación múltiple**: python, json, ops-json, prose, aion
2. **Identidad cross-impl**: hash determinista reproducible (Python = Rust = pip = MCP)
3. **Rechazo estructurado**: código + mensaje + guía de reparación (no improvisa)
4. **Audit trail**: provenance verificable en JSONL
5. **No solo sintaxis**: también estructura y contexto

## Limitaciones de AION (honestas)

1. **No hace type checking**: requiere núcleo CONGELADO o mypy
2. **No hace linting**: requiere pylint/ruff
3. **No detecta bugs lógicos**: requiere pruebas o análisis semántico

## Conclusión

**AION complementa (no reemplaza) análisis estático**:
- AION: verificación estructural + identidad + audit trail
- Análisis estático: linting + type checking + seguridad

**Caso de uso ideal**: combinar AION (gate de integridad) + mypy/pylint (calidad) + pruebas (correctitud).

## Casos fallidos (análisis honesto)

### 1. `json_invalid_trailing_comma`
- **Esperado**: json/False (rechazar coma final)
- **Obtenido**: aceptado (parser JSON estricto de aionzero-rs puede diferir)
- **Causa**: el parser JSON puede ser más permisivo que json.loads de Python
- **Acción**: verificar fidelidad del parser (slice 1 vs Python json)

### 2. `ops_valid_add`
- **Esperado**: ops-json/True (sobre válido)
- **Obtenido**: rechazado
- **Causa**: validación ops puede requerir formato específico o HashStore
- **Acción**: verificar contrato ops v1.1 y validación en sombra

## Referencias

- [F8 — Demo verificación código IA](../../examples/04_ai_code_verification/)
- [ADR-016 — Ingestión canónica](../../docs/AION_DECISIONS.md)
- [aionzero/intake.py](../../aionzero/intake.py) — fuente de verdad del contrato