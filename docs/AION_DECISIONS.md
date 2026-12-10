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
- **Enmienda 2026-12-09 (ADR-015)**: la medición obligatoria se ejecutó y el objetivo "casi-cero" quedó **refutado literalmente** (piso O(esquemas+delta); Z3: generación 0.62–0.67× desfavorable). Con modelo real (campaña E1–E5, 255 registros): GATE B 2.3–3.2× desfavorable, Z5 FAIL (32.8% < 80%), GATE D NO CUMPLE. AION ZERO permanece vigente como **capa operativa determinista verificada** (Z1/Z2/Z4, relevo `zero_relay_verified`, verificación de coste cero API), no como vía de ahorro de tokens demostrado — ver ADR-015.

## ADR-015 — Cierre de la tesis de eficiencia-vs-Python para LLM generales y reposicionamiento de AION
- **Contexto**: la campaña FASE 5 real (qwen3.8-27b vía nodeclub, 255 registros auténticos: E1 90 + E3 72 + E4 18 + E2 36 + E5-real 39; 0 dry-run, autenticidad provider-usage + shas) midió los gates A–E predefinidos y Z5. Fuentes canónicas: `docs/AION_PHASE_5_4_REPORT.md` §5, `docs/AION_CHANGELOG.md` secciones IV–VI, `experiments/e15/results/`.
- **Evidencia medida (dirección inequívoca)**:
  - **E1 (generación a correcto)**: python 30/30 (100%) · aion-t 23/30 (76.7%) · zero 19/30 (63.3% ops_valid).
  - **GATE B (tokens hasta lo correcto, media)**: python 524.7 · zero 1190.8 (2.3×) · aion-t 1683.2 (3.2×) — causa dominante: verbosidad de representación (matriz aggregate 1.70–4.59×), no el harness.
  - **E3/GATE C (modificación)**: diff 66.7% > regen 44.4% > zero 11.1% > delta 0% — sin ventaja concluyente para AION.
  - **E4**: diagnóstico texto 3/9 = estructurado 3/9 — sin diferenciación.
  - **E2 (comprensión)**: aion-t 0.284 > python 0.194 — absolutas bajas en ambos brazos.
  - **Z5 (umbral pre-registrado: ops válidas ≥80% sin reparación)**: **FAIL 32.8%** (21/64) — como predijo el piloto #2; NO tunado post-hoc.
  - **E5/GATE D (relevo multiagente, criterio pre-registrado no tunable)**: **NO CUMPLE** — B-python-refs 2441.3 tok/rep 3/3 (baseline más barato Y perfecto) · D-aion-t 3418.3 (1.40× B) 2/3 · G-aion-zero 3856.0 **0/3** (9/9 ops inválidas: hábitos `->` en lambdas; mismo patrón que Z5 y brazos zero de E1/E3) · A-prose 8577.7 3/3.
  - **Estático (E0/Z3 pre-campaña)**: ratio de representación 1.33–1.37× desfavorable; el "casi-cero" de ADR-014 quedó literalmente refutado (piso O(esquemas+delta)).
- **Decisión (PROPUESTA)**: cerrar la tesis "AION reduce el coste de tokens frente a Python para LLM generales" — refutada por medición en los escenarios medidos con qwen3.8-27b — y reposicionar AION hacia los activos **sí verificados**:
  1. **Núcleo congelado verificado**: prototype Python (conformidad 144+2skip incl. batería adversarial), prototype-rs (sintáctica 2032/2032, semántica 31/31 vs Python), pruebas mecánicas Lean 4 (P1 soundness, P3 conmutatividad de delta, sin sorry), gramática v0.4 (ADR-011/012/013).
  2. **Capa operativa determinista (aionzero)**: Z1 12/12, Z2/Z4 PASS, store cumulativo con integridad, expansión determinista, interop CBOR↔JSON, relevo multiagente verificado por paso (`zero_relay_verified=true`) con verificación de coste cero API, shim OpenAI-compatible.
  3. **Instrumento de medición honesto**: gates pre-registrados y no tunables, correcciones de harness solo bajo F5.3 §2, autenticidad verificable por registro, divulgación completa de defectos (incluidos los propios).
