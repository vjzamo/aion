# FASE 1 · Entregable 3 — Diez arquitecturas radicalmente diferentes

> Criterio: ninguna elegida por tradición. Se evalúan por 6 dimensiones: **compactitud** (tokens), **fiabilidad de generación** por LLM, **verificabilidad**, **ejecutabilidad/rendimiento**, **cobertura general**, **riesgo de diseño**. Escala cualitativa (–– / – / + / ++), justificada en texto. La elección final (04) combina; nada se descarta sin razón documentada.

## A1 — Grafo tipado puro (Graph-First)
Programa = grafo tipado de nodos operadores; sin sintaxis, solo nodos+arcos direccionados.
- Compactitud –– (boilerplate de nodos/referencias por doquier). Fiabilidad – (generar IDs consistentes es frágil sin herramientas). Verificabilidad ++ (grafo = estructura de verificación natural). Ejecutabilidad +. Cobertura ++. Riesgo +.
- Lección adoptada: el **núcleo es un grafo**, pero la superficie de generación no puede ser grafo crudo.

## A2 — Cálculo combinatorio desnudo (Kernel-First)
Programa = término en cálculo λ/conbinadores con índices de De Bruijn; semántica operacional de ~5 reglas.
- Compactitud + (mínimo teórico). Fiabilidad –– (de Bruijn ilegible incluso para modelos a escala; errores sutiles). Verificabilidad ++ (base formal perfecta). Ejecutabilidad –– (interpretación ingenua lenta; sin tipos nativos). Cobertura +. Riesgo ––.
- Lección adoptada: formalismo mínimo como *especificación* del núcleo, no como superficie.

## A3 — Declaración de intenciones (Intent-First)
Se declaran objetivos + restricciones + tests; el sistema **sintetiza** la implementación (program synthesis) y entrega código como artefacto cacheado.
- Compactitud ++ (lo que quieres en 1/10 del espacio). Fiabilidad + (menos superficie para errar). Verificabilidad + (los tests son el contrato). Ejecutabilidad n/a (depende de la síntesis). Cobertura –– (síntesis general no resuelve todo; coste de cómputo alto). Riesgo ––.
- Lección adoptada: la **tarea con contrato** es una primitiva agentiva; la síntesis es un *backend* de tareas, no el núcleo.

## A4 — Programación por restricciones (Constraint-First)
Programa = sistema de restricciones (CSP/SMT) resuelto en compilación/ejecución.
- Compactitud ++ en su dominio (planificación, layouts, scheduling). Fiabilidad +. Verificabilidad ++ (solución = certificado). Ejecutabilidad –– (solvers caros, no deterministas en tiempo). Cobertura –– (no es computación general). Riesgo –.
- Lección adoptada: refinamientos verificados por SMT *opcionalmente* en tipos.

## A5 — Memoria direccionada por contenido extrema (Hash-First)
Extensión de Unison: solo circulan hashes y "recetas de composición"; ningún texto de definición viaja dos veces jamás.
- Compactitud ++ (compresión óptima por deduplicación global). Fiabilidad + (menos que generar → más que pegar). Verificabilidad ++ (hash = identidad exacta). Ejecutabilidad ++ (Unison 1.0 demuestra). Cobertura +. Riesgo + (quién "mintea" los hashes si los modelos no pueden calcularlos → herramientas obligatorias).
- Lección adoptada: **es el eje central de AION**, corregido con el problema del minting (05 §4).

## A6 — ISA semántica (Opcode-First)
Una "CPU semántica" virtual: ~200 opcodes tipados; todo programa es un stream de opcodes (el bytecode es el lenguaje).
- Compactitud + (stream denso). Fiabilidad – (sin estructura visible, el modelo pierde el hilo; difícil de generar bien). Verificabilidad – (verificar bytecode es más duro que AST). Ejecutabilidad ++. Cobertura ++. Riesgo –.
- Lección adoptada: es la **capa baja compilada** (AION-B ejecutable), no la superficie de autoría.

## A7 — Álgebra de procesos con tipos de sesión (Session-First)
El cómputo es interacción: π-cálculo + session types como sustrato; funciones son casos particulares de protocolos.
- Compactitud + en sistemas concurrentes/distribuidos. Fiabilidad +. Verificabilidad ++ (sesiones = propiedades de protocolo demostrables). Ejecutabilidad + (BEAM-like). Cobertura –– (cómputo puro incómodo). Riesgo –.
- Lección adoptada: tipos de sesión en la **capa de protocolo agentivo** (interacción entre agentes), no en el núcleo aritmético.

## A8 — Representación latente nativa (Latent-First)
Los programas viajan como vectores/soft-prompts entre modelos; el "lenguaje" es un espacio latente compartido.
- Compactitud ++ teórica. Fiabilidad –– (sin canonicidad, sin verificación, sin independencia de fabricante — viola requisitos duros del prompt). Verificabilidad ––. Ejecutabilidad ––. Cobertura –. Riesgo ––.
- **Veredicto: rechazada como núcleo** (rompe reglas de canonicidad y verificabilidad). Se mantiene como pista de investigación [X] condicionada: solo si un puente latente↔canónico demuestra round-trip sin pérdida (06, H5).

## A9 — Híbrido verificado y direccionado (Hybrid-Verified) ← CANDIDATA
Núcleo grafo tipado + efectos≡capacidades + direccionamiento por contenido + dualidad texto/binario canónica + deltas + capa agentiva con sesiones y presupuestos. Detalle completo en 04.
- Compactitud +. Fiabilidad + (diseñada para decodificación restringida). Verificabilidad ++. Ejecutabilidad ++ (WASM). Cobertura ++. Riesgo + (complejidad → mitigada por fases).

## A10 — Programa como conocimiento demostrable (Proof-First)
Programa = base de conocimiento (hechos+reglas+consultas) + pruebas adjuntas (egglog/Prolog + PCC).
- Compactitud + en dominios declarativos. Fiabilidad +. Verificabilidad ++. Ejecutabilidad – (rendimiento general pobre). Cobertura ––. Riesgo –.
- Lección adoptada: demostraciones portadas **selectivas** por componente; consultas Datalog sobre el contexto compartido [X].

## Matriz resumen

| | Compactitud | Fiabilidad gen. | Verificabilidad | Ejecución | Cobertura | Riesgo | Rol en AION |
|---|---|---|---|---|---|---|---|
| A1 grafo | –– | – | ++ | + | ++ | + | núcleo (vía A9) |
| A2 λ puro | + | –– | ++ | –– | + | –– | especificación formal |
| A3 intención | ++ | + | + | n/a | –– | –– | primitiva `task` |
| A4 restricciones | ++ | + | ++ | –– | –– | – | refinamientos SMT |
| A5 hash | ++ | + | ++ | ++ | + | + | **eje central** |
| A6 ISA | + | – | – | ++ | ++ | – | capa baja compilada |
| A7 sesiones | + | + | ++ | + | –– | – | protocolo agentivo |
| A8 latente | ++ | –– | –– | –– | – | –– | pista [X] |
| A9 híbrido | + | + | ++ | ++ | ++ | + | **arquitectura** |
| A10 pruebas | + | + | ++ | – | –– | – | pruebas selectivas |
