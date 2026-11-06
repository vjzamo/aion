# FASE 1 · Entregable 9 — Plan de experimentación científica

> Reglas del prompt §13/§19: nada de resultados inventados; condiciones comparables; metodología, datasets, scripts y limitaciones publicados; separación explícita entre observado y teórico. **Este documento define los experimentos; sus resultados nacen vacíos y se rellenan solo con ejecuciones reales.**

## 1. Suites de tareas (datasets)

| Suite | Contenido | Para qué |
|---|---|---|
| S1 (×20) | Funciones/algoritmos pequeños, autocontenidos | Coste de generación/compacidad puro |
| S2 (×10) | Utilidades realistas (parsers, CLI, CRUD) con tests | Coste generar+verificar+depurar |
| S3 (×3) | Sistemas multi-módulo (5–15 módulos, dependencias entre sí) | Relevos, deltas, mantenimiento |
| E-corpus (corruptor) | Inyección de bugs controlados sobre S2/S3 | Estudio de modificación/depuración |
Cada tarea incluye: especificación operacional, tests de aceptación, solución de referencia en Python (validada) y su equivalente AION (validado semánticamente idéntico).

## 2. Modelos y tokenizadores

- **Modelos**: mínimo 3 APIs comerciales de proveedores distintos + 2 locales abiertos (p. ej. Qwen/DeepSeek/Llama locales). Se registra versión exacta y fecha.
- **Tokenizadores** (contaje offline sobre las mismas cadenas): o200k_base, cl100k_base, Llama-3, Qwen, DeepSeek, Gemma → ATU + peor caso + tabla completa (06 §1).

## 3. Experimentos

| ID | Pregunta | Diseño | Métrica | Hipótesis |
|---|---|---|---|---|
| **E0** | Línea base de costes | Contaje de tokens/bytes sobre las soluciones de referencia en Python/TS/JSON/TOON/AION-T/B para S1–S3 | tokens τ, ATU, bytes | – |
| **E1** | Compactitud vs fiabilidad (la paradoja de redundancia) | Generación de S1 con: (a) Python libre, (b) AION-T libre, (c) AION-T con decodificación restringida (XGrammar/llguidance); n≥30 por celda | tasa éxito 1ª pasada, tokens totales con reintentos, éxito final | H1, H2 |
| **E2** | In-context learning del lenguaje | Generación AION-T con 0/1/5 ejemplos en prompt | tasa éxito vs nº ejemplos | riesgo de prior (12 §2) |
| **E3** | Relevos multiagente | Pipeline generador→editor→revisor→mantenedor sobre S3; variantes: prosa+Python vs JSON+Python vs AION (T/B/D) | C total (06 §2), nº llamadas, éxito | H3a |
| **E4** | Modificación incremental | Inyección de bug (corpus E), pedir fix: diff textual vs delta AION-D | tokens del ciclo completo, corrección final | H3b |
| **E5** | Depuración con errores estructurados | mismo bug, diagnóstico en texto vs Error AION | tokens del ciclo error→reparación | H4 |
| **E6** | Equivalencia T↔B | Fuzzing de round-trip sobre el prototipo (≥10⁵ en prototipo; ≥10⁶ pre-estandarización) | 0 discrepancias | teorema — **ejecutado: 500k PASS 2026-11-06** (ver docs/AION_BENCHMARKS.md) |
| **E7** | Latente [X] | autoencoder latente↔canónico; round-trip | pérdida medida | H5 |

Cada experimento: semillas fijas, versiones registradas, scripts y logs crudos publicados en `experiments/`, límites de validez declarados.

## 4. Dimensiones del prompt §13 → cobertura

- **A comunicación**: E0, E1, E3, E4, E5 · **B computacional**: Fase 6 (bench de runtime WASM vs C/Rust/Python en S2) · **C calidad**: éxito semántico de E1–E5 · **D agentes**: E3 (llamadas, duplicación, recuperación) · **E seguridad**: suite de aislamiento del runtime (Fase 4+) + análisis de superficie de ataque documentado.

## 5. Criterios de registro de resultados

1. Ningún número entra en `docs/AION_BENCHMARKS.md` sin su script generador y log crudo referenciado.
2. Todo resultado se reporta con: modelo(s), tokenizador(es), versión, fecha, semilla, tamaño n, intervalo de confianza.
3. Resultados negativos se publican igual (regla 12 del prompt: no ocultar limitaciones).

## 6. Estado actual

**Ningún experimento ejecutado aún.** Requiere: prototipo parser/serializador (Fase 4 para E1/E2 mínimamente), acceso a modelos (pendiente de decidir presupuesto/infra — ver AION_NEXT_ACTIONS).
