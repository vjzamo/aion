# Estado del arte — fuentes consultadas (FASE 1)

> Registro de fuentes externas consultadas para no presentar tecnología existente como innovación propia (regla del prompt §2).
> Clasificación de cada ítem en los entregables: **[E] tecnología existente · [A] adaptación · [I] innovación propuesta · [X] experimental no demostrado**.
> Fecha de consulta: 2026-11-06.

## Resultados de búsqueda verificados hoy

| Tema | Hallazgo | Fuente |
|---|---|---|
| Lenguajes "AI-native" existentes | **MoonBit**: lenguaje de propósito general declarado AI-native (diseño+compilador+runtime+tooling "para la era LLM"). Sintaxis legible por humanos; su foco es rendimiento y tooling. Precedente directo más cercano en framing. | medium.com/@yashash.gc/beyond-syntax-the-rise-of-ai-native-programming-languages; moonbitlang.com |
| Formatos de datos para LLM | **TOON** (Token-Oriented Object Notation): serialización compacta del modelo de datos JSON, orientada a prompts. Especificación pública (github.com/toon-format/spec) y artículo arXiv 2603.03306 (Matveev, 2026). Solo datos, no programas ni semántica de cómputo. | toonformat.dev; arxiv.org/abs/2603.03306 |
| Decodificación restringida | **XGrammar** (arXiv:2411.15100, MLC), **Outlines**, **llguidance** (Microsoft). Motores maduros integrados en vLLM y SGLang; garantizan validez sintáctica mediante máscaras de token. Base tecnológica disponible para modo textual AION. | arxiv.org/abs/2411.15100; github.com/guidance-ai/llguidance |
| Protocolos agentivos | **A2A** en Linux Foundation (23-jun-2025), >150 organizaciones; IBM ACP fusionado en A2A (ago-2025); hoy bajo Agentic AI Foundation. **MCP** como capa agente↔herramienta. Convergencia MCP+A2A como pila complementaria. | linuxfoundation.org/press/linux-foundation-launches-the-agent2agent-protocol-project… |
| Código direccionado por contenido | **Unison** alcanzó **1.0 (dic-2025)**: definiciones identificadas por hash SHA3-512 del contenido, sistema de abilities (efectos), runtime distribuido. Prueba de viabilidad industrial del direccionamiento por contenido. | unison-lang.org; prensa dic-2025 |

## Conocimiento de dominio usado (verificar en Fase 3 si entra en especificación)

- **LLVM IR / MLIR**: IR por capas, dialectos; independiente de hardware. No cubre semántica de intención ni verificación de contratos agentivos.
- **WASM + Component Model + WIT**: ejecución portable aislada, interfaces tipadas, imports controlados. Candidato a sustrato de ejecución de AION.
- **Lean 4 / F*/Idris/Agda**: tipos dependientes y pruebas. Coste de tokens prohibitivo para todo el código; uso selectivo.
- **Koka / OCaml 5 / Unison abilities**: efectos algebraicos y handlers.
- **Pony / E / Cap'n Proto**: seguridad por capacidades (object-capabilities).
- **Erlang/BEAM**: árboles de supervisión, tolerancia a fallos, distribución.
- **π-cálculo / session types**: protocolos de interacción tipados.
- **egg / egglog (e-graphs, equality saturation)**: reescritura y canonicidad de términos; aplicable al optimizador.
- **CBOR determinista (RFC 8949)**: serialización binaria canónica sin dependencias propietarias.
- **Binary AST (propuesta WebAssembly/BINAST)**: precedente de AST binario; propuesta inactiva.
- **tree-sitter** (parseo tolerante a errores), **GumTree** (diferencias entre AST): base para protocolo de deltas.
- **Proof-carrying code (Necula, 1997)**: binarios que portan su prueba.
- **Git/Merkle/CAS**: direccionamiento por contenido a escala industrial.
- **Programación probabilística (Stan/Pyro)**: probabilidades explícitas.
- **Compresión de prompts (LLMLingua etc.)**: PÉRDIDA de información → **rechazada** para programas (regla 9 del prompt).
- **Mojo / Zig / Rust**: candidatos como lenguaje de implementación del prototipo (decisión en ADR-002).

## Huecos confirmados en el estado del arte (oportunidad de AION)

Ninguna tecnología o combinación pública conocida cubre simultáneamente:
1. Representación semántica de **programas** (no solo datos) dual texto/binario canónica, independiente de tokenizador y fabricante.
2. Protocolo de **deltas semánticos** entre agentes con verificación local.
3. Primitivas nativas de **tareas/delegación/verificación entre agentes** con tipos de sesión y presupuestos.
4. **Efectos unificados con capacidades** como mecanismo único (trazabilidad estática + seguridad en runtime).
5. Benchmark científico del **coste de ciclo de vida completo** (crear/entender/modificar/depurar/transmitir) entre IAs — no solo generación.

Esta lista es la hipótesis de hueco de mercado; debe re-validarse contra literatura nueva antes de Fase 8 (estandarización).
