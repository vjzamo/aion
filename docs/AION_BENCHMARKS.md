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

### AION ZERO (ADR-014) — capa de ops casi-cero (v0.5) — MEDIDO 2026-12-09

**GATE Z3** (`experiments/zero/measure.py`; 5 tokenizadores reales: cl100k_base, o200k_base, Qwen2.5-7B, DeepSeek-V3, Phi-3-mini; rangos = min–max; factor = convencional/ZERO, >1 favorece a ZERO). Evidencia: `experiments/zero/results/measure_z3{,_v1}.{json,csv}` (v1 preservado).

| Escenario | v1 (hashes 64) | v2 (nombres) | Clasificación |
|---|---|---|---|
| M1 generación one-shot | 0.52–0.61× | **0.62–0.67×** | **Desventaja demostrada** |
| M2 modificación (turno único) | 0.66–0.78× | **1.33–1.41×** | **Ventaja demostrada** |
| M2b ciclo de vida (3 turnos) | 0.53–0.62× | **1.08–1.16×** | Ventaja probable |
| M3 composición (hash-echo) | 0.84–0.88× | **1.08–1.15×** | Ventaja probable |
| M4 escala 10 defs | 0.52–0.64× | **1.55–1.59×** | **Ventaja demostrada** |
| M4 escala 50 defs | 0.61–0.74× | **2.60–2.65×** | **Ventaja demostrada, crece con escala** |

**Lectura honesta**: "casi a 0" está **REFUTADO en sentido literal** — el piso de ZERO es O(esquemas + delta); la ventaja crece con el tamaño del módulo (el convencional re-envía O(fuente) por turno) y es estable entre los 5 tokenizadores/fabricantes. La generación greenfield es una desventaja demostrada (el contrato no se amortiza) — ZERO no debe usarse ahí. Limitaciones: artifacts deterministas derivados de la verdad terreno (con modelo real el contenido lo emite el modelo y los bucles de reparación añaden tokens — GATE Z5: **MEDIDO 2026-12-09, FAIL 32.8% < 80% pre-registrado**); coste del contrato por turno = peor caso (caché de prefijos del proveedor no medida); M4 usa módulos sintéticos uniformes.

**E5 relevo multiagente (modo G-aion-zero)** — payload mecánico por transferencia (proxy bytes declarado; escenario ex_collections en 3 pasos; `experiments/e15/results/e5_dryrun.json`):

| Modo | tx (B) | Total (B) |
|---|---|---|
| A-prose | 999/500/600 | 2099 |
| B-python-refs / C-json | 719/719/829 | 2267 |
| D-aion-t | 565/565/665 | 1795 |
| E-aion-refs | 565/320/400 | 1285 |
| F-aion-deltas | 565/188/447 | **1200** |
| G-aion-zero | 725/320/423 | 1468 (+contrato compacto 417B una vez/sesión) |

`zero_relay_verified=True` (las 3 transferencias aplicadas como ops zero-ops/v1 reales + tests de comportamiento por paso, verificación local de coste cero API). Lectura honesta: sin ventaja en creación (overhead del envelope ops, consistente con M1), ventaja en modificación quirúrgica (320B vs 565B de D); el coste total de agentes con modelos (§6 F5.2) lo midió E5-real: **GATE D NO CUMPLE** (sección de campaña abajo).

**Otros gates ZERO**: Z1 **PASS 12/12** (protocolo ops end-to-end sobre corpus E1+E3) · Z2 **PASS** (determinismo de expansión) · Z4 **PASS** (interop CBOR↔JSON, mismo hash) · Z5 **FAIL medido 2026-12-09** — 21/64 = 32.8% < 80% pre-registrado (instrumento `experiments/zero/gate_z5.py`, selftest 7/7; veredicto en `experiments/zero/results/gate_z5.json`); no tunado post-hoc.

### Campaña E1–E5 con modelo real (qwen3.8-27b/nodeclub) — MEDIDO 2026-12-09
- Runners: `experiments/e15/run_e{1,2,3,4,5}.py` + `e5_real.py` · crudos: `experiments/e15/results/*.jsonl` (**255 registros auténticos**: E1 90, E3 72, E4 18, E2 36, E5-real 39; 0 dry-run; autenticidad provider-usage + shas) · agregados: `e1_agg.json`, `e5_real_agg.json`, `experiments/zero/results/gate_z5.json` · veredictos completos: `AION_PHASE_5_4_REPORT.md` §5.
- **GATE B** (tokens hasta lo correcto, media): python 524.7 · zero 1190.8 (2.3×) · aion-t 1683.2 (3.2×) — AION desfavorable en generación; causa dominante: verbosidad de representación (matriz aggregate 1.70–4.59×).
- **E3 modificación**: diff 66.7% > regen 44.4% > zero 11.1% > delta 0% (fences) — sin ventaja concluyente. **E4 depuración**: texto 3/9 = estructurado 3/9 — sin diferenciación. **E2 ICL**: aion-t 0.284 > python 0.194 (absolutas bajas ambas).
- **Z5: FAIL 32.8%** < 80% pre-registrado (no tunado).
- **E5-real / GATE D: NO CUMPLE** — B-python-refs 2441.3 tok/rep 3/3 (baseline más barato Y perfecto) · D-aion-t 3418.3 (1.40× B) 2/3 · G-aion-zero 3856.0 **0/3** (9/9 ops inválidas: hábitos `->`) · A-prose 8577.7 3/3.
- Decisión estratégica resultante: **ADR-015** (cierre de la tesis eficiencia-vs-Python para LLM generales + reposicionamiento).

## Experimentos pendientes
> ACTUALIZACIÓN 2026-12-09: la tabla usa la numeración original de FASE 1; sus bloqueantes "acceso a modelos" están **resueltos** — la campaña e15 (numeración E1–E5 propia: E1 generación, E2 ICL, E3 modificación, E4 depuración, E5 relevo) respondió estas preguntas con modelo real (sección de campaña arriba). La tabla queda como registro histórico del plan; M4 cerrada con decisión con datos (ADR-015).

| ID | Pregunta | Estado | Bloqueante |
|---|---|---|---|
| E1 | compactitud vs fiabilidad con decodificación restringida | respondida por campaña e15-E1 (generación libre; constrained decoding no se usó) | ~~acceso a modelos~~ ✅ |
| E2 | in-context learning 0/1/5 shots | respondida por campaña e15-E2 (0.284 vs 0.194, absolutas bajas) | ~~acceso a modelos~~ ✅ |
| E3 | relevos multiagente (H3a, la hipótesis central) | respondida por campaña e15-E5/E5-real (GATE D NO CUMPLE) | ~~acceso a modelos~~ ✅ |
| E4 | modificación incremental con modelos | respondida por campaña e15-E3 (sin ventaja concluyente) + parcial offline (arriba) | ~~acceso a modelos~~ ✅ |
| E5 | depuración: stack trace vs error estructurado | respondida por campaña e15-E4 (3/9 = 3/9) | ~~acceso a modelos~~ ✅ |
| E6 | round-trip T↔B | ✅ PASS 500k | — |
| E7 | puente latente [X] | pendiente | prioridad baja |
