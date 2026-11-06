# AION_KNOWN_LIMITATIONS

> Registro vivo de limitaciones conocidas (prompt regla 12: no ocultarlas). Nada aquí es vergonzoso; ocultarlo sí estaría prohibido.

## Limitaciones de conocimiento (hoy)
1. **H1 falla en el subconjunto medido**: E0-parcial muestra que AION-T consume MÁS tokens que Python en 4 tareas pequeñas estáticas (1,08×–1,12×) aunque menos bytes (0,85×). La ventaja de tokens NO está demostrada en generación puntual; la hipótesis de valor vive en relevos/deltas/multi-módulo (H3) — no medida aún.
2. **Sin datos de modelos**: E1–E5 (fiabilidad, in-context, relevos, deltas con modelos, depuración) requieren acceso a modelos; sin ellos el valor de AION sigue siendo apuesta de diseño.
3. El hueco de mercado (02 §5) se verificó contra búsquedas puntuales (2026-11-06), no contra una revisión bibliográfica sistemática.

## Limitaciones estructurales del diseño
4. **Prior de pre-entrenamiento**: Python/JS parten con ventaja masiva (confirmada ya en E0: tokenizan mejor); AION necesita in-context learning suficiente (riesgo A1 de la autocrítica; primera causa plausible de cancelación — G1).
5. **Los modelos no pueden emitir hashes ni leer B**: el direccionamiento exige tooling en el bucle (ADR-004) — no funciona sin infraestructura.
6. **La canonicidad T↔B es frágil en los bordes** (flotantes, unicode, orden) — mitigada por CBOR determinista + reglas canónicas + fuzzing E6 (500k PASS); sigue siendo el punto técnico más delicado; la prueba formal está pendiente.
7. **La seguridad es tan fuerte como la base de aislamiento**: el prototipo usa aislamiento LÓGICO (evaluadores con gas); el sandbox WASM real (ADR-003) no está activado aún.
8. **"Optimización algorítmica automática" profunda** (prompt §7) es hoy especulativa; el prototipo no incluye optimizador.
9. **Riesgo de adopción**: sin ecosistema, el lenguaje no llega a estándar aunque la tecnología funcione (la cuña de 07 §6 es la apuesta mitigadora).

## Limitaciones del prototipo v0.1 (declaradas)
10. Recursión sobre la pila del host (límite ampliado; producción: trampolín/WASM).
11. Sin perfiles de presentación (ADR-006 sin implementar) — no hay dial de redundancia medible aún.
12. Delegación agentiva local, síncrona y monomórfica en tipos ([i64]→i64); sin sesiones ni descubrimiento.
13. Deltas cubren defs; meta/importaciones viajan aparte; sin firmas criptográficas aún.
14. Contratos = meta-tests de módulo; contratos por definición e invariantes → FASE 7.
15. Ruta semántica de errores gruesa (módulo/def); falta hash+nodo fino.

## Limitaciones de recursos
16. FASE 5 completa (E1–E5) requiere acceso a modelos con decodificación restringida (API comercial o vLLM+XGrammar local) — bloqueante registrado en NEXT_ACTIONS.
