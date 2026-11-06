# AION_ARCHITECTURE

> Estado: v0.1 — arquitectura candidata de FASE 1. Fuente de autoridad: `fase1-investigacion/04-arquitectura-candidata.md`.

## Las 7 capas
| Capa | Función |
|---|---|
| **S** Núcleo semántico | Grafo de definiciones tipadas con efectos; canónico, inmutable, direccionable |
| **T** Modo textual | Serialización compacta canónica, apta para decodificación restringida |
| **B** Modo binario | CBOR determinista; almacenamiento/transporte/hashing |
| **D** Deltas | Cambios incrementales por hash, verificables en el receptor |
| **P** Protocolo agentivo | Tareas, contratos, sesiones, presupuestos, descubrimiento, errores estructurados |
| **R** Runtime | WASM aislado, medido, gates de capacidad, supervisión, persistencia |
| **X** Verificación | Tipos, refinamientos opcionales, tests-como-contrato, validación de transformaciones |

## ADRs vigentes (resumen)
- **ADR-001**: efectos ≡ capacidades (un mecanismo, trazabilidad estática + seguridad runtime).
- **ADR-002**: prototipo en Rust.
- **ADR-003**: runtime sobre WASM + Component Model.
- **ADR-004**: doble identidad nombre semántico + hash; **las herramientas mintean hashes, los modelos nunca**.
- **ADR-005**: relevos entre agentes como valores tipados, no prosa.
- **ADR-006**: dial de redundancia con perfiles de presentación equivalentes en semántica.
- **ADR-007**: determinismo por defecto; no-determinismo solo vía efectos explícitos.
Detalle y alternativas: `docs/AION_DECISIONS.md`.

## Fuera de alcance del MVP
Tipos dependientes completos, SMT, GPU/NPU, distribución multi-nodo, tipos de sesión completos, representación latente (pista [X] condicionada).
