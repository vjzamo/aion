# AION — PHASE 5.1 REAL-WORLD REPORT

> Estado: **INFRACESTRUCTURA VALIDADA — EJECUCIÓN CON MODELOS DETENIDA EN EL PUNTO EXACTO QUE REQUIERE CREDENCIALES** (§2 del mandato: "detente únicamente en la ejecución que la necesita").
> Congelación: `aion-v0.4.0-exp` (lenguaje evaluado: commit `a5cd854` — intacto durante la fase).
> Harness: `experiments/e15/` (evoluciona independiente del lenguaje, §1).
> Fecha: 2026-11-06. Ningún resultado de modelo es simulado o inventado.

## 1. Validación de infraestructura (ejecutada, sin credenciales externas)

| Verificación (§2 del mandato) | Resultado |
|---|---|
| Compatibilidad real del adaptador (petición/headers/payload contra servidor HTTP mock) | PASS (`test_providers_mock.py`) |
| Contabilidad de tokens provider-first (usage del proveedor) | PASS |
| Registro de costes vía pricing.json versionado | PASS (coste calculado = f(usage, tabla)) |
| Gestión de errores (401/HTTP → Completion trazable, sin excepción) | PASS |
| Persistencia JSONL + clave de reanudación (model\|task\|rep\|i) | PASS |
| Reanudación de campañas | Implementada (celdas completas se saltan al re-ejecutar) |
| Graduación objetiva E1 | PASS (6/6 soluciones de referencia gradúan en ambas representaciones) |
| Gradadores objetivos E2 | PASS (7 preguntas/tarea con claves verificadas por ejecución) |
| E3-offline (payloads mecánicos, 6 cambios × 3 brazos) | MEDIDO (tabla abajo) |
| E4 corpus (defectos reproducen + fixes de referencia pasan) | PASS 3/3 |
| E5 aplicador de deltas emisor→receptor sin contexto compartido | **PASS** (delta aplica, hash destino verificado, contrato verificado) |
| E5 dry-run contabilidad por modo (A–F) | MEDIDO (proxy bytes declarado como tal) |

**Disponibilidad de proveedores**: NINGUNA credencial presente en el entorno
(`AION_E1_*` no configuradas). Por mandato §2, la ejecución E1 se detiene aquí.

## 2. Resultados deterministas ya obtenidos (sin modelos)

### E3-offline — payloads mecánicos por brazo (bytes)
| Cambio | regen | diff | delta | delta/regen |
|---|---|---|---|---|
| C1 añadir | 497 | 255 | 447 | 0,90 |
| C2 condición | 387 | 305 | **188** | **0,49** |
| C3 api | 404 | 408 | 497 | 1,23 |
| C4 algoritmo | 411 | 304 | **211** | **0,51** |
| C5 dependencia | 491 | 613 | 577 | 1,18 |
| C6 permisos | 461 | 455 | **227** | **0,49** |

Lectura honesta: delta gana ~0,5× cuando el cambio es quirúrgico; pierde
cuando reescribe definiciones enteras (C3/C5). **La conclusión definitiva
requiere el ciclo con modelo** (¿aplica correctamente el delta?).

### E5-dry-run — bytes por transferencia (escenario 3 pasos, 5 roles)
A-prose 2099 · B/C 2267 · D-aion-t 1795 · E-refs 1285 · **F-deltas 1200**.
Proxy declarado: bytes ≠ tokens; incluye el coste de recuperación en E/F.

## 3. Metodología de las corridas (predefinida en la congelación)

- ≥5 repeticiones por celda; orden aleatorizado (semilla 2026); IC 95% bootstrap.
- Resultados individuales en `e1_raw.jsonl` + agregados por celda SIN mezclar modelos.
- Prompts semánticamente idénticos entre representaciones (solo difiere el formato de salida).
- Gradación oculta: vectores de prueba no revelados en el prompt; el harness ejecuta.
- Reanudación por celda; errores conservados con registro (nada se elimina).
- Métricas: tokens in/out (provider-first), coste USD (tabla versionada), latencia,
  llamadas hasta correcto, pass-rate, corrección final, regresiones.

## 4. Punto de parada y solicitud exacta (§2 y §4)

**E1 no puede ejecutarse sin credencial.** Se requiere UNA de:

```
export AION_E1_DEEPSEEK_API_KEY=<clave>   # recomendada para arrancar (coste mínimo)
export AION_E1_OPENAI_API_KEY=<clave>     # o Anthropic/Google/Z.ai
export AION_E1_VLLM_BASE_URL=<endpoint>   # o modelo local sin coste por token
```

Configurada la variable, la campaña se lanza con:
`python experiments/e15/run_e1.py --models deepseek --reps 5`

## 5. Estado por experimento (honesto)

| Experimento | Estado |
|---|---|
| E1 generación | 🟡 harness+graduación validados; **detenido: sin credencial** |
| E2 comprensión | 🟡 protocolo con gradadores objetivos implementado y verificado; corrida pendiente de credencial |
| E3 modificación | 🟢 offline medido; 🟡 brazos con modelo pendientes (aplicador de parche/delta por el modelo: implementación del parser de diffs en iteración siguiente) |
| E4 depuración | 🟢 corpus verificado 3/3; 🟡 brazos con modelo pendientes |
| E5 multiagente | 🟢 protocolo emisor→receptor con delta verificado (PASS); 🟡 corrida con 5 agentes pendiente de credencial |

## 6. Decisión de continuidad

La FASE 5 NO está completada (§10 del mandato: "hasta que E1-E5 tengan
resultados reales y reproducibles"). La infraestructura lo está; la evidencia
con modelos llegará en cuanto exista la credencial. Mientras tanto se conserva
cada registro determinista con su script.
