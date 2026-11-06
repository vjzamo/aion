# FASE 1 · Entregable 4 — Arquitectura candidata AION (v0.1)

> Combinación de las mejores ideas de 03, corregidas por las limitaciones de 01 y el hueco real de 02.
> Regla: si una tecnología existente es la mejor, se adopta y se cita; la innovación está en la **integración** (prompt §14).

## 0. Tesis en una frase

> AION no es "otro lenguaje con otra sintaxis": es un **sustrato semántico canónico y direccionado por contenido**, con **serialización dual texto/binario de semántica idéntica**, un **protocolo de deltas y tareas entre agentes**, y un **runtime aislado y medido** — donde efectos y capacidades son el mismo mecanismo, y donde todo error, contrato y tarea es un valor del lenguaje.

## 1. Las 7 capas

| Capa | Nombre | Función | Origen [E/A/I] |
|---|---|---|---|
| **S** | Núcleo semántico | Grafo de definiciones tipadas con efectos; canónico, inmutable | A1+A5 [A], efectos≡capacidades [I] |
| **T** | Modo textual | Serialización compacta generable por LLM con decodificación restringida; única canónica | Precedente TOON [A]; gramática de diseño propio [I] |
| **B** | Modo binario | CBOR determinista (RFC 8949); almacenamiento, transporte, hashing | [E] |
| **D** | Deltas | Cambios incrementales referencia por hash, verificables en el receptor | GumTree/tree-sitter [A] → protocolo propio [I] |
| **P** | Protocolo agentivo | Tareas, contratos, sesiones, presupuestos, descubrimiento de capacidades, errores estructurados | A3+A7 [A/I]; transporte delegado a MCP/A2A [E] |
| **R** | Runtime | Ejecución WASM aislada, medida, con gates de capacidad, supervisión, persistencia | BEAM+WASM [A] |
| **X** | Verificación | Tipos, refinamientos SMT opcionales, tests-como-contrato, pruebas portadas selectivas, validación de transformaciones | Lean/F*/PCC [A] |

## 2. Decisiones de arquitectura (resumen; detalle y alternativas en docs/AION_DECISIONS.md)

- **ADR-001 — Efectos ≡ Capacidades.** Un único mecanismo: cada efecto algebraico (`io`, `net`, `time`, `rand`, `agent`, `gpu`…) es simultáneamente (a) información estática en el tipo (trazabilidad, análisis, pruebas) y (b) un permiso que el runtime exige (seguridad). Un programa sin la capacidad *no compila la llamada* y *no ejecuta*. Alternativas descartadas: efectos sin capacidades (sin seguridad), capacidades sin efectos (sin trazabilidad estática, estilo Pony puro).
- **ADR-002 — Implementación del prototipo en Rust** (seguridad de memoria, WASM-first, ecosistema de parsing; Mojo/Zig: riesgo de madurez).
- **ADR-003 — Runtime sobre WebAssembly + Component Model** como primer backend: sandbox universal, portabilidad, independencia de fabricante. Nativo (Cranelift/LLVM) como backend posterior de rendimiento.
- **ADR-004 — Doble identidad: nombre semántico + hash de contenido.** Los nombres (`std/arith@2/add`) son estables y versionados (ergonómicos para modelos y registros); los hashes (SHA-256 de la forma canónica B) son identidad exacta para deduplicación y verificación. **Los modelos nunca calculan hashes: las herramientas los mintean** (los LLM no pueden calcular SHA-256 — consecuencia de diseño de 12 §3).
- **ADR-005 — Semántica de relevos = objetos, no prosa.** Intención, contrato (tipo+tests+invariantes), resultado y error son **valores tipados del lenguaje**; el transporte es delegable (MCP/A2A/HTTP/fichero), la carga útil es AION.
- **ADR-006 — Dial de redundancia.** La gramática T tendrá niveles de verbosidad *que reserializan a la misma semántica S* (perfiles de presentación); la canonicidad se define sobre un perfil de referencia. Objetivo científico: hallar el mínimo de redundancia que maximiza éxito-por-token con decodificación restringida (experimento E1 de 09).
- **ADR-007 — Determinismo por defecto.** Pureza y determinismo por defecto; la no-determinismo solo entra por efectos explícitos (`time`, `rand`, `agent`…), haciendo la ejecución reproducible salvo autorización.

## 3. Cómo ataca cada limitación (trazabilidad con 01)

| Limitación | Mecanismo AION | Clase |
|---|---|---|
| P1 redundancia | Gramática T minimal + decodificación restringida + dial de redundancia | [I] integración |
| P2 ambigüedad | Intención/contrato como valores tipados; sesiones | [I] |
| P3 retransmisión | Direccionamiento por contenido + deltas D | [A] Unison |
| P4 errores-texto | Errores como valores con ruta semántica y reparaciones | [I] |
| P5 sin agentiva | Capa P: task/contract/budget/session/discovery | [I] |
| P6 tokenizador | Canonicidad independiente del tokenizador; ATU medido sobre ≥5 tokenizadores; negociación de perfiles | [I] |
| P7 confianza | Efectos≡capacidades; tests-como-contrato; pruebas portadas selectivas | [A/I] |

## 4. Qué NO es AION (delimitación honesta)

- No compite con MCP/A2A (transporte); los usa o los sustituye localmente.
- No pretende sustituir a Python en generación one-shot trivial; su ventaja objetivo está en **ciclo de vida multiagente y multi-sesión** (ver 12 §2 — riesgo del prior de pre-entrenamiento).
- No exige representaciones latentes ni hardware exótico (pista X opcional).
- No es "Python comprimido": la semántica de tareas/contratos/efectos no existe en Python de ninguna forma comprimible.

## 5. Alcance del MVP (Fase 4) — recorte honesto

S (tipos HM + ADTs + registros por filas + efectos base + refs por hash), T (gramática v0 LL(1)-amigable), B (CBOR), D (addDef/replaceDef), P (task/contract/resultado + descubrimiento mínimo), R (intérprete + sandbox WASM), X (typechecker + tests-como-contrato + round-trip T↔B). **Queda fuera del MVP**: SMT, GPU/NPU, distribución multi-nodo, tipos de sesión completos, dependientes.
