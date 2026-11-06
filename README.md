# AION — AI-Native Programming Language & Universal AI Execution Infrastructure

> Proyecto regido por `prompt` (directiva maestra). Estado: **M0–M3 completados, M4 parcial — 2026-11-06** (FASE 1-2 ✅, formalización parcial, prototipo funcional con conformance 30/30, E6 500k PASS; E1–E5 pendientes de acceso a modelos).

## Qué es AION (tesis en una frase)
Un **sustrato semántico canónico y direccionado por contenido** con **serialización dual texto/binario** de semántica idéntica, un **protocolo de deltas y tareas entre agentes**, y un **runtime aislado y medido** — donde efectos y capacidades son el mismo mecanismo, y donde todo error, contrato y tarea es un valor tipado del lenguaje. Diseñado exclusivamente para que las IAs programen, entiendan, modifiquen y verifiquen software con coste total (tokens × fiabilidad) mínimo e independiente de fabricantes.

## Estructura
| Ruta | Contenido |
|---|---|
| `prompt` | Directiva maestra original (intacta) |
| `docs/` | Sistema de continuidad: 16 documentos (`AION_MASTER_SPEC`, `AION_DECISIONS` con ADRs 001–007, `AION_CURRENT_STATE`, `AION_NEXT_ACTIONS`, …) |
| `fase1-investigacion/` | Los 12 entregables de FASE 1 (§22 del prompt): 01 limitaciones · 02 matriz · 03 diez arquitecturas · 04 candidata · 05 representación · 06 modelo de tokens · 07 interoperabilidad · 08 compilación/ejecución · 09 experimentación · 10 roadmap · 11 gates de continuidad · 12 autocrítica |
| `estado-del-arte/fuentes.md` | Fuentes externas verificadas (con fecha) |
| `experiments/` | E0 (línea base estática, medido) · E6 (fuzzing T↔B, 500k PASS) · `.venv` |
| `prototype/` | aion-core v0.1 (Python): parser, typechecker, intérprete, serialización B, deltas, capa agentiva; `tests/` conformance 30/30; `tools/` |

## Dónde mirar primero
1. `docs/AION_CURRENT_STATE.md` — estado real hoy.
2. `fase1-investigacion/04-arquitectura-candidata.md` — el diseño.
3. `docs/AION_NEXT_ACTIONS.md` — la siguiente sesión (FASE 2: gramática EBNF + esquema CBOR).

## Reglas de oro del proyecto
Sin resultados inventados · sin benchmarks sin scripts+logs · clasificación obligatoria [E]xistente/[A]daptación/[I]novación/[X]perimental · fases con gates objetivo G1–G4 que pueden **cancelar** el proyecto · ninguna fase se cierra sin superar sus pruebas.
