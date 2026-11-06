# AION — CONGELACIÓN EXPERIMENTAL (FASE 5)

> Orden del promotor §3. Esta versión queda congelada para la campaña E1–E5.
> **No se introducirán nuevas funcionalidades** salvo correcciones que invaliden un experimento (cada una documentada como desviación).

## Identidad de la versión congelada

| Campo | Valor |
|---|---|
| Commit base | `a5cd85415d3e7ea1003a8f95a2b53ed735cb9b14` |
| Tag | `aion-v0.4.0-exp` |
| Implementación de referencia | `prototype/` (Python 3.14.4) |
| Segunda implementación | `prototype-rs/` (Rust stable, conformance sintáctica 2.032/2.032 + semántica 31/31) |
| Formalización | `prototype/formal/` (Lean 4.35.0: P1 `[propext]`, P3 `[propext, Quot.sound]`) |
| Suite de conformance | 144 passed + 2 skipped (pre-cambios, verificado en la inspección de FASE 5) |
| Gramática | T v0.4 (ADR-011/012/013) |
| Auditoría previa | `docs/AION_AUDIT_INDEPENDENT.md` — D-1…D-5 corregidos, **D-6 resuelto y verificado** (`a5cd854`; la fila D-6 del informe quedó obsoleta y fue actualizada) |

## Entorno de ejecución

| Campo | Valor |
|---|---|
| Hardware | AMD Ryzen 5 5600X (12 hilos), 15 GiB RAM, Linux 7.0.0-38-generic |
| Python | 3.14.4 (venv: tiktoken, tokenizers, cryptography) |
| Tokenizadores | cl100k_base, o200k_base (tiktoken) · Qwen2.5-7B, DeepSeek-V3, Phi-3-mini (tokenizer.json públicos) |
| Lean | 4.35.0 |
| Rust | stable (rustup, minimal profile) |

## Dataset y artefactos

- 25 tareas E0 (4 main + 17 S1 + 4 S2) · corpus diferencial 2.032 módulos · suites S1/S2/S3.
- Hashes de verificación: los artefactos canónicos son reproducibles byte-a-byte (verificación diferencial activa en cada corrida).
- Dataset de EVALUACIÓN separado del de desarrollo: las tareas E1–E5 nuevas (`experiments/e15/tasks/`) no se usan para optimizar el lenguaje durante la campaña (regla §10).

## GATES predefinidos (antes de ejecutar — sin porcentajes post-hoc)

- **GATE A (estático)**: si AION consume más tokens en estático (ya medido: 1,33–1,37×), evaluar amortización por tamaño de proyecto midiendo el coste fijo de cabecera como función del número de defs (S1 vs S2 ya sugiere 62%→34%). Umbral de interés: coste marginal por def añadida < coste marginal Python a partir de N defs — N se mide, no se proclama.
- **GATE B (E1 generación)**: comparar tokens totales (con reintentos) hasta primera solución correcta por modelo y representación. Si AION pierde, clasificar la causa: sintaxis (errores de parseo), representación (verbosidad), o proceso (reintentos). Métrica primaria: **tokens totales hasta correcto**; secundarias: nº llamadas, latencia, coste.
- **GATE C (E2/E3)**: cuantificar magnitud y limitaciones si hay ventaja en comprensión/modificación. Métrica primaria E3: tokens del ciclo completo de modificación sin regresiones (regen vs diff vs delta).
- **GATE D (E5 multiagente — experimento prioritario)**: reducción del coste total multiagente (suma de tokens de todos los agentes + retransmisiones) sin pérdida de corrección final. Es EL resultado de validación del proyecto si se cumple.
- **GATE E (honestidad)**: si ninguna combinación demuestra ventaja real, se documenta y se replantea la arquitectura (no se fuerza conclusión positiva).

Análisis estadístico: ≥5 repeticiones por celda (modelo × tarea × representación), IC 95% (bootstrap), resultados separados por modelo/proveedor/tokenizador/complejidad/operación/contexto frío-caliente. Sin mezclar modelos en agregados.

## Proveedor y credenciales

Credenciales SOLO por variables de entorno (`AION_E1_OPENAI_API_KEY`, `AION_E1_ANTHROPIC_API_KEY`, `AION_E1_GOOGLE_API_KEY`, `AION_E1_DEEPSEEK_API_KEY`, `AION_E1_ZAI_API_KEY`, `AION_E1_VLLM_BASE_URL`). Ninguna clave en código, logs, docs o commits. Adaptadores: `experiments/e15/providers.py`. Precios: tabla configurable con fecha (`experiments/e15/pricing.json`).
