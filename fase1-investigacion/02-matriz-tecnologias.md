# FASE 1 · Entregable 2 — Matriz comparativa de tecnologías existentes

> Formato: qué resuelve · qué deja sin resolver · qué adopta AION. Clasificación **[E]** existente, **[A]** adaptación, **[I]** innovación propuesta, **[X]** experimental no demostrado.

## 1. Representación intermedia y compilación

| Tecnología | Resuelve | Deja sin resolver | Adopción en AION |
|---|---|---|---|
| LLVM IR | Traducción a hardware, optimización mecánica madura | Semántica de intención, contratos, comunicación IA↔IA; legibilidad por modelos | Filosofía de IR por capas [A]; no como formato de autoría |
| MLIR (dialectos) | IR multinivel, dominio-específico | Idem + complejidad de infraestructura | Arquitectura de dialectos para HIR (core/tensor/agent) [A] |
| WASM + Component Model + WIT | Ejecución portable aislada, interfaces tipadas, sandbox | Autoría, semántica agentiva, deltas | **Sustrato de ejecución y ABI** [A] — decisión ADR-003 |
| SSA | Formas canónicas para optimizar | Nivel demasiado bajo para semántica | Subyacente en HIR [A] |
| e-graphs / egg / egglog | Reescritura por saturación de igualdad, canonicidad | — | Motor del optimizador [A];egglog estudiado también como capa de conocimiento [X] |
| Proof-carrying code (Necula '97) | Binarios que portan prueba de seguridad | Infraestructura, economía de generación | Pruebas portadas *selectivas* en componentes críticos [X] |
| Binary AST (BINAST) | Precedente de AST binario compacto | Propuesta inactiva; sin semántica dual canónica | Lecciones de serialización [E] |

## 2. Lenguajes y sus mecánicas clave

| Tecnología | Resuelve | Deja sin resolver | Adopción en AION |
|---|---|---|---|
| Unison | **Código direccionado por contenido** (hash del AST, no del texto), abilities (efectos), sin builds, refactor sin renombrar | Sintaxis para humanos; sin dualidad texto/binario canónica; sin primitivas agentivas; sin deltas explícitos; sin negociación multi-fabricante | Direccionamiento por contenido de definiciones [A] — el precedente crítico (1.0 dic-2025 valida viabilidad industrial) |
| Lean 4 / F* / Idris / Agda | Tipos dependientes, pruebas como ciudadanos de primera clase | Coste de tokens prohibitivo como base; curva de generación | Refinamientos y contratos [A]; pruebas completas solo en núcleo crítico [X] |
| Koka / OCaml 5 / Unison | Efectos algebraicos y handlers | No unifican efectos con seguridad de capacidades en runtime | Efectos algebraicos **unificados con capacidades** [I] (ADR-001) |
| Pony / E / Oz / Cap'n Proto | Object-capability security | No es el centro del lenguaje para IA | Modelo de seguridad por capacidades [A] |
| Erlang/BEAM | Supervisión, aislamiento, distribución, tolerancia a fallos | Tipado débil; sin verificación | Árboles de supervisión para tareas agentivas [A] |
| π-cálculo / session types | Protocolos de interacción tipados | Cómputo general incómodo | Tipos de sesión en la capa de protocolo agentivo [A] |
| Prolog / Datalog / SQL | Compacidad declarativa; relaciones y consultas | Rendimiento general; efectos | Lección de compacidad declarativa; capa de consultas sobre contexto [X] |
| Lustre / Esterel / Rx | Semántica formal de reactividad | — | Estudio para streams reactivos en Fase 2 [X] |
| Stan / Pyro | Probabilidad explícita como primera clase | — | Efecto `rand`/distribuciones explícitas [A] |
| Mojo / Zig / Rust / C++ | Rendimiento, control de memoria | Son lenguajes para humanos | **Rust = lenguaje de implementación del prototipo** [A] (ADR-002): seguridad de memoria, WASM-first, ecosistema; Mojo/Zig descartados por madurez/riesgo |
| MoonBit | Primer competidor declarado "AI-native" (tooling+compilador para era LLM) | Sintaxis legible por humanos; sin semántica canónica dual, sin direccionamiento por contenido, sin protocolo agentivo, sin efectos-capacidad | Análisis competitivo continuo; diferenciación en 12-autocritica §8 |
| Haskell/OCaml | HM + ADTs + typeclasses | — | Base del sistema de tipos [A] |

## 3. Serialización e intercambio

| Tecnología | Resuelve | Deja sin resolver | Adopción en AION |
|---|---|---|---|
| CBOR (RFC 8949 determinista) | Binario canónico estándar abierto | — | **Formato canónico AION-B** [A] |
| Protobuf / MessagePack | Esquemas + binario | Canonicidad débil; sin semántica de programas | Descartados como base; lecciones |
| Cap'n Proto / FlatBuffers | Acceso zero-copy | Sin canonicidad de hash estable | Lecciones para runtime |
| Git / Merkle / CAS | Direccionamiento por contenido a escala | No es formato de programa | Precedente conceptual [E] |
| tree-sitter / GumTree | Parseo tolerante; diff entre ASTs | No hay protocolo de deltas con verificación | Información del diseño de deltas [A] |
| TOON | Datos compactos para prompts, lossless vs JSON | Solo datos; sin programas, tipos, efectos, referencias, contratos | Precedente directo del modo textual; TOON **no** resuelve programas [E] |
| LLMLingua y similares | Compresión de prompts | **Con pérdida** → viola regla 9 del prompt | **Rechazada** |
| MCP / A2A | Transporte y descubrimiento agente↔herramienta/agente | **Carga útil**: qué se transmite (semántica de programas/tareas/errores) — quedan en JSON/SSoT de texto | AION es **capa de carga útil sobre MCP/A2A**, no competidor [A] |

## 4. IA generativa aplicada a código

| Tecnología | Resuelve | Deja sin resolver | Adopción en AION |
|---|---|---|---|
| Decodificación restringida (XGrammar, Outlines, llguidance, structured outputs) | Validez sintáctica garantizada en generación | Semántica: gramática válida ≠ programa correcto; coste de máscaras | La gramática AION-T se diseña para ser *fácil de restringir* (LL(1)-amigable) [A] |
| Agent frameworks (LangGraph, crew, A2A apps) | Orquestación ad-hoc | Sin semántica formal de tareas/contratos/presupuestos; sin verificación | Capa agentiva nativa [I] |
| Constrained JSON-schema outputs | Estructura garantizada | Verboso en tokens; sin semántica de cómputo | Comparación baseline en benchmarks |

## 5. Síntesis de la matriz → requerimientos de arquitectura

1. **No reinventar**: ejecución = WASM/Component Model; binario = CBOR determinista; hashing = estilo Unison/SHA-256; optimizador = e-graphs; protocolos de transporte = MCP/A2A.
2. **Hueco real a cubrir** (ningún sistema lo tiene hoy): semántica canónica dual direccionada por contenido + deltas verificables + capa agentiva formal (tareas, contratos, sesiones, presupuestos) + efectos≡capacidades + errores estructurados.
3. **Riesgo competitivo documentado**: MoonBit (framing similar, apuesta humana-legible) y "TOON+MCP" (resuelven trozos del problema sin semántica de programas).
