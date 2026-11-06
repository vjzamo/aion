# AION_NEXT_ACTIONS

> Cola de trabajo. Se actualiza al final de cada sesión (prompt §20).

## ESTADO: cola offline cerrada tras 3 ciclos (sesiones 4–6)
Programa offline ejecutado y medido: ADR-011 (−6,3%), ADR-012 (−9% adicional), ADR-013 (polimorfismo), dial fino por modelo, suites S1/S2/S3, D v0.2 con firmas, E0 v4, E4-offline, formalización P1–P5, E6 revalidado tras cada cambio de serializador.

## Único camino con valor científico restante: desbloquear FASE 5
**Acceso a modelos** para E1–E5 (decide G1.3 — relevos multiagente, deltas, mantenimiento multi-sesión):
1. **API comercial** con structured outputs (clave del usuario), o
2. **vLLM + XGrammar local** (modelo abierto; GPU/CPU).

## Opción B — solo con instrucción específica del usuario
1. **Refs mutables + value restriction** (v0.5): activaría la condición de revisión del ADR-013; gran cambio semántico.
2. **S2 hasta 10 utilidades**.
3. **P1 en Lean 4** o aceptación formal del esbozo como cierre de FASE 3.
4. **Rust (ADR-002)**: puerto lexer+parser+CBOR (requiere instalar toolchain en este entorno).
5. **Más tokenizadores** (Qwen/Llama/Gemma vía `transformers`) para E0/E1 multi-fabricante completo.

## Regla vigente
Toda ampliación requiere ADR con medición antes/después. Sin modelos, la prioridad científica (G1.3) no puede avanzar.
