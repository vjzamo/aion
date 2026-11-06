# FASE 1 · Entregable 11 — Criterios objetivos: ¿merece la pena continuar?

> El prompt exige criterios que determinen si el proyecto merece continuar (§22.12) y prohíbe declarar éxito sin demostración (§19). Estos son los **gates**; fallarlos implica pivotar o cerrar con documentación, no insistir.

## G1 — Gate de valor (tras M4, FASE 5)
Continuar solo si, con datos reales:
1. $|\mathrm{T}|_{ATU} \le |\mathrm{Python}|_{ATU}$ en S1–S3 (H1), **y**
2. $r_{AION} \ge r_{Python}$ con decodificación restringida (H2), **y**
3. en relevos/ediciones (E3/E4), reducción de coste total estadísticamente significativa (n≥30 por celda).
- Si 1 falla pero 3 se cumple → pivotar el foco a deltas/relevos (la cuña de 07 §6) y mantener T solo como portador.
- Si 2 falla → rediseñar el dial de redundancia; si tras 2 iteraciones sigue fallando, **el proyecto se cancela** con informe.
- Si 1 y 2 pasan pero 3 falla → el valor está en generación one-shot y AION no lo mejora: pivotar o cerrar.

## G2 — Gate de solidez (tras M2/M3)
- E6 (round-trip T↔B) al 100% — si la equivalencia no es alcanzable, la propuesta pierde su base: revisión arquitectónica total.
- Typechecker: 0 errores de soundness conocidos en la suite; cualquier hueco documentado en AION_KNOWN_LIMITATIONS.md.

## G3 — Gate de rendimiento (tras M5)
- Runtime WASM dentro de un factor a definir empíricamente (baseline: intérprete AION vs CPython en S2) — el objetivo es "competitivo", no "más rápido que C"; el umbral se fija con datos de M4.

## G4 — Gate de estándar (tras M7/M8)
- ≥1 implementación independiente que pase conformance sin asistencia del equipo.
- Los 12 criterios de éxito del prompt §21 evaluados con evidencia enlazada; los no cumplidos quedan documentados como limitaciones, nunca como logros.

## Regla de oro
**Toda decisión de continuar/pivotar/cerrar se toma con datos de `docs/AION_BENCHMARKS.md`, nunca con impresiones.** Si un gate no puede evaluarse por falta de recursos, se registra la bloqueante y se decide con lo disponible, documentando el sesgo del riesgo.
