# Contribuir a AION

> **Note for English readers**: the project's primary README is in English ([README.md](README.md)); the Spanish version is [README.es.md](README.es.md). Most documents under `docs/` are written in Spanish. The contribution culture described below applies equally in both languages.

AION es un repositorio de investigación e infraestructura regido por una regla única: **ninguna afirmación sin medición**. Contribuir aquí significa participar de esa disciplina, no solo de escribir código.

## Reglas de oro (no negociables)

1. **Sin resultados inventados**: nada de claims sin medición; nada de benchmarks sin script + logs; nunca presentar funcionalidad no verificada como producción lista.
2. **Pre-registro antes de implementar**: todo cambio no trivial se documenta en [`docs/AION_CHANGELOG.md`](docs/AION_CHANGELOG.md) con alcance (IN/OUT) y criterios de aceptación **no tunables** ANTES de escribir código; el resultado se añade después como sección RESULTADO (incluyendo fallos).
3. **Reporte honesto**: los fallos se reportan con su salida real; los tests no ejecutados se declaran como no ejecutados. Un "PASS" que no se ejecutó es una invención.
4. **Clasificación obligatoria**: [E]xistente · [A]daptación · [I]novación · [X]perimental.
5. **Las comparaciones son exactas**: un test o una comprobación que normaliza algo antes de comparar, o que escribe a mano la evidencia que dice medir, no comprueba nada. Si un defecto es aleatorio (semilla de hash por proceso), fija las condiciones para que el test falle *siempre* que el defecto esté presente.

## Qué NO se modifica (y por qué)

- **`prototype/` (aion-core v0.4) está CONGELADO** (tag `aion-v0.4.0-exp`): es la disciplina de reproducibilidad de la campaña medida E1–E5. Los hallazgos de conformidad o seguridad en el núcleo se **documentan** (changelog + docs), no se parchean in situ.
- **`prototype-rs/`** es un crate binario congelado (segunda implementación de conformidad): exponerlo como librería requeriría una decisión explícita registrada en un ADR.
- Las capas operativas **sí son modificables** de forma aditiva y con tests: `aionzero/`, `aionzero-rs/`, `docs/`.

## Verifica antes de contribuir

Ejecuta las suites y déjalas verdes. Los comandos exactos están en la sección **"Reproduce the evidence"** del [README](README.md) (fuente única de verdad — no se duplican aquí). Los conteos esperados están en [`docs/METRICS.md`](docs/METRICS.md): se generan ejecutando las suites y no se escriben a mano.

Además:

- `python3 tools/check_claims.py` comprueba las promesas públicas contra los artefactos reales. Un SKIP nunca cuenta como PASS.
- Si añades o quitas tests, regenera las métricas con `python3 tools/generate_metrics.py`: CI las compara con `--check` y falla si un número commiteado deja de coincidir.

**Tu contribución no puede regrestrar ninguna suite.**

## Flujo de contribución

1. **Issue primero** para cambios no triviales: bug con reproducción mínima, o propuesta con alcance explícito (IN/OUT).
2. **Pre-registra** en el changelog si el cambio no es trivial (criterios antes, código después).
3. **Implementa** cambios enfocados; no mezcles refactors con features; sigue los patrones existentes del repo.
4. **Testea** y pega la salida REAL en el PR (qué se ejecutó, qué pasó, qué no se ejecutó).
5. **Añade el RESULTADO** al changelog: criterios cumplidos, defectos cazados (aunque sean tuyos — se divulgan), riesgos restantes.

## Entorno de desarrollo

- **Python 3** + `pytest` + `cryptography` (paridad medida: congelada **144+2skip** idéntica bajo Python 3.12.16/pytest 9.2.0 —versión del job CI— y bajo 3.14/pytest 9.1.1; sin `cryptography` → 143+3, skip honesto de `test_delta_v2`. Los skips `tiktoken` y `proto-rs` son constantes ambientales del baseline publicado — changelog XXII).
- **Rust** (toolchain estable): `cargo test --locked` en `aionzero-rs/` — cero dependencias externas, goldens commiteados.
- **Sandbox WASM** (opcional): WABT (`wat2wasm`) + `wasmtime` en venv externo — ver [`prototype/sandbox/README.md`](prototype/sandbox/README.md); sin ellos sus tests se saltan honestamente.
- **Cliente MCP real** (opcional): SDK `mcp` + `pytest` en venv externo `~/.cache/aion-mcp` → `aionzero/test_mcp_real_client.py` (skip honesto sin SDK; compatibilidad medida con SDK 2.3.0 — changelog XXVI).

## Seguridad

Las vulnerabilidades NO se reportan en issues públicos: sigue [`SECURITY.md`](SECURITY.md) (reporte privado, respuesta inicial en 72 h, prioridad máxima a defectos de integridad: datos, hashes, semántica).

## Código de conducta

La participación en este proyecto se rige por el [Contributor Covenant v2.1](https://www.contributor-covenant.org/version/2/1/code_of_conduct/) — ver [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).