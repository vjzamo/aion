# AION_DECISIONS

> Registro de decisiones arquitectónicas (ADR). Formato: decisión · alternativas consideradas · justificación · estado.

## ADR-001 — Efectos ≡ Capacidades (unificado)
- **Decisión**: un único mecanismo; todo efecto es a la vez información de tipo y permiso de runtime.
- **Alternativas**: efectos puros sin capacidades (sin seguridad); capacidades sin efectos (sin trazabilidad estática, estilo Pony); separar ambos (duplicación conceptual y de código).
- **Justificación**: cubre P5+P7 con un solo concepto; los análisis (pureza, memoización, auditoría) y la seguridad comparten la misma declaración.
- **Estado**: adoptado FASE 1. A validar ergonomía en M1/M3.

## ADR-002 — Prototipo en Rust
- **Alternativas**: Mojo (madurez incierta), Zig (ecosistema menor, seguridad de memoria manual), Go/OCaml (GC/interop WASM peores para este caso), C++ (riesgo).
- **Justificación**: seguridad de memoria, WASM-first, ecosistema de parsing/validación, contratación de talento.
- **Estado**: adoptado FASE 1.

## ADR-003 — Runtime sobre WASM + Component Model
- **Alternativas**: VM propia (años de auditoría), JVM/BEAM (dependencia y modelo no nativo de capacidades), nativo-only (sin sandbox portable).
- **Justificación**: sandbox probado, portabilidad universal, WIT para ABI tipada.
- **Estado**: adoptado FASE 1.

## ADR-004 — Doble identidad; herramientas mintean hashes
- **Decisión**: nombre semántico versionado + hash SHA-256 sobre B canónico; los LLM nunca calculan hashes (no pueden); el tooling mintea, resuelve y verifica.
- **Justificación**: deduplicación y verificación exactas sin exigir capacidades imposibles a los modelos; anti-alucinación de APIs (nombre inexistente = error estructurado inmediato).
- **Estado**: adoptado FASE 1 (consecuencia de la autocrítica A3).

## ADR-005 — Relevos como valores tipados (no prosa)
- **Justificación**: P2; la ambigüedad de la prosa es el coste dominante multiagente.
- **Estado**: adoptado FASE 1.

## ADR-006 — Dial de redundancia con perfiles de presentación
- **Decisión**: perfiles de verbosidad que reserializan a la misma S; canonicidad definida sobre un perfil de referencia; toda implementación acepta el canónico.
- **Justificación**: convierte la paradoja de redundancia en parámetro medible (E1/E2).
- **Estado**: adoptado FASE 1.

## ADR-007 — Determinismo por defecto
- **Justificación**: reproducibilidad, verificación, memoización legal; el no-determinismo solo entra por efectos explícitos.
- **Estado**: adoptado FASE 1.

## ADR-002a — Prototipo v0 en Python (enmienda a ADR-002)
- **Decisión**: prototipo M3 implementado en Python 3.14 (stdlib + tiktoken en venv); Rust sigue siendo el objetivo para la toolchain de producción.
- **Alternativa**: instalar toolchain Rust en este entorno (ausente) y compilar desde cero.
- **Justificación**: entrega verificable inmediata (30/30 conformance + E6 500k PASS); el lenguaje de implementación no es el lenguaje objetivo (prompt §15); el riesgo técnico del prototipo está en el diseño, no en el rendimiento.
- **Estado**: adoptado 2026-11-06. Migración a Rust cuando el diseño se estabilice (FASE 6+).

## ADR-008 — Memoria del prototipo: GC del host
- **Decisión**: v0.1 usa el GC de Python (valores nativos); la semántica de propiedad propia (linealidad/WASM-GC) se define en FASE 6 con benchmarks de diseño.
- **Estado**: adoptado; límite declarado en KNOWN_LIMITATIONS.

## ADR-009 — Linealidad aplazada
- **Decisión**: sin tipos de linealidad/ownership en v0.1; recursos vía efectos-capacidad y presupuesto de pasos.
- **Estado**: adoptado; revisar con bench de memoria en FASE 6.

## ADR-010 — Numéricos y unicode v0.1
- **Decisión**: i64 estricto con trampas de overflow (sin envolver), división truncada hacia cero, f64 IEEE (NaN prohibido en B, ±inf permitido), floats T sin notación exponencial; identificadores ASCII + NFC pendiente de formalizar (v0.1 asume ASCII).
- **Estado**: adoptado; la trampa de overflow es observable y testeada.

## ADR-011 — Canonicidad ligera: omisión de `&{}` vacío y `@cap {}` vacío (T v0.2)
- **Decisión**: el impresor canónico omite el conjunto de efectos vacío en anotaciones y la línea `@cap` vacía. El parseo ya aceptaba la ausencia (sin cambio de gramática). Los hashes (sobre B) no cambian.
- **Alternativas**: (a) mantener explícitos (verboso sin información); (b) firmas con parámetros nombrados (cambio mayor, aplazado a v0.3); (c) imports implícitos (rechazado por ahora: ambigua la superficie verificada; se revisará con datos de E3).
- **Justificación (medida)**: en las mismas 21 tareas de E0, tokens cl100k 2632→2466 (**−6,3%**) sin perder verificabilidad; suite 103/103 PASS. Defaults seguros y coherentes con ADR-007 (puro por defecto, sin capacidades por defecto).
- **Estado**: adoptado 2026-11-06 (sesión 3).