- **Lo que NO se afirma** (cláusula anti-autoenga): no se afirma ventaja de tokens de AION sobre Python para modelos generales (medido: la pierde en generación y relevo); no se afirma que Z3/Z5 fueran tunables ni que los fallos del brazo ZERO sean del núcleo (son del protocolo ops + hábitos del modelo, medido); el núcleo congelado y aionzero NO se modifican por esta decisión.
- **Alternativas**: (b) pivotar la tesis a modelos expuestos/fine-tuneados a AION — requiere experiments nuevos con coste incierto; (c) pausar la campaña — deja activos verificados sin usar en limbo. Se propone (a) porque convierte la base de evidencia completa en conocimiento persistente sin gastar cuota ni inventar infraestructura (regla F5.3).
- **Estado**: **ADOPTADO 2026-12-09**. Procedencia: el promotor fue consultado (decisión reservada a él por el protocolo de congelación); tras la recomendación explícita de la opción (a) en el chat, confirmó con "continúa" — interpretación divulgada (patrón de trabajo registrado: imperativo corto tras recomendación = aprobación de ese plan). Sin llamadas API, sin cambios de núcleo, sin infraestructura nueva. Si el promotor opta más adelante por pivotar (b) o pausar (c), este ADR se enmienda.

## ADR-016 — FASE 6: AION como recurso universal de interop y verificación para las IA (pivot aprobado por el promotor)
- **Contexto**: tras ADR-015 (cierre de la tesis de tokens, medido), el promotor emitió la directiva 2026-12-09: AION "tiene que convertirse en un recurso de utilidad para todas las ia del mundo" y aprobó la directiva maestra propuesta para FASE 6 ("apruebo y hazlo épico"). Los activos verificados (verificación determinista a coste API cero, sustrato canónico content-addressed, deltas quirúrgicos 1.33–1.41× y 1.58→2.65× a escala, sandbox de capacidades, pruebas Lean sin sorry, doble implementación con hash idéntico) quedaban sin vía de adopción.
- **Fundamento medido (no negociable)**: (1) "todas las IA" se conecta por herramientas/servicios (MCP, API), no por lenguajes nuevos — los efectos de red de Python más Z5 32.8% prueban que los modelos no emiten AION/ops nativo válido; (2) el único diferencial medido es la verificación determinista gratuita — se entrega como servicio, no como lengua; (3) la barrera estructural se elimina invirtiendo la dirección: AION traga lo que la IA ya emite (Python/JSON/AION/ops); la IA nunca necesita aprender AION para obtener valor.
- **Decisión (APROBADA 2026-12-09)**: reposicionar AION como **capa de interop y verificación universal para artefactos generados por IA**, en tres ejes con gates:
  1. **F6 INTEROP** (en ejecución): ingestión canónica + verificación + hash de contenido de artefactos reales (Python vía `ast` canónico; ops-JSON vía contrato zero-ops/v1.1 con `apply_ops` en store sombra — fidelidad exacta a la métrica Z5; AION vía núcleo congelado con `module_hash` canónico; JSON estricto; prosa → clasificación no estructural honesta). Implementación: `aionzero/intake.py` + `experiments/interop/f6_run.py`.
  2. **F7 SERVICIO** (CONDICIONADO al gate F6): servidor MCP público + servicio instalable (pip/Docker), SLA medido (p50/p95), coste API = 0, sandbox gateado por capacidades. Toda superficie pública respaldada por el núcleo verificado congelado.
  3. **F8 UTILIDAD** (éxito falsificable): ≥1 integración externa real documentada con evidencia; si no se alcanza → informe FAIL honesto y replanteamiento; NUNCA ajuste narrativo de la métrica.
- **Corrección medida al corpus (divulgada ANTES del código)**: la directiva hablaba de "artefactos del corpus de campaña (255 registros)"; el inventario de `experiments/e15/results/` revela que solo **39 textos E5-real preservan texto completo de modelo** (E1 90 + E2 36 + E3 72 + E4 18 conservan SHA + metadatos de graduación por diseño del harness; `e4_corpus.json` es metadato diagnóstico sin artefactos). El gate de corpus F6 se ejecuta sobre esos **39 textos reales** (A-prose 12 · B-python-refs 9 · D-aion-t 9 · G-aion-zero 9; roles integrador/relevo; 0 dry-run; ok=True 39/39). El claim sigue al dato medido, no al revés.
- **Lo que NO se afirma (cláusula anti-autoenga)**: que este pivot garantice adopción o impacto "mundial" (F7/F8 sin medir — el éxito es falsificable por diseño); la tesis de tokens SIGUE CERRADA y queda prohibido revenderla; F6 NO traduce Python→AION (transpilación = decisión futura explícita, fuera de alcance implícito); los fallos conocidos de E5 se mantienen (9/9 ops G-aion-zero inválidas por el hábito `->` — el intake las clasifica honestamente, NO las repara); el núcleo congelado y las campañas no se modifican.
- **Gates falsificables (pre-registrados, no tunables)**: F6 = I1–I5 del changelog XXIV (100% de los 39 textos procesados sin crashes ni reparaciones; determinismo byte-idéntico del fichero de resultados; hashes con separación de dominio y hash AION = `module_hash` congelado; suites verdes con recuentos publicados actualizados; leak check 0). F7 = verificación end-to-end por cualquier cliente MCP + SLA medido + riesgos operativos divulgados. F8 = integraciones externas documentadas con evidencia real.
- **Estado**: **APROBADO 2026-12-09** (promotor: "apruebo y hazlo épico"). Procedencia: directiva propuesta en chat con fundamento medido; aprobación explícita del promotor. La ejecución comienza con F6; F7 solo se abre si el gate F6 pasa. Sin llamadas API en F6; sin push.

