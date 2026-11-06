# AION_SECURITY

> Estado: v0.1 — requisitos de FASE 1; mecanismos concretos en FASE 2/4. Fuente: `fase1-investigacion/04-arquitectura-candidata.md` (ADR-001), `05` §6, `08` §2.

## Modelo
1. **Efectos ≡ capacidades** (ADR-001): cada operación con efecto exige capacidad declarada en el esquema y verificada por el runtime; el compilador rechaza la llamada sin capacidad. Doble capa: análisis estático + gate en ejecución.
2. **Sin permisos implícitos** para código generado por IA: toda capacidad procede del manifiesto o de la delegación explícita de una tarea.
3. **Aislamiento**: WASM sandbox como base (auditada por la industria [E]); AION añade restricciones, nunca relaja.
4. **Integridad**: definiciones direccionadas por hash; módulos firmables; deltas firmables; verificación de dependencias por hash en el manifiesto.
5. **Cadena de suministro**: hashes fijados + registro federado de nombres; auditoría de quién mintió qué y cuándo.
6. **Separación código/datos**: T/B solo construyen S validada; nada del texto es ejecutable fuera del pipeline de validación.
7. **Límites de consumo**: presupuestos por tarea (tokens/tiempo/memoria) duros en el scheduler; protección anti-agotamiento nativa.
8. **Optimización no elimina controles** (prompt §9): las validaciones de transformación incluyen la invariancia de las capacidades exigidas.

## Superficie de ataque a tratar en FASE 2
Inyección vía entradas de tareas (validación de entrada) · gestión de secretos (fuera de S; efecto `secret` con redacción en logs) · decisiones maliciosas de un agente delegador (contratos + presupuestos + auditoría) · reproducibilidad de compilación.
