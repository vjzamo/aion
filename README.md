# AION — AI-Native Programming Language & Universal AI Execution Infrastructure

**ES** · [EN](README.en.md)

[![CI](https://github.com/vjzamo/aion/actions/workflows/ci.yml/badge.svg)](https://github.com/vjzamo/aion/actions/workflows/ci.yml) · [![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE) · [![Python ≥3.12](https://img.shields.io/badge/python-3.12%2B-blue)](pyproject.toml) · [![dependencies: zero](https://img.shields.io/badge/dependencies-zero-brightgreen)](pyproject.toml)

**El problema (30 segundos)**: cuando una IA genera código, hoy no puedes demostrar qué IA generó qué, si es canónico, ni si coincide con lo que se revisó. **AION INTEROP** es la puerta de entrada utilizable hoy: identidad criptográfica verificada cross-impl (Python = Rust = pip = MCP), veredicto determinista a coste cero de API (p50 = 0.324 ms medido) o rechazo estructurado exacto con guía de reparación — nunca repara, nunca inventa. La investigación del lenguaje (núcleo v0.4, congelado como evidencia) vive en `docs/`.

> **Capa de identidad y verificación confiable para artefactos generados por IA** (ADR-017): cada artefacto recibe un hash criptográfico verificado cross-impl (Python = Rust = pip = MCP), un veredicto determinista a coste cero de API (p50 = 0.324 ms medido) o un rechazo estructurado exacto con guía de reparación — la verificación nunca repara y nunca alucina (cómputo 100% local y determinista). Demo reproducible en 2 minutos: `python3 experiments/interop/f8_demo.py` (0 llamadas API).

> Proyecto regido por `prompt` (directiva maestra). Estado: **M0–M4 completados — 2026-12-09**: campaña de validación E1–E5 ejecutada con credencial real (255 registros auténticos, 0 dry-run); gates medidos y **ADR-015 adoptado** — cierra la tesis de eficiencia-vs-Python para LLM generales (refutada por medición) y reposiciona AION hacia sus activos verificados: núcleo v0.4 congelado (conformidad 144+2skip, Lean P1/P3 sin sorry, Rust 2032/2032 + 31/31) y capa operativa determinista `aionzero/` (139 tests: 138 + 1 de compatibilidad medida con cliente MCP real vía SDK oficial — skip honesto sin SDK; relevo verificado, verificación de coste cero API; puerto Rust slice 1 con verificación diferencial).

## Instalación rápida (capa de interop MCP)

Requisitos: Python ≥3.12 · **cero dependencias** · MIT. Wheel con sha256 publicado en la [Release v0.4.0](https://github.com/vjzamo/aion/releases/tag/v0.4.0) (instalación desde esa URL verificada):

```bash
pip install https://github.com/vjzamo/aion/releases/download/v0.4.0/aion_interop-0.1.0-py3-none-any.whl
aion-interop-mcp        # servidor MCP stdio — o desde el repo: python3 -m aionzero.mcp_server
```

### Compruébalo en 2 minutos (0 llamadas API)

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 experiments/interop/f8_demo.py   # demo 4/4 · 0 llamadas API · exit 0
python3 -m aionzero.mcp_server           # servidor MCP stdio (cero dependencias)
```

Configuración de clientes MCP reales (SDK oficial 2.3.0 y MCP Inspector 2.18.0 medidos): [quickstart ES](docs/AION_F7_MCP.md) · [EN](docs/AION_F7_MCP.en.md) · demo reproducible en 2 min (0 llamadas API): `python3 experiments/interop/f8_demo.py` · patrones de integración medidos (trust oracle · decodificación restringida · memoria con provenance): [docs/AION_INTEGRATION.md](docs/AION_INTEGRATION.md) / [EN](docs/AION_INTEGRATION.en.md).

## Qué es AION (tesis en una frase)
Un **sustrato semántico canónico y direccionado por contenido** con **serialización dual texto/binario** de semántica idéntica, un **protocolo de deltas y tareas entre agentes**, y un **runtime aislado y medido** — donde efectos y capacidades son el mismo mecanismo, y donde todo error, contrato y tarea es un valor tipado del lenguaje. Diseñado exclusivamente para que las IAs programen, entiendan, modifiquen y verifiquen software con coste total (tokens × fiabilidad) mínimo e independiente de fabricantes.

## Estructura
| Ruta | Contenido |
|---|---|
| `prompt` | Directiva maestra original (intacta) |
| `docs/` | Sistema de continuidad: `AION_MASTER_SPEC`, `AION_DECISIONS` (ADRs 001–017), `AION_CURRENT_STATE`, `AION_NEXT_ACTIONS`, `AION_BENCHMARKS`, reportes de fases 5.2–5.4 + runbook de activación, … |
| `fase1-investigacion/` | Los 12 entregables de FASE 1 (§22 del prompt): 01 limitaciones · 02 matriz · 03 diez arquitecturas · 04 candidata · 05 representación · 06 modelo de tokens · 07 interoperabilidad · 08 compilación/ejecución · 09 experimentación · 10 roadmap · 11 gates de continuidad · 12 autocrítica |
| `estado-del-arte/fuentes.md` | Fuentes externas verificadas (con fecha) |
| `experiments/` | E0 (línea base estática, medido) · E6 (fuzzing T↔B, 500k PASS) · `e15/` (campaña E1–E5 real: 255 registros) · `zero/` (gates Z1–Z5) · `.venv` |
| `prototype/` | aion-core v0.4 (Python, **CONGELADO** — tag `aion-v0.4.0-exp`): parser, typechecker, intérprete, serialización B, deltas, capa agentiva; `tests/` conformidad 144+2skip; `tools/` |
| `prototype-rs/` | segunda implementación (Rust): conformidad sintáctica 2032/2032 + semántica 31/31 vs Python |
| `aionzero/` | capa operativa AION ZERO (ADR-014): store cumulativo + ops zero-ops/v1.1 (ADT `$c`) + expansión determinista + interop CBOR↔JSON + snapshots (`aionzero-snapshot/v1`) + shim OpenAI-compatible con telemetría + ingestión canónica/verificación de artefactos IA (`intake`, ADR-016 F6) + servidor MCP stdio (`mcp_server`, F7 slice 1 — ver `docs/AION_F7_MCP.md`; compatibilidad medida con SDK MCP oficial 2.3.0) — 139 tests (138 + 1 opcional cliente real) |
| `aionzero-rs/` | puerto Rust de la capa ZERO, slices 1–3 (changelogs XV, XLI, XLII): contrato de ops v1.1 + cumulativo determinista + parser JSON estricto + SHA-256 propio FIPS 180-4 + capa intake (clasificación + guardas + rechazos + identidad prose/JSON/ops-json cross-impl) + canonicalización JSON determinista — 0 dependencias externas, 34/34 tests con verificación diferencial contra goldens del Python congelado |
| `examples/` | patrones de integración reusables (changelog XXXVIII, R4): CI gate para código IA · relevo de agente con provenance · audit trail JSONL — 0 llamadas API, deterministas, verificados en CI (job `examples`) |

## Dónde mirar primero
1. `docs/AION_CURRENT_STATE.md` — estado real hoy.
2. `docs/AION_DECISIONS.md` — ADR-015 (dirección vigente) y el resto de ADRs.
3. `docs/AION_PHASE_5_4_REPORT.md` §5 — veredictos de los gates medidos en la campaña real.
4. `docs/AION_NEXT_ACTIONS.md` — backlog del reposicionamiento (a priorizar por el promotor).
5. `docs/AION_INTEGRATION.md` — patrones de integración medidos (trust oracle, decodificación restringida, memoria con provenance).

## Evidencia medida: qué demuestra AION y qué no

La regla de oro del proyecto es que **ninguna afirmación sin medición**. Resumen del estado medido (evidencia completa en `docs/AION_BENCHMARKS.md`, ADR-015 en `docs/AION_DECISIONS.md` y `docs/AION_CHANGELOG.md`):

**Verificado (mecánicamente o por medición real):**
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
