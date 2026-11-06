# FASE 1 · Entregable 12 — Autocrítica: intento de refutación del diseño

> Orden del prompt §22: "Intenta demostrar que estás equivocado". Cada ataque se responde con mitigación concreta o cambio de diseño ya aplicado.

## A1 — "El prior de pre-entrenamiento subsidia a Python" (el ataque más serio)
Los modelos han visto billones de tokens de Python y ~0 de AION. Python parte con ventaja masiva en fiabilidad de primera pasada.
**Respuesta/mitigación**: (a) se mide directamente (E2, curva de in-context learning); (b) la gramática T se diseña regular y auto-evidente (estructuras cerradas, patrones repetitivos) para minimizar el coste de aprendizaje; (c) la apuesta estratégica está en el ciclo de vida (relevos, deltas, memoria), donde Python no tiene respuesta ni prior que valga (G1.3); (d) a futuro, si la cuña cuadra, los proveedores tienen incentivo para fine-tuning — pero **no es hipótesis del proyecto**. **Riesgo residual: alto. Es la primera causa plausible de cancelación (G1).**

## A2 — "Más denso = más errores = más caro"
La paradoja de redundancia (01) puede hacer que T pierda frente a Python.
**Respuesta**: el dial de redundancia (ADR-006) convierte esto en parámetro medible, no en apuesta; E1 es exactamente este experimento. Además la decodificación restringida desplaza el óptimo hacia más densidad de la que el texto libre permite.

## A3 — "Los modelos no calculan hashes; el direccionamiento por contenido es inviable en el modelo"
**Respuesta**: cierto y ya incorporado como ADR-004: las herramientas mintean y resuelven; los modelos solo emiten nombres. Coste: obliga a tooling en el bucle (aceptable: cualquier flujo agentivo serio ya lo tiene).

## A4 — "¿No es esto Unison + TOON + MCP re-etiquetados?"
Elementos por elemento, casi todo existe [A]. **Respuesta**: la innovación declarada está en la integración (prompt §14 lo autoriza): semántica canónica dual con equivalencia obligatoria, deltas firmables, capa agentiva formal, efectos≡capacidades. Si el benchmark E3 muestra que "Unison+MCP+JSON" iguala a AION, la conclusión honesta es cerrar (G1.3). El riesgo de "innovación de nombres" se vigila con la clasificación [E/A/I/X] obligatoria en cada documento.

## A5 — "Sobreingeniería: efectos+capacidades+sesiones+deltas+dependientes es 20 años de trabajo"
**Respuesta**: el MVP (04 §5) recorta a un núcleo implementable; dependientes/SMT/GPU/distribución quedan fuera; las fases tienen gates. Complejidad sin justificación = violación de la regla 7 del prompt; cada primitiva debe justificarse con ventaja medible (revisión en M1).

## A6 — "La equivalencia T↔B canónica es frágil (números flotantes, orden de mapas, unicode)"
**Respuesta**: B usa CBOR determinista (orden canónico definido); flotantes con representación bit a bit y semántica estricta/rápida separadas (08 §3); unicode normalizado NFC en identificadores. E6 hace fuzzing masivo. Riesgo: medio; mitigado por diseño + conformance.

## A7 — "La seguridad por capacidades es tan fuerte como el runtime"
Un runtime bug rompe el modelo entero. **Respuesta**: delegar a WASM (años de auditoría [E]) en lugar de sandbox propio; el modelo de capacidades solo *restricciones* adicionales sobre una base aislada ya probada. Documentado como límite (AION_KNOWN_LIMITATIONS).

## A8 — "El ecosistema no adoptará" (riesgo sociotécnico)
**Respuesta**: la cuña (07 §6) no requiere adopción de lenguajes: solo de protocolos de carga útil entre agentes — costo de adopción marginal. Si ni la cuña cuadra, el proyecto no alcanza su misión y G4 lo dirá con datos.

## A9 — "El benchmark puede sesgarse a favor (tareas elegidas ad hoc)"
**Respuesta**: suites pre-registradas (09) con especificaciones y tests públicos antes de correr; soluciones de referencia validadas; resultados negativos publicados igual (regla 12).

## A10 — "¿Por qué no simplemente JSON esquematizado + MCP hoy?"
Es el baseline más fuerte y barato. **Respuesta**: no modela cómputo, tipos, efectos, ni permite deltas verificables ni deduplicación estructural; su verbosidad en S3 es un objetivo de medición (E0/E3). Si gana en todo, G1 cierra el proyecto. **La autocrítica no encontró una refutación fatal del diseño; encontró una condición de cancelación clara (G1) y cinco cambios de diseño ya integrados (ADR-004, ADR-006, cuña de adopción, recorte del MVP, delimitación de la optimización algorítmica).**
