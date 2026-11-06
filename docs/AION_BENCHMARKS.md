# AION_BENCHMARKS

> Protocolo: ningún número sin script + log crudo referenciado (prompt §19). Scripts en `experiments/`; resultados crudos en `experiments/*/results.json`.

## Resultados MEDIDOS (2026-11-06)

### E6 — Equivalencia canónica T↔B (fuzzing) — ✅ PASS
- Script: `prototype/tests/fuzz_e6.py` · crudo: `experiments/E6/results.json`
- **100.000 iteraciones: PASS (31,8 s) · 500.000 iteraciones: PASS (159,9 s) — 0 fallos** (semilla 20261106; Python 3.14.4)
- Propiedad: S → B → S' y S → T → S'' con S=S'=S'' sobre módulos aleatorios (tipos, términos, patrones, meta, imports con pins).
- El fuzzing encontró y permitió corregir 6 clases reales de fallo de canonicidad antes del PASS (literales negativos, notación exponencial, tuplas de 1, TVars sueltos, anidación de tipos función, patrones nulos) — registro en CHANGELOG.
- Estado formal: evidencia empírica; la prueba matemática sigue pendiente (P2 en `AION_FORMAL_SEMANTICS.md`).

### E0 (parcial, ampliado) — línea base estática AION-T vs Python — ⚠️ resultado negativo en tokens
- Script: `experiments/E0/measure.py` · crudo: `experiments/E0/results.json` · tokenizadores: cl100k_base, o200k_base (tiktoken)
- **21 tareas** (4 main + 17 S1 de funciones puras)

| Grupo | tokens cl100k (AION/Python) | bytes (AION/Python) |
|---|---|---|
| main (4 tareas, con primitivas agentivas) | **1,08×** | 0,85×… 1,21× (agents **0,63×**) |
| S1 (17 micro-tareas puras) | **1,68×** | ~1,4–1,9× |
| **Total 21 tareas** | **1,42×** | **1,23×** |

**Lectura honesta (afinada con más datos)**:
1. AION-T consume MÁS tokens que Python en artefactos estáticos de tareas pequeñas — H1 **falla** en este régimen (trampa del prompt §4: bytes ≠ tokens; los keywords de Python tokenizan con piezas altamente frecuentes).
2. **Efecto de estructura fija**: en micro-tareas el coste fijo de canonicidad (manifiesto, @use con lista, anotación completa, @cap) domina (1,68×); en tareas con más carne y primitivas exclusivas el ratio baja (main 1,08×; agents 0,83× — única tarea donde AION gana, porque la delegación con presupuesto no existe en Python nativo).
3. Consecuencia de diseño (registrada en NEXT_ACTIONS): el dial de redundancia/perfiles y la amortización de la estructura fija (imports por capacidad implícita, anotaciones más ligeras con verificación diferida) son ahora **prioridad de FASE 6**, no cosmética.
4. La hipótesis de valor sigue intacta solo en H3 (relevos/deltas/multi-módulo) — no medible sin modelos (E1–E5). El gate G1.1 de `11-criterios-continuidad.md` hoy NO se superaría; G1.3 (relevos) es la decisión que importará.

- Limitaciones registradas: artefactos escritos a mano (no mide generación ni fiabilidad — E1/E2/E3); solo tokenizadores OpenAI; asserts/meta incluidos en el conteo.

### E4 (parcial, offline) — transferencia en modificación incremental — ⚠️ Python gana a escala pequeña
- Script: `experiments/E4_offline/run.py` · crudo: `experiments/E4_offline/results.json` · sin modelo en el bucle (solo payload)
- 4 casos de parche sobre ex/arith/arith.py (receptor "templado", diff unificado n=3):

| Caso | py diff (B / tok cl) | aion delta raw (B) | aion b64 (B / tok cl) | aion módulo B completo |
|---|---|---|---|---|
| deep_scalar (semilla) | 144 / 57 | 185 | 248 / 187 | 419 |
| root_change (square) | 105 / 41 | 298 (def completa) | 400 / 303 | 431 |
| add_fn | 127 / 46 | 211 | 284 / 217 | 516 |
| remove_fn | 126 / 46 | **98** | 132 / 103 | 322 |

**Lectura honesta**: para receptores templados y módulos PEQUEÑOS, el diff unificado de Python gana en 3/4 casos; AION-D solo gana en bytes crudos al eliminar (la op `deprecate` no lleva def). El overhead dominante son los hashes de 64 hex por operación (~100 B) — el precio de la verificación por contenido. En tokens sobre transporte JSON (b64), el binario influye y pierde. **Implicaciones de diseño registradas**: (a) refs de hash truncadas con tabla local, (b) compactación binaria del delta (varint, sin b64 sobre transportes binarios como MCP-CBOR) podrían cerrar la brecha; (c) el caso donde AION sí gana estructuralmente — receptor FRÍO (sin contexto, módulo entero por referencia) y módulos grandes multi-módulo — queda para E4 completo con modelos.
- Nada de esto invalida la verificación (los edits se validan por hash); mide solo tamaño de carga útil.

## Experimentos pendientes
| ID | Pregunta | Estado | Bloqueante |
|---|---|---|---|
| E1 | compactitud vs fiabilidad con decodificación restringida | pendiente | acceso a modelos con constrained decoding (API o vLLM local) |
| E2 | in-context learning 0/1/5 shots | pendiente | acceso a modelos |
| E3 | relevos multiagente (H3a, la hipótesis central) | pendiente | acceso a modelos |
| E4 | modificación incremental con modelos | pendiente | acceso a modelos — **parcial offline ejecutado (arriba)** |
| E5 | depuración: stack trace vs error estructurado | pendiente | acceso a modelos |
| E6 | round-trip T↔B | ✅ PASS 500k | — |
| E7 | puente latente [X] | pendiente | prioridad baja |
