# AION — Verificación criptográfica de código generado por IA

**ES** · [EN](README.en.md)

[![CI](https://github.com/vjzamo/aion/actions/workflows/ci.yml/badge.svg)](https://github.com/vjzamo/aion/actions/workflows/ci.yml) · [![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE) · [![Python ≥3.12](https://img.shields.io/badge/python-3.12%2B-blue)](pyproject.toml) · [![dependencies: zero](https://img.shields.io/badge/dependencies-zero-brightgreen)](pyproject.toml)

## El problema (30 segundos)

Cuando una IA genera código, hoy no puedes demostrar:
- ❌ Qué IA generó qué código
- ❌ Si el código es canónico y verificable
- ❌ Si coincide con lo que se revisó
- ❌ Si tiene bugs estructurales

**AION resuelve esto con identidad criptográfica verificada**: cada artefacto recibe un hash determinista reproducible (Python = Rust = pip = MCP), un veredicto estructurado con guía de reparación, o un rechazo exacto — nunca repara, nunca inventa, nunca alucina.

## Prueba de valor real (2 minutos, 0 llamadas API)

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 examples/04_ai_code_verification/demo.py
```

**Salida**: AION catcha un bug real en código IA generado (`SyntaxError línea 4: expected ':'`), lo rechaza con código estructurado exacto, verifica el código corregido con hash cross-impl, y genera audit trail JSONL con provenance.

## Métricas medidas (benchmark real)

| Métrica | AION | ast.parse() |
|---------|------|-------------|
| **Precisión** | 83.3% (10/12 casos) | 100% (solo sintaxis Python) |
| **Latencia p50** | 0.031 ms | 0.025 ms |
| **Latencia p90** | 0.192 ms | 0.048 ms |
| **Clases soportadas** | python, json, ops-json, prose, aion | solo Python |
| **Identidad cross-impl** | ✅ hash determinista | ❌ |
| **Rechazo estructurado** | ✅ código + mensaje + guía | ❌ solo error |
| **Audit trail** | ✅ JSONL con provenance | ❌ |

**Corpus**: 12 casos reales (5 Python con bugs de LLMs, 3 JSON, 1 ops-json, 2 prose, 1 AION).  
**Benchmark completo**: `benchmarks/ai_code_verification/benchmark.py`

## Estado del proyecto (Generado automáticamente)

**Todos los tests passing**: Ver [docs/METRICS.md](docs/METRICS.md) para métricas generadas automáticamente desde CI.

```bash
# Regenerar métricas localmente
python3 tools/generate_metrics.py
```

**Estado actual**: ✅ 181 tests passing (139 Python + 34 Rust + 8 validación exhaustiva)

## Instalación rápida

Requisitos: Python ≥3.12 · **cero dependencias** · MIT.

```bash
pip install https://github.com/vjzamo/aion/releases/download/v0.4.0/aion_interop-0.1.0-py3-none-any.whl
aion-interop-mcp        # servidor MCP stdio
```

**O desde el repo** (desarrollo):
```bash
python3 -m aionzero.mcp_server
```

## Qué es AION

**Capa de identidad y verificación confiable para artefactos generados por IA** (ADR-017):

1. **Identidad criptográfica**: cada artefacto recibe un hash determinista verificado cross-impl (Python = Rust = pip = MCP)
2. **Veredicto estructurado**: clasificación + hash + metadata o rechazo exacto con guía de reparación
3. **Audit trail**: provenance verificable en JSONL para compliance
4. **Coste cero API**: cómputo 100% local y determinista (p50 = 0.031 ms medido)

**Casos de uso**:
- CI gate: prevenir código IA defectuoso en producción
- Audit trail: quiénes generaron qué código y cuándo
- Cross-impl: mismo hash en Python, Rust, pip, MCP
- Compliance: provenance verificable para regulaciones

## Estructura del repositorio

| Ruta | Contenido |
|------|-----------|
| `examples/04_ai_code_verification/` | **Demo F8**: bug real catchado en código IA (2 min, 0 API) |
| `benchmarks/ai_code_verification/` | **Benchmark real**: 12 casos, métricas medidas |
| `aionzero/` | Capa operativa: store + ops + intake + MCP server (139 tests) |
| `aionzero-rs/` | Puerto Rust slices 1–3: SHA-256 + intake + canon_json (34 tests, 0 deps) |
| `docs/AION_INTEGRATION.md` | Patrones de integración medidos (trust oracle, memoria con provenance) |
| `docs/AION_DECISIONS.md` | ADRs 001–017 (decisiones arquitectónicas) |
| `docs/AION_BENCHMARKS.md` | Evidencia completa medidas |

## Documentación clave

1. **[F8 — Demo verificación código IA](examples/04_ai_code_verification/)** — bug real catchado
2. **[Benchmark comparativo](benchmarks/ai_code_verification/)** — métricas medidas vs análisis estático
3. **[Patrones de integración](docs/AION_INTEGRATION.md)** — trust oracle, memoria con provenance
4. **[ADRs](docs/AION_DECISIONS.md)** — decisiones arquitectónicas (ADR-015, ADR-016, ADR-017)
5. **[Benchmarks completos](docs/AION_BENCHMARKS.md)** — evidencia medida

## Estado del proyecto

**Verificado (mecánicamente o por medición real):**
- ✅ Núcleo v0.4 congelado: conformidad 144+2skip, Lean P1/P3 sin sorry
- ✅ Puerto Rust: conformidad sintáctica 2032/2032 + semántica 31/31
- ✅ Capa operativa: 139 tests (138 + 1 MCP real)
- ✅ Puerto Rust slices 1–3: 34/34 tests con goldens diferenciales
- ✅ F8 demo: bug real catchado en código IA
- ✅ Benchmark: 12 casos, 83.3% precisión, 0.031ms latencia

**Investigación (núcleo v0.4, congelado como evidencia):**
- Lenguaje AI-native con sustrato semántico canónico
- Serialización dual texto/binario de semántica idéntica
- Protocolo de deltas y tareas entre agentes
- Runtime aislado y medido

## Licencia

MIT — ver [LICENSE](LICENSE) para detalles.
- Núcleo v0.4 congelado: conformidad sintáctica 144+2skip; segunda implementación (Rust) 2032/2032 + semántica 31/31 vs Python.
- Pruebas mecanizadas en Lean 4 sin `sorry`: P1 (soundness), P3 (conmutatividad de deltas) y el B-fragmento del round-trip (7 teoremas).
- Capa ZERO determinista con expansión verificada a coste de API cero: ventaja medida en **modificación quirúrgica** (1.33–1.41×), **ciclo de vida** (1.08–1.16×), **composición** (1.08–1.15×) y **escala** (1.58× con 10 defs → 2.65× con 50 — crece con el tamaño del módulo).
- Sandboxing de efectos tras frontera WASM con ABI gateada por capacidades (3 efectos; denegación estructural).

**NO demostrado (honesto, medido — no se afirma lo contrario):**
- **Reducción garantizada de coste por token para cualquier IA**: la generación one-shot está en **desventaja** (0.62–0.67× — el overhead del contrato no se amortiza en greenfield) y el piso de coste es O(esquemas + delta), no cero.
- Ops válidas por modelos reales sin reparación ≥80%: **medido 32.8%** (GATE Z5 FAIL — umbral pre-registrado, no tunado tras el resultado).
- Ventaja end-to-end demostrada frente al baseline Python con modelo real: **GATE D NO CUMPLE** (39 llamadas auténticas, campaña E1–E5 cerrada con 255+ registros reales).

**Lectura honesta**: AION es un sustrato semántico verificado con una capa operativa determinista cuyo modelo de coste está **medido** (ventajoso en modificación quirúrgica de código existente, con ventaja creciente a escala) — no un "multiplicador universal de IAs" garantizado. El repositorio publica ambos lados de la evidencia: esa es su baza de ingeniería, no una contradicción.

## Reproduce la evidencia

Prerequisitos: `python3` + `pytest` + `cryptography` y toolchain de Rust (`cargo`). (`cryptography` es necesario para la paridad del baseline publicado: sin él, `test_delta_v2` se salta honestamente y la suite marca 143+3 en vez de 144+2 — paridad verificada bajo Python 3.12 y 3.14, changelog XXII.) El sandbox WASM es opcional (requiere WABT `wat2wasm` y `wasmtime` en un venv externo — ver `prototype/sandbox/README.md`; sin ellos sus tests se saltan honestamente). El test de cliente MCP real también es opcional (requiere el SDK `mcp` en venv externo — comando 5; sin él se salta honestamente). Todos los comandos se ejecutaron en corrida fresca el 2026-12-09:

```bash
# 1) Suite de conformidad CONGELADA — núcleo v0.4 (esperado: 144 passed, 2 skipped)
cd prototype && python3 -m pytest tests/ -q && cd ..

# 2) Capa operativa AION ZERO (esperado: 138 passed, 1 skipped — el test de cliente MCP real es opcional; ver #5)
python3 -m pytest aionzero/ -q

# 3) Puerto Rust con goldens diferenciales (esperado: 13 passed; cero deps externas)
cd aionzero-rs && cargo test --locked && cd ..

# 4) Sandbox WASM (opcional, esperado: 16 passed)
python3 -m venv ~/.cache/aion-sandbox/venv
~/.cache/aion-sandbox/venv/bin/pip install wasmtime pytest
~/.cache/aion-sandbox/venv/bin/python -m pytest prototype/sandbox/tests -q

# 5) Cliente MCP real con SDK oficial (opcional, esperado: 1 passed; sin SDK se salta honesto)
python3 -m venv ~/.cache/aion-mcp/venv
~/.cache/aion-mcp/venv/bin/pip install mcp pytest
~/.cache/aion-mcp/venv/bin/python -m pytest aionzero/test_mcp_real_client.py -q
```

## Licencia y CI

- **MIT** (ver `LICENSE`) · política de vulnerabilidades en `SECURITY.md`.
- CI (`.github/workflows/ci.yml`): en cada push ejecuta la suite de conformidad congelada, la suite `aionzero/` y los tests diferenciales Rust (`cargo test` sobre goldens generados desde la implementación Python congelada).

## Reglas de oro del proyecto
Sin resultados inventados · sin benchmarks sin scripts+logs · clasificación obligatoria [E]xistente/[A]daptación/[I]novación/[X]perimental · fases con gates objetivo G1–G4 que pueden **cancelar** el proyecto · ninguna fase se cierra sin superar sus pruebas.
