# AION_NEXT_ACTIONS

## Prioridad actual (2026-12-09): AION ZERO (ADR-014)
1. **Z5 + campaña E1–E5 con credencial** (único bloqueo externo): al configurar `AION_E1_*`, `auto_resume.py --run` ejecuta E1–E4 y ZERO queda validado con modelo real (umbral predefinido: ops válidas ≥80% sin reparación).
2. **E5 con protocolo ZERO**: los brazos multiagente deben usar ops por hash/nombre (delta-apply ya verificado) — medir coste total de agentes (§6 del mandato F5.2).
3. **Cruce ZERO×E1–E5**: re-medir E1/E3 con el harness ZERO cuando exista modelo (el brazo "convencional" ya está; añadir brazo "ZERO-ops" a run_e1/run_e3).
4. Shim OpenAI-compatible (`aionzero/shim.py`) para compatibilidad universal con cualquier SDK/endpoint.
5. Bridges de interop runtime (host-defs) — requiere decisión sobre el núcleo congelado (NO antes de la campaña).


> Cola de trabajo. Se actualiza al final de cada sesión (prompt §20).

## ESTADO: cola offline cerrada tras 7 ciclos (sesiones 3–10)
Programa offline ejecutado y medido: ADR-011/012/013, dial fino por modelo, suites S1/S2/S3, D v0.2 con firmas, E0 v5 multi-fabricante (5 tokenizadores), E4-offline, **P1+P3 demostradas mecánicamente en Lean (FASE 3 completa)**, E6 revalidado tras cada cambio.

## FASE 5 (ACTIVA — orden del promotor)
Infraestructura E1–E5 lista y congelada (`aion-v0.4.0-exp`). **Auto-reanudación lista**: `experiments/e15/auto_resume.py --watch` lanza la campaña en cuanto exista credencial (preflight de integridad incluido; estado actual WAITING_CREDENTIAL). Único bloqueante: credenciales de modelos (una variable de entorno basta; ver `AION_EXPERIMENTS_E1_E5.md`). Sin credenciales no se ejecuta ni se simula NADA.

## AION-MEMORY (propuesta — NO INICIADA sin autorización expresa)
`docs/AION_MEMORY_RESEARCH.md`: estudio independiente de reducción de RAM/VRAM/latencia por optimización automática (PagedAttention, prefix caching, KV cuantizada, speculative decoding, constrained decoding). Conclusión del estudio: el stack de serving es maduro; la palanca propia de AION es la reducción de tokens (se demuestra en E1–E5); la idea distintiva registrada [X] es "contenido del módulo como clave de caché de prefijos multiagente". Gate de entrada propuesto: GATE D.

## Único camino con valor científico restante: desbloquear FASE 5
**Acceso a modelos** para E1–E5 (decide G1.3 — relevos multiagente, deltas, mantenimiento multi-sesión):
1. **API comercial** con structured outputs (clave del usuario), o
2. **vLLM + XGrammar local** (modelo abierto; GPU/CPU).

## Opción B — solo con instrucción específica del usuario
1. **Refs mutables + value restriction** (v0.5): activaría la condición de revisión del ADR-013; gran cambio semántico.
2. **S2 hasta 10 utilidades**.
3. ~~P1 en Lean 4~~ ✅ HECHA (CoreSoundness.lean, FASE 3 completa).
4. ~~Rust (ADR-002)~~ ✅ HECHO Y SUPERADO: prototype-rs con typechecker+intérprete completos — conformance sintáctica (2.032/2.032) y semántica (31/31) con Python.
5. **Más tokenizadores** (Qwen/Llama/Gemma vía `transformers`) para E0/E1 multi-fabricante completo.

## Regla vigente
Toda ampliación requiere ADR con medición antes/después. Sin modelos, la prioridad científica (G1.3) no puede avanzar.
