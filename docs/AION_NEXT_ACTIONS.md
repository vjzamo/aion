# AION_NEXT_ACTIONS

> Cola de trabajo. Se actualiza al final de cada sesión (prompt §20).

## ESTADO: cola offline CERRADA (sesión 5)
El programa offline planificado está completo y medido. Todo lo que queda requiere una de estas dos cosas:

### Opción A — desbloquear FASE 5 (recomendada; decide G1)
Acceso a modelos para E1–E5:
1. **API comercial** con structured outputs (clave del usuario), o
2. **vLLM + XGrammar local** (modelo abierto; requiere GPU/CPU).
E3 (relevos multiagente) y E4 (deltas con modelos) son los experimentos que deciden si AION continúa, pivota o se cancela con datos.

### Opción B — instrucción específica del usuario (trabajo offline restante)
1. **v0.4 — polimorfismo de defs**: generalización HM a nivel de def (decisión de value-restriction con efectos tracked); eliminaría `polymorphic_needs_annotation`.
2. **S2 hasta 10 utilidades**.
3. **P1 en Lean 4** (prueba mecánica) o aceptación formal del esbozo como cierre de FASE 3.
4. **Rust (ADR-002)**: puerto lexer+parser+CBOR con gramática v0.3 congelada.
5. **Dial fino por modelo** (elegir perfil según tokenizador del consumidor — infraestructura lista).

## Regla vigente
Toda ampliación del lenguaje requiere ADR con medición E0 antes/después. Sin modelos, la prioridad científica (G1.3) no puede avanzar.
