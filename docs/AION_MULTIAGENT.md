# AION_MULTIAGENT — diseño de colaboración multiagente

> Complementa `AION_RESEARCH.md` (§14) y `experiments/e15/run_e5.py` (harness).

## Roles y pipeline (E5)

architect → developer → reviewer → tester → integrator

Cada transferencia entrega: (artefacto o referencia) + (contrato: tests) +
(presupuesto) + (capacidades). El receptor verifica ANTES de trabajar:
1. hash del artefacto contra el pin,
2. typecheck local,
3. tests del contrato.

## Modos A–F (definidos y contabilizados en el harness)

| Modo | Qué viaja | Ventaja esperada | Riesgo |
|---|---|---|---|
| A prose | descripción natural | cero infraestructura | ambigüedad acumulativa (P2) |
| B python-refs | código completo | familiaridad (prior de entrenamiento) | verbosidad; sin verificación |
| C json | código+datos en JSON | estructura | igual de verboso; sin semántica |
| D aion-t | módulo canónico completo | canonicidad + verificación | retransmite lo estable |
| E aion-refs | refs por hash + defs nuevas | no retransmite lo estable | requiere recuperación |
| F aion-deltas | delta firmado + refs | mínimo flujo | aplica correctamente el modelo? |

## Memoria semántica compartida (modo F completo — diseño)

- Almacén CAS (content-addressed) local por agente; sincronización por
  intercambio de deltas firmados (sin servidor central).
- Entrada de memoria: {hash, def, contrato, autor, firma} — auditable.
- Recuperación: solo defs ausentes; verificación local por hash al recibir.

## Métricas contabilizadas por transferencia (implementadas)
tokens del mensaje (provider-first), bytes del artefacto, refs recuperadas
× coste de recuperación, llamadas, latencia, corrección final del test set.

## Estado
Diseño + harness + dry-run listos. Corridas reales: bloqueadas por
credenciales (ver `AION_EXPERIMENTS_E1_E5.md`).
