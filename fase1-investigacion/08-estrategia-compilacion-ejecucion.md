# FASE 1 · Entregable 8 — Estrategia de compilación y ejecución

> Principio (prompt §7): el compilador no modifica el comportamiento observable sin autorización explícita. Toda optimización es verificada.

## 1. Pipeline de compilación (multinivel, estilo MLIR)

```
AION/S (semántica canónica, validada)
  │  typecheck + análisis de efectos + contratos
  ▼
HIR-core      — IR tipado independiente de hardware (funcional, SSA-like)
  │  optimización global verificada (e-graphs + validación de traducción)
  ▼
HIR-platform  — dialectos: core / tensor / agent
  │  selección de recursos, planificación
  ▼
Backends:  WASM+Component Model (primero) → nativo (Cranelift/LLVM) → GPU/NPU (Fase 6+)
```

- **Optimización por saturación de igualdad** (egg/egglog [E]) sobre HIR-core con modelo de coste; **cada transformación se valida** (translation validation: comprobación de equivalencia semántica por-instancia, no prueba total del compilador) — garantía del prompt §7.
- **La intención semántica no se "adivina"**: los contratos y efectos declarados en S son las pistas de optimización (pureza → memoización legal, efectos → orden observable invariante). La "optimización algorítmica automática" ambiciosa del prompt se delimita: MVP = eliminación de redundancia + memoización de puros + fusion de operaciones; reescrituras algorítmicas profundas = Fase 6 como transformaciones *opt-in* verificadas.

## 2. Runtime (AION/R)

| Requisito del prompt §8 | Mecanismo |
|---|---|
| Local/remota/distribuida | WASM como unidad de ejecución; orquestador de tareas P; MVP local, distribución Fase 7 |
| Sandboxing/aislamiento | WASM sandbox + capacidades por componente (sin capacidad = sin syscall) [E] |
| Gestión de recursos/limites | Medición por tarea: tokens externos, tiempo, memoria, FLOPs; límites duros en el scheduler |
| Concurrencia | Efectos `agent`/`async` con scheduler cooperativo + preemptivo (estilo BEAM [E]) |
| Fallos/recuperación/cancelación/reanudación | Árboles de supervisión [E] sobre tareas agentivas; tareas reanudables desde snapshots de contexto persistentes |
| Persistencia | Contexto persistente = objetos direccionados por hash (Merkle); reanudación = rehídración verificable |
| Trazabilidad/telemetría | Eventos estructurados por tarea; configurable por contrato |
| Compatibilidad entre versiones | Manifiesto declara versión mínima; runtime rechaza estructuradamente lo no soportado |

## 3. Selección de hardware (prompt §7: CPU/GPU/NPU)

- MVP: CPU vía WASM. El dialecto tensor (Fase 6+) declara operaciones de dominio matemático; el backend elige dispositivo según capacidades declaradas por el runtime (estilo: WASI + extensiones; paralelismo con SIMD/threads de WASM).
- La semántica de resultados numéricos flotantes se fija en la especificación (reproducibilidad vs rendimiento: modo estricto IEEE determinista vs modo rápido autorizado por contrato).

## 4. Relación con la capa agentiva

- Cada `task` P se ejecuta como proceso supervisado con presupuesto (tokens/tiempo/memoria) y capacidades mínimas exigidas por su contrato.
- Resultado de tarea = valor tipado + evidencia (tests pasados, hashes de artefactos, logs resumidos) → verificable por el emisor sin re-ejecutar.

## 5. Decisiones abiertas (registradas en docs/AION_DECISIONS.md)

- ¿GC sobre WASM nativo (WASM GC proposal) o conteo de referencias propio? → decidir en Fase 2 con benchmark de memoria.
- Modelo de punteros/referencias en HIR-core (linealidad explícita vs GC puro) → Fase 2.
- Estrategia de reproducibilidad de compilación (hash del binario vs hash del HIR) → Fase 3.
