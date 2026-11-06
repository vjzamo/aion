# AION_NEXT_ACTIONS

> Cola de trabajo priorizada. Se actualiza al final de cada sesión (prompt §20).

## Bloqueante principal (decisión del usuario necesaria)
**Acceso a modelos** para E1–E5: (1) API comercial con structured outputs, o (2) vLLM + XGrammar local. La evidencia actual concentra la hipótesis de valor en **G1.3: relevos multiagente + deltas + mantenimiento multi-sesión**. E0/E4-offline ya demostraron que el valor NO está en la compacidad estática de micro-tareas.

## Estado del trabajo offline (esta cola queda CERRADA salvo nueva instrucción)
Hecho y medido: suites S1/S2/S3, perfiles ADR-006, D v0.2 (subárbol+firmas), ADR-011 (−6,3%), análisis de cabecera, E4-offline, formalización P1–P5 con estados honestos, emit_grammar, git.

## Restante offline (solo si el usuario lo pide antes que modelos)
1. **v0.3 — parámetros nombrados** (`fn f(x: i64) -> i64`): ahorra tokens de anotación en fns con nombres cortos; ADR con medición E0 antes de adoptar.
2. **S2 hasta 10 utilidades** (parser de expresiones simple, cola de prioridad con listas, etc.).
3. **M2 mecánico**: P1 en Lean 4, o aceptación formal del esbozo como estado final de FASE 3.
4. **Rust (ADR-002)**: puerto lexer+CBOR con la gramática v0.2 congelada.

## Regla vigente
Toda ampliación del lenguaje requiere ADR con medición E0 antes/depués; prioridad absoluta a lo que desbloquea o aproxima E1–E5.
