# FASE 1 · Entregable 10 — Roadmap de desarrollo

> Fases del prompt §16 con hitos concretos y criterios de aceptación objetivos. Regla: no se declara terminada una fase sin superar sus pruebas.

## M0 — FASE 1: Investigación ✅ (esta entrega)
**Entregables**: 12 documentos de `fase1-investigacion/` + estado del arte con fuentes + sistema de continuidad completo.
**Aceptación**: los 12 entregables existen, son coherentes entre sí, clasifican novedades honestamente y definen métricas/hipótesis falsables. → *Cumplido en esta sesión; revisión crítica en 12.*

## M1 — FASE 2: Arquitectura detallada
Diseño completo de S (gramática concreta de T v0.1, esquema CBOR de B, semántica de D/P), decisiones abiertas de 08 cerradas con benchmarks de diseño.
**Aceptación**: AION_GRAMMAR.md con EBNF completa; esquema B completo; 0 decisiones abiertas sin ADR.

## M2 — FASE 3: Formalización
Semántica operacional estructurada; enunciado (y prueba esbozada) de la equivalencia T↔B y de seguridad de tipos (progress+preservation); conmutatividad de deltas.
**Aceptación**: documento formal revisable; propiedades enunciadas con pruebas o marcadas explícitamente como conjetura a validar por fuzzing (E6).

## M3 — FASE 4: Prototipo mínimo funcional (Rust)
Parser T → S → typechecker → serializador/deserializador B → intérprete → delta engine → 5 programas de ejemplo → suite de conformance v0 (round-trip incluido).
**Aceptación**: los 5 ejemplos ejecutan con resultados correctos; E6 pasa al 100%; CI verde.

## M4 — FASE 5: Validación experimental
E0–E5 ejecutados (09); línea base y umbrales de aceptación fijados a partir de datos.
**Aceptación**: `docs/AION_BENCHMARKS.md` poblado con metodología+resultados+limitaciones; decisión G1 (11) tomada con datos.

## M5 — FASE 6: Optimización
Optimizador e-graphs sobre HIR-core con validación de traducción; bench computacional (dimensión B).
**Aceptación**: mejoras medidas sin violar equivalencia observable; suite de regresión verde.

## M6 — FASE 7: Ecosistema
Biblioteca estándar ampliada; registro de módulos; integración MCP/A2A como perfiles; herramientas de inspección y depurador básico.
**Aceptación**: 2 pipelines multiagente externos funcionan solo con la especificación + conformance.

## M7 — FASE 8: Estandarización
Especificación pública completa, proceso de propuestas, licencias, suite de conformance certificable.
**Aceptación**: terceros pueden reimplementar desde cero y pasar conformance sin contactar al equipo.

## M8 — FASE 9: Adopción
Demostraciones con ≥2 implementaciones independientes; documentación de integración para proveedores de modelos.
**Aceptación**: criterios de éxito finales del prompt §21 evaluados uno a uno, con evidencia.

## Dependencia de recursos
M3–M4 requieren: entorno Rust + acceso a APIs de modelos (o modelos locales suficientes). Sin acceso a modelos, M4 se limita a E0/E4/E6/E7 (offline) y se documenta la bloqueante.
