# AION_BENCHMARKS

> Protocolo: ningún número sin script + log crudo referenciado (prompt §19). Scripts en `experiments/`; resultados crudos en `experiments/*/results.json`.

## Resultados MEDIDOS (2026-11-06)

### E6 — Equivalencia canónica T↔B (fuzzing) — ✅ PASS
- Script: `prototype/tests/fuzz_e6.py` · crudo: `experiments/E6/results.json`
- **100.000: PASS (31,8 s) · 500.000: PASS (159,9 s) · revalidación post-ADR-013 (renombrado de TVars): 200.000 PASS (63,7 s) — 0 fallos** (semilla 20261106; Python 3.14.4)
- Propiedad: S → B → S' y S → T → S'' con S=S'=S'' sobre módulos aleatorios (tipos, términos, patrones, meta, imports con pins).
- El fuzzing encontró y permitió corregir 6 clases reales de fallo de canonicidad antes del PASS — registro en CHANGELOG.
- Estado formal: evidencia empírica; la prueba matemática sigue pendiente (P2 en `AION_FORMAL_SEMANTICS.md`).

### E0 (v5, multi-fabricante) — línea base estática AION-T vs Python — ⚠️ negativo en micro-tareas; amortización confirmada; ratio INDEPENDIENTE del tokenizador
- Script: `experiments/E0/measure.py` · crudo: `experiments/E0/results.json` · **5 tokenizadores reales**: cl100k_base, o200k_base (tiktoken) + Qwen2.5-7B, DeepSeek-V3, Phi-3-mini (ficheros tokenizer.json públicos, lib `tokenizers`)
- **25 tareas** (4 main + 17 S1 + 4 S2). AION sobre el artefacto canónico v0.2 (ADR-011).

| Tokenizador | ratio total (AION/Python) |
|---|---|
| cl100k_base | 1,344 |
| o200k_base | 1,370 |
| Qwen2.5-7B | 1,369 |
| DeepSeek-V3 | 1,359 |
| Phi-3-mini | 1,328 |
| **ATU** (media §4) | 147,5 vs 109,0 tokens |

**Hallazgos acumulados**:
1. **Independencia de tokenizador del ratio (nuevo, §4)**: el ratio AION/Python se mantiene en 1,33–1,37 en los 5 tokenizadores de fabricantes distintos — el diseño NO favorece a un fabricante; el diferencial de coste es estructural (cabecera+esquemas), no de tokenización.
2. **Amortización** (62% cabecera en S1 → 34% en S2; main 1,011×; roman 1,27×) y **ADR-011/012** (−6,3% y −9% adicionales con perfiles) — ver sesiones 4-5.
3. H1 falla en estático; la hipótesis de valor permanece en H3 (relevos/deltas) — pendiente de modelos (E1–E5). G1.1 no se superaría hoy; G1.3 decide.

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
