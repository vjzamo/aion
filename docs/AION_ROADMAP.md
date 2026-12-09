# AION_ROADMAP

> Estado: **M0–M4 completados** (M4: 2026-12-09 — campaña real con credencial + decisión con datos ADR-015). Fuente detallada: `fase1-investigacion/10-roadmap-desarrollo.md`.

| Hito | Fase | Contenido | Aceptación | Estado |
|---|---|---|---|---|
| **M0** | 1 Investigación | Estado del arte, arquitecturas, candidata, modelo de tokens, plan de experimentos | 12 entregables coherentes | ✅ 2026-11-06 |
| **M1** | 2 Arquitectura | EBNF completa T v0.1, esquema CBOR B v0.1, D/P v0.1, ADRs 002a/008/009/010 | docs AION_GRAMMAR/SEMANTICS/PROTOCOL con la implementación como fuente | ✅ 2026-11-06 |
| **M2** | 3 Formalización | Semántica operacional + reglas de tipado; propiedades P1–P5 | **P1 demostrada mecánicamente** (núcleo puro, Lean 4.35, `#print axioms` = `[propext]`) · **P3 demostrada mecánicamente** (deltas con guardas) · P2 evidencia E6 700k · P4/P5 argumentadas con alcance declarado | ✅ completa (alcances declarados en FORMAL_SEMANTICS) |
| **M3** | 4 Prototipo | Python: parser→S→typechecker→B→intérprete→deltas→agentes; 5 ejemplos; conformance | **30/30 tests verde**; 5 programas ejecutan con metas correctas; E6 500k PASS | ✅ 2026-11-06 |
| **M4** | 5 Validación | E0 ✅ (21 tareas) · E4 ✅ (offline + modelo, 18 regs) · E6 ✅ (500k) · E1–E5 campaña real ✅ (255 registros, 0 dry-run) · gates A–E medidos + Z5 | acceso a modelos; decisión G1 con datos | ✅ 2026-12-09 — decisión con datos: ADR-015 |
| **M5** | 6 Optimización | e-graphs + validación de traducción; bench computacional; perfiles ADR-006 | mejoras sin violar equivalencia | ⬜ |
| **M6** | 7 Ecosistema | stdlib ampliada, registro, perfiles MCP/A2A, sandbox WASM, contratos por def | 2 pipelines externos solo con spec+conformance | ⬜ |
| **M7** | 8 Estandarización | spec pública, REPs, licencias, conformance certificable | reimplenación por terceros | ⬜ |
| **M8** | 9 Adopción | ≥2 implementaciones independientes; criterios §21 | evidencia por criterio | ⬜ |

Regla activa: ninguna fase se cierra sin superar sus pruebas — M2 cerrada con P1/P3 demostradas mecánicamente (Lean 4.35, sin sorry); M4 cerrada con campaña real y decisión G1/E tomada con datos (ADR-015).
