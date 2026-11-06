# AION_BENCHMARKS

> Protocolo: ningún número sin script + log crudo referenciado (prompt §19). Scripts en `experiments/`; resultados crudos en `experiments/*/results.json`.

## Resultados MEDIDOS (2026-11-06)

### E6 — Equivalencia canónica T↔B (fuzzing) — ✅ PASS
- Script: `prototype/tests/fuzz_e6.py` · crudo: `experiments/E6/results.json`
- **100.000 iteraciones: PASS (31,8 s) · 500.000 iteraciones: PASS (159,9 s) — 0 fallos** (semilla 20261106; Python 3.14.4)
- Propiedad: S → B → S' y S → T → S'' con S=S'=S'' sobre módulos aleatorios (tipos, términos, patrones, meta, imports con pins).
- El fuzzing encontró y permitió corregir 6 clases reales de fallo de canonicidad antes del PASS (literales negativos, notación exponencial, tuplas de 1, TVars sueltos, anidación de tipos función, patrones nulos) — registro en CHANGELOG.
- Estado formal: evidencia empírica; la prueba matemática sigue pendiente (P2 en `AION_FORMAL_SEMANTICS.md`).

### E0 (parcial) — línea base estática AION-T vs Python — ⚠️ resultado negativo en tokens
- Script: `experiments/E0/measure.py` · crudo: `experiments/E0/results.json` · tokenizadores: cl100k_base, o200k_base (tiktoken)
- 4 tareas pequeñas (S1-like): arith, adts, collections, agents

| Métrica (total 4 tareas) | AION-T | Python | ratio AION/Python |
|---|---|---|---|
| bytes | 2.156 | 2.526 | **0,854** |
| tokens cl100k | 856 | 791 | **1,082** |
| tokens o200k | 862 | 770 | **1,119** |

Por tarea (tokens cl100k): arith 1,42× · adts 1,07× · collections 1,42× · agents **0,83×**.

**Lectura honesta**: en artefactos estáticos de tareas pequeñas, AION-T es más compacto en BYTES pero **consume MÁS TOKENS que Python** — exactamente la trampa del prompt §4 (caracteres ≠ tokens): los keywords de Python tokenizan con piezas muy frecuentes; los sigilos de AION se fragmentan. H1 (compacidad en tokens de generación) **falla en este subconjunto**. Solo `agents` (0,83×) gana: donde existen primitivas que Python no tiene (delegación con presupuesto), AION es menor incluso en tokens.
- Limitaciones registradas: artefactos escritos a mano (no mide generación ni fiabilidad — eso es E1/E2/E3); sin multi-módulo (H3, donde está la hipótesis central); solo tokenizadores OpenAI.

## Experimentos pendientes
| ID | Pregunta | Estado | Bloqueante |
|---|---|---|---|
| E1 | compactitud vs fiabilidad con decodificación restringida | pendiente | acceso a modelos con constrained decoding (API o vLLM local) |
| E2 | in-context learning 0/1/5 shots | pendiente | acceso a modelos |
| E3 | relevos multiagente (H3a, la hipótesis central) | pendiente | acceso a modelos |
| E4 | modificación incremental diff vs delta (H3b) | pendiente | acceso a modelos (el mecanismo D ya está implementado y demostrado offline) |
| E5 | depuración: stack trace vs error estructurado | pendiente | acceso a modelos |
| E6 | round-trip T↔B | ✅ PASS 500k | — |
| E7 | puente latente [X] | pendiente | prioridad baja |
