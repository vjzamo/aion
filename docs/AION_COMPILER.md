# AION_COMPILER

> Estado: v0.1 — estrategia de FASE 1; implementación empieza en FASE 4 (M3). Fuente: `fase1-investigacion/08-estrategia-compilacion-ejecucion.md`.

## Pipeline
```
S validado (tipos+efectos+contratos)
→ HIR-core (SSA-like, independiente de hardware)
   ↳ optimización por saturación de igualdad (egg/egglog) + validación de traducción
→ HIR-platform (dialectos core / tensor / agent)
→ Backends: WASM+Component Model (primero) → nativo Cranelift/LLVM → GPU/NPU (FASE 6+)
```

## Garantías
- El compilador no altera comportamiento observable sin autorización explícita (prompt §7); cada transformación se valida por instancia (translation validation).
- Determinismo estricto IEEE disponible como modo contractual; modo rápido requiere autorización en contrato.

## Delimitación honesta
MVP: eliminación de redundancia, memoización de puros, fusion. Reescrituras algorítmicas profundas ("optimizar algoritmos automáticamente"): FASE 6 como transformaciones opt-in verificadas — es la parte más especulativa del diseño.

## Decisiones abiertas
GC sobre WASM-GC vs conteo propio · linealidad vs GC puro en HIR-core · hash de compilación reproducible. → ADRs en FASE 2.
