# AION_NEXT_ACTIONS

> Cola de trabajo priorizada. Se actualiza al final de cada sesión (prompt §20).

## Bloqueante principal (decisión del usuario necesaria)
**Acceso a modelos** para E1–E5. Opciones:
1. API comercial con structured outputs (clave del usuario).
2. vLLM + XGrammar local (modelo abierto; requiere GPU/CPU).
La hipótesis de valor de AION ya NO está en la compacidad estática (E0: 1,42× tokens peor que Python en 21 tareas) sino en H3: **relevos multiagente, deltas y mantenimiento multi-sesión**. Solo E3/E4 pueden decidir G1.

## Trabajo no bloqueado (siguiente sesión, por prioridad)
1. **Atacar la estructura fija** (respuesta de diseño a E0): 
   a. Imports por capacidad implícita (omitir @use cuando el nombre es único en el universo de módulos cargados — verificación difiere al tooling) y medir el ahorro.
   b. Anotaciones ligeras: firma solo en B/manifiesto, cuerpo autónomo en T con verificación diferida; comparar tokens.
   c. Repetir E0 con las variantes → decidir si entran en la gramática v0.2 (ADR nuevo).
2. **S2 (10 utilidades con tests)** para acercar el régimen de medición al real (módulos medianos donde el coste fijo se amortiza).
3. **E4 offline acotado**: ciclo de modificación herramienta↔herramienta (sin modelo): parchear módulos vía deltas entre "agente emisor" y "receptor" simulados con el prototipo y medir bytes/tokens transferidos vs diff textual de Python (difflib) — primer dato real de H3b sin modelos.
4. **M2 mecánico**: llevar P1 a Lean 4 (o aceptar formalmente el esbozo como estado final de FASE 3 — decidir).
5. **Rust (ADR-002)**: puerto del lexer+CBOR cuando la gramática v0.2 se congele.

## Regla vigente
No ampliar más la superficie del lenguaje hasta decidir G1 con datos de modelos; priorizar lo que acerca E1–E5 o reduce el coste fijo medido.
