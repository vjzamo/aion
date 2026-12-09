# AION_EXPERIMENTS_E1_E5 — estado de la campaña

> Congelación: `aion-v0.4.0-exp` (commit base `a5cd854`). Detalles: `AION_EXPERIMENT_FREEZE.md`.
> Regla inviolable: ningún resultado de modelo se declara hasta existir como registro trazable en `experiments/e15/results/`.
>
> **ESTADO 2026-12-09: CAMPAÑA EJECUTADA Y CERRADA** — 255 registros reales (E1 90 + E3 72 + E4 18 + E2 36 + E5-real 39; 0 dry-run). Veredictos de gates: `AION_PHASE_5_4_REPORT.md` §5; decisión estratégica: **ADR-015**. Las filas "pendiente de credencial" de abajo son el estado histórico pre-campaña.

## Infraestructura (LISTA — `experiments/e15/`)

| Componente | Estado |
|---|---|
| Adaptadores: OpenAI, Anthropic, Google, DeepSeek, Z.ai, vLLM local | ✅ `providers.py` (credenciales por env `AION_E1_*`; contabilidad provider-first; coste vía `pricing.json` versionado) |
| E1: 6 tareas semilla (algoritmos ×2, estructuras ×2, negocio, validación) × representaciones (python, aion-t) × ≥5 repeticiones, orden aleatorizado, bootstrap IC 95% | ✅ harness validado: las 6 tareas gradúan sus soluciones de referencia en ambas representaciones (6/6 PASS) |
| E3: 6 cambios (añadir/condición/api/algoritmo/dependencia/permisos) × 3 brazos (regen/diff/delta) | ✅ offline medido; model-loop listo pendiente de credenciales |
| E4: corpus de defectos (lógica, runtime, regresión) × brazos (traceback vs Error estructurado) | ✅ corpus verificado: 3/3 reproducen, 3/3 fixes de referencia pasan |
| E5: pipeline de 5 roles × 6 modos (A–F) con contabilidad por transferencia | ✅ dry-run; corrida real requiere credenciales |

## Resultados ya medidos (sin modelos — deterministas)

### E3-offline (payloads mecánicos, bytes)
| Cambio | regen | diff | delta | delta/regen |
|---|---|---|---|---|
| C1 añadir | 497 | 255 | 447 | 0,90 |
| C2 condición | 387 | 305 | **188** | **0,49** |
| C3 api | 404 | 408 | 497 | 1,23 |
| C4 algoritmo | 411 | 304 | **211** | **0,51** |
| C5 dependencia | 491 | 613 | 577 | 1,18 |
| C6 permisos | 461 | 455 | **227** | **0,49** |

Lectura honesta: delta gana cuando el cambio toca pocas definiciones
(4/6 casos, ~0,5×) y pierde cuando reescribe definiciones enteras
(C3/C5: el delta transporta la def completa). El dial fino (edits de
subárbol) ya mitiga parte; la conclusión definitiva requiere el ciclo
completo con modelos (¿el modelo APLICA bien el delta?).

### E5-dry-run (bytes por transferencia en el escenario semilla)
A-prose 2099 · B/C 2267 · D-aion-t 1795 · E-refs 1285 · **F-deltas 1200**.
Proxy declarado (bytes≠tokens); verificación con modelos pendiente.

## Pendiente de credenciales (lo único que bloquea resultados)

Variables de entorno (una basta para empezar; varias permiten comparativa entre fabricantes):
```
AION_E1_OPENAI_API_KEY      # OpenAI
AION_E1_ANTHROPIC_API_KEY   # Anthropic
AION_E1_GOOGLE_API_KEY      # Google
AION_E1_DEEPSEEK_API_KEY    # DeepSeek (la más económica para la campaña completa)
AION_E1_ZAI_API_KEY         # Z.ai
AION_E1_VLLM_BASE_URL       # modelo local (sin coste por token)
```
Corrida mínima recomendada: DeepSeek (5 fabricantes-tareas cubiertas a coste
mínimo) o vLLM local (coste cero, requiere GPU para modelos con constrained
decoding). Ejecución: `run_e1.py --models deepseek --reps 5`.

## Pendiente de expansión (antes de la campaña definitiva)
- E1: completar de 6 a ≥20 tareas cubriendo las 10 categorías del mandato;
  APIs/BD/red/ficheros requieren efectos net/fs en el runtime (no implementados
  — bloqueo de alcance declarado, no oculto).
- E2: protocolo de comprensión (predict-output + reconstrucción) con gradador.
- E4: ampliar a 8 clases (concurrencia/integración requieren runtime v0.5).
- E5: aplicación real de parches/deltas por el modelo (aplicador de diffs).