## ADR-017 — FASE 8: icono — capa de identidad y verificación confiable para artefactos IA (aprobado por el promotor)
- **Contexto**: tras ADR-016 (F6 PASS + F7 slices 1/1.5/1.6/2-local: servidor MCP real cero-deps, compatibilidad medida con DOS clientes reales independientes — SDK `mcp` 2.3.0 y MCP Inspector 2.18.0 —, wheel pip verificada, quickstarts ES/EN), el promotor emitió la directiva 2026-12-10: "continua con todo lo necesario para que sea un icono", tras la propuesta explícita del asistente (paquete de lanzamiento FASE 8).
- **Fundamento medido (la promesa icono es CONFIANZA, no velocidad)**: (1) **Identidad criptográfica cross-impl**: el mismo artefacto produce el mismo hash en 4 rutas verificadas — núcleo Python congelado (`2d566bee…`, XXIII) = Rust proto-rs (XXIII) = paquete pip instalado (XXVII) = transporte MCP (XXV/XXVI) — confirmada además vía dos clientes MCP reales de pilas independientes (XXVI/XXVIII). (2) **Verificación determinista a coste API cero**: p50 = 0.324 ms · p95 = 3.026 ms medidos sobre 39 llamadas reales (XXV); nunca repara; rechazo estructurado con código y guía (39/39 procesados, 0 crashes, XXIV). (3) **Instalabilidad cero-deps**: wheel con cero `Requires-Dist`, MIT, paridad 3.12/3.14 (XXVII). (4) **Cultura de evidencia bidireccional**: el repo publica sus propios FAIL (Z5 32.8%, GATE D NO CUMPLE, one-shot 0.62–0.67×) — el rigor es el diferenciador.
- **Decisión (APROBADO 2026-12-10)**: posicionar AION INTEROP como **capa de identidad y verificación confiable para artefactos generados por IA** — "cada artefacto recibe un hash criptográfico verificado cross-impl, un veredicto determinista a coste cero de API, o un rechazo estructurado exacto" — con salida por gates falsificables:
  1. **Publicación** (acción del usuario): push a GitHub → existencia pública + CI pública sobre las suites publicadas.
  2. **Utilidad real (F8, falsable)**: ≥1 integración externa real documentada con evidencia (issue/PR público o uso externo trazable); si no se alcanza → informe FAIL honesto y replanteamiento; NUNCA ajuste narrativo de la métrica.
  3. **Señales honestas medidas**: adopción (stars/forks/descargas) = métricas públicas tal cual; sin inflado sintético ni tuning.
- **Lo que NO se afirma (cláusula anti-autoenga)**: reducción de coste por token (tesis CERRADA por ADR-015 — prohibido revenderla); ventaja end-to-end sobre Python (GATE D NO CUMPLE, medido); que modelos reales emitan AION/ops válidos nativo (Z5 FAIL 32.8%); "impacto mundial garantizado" (la adopción la decide el mundo — este ADR hace real y falsable el oferta, no asegura que se adopte). La ventaja medida en modificación quirúrgica (1.33–1.41×) se mantiene divulgada como modesta.
- **Estado**: **APROBADO 2026-12-10**. Procedencia: propuesta explícita en chat (paquete FASE 8) + directiva del promotor "continua con todo lo necesario para que sea un icono" — interpretación divulgada según precedente ADR-015 (imperativo corto tras recomendación = aprobación de ese plan); enmendable con una palabra si el promotor prefiere otro posicionamiento. Ejecución: paquete XXX del changelog (demo reproducible + one-liner de portada + kit de lanzamiento ES/EN). Sin llamadas API; sin push; núcleo congelado intacto.

