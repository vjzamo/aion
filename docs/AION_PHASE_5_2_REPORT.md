# AION — PHASE 5.2 REPORT

> Fecha: 2026-11-06. Congelación intacta: `aion-v0.4.0-exp` → `a5cd854` (verificado, cero diffs en `prototype/aioncore` y `prototype-rs/src`).
> Suite: 144 passed + 2 skipped. Rust: 32/32 módulos PASS. Diferenciales: sintáctico 2.032/2.032, semántico 31/31.

## 1. Auditoría de estado (§3) — resultado

| Verificación | Resultado |
|---|---|
| Tag `aion-v0.4.0-exp` → `a5cd854` | ✅ intacto |
| Lenguaje congelado sin cambios desde la congelación | ✅ (git diff vacío) |
| Suite de conformidad | ✅ 144+2skip |
| Adaptadores / persistencia / reanudación / preflight | ✅ `launch_ok=true` |
| `campaign_state.json` | solo resultados deterministas previos (e3_offline, e4_corpus, e5_dryrun) — sin corridas de modelos |
| Credenciales `AION_E1_*` | **NINGUNA en el entorno** (verificado sin mostrar valores) |

## 2. Ejecuciones con modelos reales (§4–§7)

**Estado: BLOQUEADAS — cero credenciales.** Por §5: no simuladas, no fabricadas,
no sustituidas por mocks. Cada experimento queda en este estado:

| Exp. | Preparación | Corrida real |
|---|---|---|
| E1 | ✅ harness+graduación validados (6/6 referencias) | ⛔ sin credencial |
| E2 | ✅ **completado en esta fase**: protocolo con gradadores objetivos + modo modelo (prompt, parsing `RESULT:/DEPS:`, contabilidad, reanudación) | ⛔ sin credencial |
| E3 | ✅ **completado**: parser+aplicador de diffs unificados (round-trip 6/6, corruptos rechazados) + brazos regen/diff/delta listos | ⛔ sin credencial |
| E4 | ✅ corpus verificado 3/3 (reproduce + fix de referencia) | ⛔ sin credencial |
| E5 | ✅ **completado**: aplicador de deltas emisor→receptor verificado end-to-end (from/to_hash + typecheck + contrato) | ⛔ sin credencial |

**Ninguna corrida de modelos ha ocurrido. Ningún resultado de modelo existe.**

## 3. Resultados deterministas disponibles (sin modelos — ya registrados)

- E0 v5: 25 tareas × 5 tokenizadores reales — AION/Python 1,328–1,370 (estable entre fabricantes).
- E3-offline: delta 0,49× en cambios quirúrgicos; 1,18–1,23× cuando reescribe defs (6 casos medidos).
- E5-dry-run: contabilidad por modo (F-deltas 1200B < A-prose 2099B) — proxy bytes declarado.
- E6: 700k módulos, 0 fallos T↔B.

## 4. Completado en FASE 5.2 (harness, separado de la congelación)

1. **`diffutil.py`** — parser+aplicador de diffs unificados con búsqueda tolerante de contexto y rechazo de parches corruptos; selftest: 6/6 parches de E3 aplican exacto + corrupto rechazado.
2. **`run_e2.py` modo modelo completo** — prompts por representación, parsing de respuestas (`RESULT:/DEPS:`), gradación objetiva, contabilidad y reanudación.
3. **`run_e1.py` reanudación** por celda (model|task|rep|i).
4. **`aggregate.py`** — CSV resumen + matriz de ratios AION/Python por tarea y modelo (declarado: sin corridas → sin filas fabricadas).
5. F4 (auditoría) ajustado a detección perezosa de `@mod` duplicado — permitiendo el directorio de ejemplos con la variante v1/v2 sin perder la protección.

## 5. Gates (§12) — estado científico HONESTO

| Gate | Estado |
|---|---|
| A (amortización estática) | **INCONCLUSO** — medible parcialmente offline: coste fijo 62%→34% (S1→S2); el cruce N defs no se puede medir sin corpus mayor |
| B (E1 generación) | **INCONCLUSO** — sin corridas |
| C (E2/E3 comprensión-modificación) | **INCONCLUSO** — sin corridas con modelo |
| D (E5 multiagente) | **INCONCLUSO** — protocolo verificado, sin agentes reales |
| E (honestidad) | **APLICADO**: no se fuerza conclusión positiva; se declara inconcluso |

## 6. Bloqueos exactos y reanudación

Único bloqueo: credenciales `AION_E1_*` (ninguna en el entorno). Comando exacto de reanudación:
```
export AION_E1_DEEPSEEK_API_KEY=<clave>      # u otro proveedor
python3 experiments/e15/auto_resume.py --run # preflight + E1+E3+E4 automáticos; E2/E5 con --model
# o en espera continua: python3 experiments/e15/auto_resume.py --watch
```

## 7. Conclusión científica (independiente de afirmaciones del sistema)

**INCONCLUSO para todos los gates que dependen de modelos.** Lo demostrado a
fecha de hoy: representación canónica dual verificada entre dos
implementaciones, propiedades formales P1/P3, protocolo de deltas
emisor→receptor verificado end-to-end, y una desventaja de coste estático
medida (1,33–1,37× tokens vs Python). Lo no demostrado: cualquier ventaja de
E1–E5. La recomendación científica es **continuar la campaña en cuanto exista
credencial** y no declarar superioridad en ningún régimen hasta entonces.
