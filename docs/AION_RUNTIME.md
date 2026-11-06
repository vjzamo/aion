# AION_RUNTIME

> Estado: v0.1 — estrategia de FASE 1; implementación en FASE 4+. Fuente: `fase1-investigacion/08-estrategia-compilacion-ejecucion.md` §2.

## Diseño
- **Unidad de ejecución**: WASM + Component Model (sandbox probado [E]); capacidades como gates de syscall; sin capacidad = sin acceso.
- **Concurrencia**: scheduler cooperativo + preemptivo (estilo BEAM) para efectos `agent`/`async`.
- **Tareas agentivas**: procesos supervisados (árboles de supervisión) con presupuesto (tokens/tiempo/memoria) y capacidades mínimas por contrato; reanudables desde snapshots de contexto direccionados por hash.
- **Recursos**: medición por tarea con límites duros; telemetría estructurada configurable.
- **Persistencia**: contexto como objetos Merkle direccionados por contenido; rehidratación verificable.

## Mapa prompt §8 → mecanismo
local/remota/distribuida → orquestador P (MVP local) · sandboxing → WASM · límites → metering · fallos → supervisión · cancelación/reanudación → snapshots · compatibilidad → manifiesto de versión.

## Pendientes FASE 2/4
Modelo de memoria final (WASM-GC?) · política de scheduling real · formato de snapshots · telemetría mínima.
