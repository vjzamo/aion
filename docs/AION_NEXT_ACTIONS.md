# AION_NEXT_ACTIONS

## Prioridad actual (2026-12-09, cierre sesión 17): CAMPAÑA CERRADA — ejecutar reposicionamiento ADR-015
1. ~~Z5 + campaña E1–E5 con credencial~~ ✅ **HECHO (medido)**: Z5 FAIL 32.8% < 80% (umbral pre-registrado, NO tunado); campaña completa con 255 registros reales (E1 90 + E3 72 + E4 18 + E2 36 + E5-real 39; 0 dry-run) — veredictos en `AION_PHASE_5_4_REPORT.md` §5.
2. ~~E5 con protocolo ZERO~~ ✅ **HECHO (medido)**: E5-real (runner `e5_real.py`, protocolo pre-registrado en changelog V) — **GATE D NO CUMPLE**: B-python-refs 2441.3 tok/rep 3/3 (baseline más barato Y perfecto); D-aion-t 3418.3 (1.40× B) 2/3; G-aion-zero 3856.0 0/3 (9/9 ops inválidas); A-prose 8577.7 3/3. Re-evaluable sin llamadas: `run_e5.py --agg`.
3. ~~Cruce ZERO×E1–E5~~ ✅ **HECHO (medido)**: brazo zero en E1 63.3% ops_valid; en E3 zero 11.1% / delta 0% — mismo patrón que Z5 (hábitos `->` del modelo + sintaxis AION estricta).
4. **Ejecutar ADR-015**: reposicionamiento hacia los activos verificados — backlog pendiente de priorizar por el promotor (ver secciones inferiores y `AION_DECISIONS.md` "Decisiones pendientes").
5. ~~Shim OpenAI-compatible~~ ✅ **HECHO**: `aionzero/shim.py` — endpoint `GET /v1/models` + `POST /v1/chat/completions` que sirve el resolvedor ZERO determinista (protocolo estructural ops/call/query/list, `usage=0` = coste API cero, errores `{code,message,repair}`); tests 12/12 + smoke CLI con curl.
6. Bridges de interop runtime (host-defs) — requiere decisión sobre el núcleo congelado (la campaña ya está cerrada; la decisión sigue pendiente).


> Cola de trabajo. Se actualiza al final de cada sesión (prompt §20).

## ESTADO: cola offline cerrada tras 7 ciclos (sesiones 3–10)
Programa offline ejecutado y medido: ADR-011/012/013, dial fino por modelo, suites S1/S2/S3, D v0.2 con firmas, E0 v5 multi-fabricante (5 tokenizadores), E4-offline, **P1+P3 demostradas mecánicamente en Lean (FASE 3 completa)**, E6 revalidado tras cada cambio.

## FASE 5 (CERRADA — 2026-12-09)
Infraestructura E1–E5 congelada (`aion-v0.4.0-exp`) y campaña **ejecutada con credencial real**: 255 registros auténticos, 0 dry-run, 5 defectos de harness corregidos bajo F5.3 §2 con divulgación completa (changelog IV–VI). Veredictos medidos: GATE A desfavorable · B AION pierde · C sin ventaja · D NO CUMPLE · E aplicado · Z5 FAIL → **ADR-015**.

## AION-MEMORY (propuesta — NO INICIADA sin autorización expresa)
`docs/AION_MEMORY_RESEARCH.md`: estudio independiente de reducción de RAM/VRAM/latencia por optimización automática (PagedAttention, prefix caching, KV cuantizada, speculative decoding, constrained decoding). Conclusión del estudio: el stack de serving es maduro; la palanca propia de AION es la reducción de tokens (se demuestra en E1–E5); la idea distintiva registrada [X] es "contenido del módulo como clave de caché de prefijos multiagente". Gate de entrada (GATE D): **NO CUMPLE medido 2026-12-09** → la idea queda archivada por su propio gate; reabrir solo con nueva evidencia.

## Único camino con valor científico restante: ejecutar el reposicionamiento ADR-015
~~Acceso a modelos para E1–E5~~ ✅ Resuelto (ruta comercial nodeclub y ruta local vLLM ambas validadas y usadas). Camino actual: backlog de activos verificados según ADR-015 — sandbox WASM, telemetría mínima, formato de snapshots, refs mutables + value restriction (v0.5), zero-ops v1.1, puerto Rust completo (ver `AION_DECISIONS.md` "Decisiones pendientes" y "Opción B" abajo) — **a priorizar por el promotor**.

## Opción B — solo con instrucción específica del usuario
1. **Refs mutables + value restriction** (v0.5): activaría la condición de revisión del ADR-013; gran cambio semántico.
2. **S2 hasta 10 utilidades**.
3. ~~P1 en Lean 4~~ ✅ HECHA (CoreSoundness.lean, FASE 3 completa).
4. ~~Rust (ADR-002)~~ ✅ HECHO Y SUPERADO: prototype-rs con typechecker+intérprete completos — conformance sintáctica (2.032/2.032) y semántica (31/31) con Python.
5. **Más tokenizadores** (Qwen/Llama/Gemma vía `transformers`) para E0/E1 multi-fabricante completo.

## Regla vigente
Toda ampliación requiere ADR con medición antes/después. Campaña cerrada: la prioridad científica (G1.3) fue decidida con datos (ADR-015).