## ADR-018 — FASE 9: camino de mejora del rendimiento de las IA (decodificación restringida + trust oracle + memoria tamper-evident) (aprobado por directiva del promotor)
- **Contexto**: tras ADR-016/017 (F6 PASS · F7 slices 1/1.5/1.6/2-local · lanzamiento público con Release+wheel+CI verde), el promotor pidió en chat (2026-12-10): "analiza ideas y cosas que necesiten las IA a futuro que todavía no estén utilizando. Como podemos maximizar el rendimiento de cualquier IA". Se entregó un análisis rankeado anclado a mediciones (A decodificación restringida · B trust oracle · C memoria tamper-evident · D SBOM/procedencia · E replay; recomendación A+B) con gobernanza registrada: "dirección elegida = ADR-018 + criterios pre-registrados antes de código, NO iniciar sin selección explícita del promotor". El promotor emitió entonces la directiva "Añade todas las mejoras, verifica que todo funciona a la perfeccion y actualiza la repo" = selección explícita (interpretación divulgada según precedente ADR-015/017).
- **Fundamento medido**: rendimiento efectivo = corrección × confianza ÷ coste — la tesis de tokens está CERRADA (ADR-015, prohibido revenderla); activos medidos de AION: verificación p50 = 0.324 ms a coste API cero · identidad cross-impl (`2d566bee…`, 4 rutas) · modificación quirúrgica 1.33–1.41× · escala 2.65× con 50 defs. Huecos medidos: Z5 32.8% (fiabilidad de protocolo — hábitos de `src`) · sonda externa mem0 (2026-12-10): los líderes de memoria de agentes carecen de verificación criptográfica/tamper-evidence (white space real; compiten en retrieval/tokens, no en verificación) · GATE D sin ventaja end-to-end.
- **Decisión (APROBADA por directiva 2026-12-10)**: FASE 9 slice 1 = mejoras ejecutables dentro de las invariantes congeladas: **(A)** JSON Schema máquina-legible de zero-ops/v1.1 fiel al contrato congelado con equivalencia medida + trust oracle verify→gate (decisión honesta en tres vías: ACCEPT/REJECT/NON_STRUCTURAL; nunca ejecuta ni repara) + memoria tamper-evident sobre primitivas verificadas (store+ops+snapshots); **(D/E)** alcance honesto documentado (sin invocar tooling nuevo: SBOM = futuro divulgado; replay = snapshots verificados XIII).
- **Resultado medido (changelog XXXIV — commits `a51e362` + `e6ade58`, CI verde runs 48521873512/48522075954)**: schema ≡ contrato en 72 casos / 0 discrepancias (43 fixtures + 24 candidatos de corpus real + 5 envelope); quirks estructurales del contrato rechazados por la capa semántica 6/6 con códigos medidos; oracle 6/6; provenance 7/7 (tampering 2/2 `snapshot:tampered`). **Hallazgo honesto divulgado**: los 24 candidatos reales de campaña son 24/24 estructuralmente válidos pero solo 7/24 (29.2%) semánticamente válidos (mecanismo exacto de Z5; consistente con 32.8%) y la brecha de formato del brazo G era 9/9 → **la decodificación restringida por sí sola NO arregla Z5** (cuello semántico); el aporte medido del schema = contrato portable + prevención de deriva + defensa en profundidad.
- **Lo que NO se afirma (cláusula anti-autoenga)**: "arregla Z5" vía decodificación (refutado por la propia medición de este ADR); tesis de eficiencia nueva (ADR-015 vigente); memoria firmada criptográficamente (tamper-evident ≠ firmado — XIII); producción (TRL≈4–5); adopción (F8 sigue abierto y falsable).
- **Gates falsificables**: Z6 estilo — validez SEMÁNTICA + éxito de tarea bajo decodificación restringida con umbral pre-registrado no tunable (propuesto; Z6-P ejecutado localmente 2026-12-10 — changelog XXXV: veredicto INOPERABLE-schema, limitación medida del proveedor llama-cpp-python 0.3.38 con escalera de 5 variantes empíricamente probada; el gate semántico con proveedor que APLIQUE el schema sigue abierto pendiente de credencial en la nube + rotación de clave nodeclub); F8 (≥1 integración externa real documentada) sigue siendo el gate de adopción.
- **Estado**: **APROBADO 2026-12-10** (directiva del promotor "Añade todas las mejoras…"). Procedencia: **registrado post-hoc** — el análisis previo había registrado la gobernanza "dirección elegida = ADR-018" pero no llegó a escribirlo en el repo; este ADR documenta la dirección ya ejecutada bajo directiva del promotor (precedente: ADR-017 se registró con su ejecución). Enmendable con una palabra si el promotor prefiere otra dirección. Ejecución: changelog XXXIV (criterios AE1–AE7 pre-registrados antes del código). Sin llamadas API; núcleo congelado intacto.

## Decisiones pendientes (→ FASE 5/6)
Perfiles de presentación (dial de redundancia ADR-006 sin implementar) · sandbox WASM real (ADR-003 pendiente de activar; **slice iniciado 2026-12-09**: `prototype/sandbox/` — superficie de efectos tras frontera WASM con ABI gateada por capacidades, changelog X; runtime completo NO activado) · telemetría mínima · formato de snapshots · licencias definitivas · ruta semántica fina en errores (hash+nodo).
