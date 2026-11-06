# FASE 1 · Entregable 7 — Estrategia de interoperabilidad universal

> Objetivo del prompt §11: arquitectura que permita **adopción voluntaria** por cualquier proveedor de IA, sin dependencia propietaria. AION no asume que nadie adopte: diseña para que adoptar sea barato y verificable.

## 1. Posicionamiento en la pila existente

```
┌────────────────────────────────────────────┐
│  Aplicaciones / orquestación               │
├────────────────────────────────────────────┤
│  Transporte y descubrimiento: MCP / A2A /  │   [E] existentes — AION no compite aquí
│  HTTP / ficheros / git                     │
├────────────────────────────────────────────┤
│  AION/P — protocolo de carga útil:         │   ← donde AION vive
│  tareas, contratos, deltas, errores,       │
│  manifiestos, negociación                  │
├────────────────────────────────────────────┤
│  AION/S+T+B — semántica canónica dual      │
├────────────────────────────────────────────┤
│  Runtime: WASM / nativo                    │
└────────────────────────────────────────────┘
```

La carga útil de los protocolos actuales es texto libre/JSON sin semántica de programas; AION es esa capa faltante, agnóstica al transporte (MVP: ficheros + HTTP; integración MCP/A2A documentada como perfil).

## 2. Componentes de la especificación abierta (Fase 8)

| Componente | Contenido | Estado previsto |
|---|---|---|
| Gramática formal T | EBNF + precedencias + canonicidad del perfil de referencia | Fase 2/3 |
| Semántica normativa S | Operacional estructurada (small-step) + reglas de tipos/efectos | Fase 3 |
| Formato B | Esquema CBOR determinista + reglas de hash | Fase 2/3 |
| Equivalencia T↔B | Teorema + suite de conformance ejecutable (fuzzing incluido) | Fase 3/8 |
| ABI | Convenciones sobre Component Model (WIT) para módulos AION | Fase 4+ |
| Protocolo P | Esquemas de tarea/contrato/delta/error + negociación de capacidades | Fase 2/4 |
| Versionado | SemVer del lenguaje + políticas de compatibilidad + migraciones automáticas | Fase 7/8 |
| Conformance | Test-vectors públicos; una implementación "conforme" = pasa el 100% | Fase 8 |

## 3. Negociación de capacidades y perfiles

- Todo intercambio comienza con un **manifiesto**: `{aion_version, capacidades_requeridas, perfiles_soportados, hashes_conocidos}`.
- **Perfiles de presentación** (ADR-006): re-serializaciones de la misma S (verbosidad distinta). Regla de interoperabilidad: toda implementación debe **aceptar el perfil canónico**; emitir perfiles es opcional. La conversión entre perfiles es mecánica y verificable (mismo hash S tras normalizar).
- **Capacidades**: el receptor declara qué efectos puede ejecutar (runtime) y qué representaciones entiende (modelo); el emisor elige perfiles y recorta programas a las capacidades disponibles, o falla estructuradamente con la lista de huecos.

## 4. Independencia de fabricantes (prompt §4)

1. La semántica S no menciona tokenizadores; T está definida sobre caracteres/bytes.
2. Benchmarks obligatorios sobre ≥5 tokenizadores con tabla completa (06 §1).
3. Sin APIs propietarias en el núcleo; el registro de nombres semánticos es un espacio abierto federable (sin servidor central obligatorio: un nombre = prefijo de organización + módulo + versión).
4. La suite de conformance es pública y ejecutable offline.

## 5. Gobernanza (borrador Fase 8)

- Especificación y herramientas de referencia con licencia abierta (provisional: Apache-2.0 para código, CC-BY-4.0 para la especificación — decisión formal en Fase 8).
- Proceso público de propuestas (REPs: AION Enhancement Proposals) con revisión técnica; precedentes de proceso: Python PEPs/Rust RFCs [E].
- Camino realista a neutralidad: el precedente A2A (Google → Linux Foundation, 2025) demuestra la ruta "origen único → fundación neutral" [E]. AION se diseña desde el día 1 para esa migración (sin marca incrustada en la semántica, sin servidor central, conformance verificable por terceros).
- Certificación de implementaciones = pasar la suite de conformance de la versión, publicada con hashes.

## 6. Estrategia de adopción honesta

El riesgo real de AION no es técnico sino de ecosistema (12 §4). La entrada ("cuña") diseñada:
1. **Interlingua de relevo entre agentes** (no requiere reemplazar Python: solo que los agentes se pasen S/T/B entre sí en los handoffs).
2. **Formato de módulos + deltas** para memoria computacional persistente entre sesiones.
3. **Contratos verificables** para revisión automatizada de código generado.
Cada una aporta valor standalone y se puede medir por separado (09, E3).
