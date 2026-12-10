# Changelog — AION INTEROP

> Changelog para usuarios (conciso). Log completo de ingeniería con mediciones,
> pre-registros y decisiones: [docs/AION_CHANGELOG.md](docs/AION_CHANGELOG.md) ·
> ADRs: [docs/AION_DECISIONS.md](docs/AION_DECISIONS.md).
> Formato inspirado en [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) ·
> versionado: [SemVer](https://semver.org/).

## [Unreleased]

Sin cambios publicados todavía.

## [0.1.1] — 2026-12-11

Versión corregida (tag del repositorio `v0.4.1`). Sustituye a la wheel de la
release v0.4.0, que era anterior a los arreglos de esta versión.

### Seguridad

- **El shim local rechaza las peticiones que vienen de un navegador.** El servidor
  OpenAI-compatible (`python3 -m aionzero.shim`) no valida antes ni `Origin` ni
  `Host`, así que una página web abierta en tu navegador podía enviarle
  `add/replace/remove/call` (DNS rebinding). Ahora responde 403. También acota el
  cuerpo a 32 MiB antes de leerlo y avisa si se le indica una dirección que no es
  de loopback. Detalle y límites en [docs/AION_THREAT_MODEL.md](docs/AION_THREAT_MODEL.md) §8.
  La wheel de la release v0.4.0 era anterior a este arreglo; **esta versión lo incluye**.

### Corregido

- **El veredicto es idéntico entre procesos.** Antes, el texto de algunos errores
  llevaba un identificador (`[t137]` o `[t138]`) que dependía del proceso. Clase,
  `ok`, código y hash ya eran estables; el mensaje no, y forma parte del rastro de
  auditoría.
- **`verify()` y `canonicalize()` ya no lanzan `RecursionError`** con entradas
  muy anidadas: devuelven el rechazo estructurado `input-too-complex` (criterio I1).
- **Puerto Rust (`aionzero-rs`): reescrito para coincidir con Python.** El anterior
  estaba verificado con 6 casos elegidos a mano; sobre un corpus de 571 aceptaba
  17 artefactos que Python rechaza. Lo que no puede certificar devuelve ahora
  `Unsupported` (nunca un hash): clases `python` y `aion`, sobres `ops-json` salvo
  sus dos rechazos, enteros fuera de `i64`. [Qué certifica](docs/PARITY_PYTHON_RUST.md).

### Añadido

- `examples/04_ai_code_verification/verify_loop.py`: bucle generar → verificar →
  corregir → reverificar con artefactos fijos (sin modelo), 6 expectativas
  falsables, `exit 0`/`1`. Explica por qué gatear solo por `ok` no basta.
- `python3 tools/check_claims.py`: comprueba las promesas públicas contra los
  artefactos reales (10 comprobaciones; lo que no puede ejecutarse es SKIP, nunca PASS).
- [Benchmarks de latencia](benchmarks/ai_code_verification/README.md) contra la
  biblioteca estándar, y [docs/METRICS.md](docs/METRICS.md) generado por ejecución
  (CI falla si un número commiteado deja de coincidir).

### Retirado

- «Precisión 83.3% frente a `ast.parse`», «p50 = 0.031 ms», «181 tests», «F8 demo»:
  no estaban respaldados por una medición con método. [Detalle](docs/AION_CHANGELOG.md) (XLIII).
- `experiments/interop/f8_demo.py` pasa a ser `identity_demo.py`: F8 es la puerta de
  adopción externa y sigue abierta; el script era una demo de identidad.

### Núcleo (invariable)

- aion-core v0.4 **CONGELADO** (tag `aion-v0.4.0-exp`), byte-idéntico a la versión 0.1.0.
- Puerto Rust `aionzero-rs` reescrito y fail-closed (ver «Corregido»); cero dependencias.

- **Memoria tamper-evident — validación sin restauración**: `aionzero.snapshot.validate_snapshot(data)`
  verifica integridad de snapshots (formato + verificación cruzada de `unit_defs`) SIN reconstruir
  el store completo. Retorna `{valid, format, units_count, modules_count, error, message}` — nunca
  lanza excepciones. Útil para agentes que quieren chequear snapshots antes de cargarlos.
  Patrón documentado en [docs/AION_INTEGRATION.md](docs/AION_INTEGRATION.md) §4.

- **Atestación R2 (in-toto Statement v1, sin firmar)**: `aionzero.attest.attest(text,
  name)` emite cualquier artefacto verificable como Statement v1 compatible con la spec
  in-toto (re-verificada contra fuente primaria 2026-12-10), con el veredicto de AION en
  el `predicate` (`signed: false` legible por máquinas). El `subject.digest` lleva el
  sha256 PLANO del input exacto (reproducible con `sha256sum`); la identidad canónica de
  AION se ancla a la identidad cross-impl publicada (`2d566bee…` para `ex_arith`).
  Rechazos honestos espejo de `intake` (nunca fabrica digest; nunca crashea — criterio
  I1). Patrón documentado en [docs/AION_INTEGRATION.md](docs/AION_INTEGRATION.md) §6.
  **Divulgado**: sin firma — tamper-evident solo por re-verificación (tamper-evident ≠
  firmado, postura XIII); la tooling in-toto que exija sobre firmado lo rechazará;
  SLSA Provenance fuera de alcance semántico (AION no observa builds); sin herramienta
  MCP (contrato congelado; futura v0.5 con selector). Añade 9 tests de atestación y 7 de
  `validate_snapshot`; conteos actuales en [docs/METRICS.md](docs/METRICS.md). La wheel sigue cero dependencias.

## [0.1.0] — 2026-12-10

Versión empaquetada del wheel pip `aion-interop` (disponible en la
[Release v0.4.0](https://github.com/vjzamo/aion/releases/tag/v0.4.0); nombre y
versión provisionales — la publicación en PyPI es decisión del usuario).

### Añadido

- **Superficie de adopción (R4)**: `examples/` con 3 patrones reusables,
  0 llamadas API y verificados en CI (job `examples`):
  [CI gate](examples/01_ci_gate/) para código generado por IA (exit 0 con hash
  · exit 1 con rechazo estructurado, nunca repara) ·
  [relevo de agente con provenance](examples/02_agent_relay/) (cadena de hashes
  tamper-evident) · [audit trail](examples/03_audit_trail/) (veredictos como
  JSONL determinista, byte-idéntico entre ejecuciones).
- **Metadatos PyPI**: README embebido como Description + `[project.urls]`
  (Homepage/Repository/Issues) + keywords + classifiers honestos
  (Development Status 3-Alpha — refleja el TRL≈4–5 publicado). La wheel sigue
  **cero dependencias** (`Requires-Dist: 0` medido) y la versión **0.1.0 no
  cambia**.
- **Robustez operativa (XXXVII)**: guardas de entrada (`input-too-large` a 8M
  caracteres · frame de transporte 32M · `non-utf8-text` para surrogados crudos
  y por escape — corrección de un defecto real cazado por sonda forense) ·
  fuzzer determinista N=50k (0 excepciones no controladas) · medición de escala
  (p50 0.051 ms in-process · p50 0.104 ms por MCP stdio real) · threat model
  ([docs/AION_THREAT_MODEL.md](docs/AION_THREAT_MODEL.md): veredictos explícitos
  OWASP LLM Top 10 + Agentic Top 10).

### Núcleo (invariable)

- aion-core v0.4 **CONGELADO** (tag `aion-v0.4.0-exp`): conformidad 144+2skip ·
  puerto Rust 13/13 · identidad de hash cross-impl `2d566bee…` · pruebas Lean 4
  sin `sorry`.
- Capa operativa `aionzero`: 122+1 tests · cero dependencias runtime · MIT.