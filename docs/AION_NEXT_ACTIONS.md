# AION_NEXT_ACTIONS

> Cola de trabajo priorizada. Se actualiza al final de cada sesión (prompt §20).

## Bloqueante principal (decisión del usuario necesaria)
**Acceso a modelos** para E1–E5 (fiabilidad, in-context, relevos, deltas, depuración). Opciones:
1. API comercial con structured outputs (OpenAI/Anthropic/… + clave) — más rápido.
2. vLLM + XGrammar local con modelo abierto (Qwen/Llama) — gratis tras instalación, requiere GPU/CPU suficiente.
Sin esto, la FASE 5 no puede decidir G1 con datos de modelos.

## Trabajo no bloqueado (siguiente sesión)
1. **Ampliar suites S1–S3** (datasets + referencias Python + AION): subir de 4 tareas a 20 (S1) y añadir 1 sistema multi-módulo (S3) — necesario para H3 (relevos) cuando haya modelos, y medible offline en bytes/tokens ya.
2. **Perfiles de presentación (ADR-006)**: implementar el dial de verbosidad (perfil canónico + perfil legible) con verificación de semántica idéntica — prepara E1.
3. **M2 restante**: prueba formal de P1 (progresión/preservación) sobre el núcleo reducido; conmutabilidad P3.
4. **Rust (ADR-002)**: esqueleto del puerto de aion-core a Rust (lexer+parser+CBOR) cuando el diseño se congele tras S1.
5. **Higiene**: git init del proyecto (ahora mismo no hay control de versiones — regla 14 del prompt pide copias de seguridad antes de cambios destructivos).

## Criterio de parada de esta fase
Si el usuario no habilita acceso a modelos, continuar por 1–2 y 5 (valor offline: más datasets + dial + versionado) hasta agotar utilidad offline.