## ADR-012 — Anotaciones opcionales con verificación diferida (T v0.3)
- **Decisión**: la anotación de esquema en `fn` es OPCIONAL en T. Sin anotación, el typechecker infiere el esquema en orden topológico de dependencias con reglas estrictas: (1) una def sin anotación que participe en un ciclo → `recursive_needs_annotation`; (2) un esquema inferido con variables libres → `polymorphic_needs_annotation` (defs monomórficas en v0.3); (3) la aridad inferida = máximo `$n` usado (un parámetro declarado sin usar se elimina). El **perfil de generación sin esquema** (`A.module(m, schema=False)`) solo elimina la anotación de las defs no recursivas. La verificación cierra por hash: el receptor resuelve y el hash B del S resuelto debe coincidir con el fijado.
- **Alternativas**: (a) canónico sin anotaciones (rompe parse(print(S))==S; rechazado); (b) defs polimórficas por generalización (nueva semántica mayor; aplazado — requiere decisión de value-restriction); (c) mantener obligatorias (coste fijo medido).
- **Justificación (medida, E0 v3)**: perfil sin esquema = 0,91× del canónico en 25 tareas (clamp 0,76×; módulos puramente recursivos 1,0×). Combinado con ADR-011, el perfil de generación del grupo main ≈ **0,92× vs Python** — por debajo de paridad, con esquema verificable por hash.
- **Estado**: adoptado 2026-11-06 (sesión 5). Suite 131/131 PASS. E6 sin cambios (los módulos del fuzz llevan anotación).

## ADR-013 — Polimorfismo de definiciones (T v0.4)
- **Decisión**: las defs SIN anotación se **generalizan** (HM): las variables libres del esquema inferido se cuantifican y cada llamada instancia tipos frescos. Las ANOTADAS siguen siendo monomórficas (lo declarado es lo que hay). El serializador renombra TVars canónicamente por primera aparición (a, b, c…) → el hash de un esquema depende de su estructura, no del nombre interno de la variable.
- **Justificación de soundness sin value restriction**: la value restriction de ML existe por referencias mutables; en v0.4 no existen refs mutables y los efectos están trazados en el tipo, por lo que generalizar expresiones no-valor es seguro. **Condición registrada**: si v0.5+ añade refs mutables, esta decisión DEBE revisarse (value restriction) — quedará en KNOWN_LIMITATIONS mientras tanto.
- **Alternativas**: (a) mantener monomórfico con `polymorphic_needs_annotation` (protocolo de reparación del emisor; coste de tokens); (b) clases de tipos (mucho mayor alcance).
- **Medido**: revl (antes bloqueada) ahora infiere `[a] → [a]` polimórfica; test de doble instanciación (id2 con i64 y [i64] en el mismo módulo) PASS; E6 revalidado 200k PASS con el renombrado; suite 132/132.
- **Estado**: adoptado 2026-11-06 (sesión 6).


## ADR-014 — AION ZERO: arquitectura de consumo de tokens casi-cero (v0.5)
- **Decisión**: el modelo de IA deja de ser ESCRITOR y LECTOR de código fuente. Pasa a ser un **operador sobre un grafo de definiciones direccionadas por hash**: recibe esquemas (tipos, no cuerpos) y devuelve **operaciones JSON** (add/replace/remove/call sobre `#hash`); el runtime AION expande, verifica y ejecuta localmente con **coste de API cero**. El consumo de tokens pasa de O(fuente) a O(delta).
- **Principios**:
  1. **Hash-addressing** (ADR-004 existente): los modelos nunca computan hashes; el tooling los mina y los verifica.
  2. **Esquemas-only prompting**: el prompt lleva firmas (`gcd : Int -> Int -> Int`) y refs `#hex`, nunca cuerpos.
  3. **Delta-complete edits** (extiende delta.py + diffutil): el modelo emite ops JSON; la aplicación se verifica por hash from→to + typecheck + contrato.
  4. **Expansión local determinista**: la resolución `#hash`→código es 100% local (cero llamadas API). Es la amortización del Gate A llevada al extremo: 0% de coste de API en expansión.
  5. **Hash-echo**: para composición, el modelo solo SELECCIONA y ORDENA defs existentes por hash — el output está acotado por el número de ops, no por el tamaño del código.
  6. **Compatibilidad universal**: ops en JSON (cualquier LLM los emite); interchange CBOR↔JSON; endpoint OpenAI-compatible (cualquier app que hable `/v1/chat/completions` participa); bridge Python para código existente.
- **Alternativas**: (a) micro-tokenización propia (no ayuda: el coste es semántico, no de tokenizer); (b) compresión de prompts (parcial, no estructural); (c) mantener prompt+completion convencionales y optimizar el lenguaje (lo que v0.4 mide: 1,33–1,37× PEOR en estático).
- **Justificación**: el coste de API domina el costo de desarrollo asistido por IA. Reducir el tráfico de código a O(deltas) con verificación criptográfica por hash es la única vía estructural a "casi-cero", y cada pieza (hash refs, deltas firmados, typecheck, contrato) ya existe y está verificada en v0.4 — ZERO las compone.
- **Congelación**: se implementa como CAPA SUPERIOR (`aionzero/`) sobre el núcleo v0.4 congelado — `prototype/aioncore` y `prototype-rs/src` NO se modifican; el tag `aion-v0.4.0-exp` y la campaña E1–E5 permanecen intactos y reanudables.
- **Estado**: adoptado 2026-12-09 (cambio estratégico del promotor). Medición obligatoria antes de cualquier afirmación de reducción (experiments/zero/).

## Decisiones pendientes (→ FASE 5/6)
Perfiles de presentación (dial de redundancia ADR-006 sin implementar) · sandbox WASM real (ADR-003 pendiente de activar) · telemetría mínima · formato de snapshots · licencias definitivas · ruta semántica fina en errores (hash+nodo).
