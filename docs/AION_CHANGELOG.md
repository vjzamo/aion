# AION_CHANGELOG

## 2026-12-09 — Sesión 17 cierre (XIII) — Snapshots del store cumulativo: durabilidad/versionado — PRE-REGISTRO
- **Procedencia**: "continúa" del promotor tras recomendación explícita ("snapshots del store cumulativo") = aprobación de ese plan (patrón registrado: imperativo corto tras recomendación = aprobación de ese plan).
- **Estado investigado (antes de registrar)**: estado de `HashStore` = `units` (fragmentos fuente, orden de inserción — verdad terreno), `unit_defs` (por unidad {nombre: hash}), `def_loc` (visibilidad viva), `defs` (histórico completo), `mod_hashes`/`mod_def_loc` (módulos explícitos — **los fuentes NO se retienen**), `_progs`/`_evals`/`_cum_text`/`_cum_mod` (cachés reconstruibles). `_build_cum` determinista; `_commit_cum` re-verifica (parse+typecheck). Probe ejecutado: `add_module` exige cabecera `#aion 1` + `@mod` (confirmado con error estructurado y con éxito: módulo explícito + fragmento cumulativo coexisten, ejecución both vías OK). Núcleo congelado intacto.
- **IN (pre-registrado)**:
  1. `aionzero/snapshot.py` nuevo (autocontenido): formato `aionzero-snapshot/v1` (JSON determinista: `format`, `modules` {key: fuente} de módulos explícitos, `units`, `unit_defs`); `save_snapshot(store) -> str` (serialización determinista: claves ordenadas, separadores compactos); `load_snapshot(data) -> HashStore` = **restauración con re-verificación completa**: (a) guardas de formato/JSON estructuradas; (b) módulos explícitos re-validados vía `add_module`; (c) `unit_defs` almacenadas se RE-COMPUTAN desde `units` y se comparan (divergencia → `snapshot:tampered`); (d) cumulativo re-compilado y re-verificado vía `_commit_cum` (tipos/caps/imports); (e) `defs`/`def_loc` re-indexados desde las units. Helpers de disco `save_snapshot_file`/`load_snapshot_file`.
  2. `store.py` (aditivo, sin cambio de comportamiento): `self.mod_src = {}` + retención del fuente en `add_module` (necesaria para fidelidad completa de módulos explícitos en el snapshot).
  3. `aionzero/test_snapshot.py` nuevo (criterios S1–S7).
  4. Anotación en ZERO_ARCHITECTURE.md (puntero; historial no reescrito).
- **Criterios de aceptación (pre-registrados, no tunables)**: **S1** determinismo de ida-y-vuelta: `save → load → save` produce JSON **byte-idéntico**. **S2** identidad de hashes: `available_hashes()` idéntico y `module_hash` del cumulativo idéntico (`module_hash(parse(_cum_text))` en ambos stores). **S3** identidad de ejecución: `run()` sobre hashes comunes devuelve valores idénticos (ruta cumulativa y ruta de módulo explícito). **S4** detección de manipulación: unit fuente alterada (sintaxis inválida o hashes divergentes) → `load_snapshot` lanza `OpError` estructurado (`snapshot:tampered`/`snapshot:corrupt`), NUNCA devuelve un store inválido; `unit_defs` alteradas → igual. **S5** guardas de formato: `format` incorrecto o JSON malformado → `OpError` estructurado `snapshot:format`. **S6** fidelidad de módulos explícitos: store con `add_module` + fragmentos → round-trip completo: `mod_hashes`/`mod_def_loc` idénticos, `available()` idéntico, ejecución desde módulo explícito funciona tras restaurar. **S7** cero cambios de núcleo congelado: suite congelada **144+2skip** verde con runner del sistema; suite aionzero COMPLETA verde (baseline 76 + nuevos; cero regresiones); sin dependencias nuevas en el repo.
- **OUT honesto (desviaciones declaradas)**: el snapshot captura el **estado vivo** (units + módulos explícitos), NO el histórico completo de `defs` reemplazadas — tras restaurar, `query`/`replace` sobre hashes históricos lanza `unknown_hash` (semántica declarada; el histórico completo = replay del log de ops, fuera de alcance). Cachés (`_evals`/`_progs`) no se serializan (se reconstruyen bajo demanda). Sin integración con shim/ops (trabajo futuro; alcance acotado). Sin cifrado/compresión/firma criptográfica (la integridad se verifica por re-parseo + verificación cruzada + re-typecheck, no por firma — v1). `load_as_units` (multi-módulo base) no se integra (limitación de onboarding ya declarada en ZERO_ARCHITECTURE §5).
- **Reporte honesto**: si algo se bloquea → INCONCLUSO con artefactos; núcleo congelado (prototype/aioncore, tests, prototype-rs) intacto; sin llamadas API.

### RESULTADO (mismo día — criterios de aceptación PRE-REGISTRADOS S1–S7 cumplidos)
- **S1 ✓** ida-y-vuelta byte-idéntica: `save → load → save` produce el MISMO JSON; round-trip por disco (`save_snapshot_file`/`load_snapshot_file`) incl. store vacío.
- **S2 ✓** identidad de hashes: `available_hashes()` idéntico; `module_hash(parse(_cum_text))` idéntico; `_cum_text` idéntico.
- **S3 ✓** identidad de ejecución: ruta cumulativa (`f(2,3)=5`), ruta de módulo explícito (`triple(3)=27`) y ops v1.1 sobre el store restaurado (`area(Circle(3.0))=9.0`, ground truth congelado `ex_adts`).
- **S4 ✓** detección de manipulación (4 casos): unit fuente alterada (cuerpo distinto → hash divergente), `unit_defs` alteradas, unit con sintaxis inválida, unit semánticamente inválida → `OpError` estructurado (`snapshot:tampered`/`check:*`); nunca un store inválido.
- **S5 ✓** guardas: JSON malformado / `format` incorrecto / JSON no-dict → `snapshot:format`; estructura inválida (units no-lista) → `snapshot:malformed`.
- **S6 ✓** fidelidad de módulos explícitos: `mod_hashes`/`mod_def_loc`/`mod_src`/`available()` idénticos tras round-trip; ejecución desde módulo explícito funcional tras restaurar.
- **S7 ✓** suite congelada **144 passed + 2 skipped** (runner del sistema); suite aionzero **87 passed** (baseline 76 + 11 nuevos `test_snapshot.py`, cero regresiones incl. adversarial/shim); cero dependencias nuevas en el repo.
- **Defecto REAL del store descubierto por los tests S3/S6 y corregido** (capa aionzero, no núcleo): `store.run` enrutaba al evaluador CUMULATIVO cualquier def cuyo nombre estuviera en `def_loc` cuando existía `_cum_mod` — una def que vive SOLO en un módulo explícito (coexistiendo con el cumulativo) fallaba con `unknown_def`. El probe inicial no lo cazó porque ejecutaba antes de añadir fragmentos. Fix aditivo: la rama cumulativa exige pertenencia real al módulo cumulativo (`any(x.name == d.name for x in m.defs)`); los nombres no colisionan entre units y módulos (`name_collision` en `add_fragment`) → comprobación inequívoca. Suite completa verde con el fix (cero regresiones).
- **Defecto propio divulgado** (cazado por la corrida, no por suposición): el test S4 inicial alteraba `units[1]` (fragmento ADT, sin `add($1, $2)`) → replace no-op → DID NOT RAISE; corregido a `units[0]`.
- **Alcance declarado vigente**: estado vivo (units + módulos explícitos), no histórico de defs reemplazadas; cachés reconstruibles; sin firma criptográfica (integridad por re-parseo + verificación cruzada + re-typecheck); sin integración shim/ops (futuro).
- Ficheros: `aionzero/snapshot.py` (nuevo), `aionzero/store.py` (`mod_src` aditivo + fix de routing divulgado), `aionzero/test_snapshot.py` (nuevo, 11 tests), changelog XIII, ZERO_ARCHITECTURE anotado. **Sin llamadas API**, núcleo congelado intacto.

## 2026-12-09 — Sesión 17 cierre (XII) — zero-ops v1.1: valores ADT en el contrato de ops — PRE-REGISTRO
- **Procedencia**: "continúa" del promotor tras recomendación explícita = aprobación de ese plan (patrón registrado). **Corrección divulgada**: la recomendación había fusionado dos ítems distintos del backlog — "refs mutables v0.5" (gran cambio semántico que "activaría la condición de revisión del ADR-013"; NEXT_ACTIONS:27 — afecta a la semántica del núcleo congelado → RESERVADO a decisión explícita del promotor) y "zero-ops v1.1" (ZERO_ARCHITECTURE.md:112 — valores ADT en args de `call`; aditivo, bien acotado). Se ejecuta **zero-ops v1.1**; refs mutables v0.5 queda pendiente de decisión explícita.
- **Estado investigado (antes de registrar)**: baseline suite aionzero **64 passed**; `_build_cum` eleva `typ` desde los src de `add` (los TIPOS ADT ya son añadibles por ops — falta solo la capa de VALORES); `store.run` pasa args crudos al núcleo; el `j2v` del harness de conformidad congelado (`test_conformance.py:40`) es la referencia de semántica `$c`: `{"$c":[tag,[args]]}` → `VAdt(tag, tuple(...))`, listas se conservan como listas, dicts sin `$c` → error; salida: `_jsonable` degenera `VAdt` a `{"$repr": ...}` (pérdida de estructura — ops.py:325). AION source NO tiene sintaxis de construcción ADT en expresiones (solo patrones) → el test de salida usa función identidad. Nada fija el literal "zero-ops/v1" fuera de docs/harnesses históricos (e15 congelado, no se toca).
- **IN (pre-registrado)**:
  1. `aionzero/ops.py`: decodificador `_j2v` recursivo (semántica idéntica al j2v del harness congelado, autocontenido en aionzero — ficheros congelados NO se tocan) aplicado a los args de `call` antes de `store.run`; validación estructurada de nodos `$c` en `validate_op` (malformado → `bad_op` con repair); codificador de salida `VAdt → {"$c":[tag,[campos]]}` recursivo en `_jsonable` (el fallback `$repr` queda SOLO para tipos desconocidos — sin pérdida silenciosa).
  2. `OPS_VERSION` → `zero-ops/v1.1` (superset estricto aditivo de v1: todo JSON válido en v1 sigue válido y con comportamiento idéntico; dicts sin `$c` ya carecían de semántica en v1 — pasan a rechazo estructurado en la frontera, divulgado).
  3. `COMPACT_CONTRACT` + `ops_prompt_fragment` documentan el encoding `$c` (coste acotado: una línea).
  4. Docstrings de contrato actualizadas (ops.py, interop.py); nota de estado en ZERO_ARCHITECTURE.md:112 (puntero, historial no reescrito).
  5. `aionzero/test_zero_v11.py` nuevo (aditivo).
- **Criterios de aceptación (pre-registrados, no tunables)**: **C1** ida-y-vuelta con ground truth congelado (`ex_adts` @meta): `area({"$c":["Circle",[3.0]]})` = 9.0 y `total(Circle(3.0), Rect(2.0,5.0))` = 19.0 vía ops; versión reportada `zero-ops/v1.1`. **C2** salida estructurada: `id_shape({"$c":["Rect",[2.0,5.0]]})` → value == `{"$c":["Rect",[2.0,5.0]]}` (sin `$repr`). **C3** retrocompatibilidad: suite aionzero COMPLETA verde (baseline 64 + nuevos; cero regresiones) y args escalares v1 con comportamiento idéntico. **C4** `$c` malformado (lista de campos ausente, tag no-string, `$c` no-lista, dict sin `$c`) → error estructurado `bad_op` con repair, sin excepciones no controladas. **C5** constructor desconocido (`Square`) → error ESTRUCTURADO del núcleo (`check:`/`core:`), como cualquier otro error del núcleo. **C6** determinismo + recursión: mismo lote en dos stores → resultados idénticos; `$c` anidado (ADT dentro de ADT) decodifica recursivamente y ejecuta (=9.0).
- **OUT honesto**: esquemas `query`/`list` para tipos ADT (siguen siendo strings de tipo); refs a valores ADT (los valores no son direccionables); ADTs dentro de args lista no testeados individualmente (misma ruta recursiva del decodificador — la recursión se cubre en C6); sintaxis de construcción ADT en el lenguaje (no existe); "refs mutables v0.5" (ítem distinto, reservado); las mediciones Z1–Z5 quedan históricas para los contratos bajo los que se corrieron (v1/v2-compacto) — v1.1 se acepta con sus propios criterios C1–C6, offline, sin llamadas API.
- **Reporte honesto**: si algo se bloquea → INCONCLUSO con artefactos; núcleo congelado (prototype/aioncore, tests, prototype-rs) intacto; sin llamadas API.

### RESULTADO (mismo día — criterios de aceptación PRE-REGISTRADOS C1–C6 cumplidos)
- **C1 ✓** ground truth congelado (`ex_adts` @meta): `area({"$c":["Circle",[3.0]]})` = 9.0; `total(Circle(3.0), Rect(2.0,5.0))` = 19.0; versión reportada `zero-ops/v1.1`.
- **C2 ✓** salida estructurada: `id_shape(Rect(2.0,5.0))` → value == `{"$c":["Rect",[2.0,5.0]]}`; sin `$repr`.
- **C3 ✓** retrocompatibilidad: suite aionzero **76 passed** (baseline 64 + 12 nuevos, cero regresiones — incluidos test_zero_adversarial y test_shim); args escalares v1 con comportamiento idéntico.
- **C4 ✓** `$c` malformado (6 casos: campos ausente, tag no-string, `$c` no-lista, dict sin `$c`, anidado malformado, dict sin `$c` interno) → `bad_op` estructurado con repair; sin excepciones no controladas.
- **C5 ✓** constructor desconocido (`Square` sobre `Shape`) → error estructurado del núcleo (`core:`/`check:`), nunca excepción no controlada.
- **C6 ✓** determinismo + recursión: mismo lote en dos stores → resultados idénticos (hashes incluidos); `$c` anidado (`Wrapped(Circle(3.0))`) decodifica recursivamente → 9.0.
- **Contrato**: `OPS_VERSION = "zero-ops/v1.1"` (superset estricto aditivo); `_j2v`/`_validate_c`/`_jsonable` en `aionzero/ops.py` (semántica del j2v del harness congelado, autocontenida — ficheros congelados NO tocados); `COMPACT_CONTRACT` y `ops_prompt_fragment` documentan `$c` (una línea, coste acotado); docstrings de ops.py/interop.py actualizados; ZERO_ARCHITECTURE.md anotado (gap (3) resuelto + versión de contrato).
- Suite congelada **144 passed + 2 skipped** re-verificada; núcleo/aioncore/prototype-rs intactos; **sin llamadas API**.
- Divulgado (defecto propio cazado por validación, no por suposición): el test C3 inicial usaba `fn d : (i64)` con cuerpo `add($1, $2)` → el núcleo lo rechazó con `check:pos_out_of_range` (el error estructurado funcionó como diseñó) → corregido a `(i64, i64)`.

## 2026-12-09 — Sesión 17 cierre (XI) — Sandbox WASM: efecto `agent_eval` tras ABI gateada por capacidades — PRE-REGISTRO
- **Procedencia**: "continúa" del promotor tras recomendación explícita ("dime 'continúa' para `agent_eval`") = aprobación de ese plan (patrón registrado: imperativo corto tras recomendación = aprobación de ese plan). Extiende el slice X al tercer efecto; mismo marco de alcance (superficie de efectos, NO evaluador).
- **IN (pre-registrado)**:
  - `prototype/sandbox/agent.wat`: guest que importa `aion.host.eval (name_ptr i32, name_len i32, args_ptr i32, nargs i32, budget i64) -> (status i32, payload i64)`, exporta `delegate` (reenvía parámetros al import) y `memory` (1 página). El host define el import SOLO si `agent` ∈ caps → denegación estructural en instantación (mismo patrón que `now`).
  - `host.py`: `sandboxed_agent_eval(ev, store, name, argvals, budget) -> SandboxedDelegate(vadt, status, payload)`. El host escribe nombre (UTF-8, offset 0, ≤256 B) y args (i64 LE, offset 512, ≤32 args — límites declarados) en memoria del guest; el callback del import decodifica desde memoria del guest y llama a **`ev.bi_agent_eval(store, [name, argvals, budget])`** — la MISMA función del núcleo que usa el gate del intérprete (semántica fiel, sin reimplementación); reduce a `status`: 0=Ok, 1=budget_exceeded, 2=trap:`<code>`, 3=error duro (`AionError` unknown_child/child_not_pure → se re-lanza del lado host preservando código); `payload` = valor i64 si Ok, 0 si no. El `vadt` completo se captura del lado host (fidelidad Res(I64,STR)).
  - Tests B1–B7 con ground truth de `examples/ex_agents.aion` (`partial`/`spin`, @meta expect 14/285/true) + child `dz` (div_by_zero) + child desconocido.
- **Criterios de aceptación (pre-registrados, no tunables)**: **B1** `agent.wat` compila con wat2wasm y pasa wasm-validate (extensión de A1). **B2** ruta Ok: `partial(0,4)` budget 100000 → vadt == `VAdt("Ok",(14,))` del núcleo directo, status 0, payload 14. **B3** presupuesto: `spin(1)` budget 1000 → `Err("budget_exceeded")`, status 1. **B4** trampa: `dz(0)` → `Err("trap:div_by_zero")`, status 2. **B5** error duro: child desconocido → mismo `AionError("unknown_child")` que la llamada directa al núcleo + status 3. **B6** gate: `agent` ∉ caps (incl. capacidades ajenas) → `capability_denied` estructural; declarado → funcional. **B7** ABI: imports del guest == `[("aion.host","eval")]` + memory exportada; suite congelada 144+2skip intacta (A5 de X); cero dependencias nuevas en repo (A6 de X).
- **OUT honesto (desviaciones declaradas)**: el string de error NO cruza la frontera WASM (solo status; el flujo de control del guest distingue ok/presupuesto/trampa — fidelidad completa de `Res(I64,STR)` preservada del lado host vía `vadt` devuelto). Payload i64 (fiel al esquema `agent_eval`: `Res(I64,STR)` — Ok porta I64). Límites de tamaño: nombre ≤256 B, args ≤32 (SandboxError si excede). El cómputo delegado sigue ejecutándose in-process (el import del host llama a `bi_agent_eval`): lo sandboxeado es el CANAL (gate estructural + frontera WASM), no el evaluador — coherente con el alcance de X. `child_not_pure` no se testea individualmente (mismo código path que B5; declarado).
- **Probes de mecanismo (antes de pre-registrar, 2026-12-09)**: `Memory.write(store, bytes, start)` / `Memory.read(store, start, stop)` (wasmtime 51); `ex_agents.aion` verificado como ground truth (@meta: partial(0,4)=14, delegate(5)=285, spincheck(0)=true); `bi_agent_eval` leído: child puro del mismo store, `Evaluator(steps_limit=budget)`, Err enumerables (`budget_exceeded`/`trap:<code>`), duros `unknown_child`/`child_not_pure`.
- **Reporte honesto**: si algo se bloquea → INCONCLUSO con artefactos, sin forzar. Sin llamadas API, sin cambios de núcleo congelado.

### RESULTADO (mismo día — criterios de aceptación PRE-REGISTRADOS B1–B7 cumplidos)
- **B1 ✓** `agent.wat` compila con `wat2wasm` y pasa `wasm-validate` (A1 extendido a los tres guests).
- **B2 ✓** ruta Ok: `partial(0,4)` budget 100000 → vadt == `VAdt("Ok",(14,))` del núcleo directo; status 0, payload 14 (el valor cruza la frontera WASM como i64; nombre/args cruzan vía memoria lineal).
- **B3 ✓** `spin(1)` budget 1000 → `Err("budget_exceeded")`; status 1.
- **B4 ✓** `dz(0)` → `Err("trap:div_by_zero")`; status 2.
- **B5 ✓** child desconocido → mismo `AionError("unknown_child")` que la llamada directa al núcleo; status 3 (error duro re-lanzado del lado host preservando código).
- **B6 ✓** `agent` ∉ caps (incl. capacidades ajenas time/rand) → `capability_denied` estructural; declarado → funcional.
- **B7 ✓** ABI del guest == `[("aion.host","eval")]`; exports `{delegate, memory}`; suite congelada **144 passed + 2 skipped** con runner del sistema; cero dependencias nuevas en el repo (A5/A6 de X re-verificados).
- Tests del sandbox: **16/16 passed** (9 de X + 7 nuevos de XI), 0.17s.
- **Aprendizajes de mecanismos (wat2wasm 1.0.36 / wasmtime 51)**: en el typeuse de un `import`, wat2wasm RECHAZA params/results con nombre (`(result $status i32)` → "unexpected token") — el id de función sí se permite (`(func $host_eval ...)`); multi-valor `(result i32) (result i64)` OK; `Memory.write(store, bytes, start)` / `Memory.read(store, start, stop)` para el canal nombre/args.
- **Estado honesto de P4** (actualizado en `AION_FORMAL_SEMANTICS.md` §4): tercer efecto tras frontera WASM gateada por capacidades; aislamiento **parcial** (el canal, no el evaluador): el cómputo delegado sigue in-process vía `bi_agent_eval` (misma función del núcleo que usa el gate del intérprete). Desviaciones declaradas vigentes: strings de error no cruzan la frontera (fidelidad Res(I64,STR) del lado host), payload i64 (fiel al esquema), límites nombre ≤256 B / args ≤32.
- Sin llamadas API, sin cambios de núcleo congelado. Ficheros: `prototype/sandbox/agent.wat` (nuevo) + `host.py`/`tests`/`README.md` (extensión aditiva) + changelog XI + FORMAL_SEMANTICS §4.

## 2026-12-09 — Sesión 17 cierre (X) — Sandbox WASM (slice de activación de ADR-003): PRE-REGISTRO + procedencia divulgada
- **Procedencia (divulgada)**: tras el informe de cierre final (cola cerrada; siguiente paso = decisión del promotor), el promotor respondió "continúa"; el cuestionario estructurado de selección de ítem del backlog quedó SIN RESPUESTA (mismo patrón que GATE E/ADR-015). Conforme al precedente registrado en ADR-015 (sin respuesta → proceder con el criterio recomendado, divulgar procedencia, vía de enmienda de una palabra), se procede con la **opción recomendada: sandbox WASM** — ítem que ADR-015 lista en "Decisiones pendientes" ("sandbox WASM real (ADR-003 pendiente de activar)"; ROADMAP M6). Si el promotor prefiere otro ítem del backlog, se pivota sin pérdida (trabajo aditivo y reversible).
- **Alcance PRE-REGISTRADO** (slice mínimo verificable de ADR-003; NO es el runtime completo):
  - **IN**: directorio nuevo `prototype/sandbox/` (aditivo; no toca `aioncore`, `prototype/tests/`, `prototype-rs` ni `aionzero`). (1) `rand.wat`: guest de cómputo puro que implementa `_rand` de `aioncore.builtins` (LCG `seed*6364136223846793005 + 1442695040888963407`, wrap mod 2^64, máscara 2^63−1), export `rand(i64)->i64`, superficie de imports ∅. (2) `now.wat`: guest que importa `aion.host.now (func (result i64))` — ABI declarado del efecto `time`. (3) `host.py`: host vía wasmtime 51 (venv externo `~/.cache/aion-sandbox/venv`, no declarado en el repo); `sandboxed_rand(seed)` y `sandboxed_now()` — si `time` ∉ caps el host NO define el import → denegación estructural (WasmtimeError "unknown import") mapeada a `AionError("capability_denied")` (mismo código que el gate del intérprete): la puerta pasa a ser ausencia de función en la ABI, no comprobación en runtime. (4) `tests/test_sandbox_wasm.py` con skips honestos (sin wasmtime/wat2wasm → skip; el runner del sistema para la suite congelada no recoge este directorio).
  - **Criterios de aceptación (pre-registrados, no tunables)**: **A1** ambos `.wat` compilan con `wat2wasm` (exit 0) y pasan `wasm-validate`. **A2** equivalencia del `rand` sandbox con `_rand` del núcleo en ≥1000 semillas deterministas incluyendo extremos i64 (0, −1, −2^63, 2^63−1, 2^62). **A3** superficie de imports del guest `rand` = ∅ y la de `now` = exactamente `[(aion.host, now)]` (asertado sobre el módulo). **A4** `time` no declarado → `capability_denied`; declarado → funcional (timestamp plausible). **A5** cero cambios de núcleo congelado: suite **144+2skip** verde con el runner del sistema (`python3 -m pytest tests/` desde `prototype/`). **A6** sin dependencias nuevas dentro del repo (wasmtime/pytest en venv externo; wat2wasm es WABT del sistema).
  - **OUT honesto (no sobre-afirmar)**: NO es la activación completa de ADR-003: fuera Component Model/WIT, runtime completo, WASI, sandbox de `agent_eval` y rendimiento. El intérprete AION sigue corriendo in-process (Python); este slice aísla la **superficie de efectos**, no el evaluador. **P4 NO pasa a "aislamiento real verificado"**: gana aislamiento parcial demostrado (primeros efectos tras frontera WASM con ABI gateada por capacidades); el estado de P4 en `AION_FORMAL_SEMANTICS.md` se actualiza en consecuencia, con puntero.
- **Probes de mecanismo (ANTES de implementar, 2026-12-09)**: suite WABT en `/usr/bin` (`wat2wasm` 1.0.36, `wasm-validate`); `wasmtime` 51.0.0 (wheel py3-none, Python 3.14) instalado en venv externo. API: `Module.from_file`, `Linker.define_func(module, name, FuncType, callable)`, `ValType.i64()`, `Instance(store, mod, [])`, `Instance.exports(store)`. Probes ejecutados: LCG en WAT → `rand(42)`=1258627373665771185 = `_rand(42)` de Python, extremos (0, −1, i64 min/max) MATCH; guest `now` devuelve timestamp del host vía import; import NO definido → `WasmtimeError: unknown import 'aion.host::now' has not been defined` (denegación estructural demostrada en probe).
- **Reporte honesto**: si algo se bloquea → INCONCLUSO con artefactos y aprendizajes, sin forzar. Sin llamadas API, sin cambios de núcleo congelado.

### RESULTADO (mismo día — criterios de aceptación PRE-REGISTRADOS cumplidos)
- **A1 ✓** `rand.wat`/`now.wat` compilan con `wat2wasm` (WABT 1.0.36) y pasan `wasm-validate` (test `test_wat_compila_y_valida`).
- **A2 ✓** equivalencia del `rand` sandbox con `_rand` del núcleo en **1008 semillas deterministas** (extremos 0, ±1, −2^63, 2^63−1, 2^62, 2^63−2 incluidos): 0 discrepancias.
- **A3 ✓** superficie de imports del guest `rand` = ∅; la del `now` = exactamente `[("aion.host", "now")]` (asertado sobre el módulo).
- **A4 ✓** `time` no declarado → `AionError("capability_denied")` por denegación **estructural** (import no definido → WasmtimeError "unknown import"); declarado → funcional (timestamp ms plausible). Capacidades `rand`/`agent` NO habilitan `time` (test dedicado).
- **A5 ✓** suite congelada **144 passed + 2 skipped** con el runner del sistema; cero cambios en `aioncore`, `prototype/tests/`, `prototype-rs`, `aionzero`.
- **A6 ✓** cero dependencias nuevas en el repo: wasmtime 51.0.0 + pytest en venv externo `~/.cache/aion-sandbox/venv`; `wat2wasm` es WABT del sistema; skips honestos si faltan herramientas.
- Tests del slice: **9/9 passed** (`/home/raul/.cache/aion-sandbox/venv/bin/python -m pytest prototype/sandbox/tests -q`, 0.13s).
- **Estado honesto de P4**: aislamiento parcial demostrado en la superficie de efectos, NO aislamiento real completo — el intérprete sigue in-process; el slice aísla los primeros efectos tras frontera WASM con ABI gateada por capacidades (la denegación pasa de comprobación en runtime a ausencia estructural de la función). Actualizado en `AION_FORMAL_SEMANTICS.md` §4 con puntero; línea "Decisiones pendientes" de ADR-015 anotada (historial no reescrito).
- **Procedencia** (como se pre-registró): "continúa" del promotor + cuestionario de selección SIN RESPUESTA → opción recomendada conforme al precedente ADR-015; enmendable con una palabra si elige otro ítem del backlog.
- Sin llamadas API, sin cambios de núcleo congelado. Ficheros: `prototype/sandbox/{rand.wat, now.wat, host.py, README.md, tests/test_sandbox_wasm.py}` (nuevo, aditivo) + changelog X + FORMAL_SEMANTICS §4 + anotación ADR-015.

## 2026-12-09 — Sesión 17 cierre (IX) — P2 en Lean: B-fragmento MECANIZADO (pre-registrado + resultado: compila sin `sorry`, axiomas estándar; T permanece empírica)

- **Interpretación (divulgada)**: el "continúa" repetido del promotor tras los informes de cierre y el mapa de backlog = delegación para elegir y ejecutar el siguiente ítem sin bloqueos. En el mapa propio del proyecto (mostrado al promotor al responder "¿qué falta por desarrollar?"), el único ítem marcado **"sin bloqueo, candidato post-campaña"** es **P2 en Lean** (equivalencia canónica T↔B; hoy solo evidencia empírica E6 700k módulos + argumento estructural). Campaña completada → prerequisito documentado cumplido. Trabajo aditivo (fichero Lean nuevo en `prototype/formal/`): no toca núcleo congelado ni aionzero, es reversible y no es infraestructura nueva (criterio F5.3 §2: verificación mecánica de una propiedad ya documentada, mismo linaje que P1/P3). Si el promotor quiere otro ítem del backlog, se pivota sin pérdida.
- **Alcance PRE-REGISTRADO** (disciplina P1/P3: alcance declarado; P2 NO se promete DEMOSTRADA):
  - **IN**: modelo inductivo de `Term`/`Ty`/`Pat` fiel a `prototype/aioncore/ast.py`; codificación estructural fiel a `prototype/aioncore/serial.py` (tags de término 0–16, patrón 0–8, tipo 0–9). CBOR a nivel de modelo de datos (`cbOfB`/`bOfCB`); teoremas de ida-y-vuelta: `bToTerm (termToB t) = some t` (incondicional, para cualquier payload flotante opaco `P`), `bToPat (patToB p) = some p` (incondicional), `bToType (typeToB t) = some t` bajo hipótesis `NoTVars t` + `CanonEffs t` (la implementación guarda `sorted(effs)` y decodifica `frozenset`; bajo efectos estrictamente crecientes, ordenar es identidad y la ida-y-vuelta es exacta a nivel de lista), y sus composiciones a través del modelo CBOR.
    - **Enmienda (mismo día, ANTES de cualquier resultado de compilación)**: el renombrado canónico de TVars (ADR-013) NO se hilaba en el modelo. Discovery de implementación: el hilado `ren` es inert bajo la hipótesis `NoTVars` del teorema de tipos, y transportarlo habría añadido tres inducciones de invarianza sin valor probatorio. La ruta TVar (`TVar "x" → "a"`) queda FUERA del alcance mecanizado (argumento estructural ADR-013 + E6 200k post-ADR-013, ya declarado en OUT); el modelo almacena el nombre TVar tal cual en su rama `[5, nombre]`.
  - **OUT (declarado)**: capa T a nivel de string (impresor/parser sobre strings: `repr` de floats Python, precedencia de operadores, lexing) → permanece evidencia empírica E6 (700k PASS) + argumento estructural; fidelidad IEEE754 (`P` opaco: los teoremas valen para CUALQUIER payload); fidelidad byte-level de CBOR (varints/major types — cubierta por tests de `cbor.py` + E6 end-to-end); canonicalización de orden de `module_to_b` (sorts por nombre); normalización `sorted(effs)`/`frozenset` (el modelo usa `List String` bajo la hipótesis Canon). Desviaciones menores declaradas en la cabecera del fichero (p. ej. el decodificador del modelo devuelve `none` en formas malformadas donde la implementación lanza `ValueError`).
  - **Criterios de aceptación**: `prototype/formal/BRoundTrip.lean` compila con el Lean del proyecto sin `sorry`; `#print axioms` en los teoremas principales → solo axiomas estándar; suite de conformidad congelada 144+2skip intacta; núcleo y aionzero intactos (fichero aditivo).
  - **Reporte honesto**: si el intento se bloquea → INCONCLUSO con artefactos y aprendizajes, sin forzar. Resultado esperado honesto: "B-fragmento mecanizado a nivel de modelo (alcance declarado); T-fragmento permanece empírico (E6) + argumento estructural".
- **Nota de mecanismo (probeado ANTES de escribir el fichero)**: `partial def` de Lean 4 contamina `#print axioms` con `sorryAx` y ni siquiera despliega con `rfl` (probe: `f 3 = 0` falla; `'probeA' depends on axioms: [sorryAx]`) → descartado. Mecanismo elegido: recursión bienfundada (`mutual` + `termination_by` + `decreasing_by`) con medidas sobre el payload (`cSize` para valores, `lsum + 1` para listas) — terminación justificada sin axiomas no estándar.

### RESULTADO (mismo día — criterios de aceptación PRE-REGISTRADOS cumplidos)
- **`prototype/formal/BRoundTrip.lean` compila LIMPIO** (Lean 4.36.0; `~/.elan/bin/lean prototype/formal/BRoundTrip.lean`): 0 errores, 0 avisos, sin `sorry`. `#print axioms` de los 7 teoremas principales (`patRT`, `termRT`, `typeRT`, `cbRT`, `termRTcb`, `patRTcb`, `typeRTcb`) → **`[propext, Quot.sound]`** (solo axiomas estándar; mismo perfil que P1/P3). Suite de conformidad congelada: **144 passed + 2 skipped** intacta (fichero aditivo; núcleo `prototype/aioncore`, `prototype-rs` y `aionzero` intactos).
- **Demostrado (nivel de modelo de datos, alcance IN pre-registrado)**: `termRT`/`patRT` incondicionales para CUALQUIER payload opaco `P`; `typeRT` bajo `NoTVars P t` + `CanonEffs P t`; `cbRT` (transporte CBOR inverso exacto a nivel de modelo) + las 3 composiciones. Modelo fiel a `serial.py` (tags término 0–16, patrón 0–7, tipo 0–9); decodificadores con recursión bienfundada; hipótesis de tipos como predicados inductivos (`NoTVars`/`Canon`/`CanonEffs` — inversión por `cases`, sin maquinaria WF). **P2 NO se declara DEMOSTRADA como un todo** (como pre-registrado): la capa T a nivel de string permanece empírica (E6 700k) + argumento estructural. Estado actualizado en `AION_FORMAL_SEMANTICS.md` §4.
- **Corrección tipográfica del alcance** (verificada en `serial.py`, fuente de verdad): los tags de patrón son **0–7** (8 constructores), no "0–8" como decía la línea IN de la pre-registración (confusión entre conteo y rango). La pre-registración no se reescribe; se enmienda aquí y en la cabecera del fichero.
- **Aprendizajes de mecanismos Lean 4** (probeados antes/durante; reutilizables para futuras mecanizaciones): (1) en bloques `mutual` el docstring va DESPUÉS de `mutual` (entre ambos: error de parseo); (2) el checker de terminación rechaza proyecciones bajo `map` (`cs.map fun a => … a.2`) → helpers de lista con recursión estructural directa (`tSizeArm`, `encArmList`) en bloques `mutual` junto a `tSize`/`termToB`; (3) `simp [f]` despliega ecuaciones de defs `mutual` y de WF; (4) `omega` no prueba objetivos de ecuación → patrón correcto `ih X (by omega-bound)`; (5) `simp at h` que reduce `h` a `False` cierra el objetivo → el `omega` secuencial siguiente exige `<;>`; (6) args implícitos no se pasan posicionales (`le_lsum_map`: `x`/`xs` hechos explícitos); (7) `P` indeterminable en enunciados (`bToStrListRT`) → argumento con nombre `(P := P)`; (8) `mutual` acepta recursión estructural (probe con helper de lista sobre pares: EXIT=0, sin axiomas).
- **Iteraciones**: 5 rondas de compilación hasta EXIT=0 (terminación de `ematch` bajo `map` → helpers `mutual`; `mutual` antes del docstring; `omega` en objetivos de ecuación → `ih`; args implícitos de `le_lsum_map`; positividades `1 ≤ 1+X+Y` → `<;> omega`). Sin llamadas API, sin cambios de núcleo/aionzero, sin infraestructura nueva.

## 2026-12-09 — Sesión 17 cierre (VIII) — ADR-015 ADOPTADO: campaña cerrada y reposicionamiento documentado en el árbol de docs
- **Adopción**: el promotor confirmó la opción recomendada (a) con "continúa" en chat, tras la recomendación explícita ("un 'acepto el reposicionamiento' lo pasa de PROPUESTA a adoptado") — interpretación divulgada aquí y en el propio ADR (patrón de trabajo registrado: imperativo corto tras recomendación = aprobación de ese plan). **ADR-015 pasa de PROPUESTA a ADOPTADO** con procedencia registrada; enmendable con una palabra si el promotor opta por pivotar (b) o pausar (c).
- **Pase documental de reposicionamiento** (sin llamadas API, sin cambios de núcleo, sin infraestructura nueva):
  - `AION_DECISIONS.md`: ADR-015 estado ADOPTADO (procedencia + vía de enmienda).
  - `AION_PHASE_5_4_REPORT.md` §7 ítem 2: GATE E → resuelto con ADR-015 adoptado.
  - `AION_CURRENT_STATE.md`: campaña completada (255 registros, gates medidos), decisiones vigentes 001–015, bloqueante de credenciales resuelto, próxima tarea = backlog del reposicionamiento.
  - `AION_NEXT_ACTIONS.md`: prioridad = ejecutar ADR-015 (ítems 1–3 de la cola ZERO marcados HECHO-medido); FASE 5 CERRADA; AION-MEMORY archivado por su propio gate (GATE D NO CUMPLE); "único camino con valor" = backlog de activos verificados a priorizar por el promotor.
  - `AION_ROADMAP.md`: **M4 ✅ cerrada** (campaña real + decisión G1/E con datos); regla activa actualizada (M2 ya no "parcial" — contradecía a su propia fila).
  - `AION_TOKEN_EFFICIENCY.md` y `AION_ZERO_ARCHITECTURE.md`: notas de estado actualizadas (la afirmación "sin resultados medidos" y el título "casi-cero" quedan enmendados con punteros a la medición y a ADR-015 — sin crear fuentes de verdad en competencia).
- Recibos de cierre previos (sección VII): barrido de secretos en todo el historial git = 0 coincidencias; suite congelada 144+2skip verde; servidor local :8088 detenido.
- **Complemento (mismo día, pase de consistencia final)**: `README.md` (portada desactualizada desde 2026-11-06: M4 parcial → M0–M4 completados, E1–E5 "pendientes" → campaña ejecutada, ADRs 001–007 → 001–015, filas prototype-rs/ y aionzero/ añadidas, "Dónde mirar primero" actualizado); `AION_BENCHMARKS.md` (Z5 INCONCLUSO → FAIL 32.8% medido; E5-real "pendiente de credencial" → GATE D NO CUMPLE medido; nueva sección de campaña E1–E5 con punteros a runners/crudos/agregados; tabla "Experimentos pendientes" de FASE 1 marcada como respondida — numeración original conservada como registro histórico); **enmienda a ADR-014** (precedente ADR-002a: el historial no se reescribe, se enmienda — "casi-cero" refutado literalmente, ZERO vigente como capa operativa determinista verificada); `AION_EXPERIMENTS_E1_E5.md` (línea de estado: campaña ejecutada y cerrada). Los reportes de fase 5.2/5.3/REAL_WORLD **no se reescriben** (snapshots históricos correctos en su fecha).

## 2026-12-09 — Sesión 17 cierre (VII) — ADR-015 PROPUESTO: cierre de la tesis eficiencia-vs-Python para LLM generales + reposicionamiento (pendiente de confirmación del promotor)
- **Recibos de cierre ejecutados**: barrido de secretos en TODO el historial git (todas las revisiones, solo lista de ficheros) → 0 coincidencias del prefijo de clave conocido y de patrones genéricos de clave API (la clave vive solo en `~/.bashrc`, fuera del repo); suite de conformidad congelada → **144 passed + 2 skipped**; árbol de trabajo limpio (salvo `.dynos/`, ajeno); servidor llama.cpp local (:8088) detenido tras commitear aabf164 (corrección de integridad del informe E5; veredicto GATE D invariable).
- **GATE E (decisión reservada al promotor por el protocolo de congelación)**: cuestionario estructurado con las 3 opciones (reposicionar / pivotar / pausar) quedó SIN RESPUESTA. Se procedió con el criterio recomendado por la evidencia, documentándolo como tal: **ADR-015 en `docs/AION_DECISIONS.md`, estado PROPUESTA** — cierra la tesis "AION reduce el coste de tokens frente a Python para LLM generales" (refutada por medición: GATE B 2.3–3.2×, GATE D NO CUMPLE con 1.40× y menor corrección, Z5 FAIL 32.8% < 80%) y reposiciona AION hacia los activos verificados (núcleo congelado con conformidad + Lean + Rust, capa determinista aionzero, instrumento de medición honesto), con cláusula anti-autoenga explícita ("lo que NO se afirma") y evidencia completa con punteros a resultados. **Pendiente de confirmación del promotor**; si elige pivotar o pausar, el ADR se enmienda. Sin llamadas API, sin cambios de núcleo, sin infraestructura nueva.

## 2026-12-09 — Sesión 17 cont. (VI) — E5-real (GATE D) CONSTRUIDO Y MEDIDO: NO CUMPLE; base de evidencia completa, GATE E aplicado
### Corrida real (39 llamadas, qwen3.8-27b/nodeclub; 51 registros = 39 llamadas + 12 summaries; autenticidad 39/39 provider-usage, shas completos, 0 dry-run, 0 fallos API)
- Protocolo pre-registrado en la sección V ANTES de cualquier llamada. Runner nuevo `e5_real.py` reusando componentes verificados: graduadores congelados, enseñanza de sintaxis validada (tasks_e1), aionzero (HashStore/apply_ops, store cumulativo con verificación de coste cero API).
- **El test stub offline cazó un bug real ANTES de gastar cuota**: `e5_grade_aion` reusaba `grade_aion` de E1 que gradúa UNA entrada (`task.entry`) → corregido a multi-función con la misma semántica (fences, parse, carga, ejecución, plain_eq). Re-verificación 3 runs PASS: cadena completa con artefactos ground-truth → `final_correct=True` en 4/4 modos; reanudación estable (0 registros nuevos); replay local regenera summaries (0 llamadas API).
- Batería pre-registrada verde: stubs 3/3 · mocks 4/4 · E1 selfcheck PASS · dry-run E5 `zero_relay_verified=true`.

### Resultados medidos (tokens/rep = suma de llamadas incl. reasoning; corrección = suite v3 completa)
| Modo | tokens/rep (media) | correctas | diagnóstico |
|---|---|---|---|
| A-prose | 8577.7 | 3/3 | relevo fiable pero 3.5× más caro que B |
| B-python-refs | **2441.3** | 3/3 | baseline más barato Y perfecto |
| D-aion-t | 3418.3 (1.40× B) | 2/3 | rep1 fallo paso 3: `unknown_def: squares` (contenido del modelo) |
| G-aion-zero | 3856.0 | **0/3** | 9/9 ops inválidas: hábitos `->` sin paréntesis (Haskell/JS) en lambdas de los `src` + 1 `type_mismatch` |

- **GATE D: NO CUMPLE** (criterio pre-registrado, no tunable: media de tokens < AMBAS baselines Y corrección ≥2/3). D no bate a B (más caro y menos correcto); G 0/3. Veredicto en `results/e5_real_agg.json`.
- Lectura honesta: el protocolo ZERO-ops es el eslabón más débil para este modelo (JSON anidado + sintaxis AION estricta — mismo patrón que Z5 FAIL 32.8 % y los brazos zero de E1/E3), y Python se mantiene como baseline fuerte en coste y corrección para relevos multiagente.

### Tabla de gates COMPLETA (todo medido; GATE E aplicado)
A **DESFAVORABLE** (estático pre-existente: 1.33–1.37×; Z3: generación 0.62–0.67×, escala 50 defs 2.65×) · B **AION pierde en generación** (2.3–3.2× tokens hasta correcto; verbosidad dominante) · C **sin ventaja concluyente** (diff 66.7 % > regen 44.4 % > zero 11.1 % > delta 0 %; E2 comprensión 0.284 vs 0.194) · D **NO CUMPLE medido** (tabla anterior) · E **APLICADO**: ninguna combinación demuestra ventaja real de AION sobre Python/relevo-prosa tradicional con qwen3.8-27b — documentado como medido, sin forzar conclusión positiva. El replanteamiento de arquitectura que prevé GATE E corresponde al promotor con esta base de evidencia completa. Z5 complementario: **FAIL** (32.8 % < 80 %).

### Corrección de integridad del informe E5 (post-corrida; 0 llamadas API)
Al re-evaluar el agregado con `run_e5.py --agg` (0 llamadas) se detectó un defecto de INFORME en `e5_real_agg.json`: el flag per-modo `demuestra_ventaja` se calculaba solo con (tokens_media no nula Y corrección ≥2) **sin comparar contra las baselines** → `D-aion-t` marcaba `true` pese a costar 1.40× la baseline B, y las propias baselines A/B también lo marcaban (semántica sin sentido para un baseline). El **veredicto GATE D no cambia** (NO CUMPLE — el cálculo de winners, que sí comparaba contra ambas baselines, era correcto desde el origen). Corregido el informe per-modo (criterio GATE D completo solo para los modos AION; `null` para baselines), regenerado el agg sobre los mismos 51 registros y verificado: flags D/G `false`, baselines `null`, veredicto idéntico. Divulgado aquí y en el commit; mismo patrón que los defectos de harness F5.3 §2 (reproducir offline → fix mínimo → verificar → divulgar).

## 2026-12-09 — Sesión 17 cont. (V) — E5-real (GATE D): CONSTRUCCIÓN AUTORIZADA + protocolo PRE-REGISTRADO (antes de cualquier llamada)
### Autorización
- El promotor eligió "Construir + ejecutar (Recomendada)" ante el hallazgo de que `run_e5.py --real` es un stub (sección IV, ítem D). Alcance: runner multiagente acotado, protocolo pre-registrado aquí ANTES de la corrida, ejecución con `qwen3.8-27b` vía nodeclub (flat-rate).
### Escenario (idéntico al dry-run verificado)
- Módulo `ex_collections` evoluciona en 3 pasos: S1 crear (square, squares, evens=múltiplos de 2, total, upto — ground truth `examples/ex_collections.aion` verificado) → S2 modificar evens a múltiplos de 3 → S3 añadir cube/cubes. Suite de comportamiento v3 (ground truth, del relay G verificado offline): square(5)=25, squares([1,2,3])=[1,4,9], evens([1..6])=[3,6], total([1,2,3])=6, upto(3)=[0,1,2], cube(3)=27, cubes([1,2,3])=[1,8,27].
### Modos (acotados por la autorización): A-prose · B-python-refs · D-aion-t · G-aion-zero
- Cadena por modo×rep = 3 llamadas relevo (una por paso) + integrador solo en A (la prosa no es ejecutable: el integrador la re-instanta en AION). B/D son directamente ejecutables; en G el receptor es el HashStore local (coste de verificación cero API — §6 F5.2), sin integrador.
- Entrada de cada llamada: estado anterior en el formato del modo (S1: solo spec en lenguaje natural, IDÉNTICA para todos los modos) + spec del paso (natural, idéntica) + instrucción de formato del modo. **Enseñanza de sintaxis AION verificada localmente** en las instrucciones de D y G (mismo patrón que la corrección de specs autorizada en sección III: esqueleto `#aion 1`/`@mod`/`@use`/`@cap`, plantilla `fn`, `$n`, `if{}`, `match/case`, builtins, ejemplo) — autorizada explícitamente por el promotor en esta autorización.
- Formatos: A = descripción en lenguaje natural del estado (sin código); B = código Python del estado + nombres de función (referencias tradicionales); D = módulo AION completo (retransmisión textual íntegra — definición pre-registrada del modo en el dry-run); G = ops JSON zero-ops/v1 (refs por nombre) aplicadas al store local.
### Graduación (100% local, objetiva, sin reparación)
- Por paso (cuando el artefacto es localmente verificable): D → parse + tests del paso (nuevos + regresión, ejecución real); G → apply_ops + call por nombre + tests; B → exec Python + tests. A → no graduable por paso (la prosa no es ejecutable; solo final).
- Final: A (integrador) → grade_aion con suite v3; B → grade_python suite v3; D → grade_aion suite v3; G → store tras los 3 pasos → suite v3 por llamada.
- Intento único sin reparación (condiciones equivalentes a Z5/E1). Artefacto inválido en el paso k → el paso k+1 recibe el último estado VÁLIDO + nota de fallo (regla de degradación pre-registrada, espejo de relevos reales) y se registra.
### Contabilidad
- Todas las llamadas: `tokens_in`+`tokens_out` del proveedor (el reasoning INCLUYE — coste real honesto), latencia, coste (None flat-rate), validez por paso, corrección final. Coste total modo×rep = suma de tokens de sus llamadas. Reanudación por (modo, rep, paso): las llamadas completadas se saltan y la cadena se reconstruye desde `response_text`; cada rep completada escribe un registro `summary` (total_tokens, final_correct); las reps sin summary quedan excluidas de agregados y se reportan como incompletas (un replay de reps con llamadas completas regenera el summary localmente, 0 llamadas API).
### Reps y criterio GATE D (pre-registrados, NO tunables post-hoc)
- **3 reps por modo** → 39 llamadas previstas ((4+3+3+3)×3). n pequeño: se declara honestamente.
- **Criterio GATE D**: un modo demuestra ventaja si su media de tokens totales por rep es MENOR que BOTH baselines (A-prose y B-python-refs) Y su corrección final es ≥2/3 reps. GATE D SE CUMPLE si algún modo AION (D o G) lo cumple; si ninguno, GATE D NO SE CUMPLE y se documenta (GATE E: replanteamiento, sin forzar conclusión).
### Límites declarados
- No se miden modos C/E/F (acotamiento autorizado). El integrador de A es una llamada más (coste de conversión prosa→código — intrínseco al modo). B puede beneficiar al modelo (Python nativo) — es el baseline incumbente a batir, no un truco. Sin mezcla de modelos en agregados.
### Verificación previa a la corrida real (obligatoria)
- Dry-run E5 existente debe seguir PASS (`zero_relay_verified=True`); runner probado offline con provider stub REDIRIGIENDO el pool de forma verificada (lección de la contaminación E2: comprobar conteos tras el test stub); mocks adaptadores 4/4; selfcheck E1 PASS; conteo de registros tras cada fase.

## 2026-12-09 — Sesión 17 cont. (IV) — Campaña COMPLETA con modelo real (qwen3.8-27b/nodeclub): resultados medidos, Z5 FAIL, 5 defectos de harness corregidos
### Campaña (216 registros reales en pools: E1 90 + E3 72 + E4 18 + E2 36; 0 dry-run; usage del proveedor; E1 con shas completos)
- **E1**: python **30/30 (100 %)** · aion-t **23/30 (76.7 %)** · zero **19/30 (63.3 %)** `ops_valid`.
- **GATE B medido** (tokens hasta primera solución correcta, pre-registrado): python **524.7** | zero **1190.8 (2.3×)** | aion-t **1683.2 (3.2×)** → AION desfavorable en generación. Causas clasificadas: (1) verbosidad de la representación (matriz de ratios `aggregate.py`: AION consume **1.70–4.59×** los tokens de Python por tarea, incluso cuando acierta); (2) hábitos de sintaxis residuales (`->`/`;` JS en zero; Haskell `then` en E4); (3) semántica (`dedupe` 0/5 en ambos brazos AION — el modelo implementa mal la lógica, no la sintaxis).
- **E3**: diff **12/18 (66.7 %)** > regen **8/18 (44.4 %)** > zero **2/18 (11.1 %)** > delta **0/18** (el modelo envuelve las defs en fences markdown; `_derive_delta_ops` no los tolera — diseño pre-registrado del brazo delta intacto). **GATE C** tokens_ok (celdas sin regresiones): regen **6381** (8 celdas) | diff **17151** (12) | zero **1404** (2).
- **E4** (diagnóstico, post-fix): texto **3/9** = estructurado **3/9** — sin diferenciación de brazos para este modelo (los fallos son hábitos de sintaxis `then`/`cond`, no calidad del diagnóstico). Pre-fix 0/18 aislado en `e4_model_raw_prefences.jsonl`.
- **E2** (comprensión, pool limpio): accuracy media aion-t **0.284** > python **0.194** (ventaja relativa en 2 tareas, empates en 4; absolutas bajas por el formato estricto RESULT:/DEPS:/INV: exigido por el protocolo pre-registrado).
- **Z5: FAIL** — 21/64 = **32.8 %** < umbral **80 %** pre-registrado (E1-zero 63.3 %, E3-zero/delta 5.9 %). Predicho honestamente por el piloto #2 (33 %); NO tunado. Veredicto en `experiments/zero/results/gate_z5.json`.

### Fixes de harness (F5.3 §2 — defectos bloqueantes reproducibles; todos verificados offline ANTES de re-ejecutar)
1. `run_e2.py` `build_e2_prompts`: faltaba `for q in qs` en el join → `NameError` en la primera tarea **antes de cualquier llamada API** (E2 original rc=1 con JSONL vacío). Reproducido offline con provider stub.
2. `run_e2.py`/`run_e4.py` dispatch: `--reps 3` se pasaba como nombre de modelo (`get_provider('--reps')` → KeyError, verificado).
3. `run_e4.py`: `sys.exit(verify_corpus())` **pre-emptaba** el dispatch `--model` (código muerto → el modo modelo nunca se ejecutó; rc=0 encubridor). Corregido el orden del dispatch.
4. `run_e4.py` `run_model`: faltaban los imports `AionError` (NameError al evaluar `except` en el primer defecto de runtime) y `time` (NameError al escribir el primer registro).
5. `run_e4.py` `grade()`: **no toleraba fences markdown** mientras los graduadores congelados E1 (`grade_aion`) y E3 (`_parse_ops_json`) sí → 18/18 registros pre-fix fallidos con `LexError` en offset 0 (cero señal: medía "¿evitó el modelo markdown?" no "¿corrige el defecto?"). Alineado con el patrón establecido; lo medido no cambia (corrección verificada por ejecución del test set). Verificación offline: programa fenceado y sin fence gradúan idénticamente.

### Divulgaciones (integridad)
- **Aut-contaminación del pool E2 (detectada y corregida)**: el test stub offline no redirigió escrituras (`Path(__file__).parent / ...` sortea el redirector por constructor) → **12 registros `model="stub-model"`** quedaron en `e2_model_raw.jsonl`. Detectada por descuadre de conteo (48 ≠ 6×2×3=36); retirados del pool (salida falsa de mi propio test, sin valor científico) y documentados aquí. Pool limpio: 36 registros reales.
- `campaign_state.json` refleja la corrida original (e2 rc=1); E4/E2 se re-ejecutaron individualmente con los runners corregidos (reanudación por celda). **No** se re-lanzó `auto_resume --run` porque `run_e3.py` no tiene reanudación por celda (re-ejecutarlo duplicaría 72 llamadas) — limitación documentada, no corregida sin autorización.
- El formato pre-registrado de E3 no incluye `prompt_sha`/`response_sha` (E1 sí): diferencia de diseño documentada tal cual; no se modifica post-hoc.
- 6 registros de E3 con tokens 0: casos `content=null` (reasoning agotó el budget 2048), registrados honestamente.

### Veredicto honesto de gates (GATE E aplicado — no se fuerza conclusión positiva)
- **A (estático)**: DESFAVORABLE (mediciones existentes: 1.33–1.37×; Z3: generación 0.62–0.67×, escala 50 defs 2.65×).
- **B (generación)**: AION pierde (3.2× aion-t / 2.3× zero en tokens-hasta-correcto; verbosidad como causa dominante).
- **C (comprensión/modificación)**: sin ventaja concluyente — diff mejor pass-rate (66.7 %) pero más caro por celda ok; zero/delta inutilizables para este modelo; E2 ventaja relativa leve aion-t (0.284 vs 0.194, absolutas bajas).
- **D (multiagente E5)**: NO ejecutado — **hallazgo al cierre (corrección)**: `run_e5.py --real` NO está implementado — `run_real()` es un stub que se rehúsa con `SystemExit` ("sin modelos no se ejecuta ni se simula"); lo verificado offline es solo el dry-run de payloads mecánicos (`zero_relay_verified=True`). La línea del runbook "Lanzamiento posterior: run_e5.py --real <proveedor>" era una afirmación falsa ya corregida; la condición de entrada (E1 validado) sí está cumplida, pero construir el runner multiagente es **infraestructura nueva** (F5.3 §2 prohíbe iniciarse por iniciativa propia) → **decisión de alcance pendiente del promotor**. Escaneo de stubs restantes: ninguno (`providers.py` NotImplementedError = clase abstracta legítima).
- **E (honestidad)**: aplicado — ninguna combinación demuestra ventaja real de AION con este modelo; documentado como medido.

## 2026-12-09 — Sesión 17 cont. (III) — Corrección de specs AION (AUTORIZADA por el promotor) + piloto #2 + campaña completa lanzada
### Autorización y alcance
- El promotor eligió "Corregir specs + campaña" tras el hallazgo estructural del piloto anterior. Alcance autorizada: specs que piden salida AION en E1/E2/E3. **E2 no requirió cambio** (lee un programa dado in-context — diseño) ni **E4** (el programa defectuoso va en el contexto — imitable); **E5 diferido** (gated en GATE D) con el mismo hueco conocido documentado. `aionzero/ops.py` **NO se tocó** (COMPACT_CONTRACT intacto → mediciones Z3 v2 y payloads E5-G siguen vigentes); la enseñanza de sintaxis del brazo zero de E3 va del lado del harness.
### Qué cambió (antes → después)
- `tasks_e1.py` `REPRESENTATIONS["aion-t"]`: antes = lista de keywords sin sintaxis concreta → después = esqueleto exacto del módulo (`#aion 1` / `@mod` / `@use std/core@1 (...)` / `@cap {}`), plantilla `fn <n> : (<tipos>) -> <ret> &{} = <cuerpo>`, args posicionales `$1,$2`, `if <c> { a } else { b }`, `match <e> { case Ok(y) -> a, case Err(x) -> b }`, lambdas, **lista completa de builtins std/core@1 con firmas** (el texto viejo prometía "operaciones indicadas" y ninguna lo era), y ejemplo completo válido.
- `run_e1.py` `ZERO_SYSTEM`: añadida sintaxis de defs + lista de builtins/constructores + ejemplo de op add verificada (`{"op":"add","src":"@use std/core@1 (add)\nfn add1 : ..."}`).
- `run_e3.py` brazo zero: fragmento de sintaxis AION añadido al prompt (junto al contrato compacto + esquemas que ya recibía).
- **Integridad**: cada patrón enseñado fue verificado localmente contra el intérprete REAL antes de incluirlo (op add con @use+fn → `call add1(41)=42`; módulo demo del spec → ejecuta; `match Ok/Err` → parsea+y ejecuta, con Ok/Err en el @use — los constructores también se declaran). Gates, umbrales (Z5 ≥80 %) y constantes (MAX_TOKENS=2048, TEMP=0.2, reps) **sin cambios**.
### Verificación post-cambio
- Batería: E1 selfcheck **PASS** · E3 offline OK · mocks **4/4** · E5 dry-run `zero_relay_verified=true` (nada de aionzero roto).
### Piloto #2 (18 llamadas, `qwen3.8-27b`, `e1_nodeclub_pilot2`, aislado)
- **python 6/6 (100 %)** · **aion-t 5/6 (83 %)** (único fallo = semántico: `dedupe` devolvió `[1]` en vez de `[1,2,3]` — capacidad real, no sintaxis) · **zero 2/6 (33 %, `ops_valid`)**.
- Contraste con piloto #1 (specs viejas, mismo modelo): aion-t 0/6→5/6, zero 0/6→2/6 — **el instrumento funciona**; los fallos restantes son de capacidad del modelo (hábitos JS `;` en src, `->` Haskell, 1 caso de reasoning que agotó el budget 2048 → `content=null` registrado honestamente `ok=False` con `tokens_in_source="none"`).
- **Implicación Z5 (honestidad pre-registrada, NO tunada)**: 33 % < umbral 80 % en el piloto → la campaña probablemente produzca veredicto **FAIL** de Z5 para este modelo (n=6 es diminuto; la campaña medirá 30 celdas zero de E1 + brazos E3). Se lanza tal cual: medir la verdad, no manipular el protocolo hasta pasarlo.
### Campaña completa lanzada
- `auto_resume.py --run` (preflight de integridad → E1 5 reps → E3 4 brazos×3 → E4 → E2; E5 gated GATE D) con `qwen3.8-27b` vía nodeclub (flat-rate; `cost_usd=None` honesto por no estar tabulado). Veredicto Z5 + gates B/C + agregación al terminar.

## 2026-12-09 — Sesión 17 cont. (II) — Credencial nodeclub.ai + piloto E1 con modelo capaz: hallazgo ESTRUCTURAL en las specs pre-registradas
### Credencial y verificación del vendor
- El promotor proporcionó credencial de **nodeclub.ai** (vendor OpenAI-compatible flat-rate; la pegó en el chat contra las reglas del proyecto — **rotación recomendada**; usada SOLO vía `~/.bashrc`, nunca en código/logs/resultados/commits). Verificado: `https://api.nodeclub.ai/v1/models` → 200 (`qwen3.8-27b`, `qwen4-35b-a3b` + FP8); completion real con usage del proveedor (~3s/llamada, 30 req/min, 3 paralelos).
- **Cambio aditivo al harness** (commit `f54a4f2`, justificación F5.3 §2 — bloqueos reproducibles de la integración ordenada): provider `vllm` acepta vendors remotos — auth OPCIONAL (`AION_E1_VLLM_API_KEY` → header `Authorization: Bearer`; ausente ⇒ comportamiento local original intacto) + default model en runtime (`AION_E1_VLLM_MODEL`; necesario porque `auto_resume`/E2-E4 pasan el nombre del proveedor sin sufijo `:modelo`). Verificación: mocks **4/4** (nuevo `vllm-remote-compat`), selfcheck E1 PASS, smoke vía provider real PASS.
### Piloto E1 nodeclub (18 llamadas, `qwen3.8-27b`, aislado: `e1_nodeclub_pilot`)
- **Autenticidad 18/18**: `tokens_in_source="provider"`, shas completos, 0 dry-run. **python 6/6 (100 %)** · aion-t **0/6** · zero **0/6** `ops_valid`. El reasoning consume ~800–930 tokens-out por llamada (dentro del budget 2048 — sin truncados; `finish_reason=stop`).
- **Causa raíz diagnosticada (hallazgo ESTRUCTURAL, no de capacidad del modelo)**: las specs pre-registradas NO contienen sintaxis concreta de AION — `REPRESENTATIONS["aion-t"]` es una lista de keywords ("let-in, if-then-else, match...") sin cabecera `#aion 1`, sin plantilla `fn name : (types) -> ret = body`, sin ejemplos; `ZERO_SYSTEM` pide "def AION completa con anotación" sin dar la sintaxis; `NEUTRAL_PREAMBLE` es genérico; los specs de tarea son puramente semánticos. Ningún modelo que no haya visto AION en entrenamiento puede derivarla: el 27B emite híbrido Haskell-AION (`--` comentarios, `\(a: i64) ->`, `let ... in`, sin cabecera) y el 1.5B local OCaml-AION — **el mismo 0 % con dos modelos de capacidades muy distintas demuestra que el instrumento, no el modelo, es el factor**.
- **Implicación para la campaña**: lanzarla como está produciría aion-t/zero ≈0 % **por construcción** — veredictos técnicamente reales pero científicamente vacíos para la fiabilidad de AION (medirían "adivinar sintaxis no documentada"); solo el brazo python sería informativo (GATE B). Corregir las specs (añadir sintaxis mínima + ejemplo completo a las reps que piden salida AION en E1/E2/E3) es un **cambio de protocolo que exige autorización explícita del promotor** (regla: "no reescribir el protocolo tras ver resultados" — los pilotos quedan aislados como evidencia motivadora; gates/umbral Z5 no cambian). **Decisión pendiente del promotor.**

## 2026-12-09 — Sesión 17 cont. — Ruta de inferencia local (permiso del promotor) + piloto E1 REAL
### Autorización y ruta
- El promotor autorizó desbloquear la campaña ("solucionalo tienes acceso a todo y mi permiso"). Credenciales `AION_E1_*`: NINGUNA (7 chequeos). Único camino dentro del permiso: modelo local con coste API cero vía el provider **`vllm` nativo del harness** (`providers.py` — solo requiere `AION_E1_VLLM_BASE_URL`; **cero cambios de harness**, núcleo congelado intacto).
- Stack (todo fuera del repo): `llama-cpp-python 0.3.38` (wheel cp312 prebuiltd — el Python 3.14 del sistema no tiene wheel ni cmake; venv Python 3.12.16 vía `uv`) + `Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF` Q4_K_M (1.1GB, público, sin gating) + servidor OpenAI-compatible `127.0.0.1:8088` (ctx 4096, 8 hilos CPU, plantilla ChatML del propio GGUF; `chat_format=None`). GPU AMD Polaris: sin soporte ROCm/CUDA → CPU. Smoke test PASS: `usage` real del servidor, ~35 tok/s, RAM disponible estable (mmap).
- Rutas eliminadas por evidencia antes de elegir: `llama-cpp-python` en py3.14 (sin wheel cp314), build desde fuente (sin cmake), releases de llama.cpp (bundles CUDA-only), Ollama (bundles 1.0–1.7GB mayoritariamente inútiles; ROCm muerto en Polaris).
### Piloto E1 REAL (18 llamadas, aislado de campaña)
- Comando (argumentos CLI verificados contra el script antes de ejecutar, F5.3 §4): `AION_E1_VLLM_BASE_URL=http://127.0.0.1:8088 run_e1.py --models vllm:qwen2.5-coder-1.5b --reps 1 --out e1_local_pilot` → `results/e1_local_pilot_raw.jsonl` + `e1_local_pilot_agg.json`. **NO** contamina los pools de campaña (`e1_raw.jsonl`/`e3_model_raw.jsonl`): gate_z5/aggregate no lo leen.
- **Autenticidad verificada 18/18**: `tokens_in_source="provider"` (usage del servidor), `prompt_sha`+`response_sha` presentes, `dry_run=false`, latencias reales (media 3.6–5.6s), provider=vllm, modelo=qwen2.5-coder-1.5b.
- **Resultados (crudos, honestos)**: python **6/6 (100%)** · aion-t **0/6** · zero **0/6** `ops_valid=0/6`.
- **Diagnóstico de causa raíz** (llamadas diagnósticas locales, sin escribir datos de campaña): (1) aion-t — el modelo alucina sintaxis estilo OCaml (`let rec`, `match n with | 0 ->`): nunca vio AION en entrenamiento; el graduador congelado ya maneja fences y el prompt ya prohíbe prosa/fences. (2) zero — el sobre JSON es CORRECTO (`{"ops":[{"op":"add","src":...}]}` dentro de ```json) pero los `src` son ecuación matemática (`fib(n) = fib(n-1) + fib(n-2)`) en vez de defs AION anotadas → `apply_ops` las rechaza correctamente (`syntax: ParseError`). **El límite es capacidad del modelo, no del harness.**
- **Conclusión**: el pipeline E1 queda validado end-to-end con modelo real local (llamada → usage → graduación → rec → reanudación por celda). Para los gates: con 1.5B, Z5 daría un FAIL real que confunde "protocolo roto" con "modelo pequeño sin conocer la sintaxis" — la lectura pre-registrada del umbral ≥80% supone un modelo capaz de seguir instrucciones de formato.
### Decisión pendiente (promotor)
Campaña completa local 1.5B (2–5h CPU; mide capacidad zero-shot de sintaxis desconocida, no la tesis AION) vs credencial API (ruta pre-registrada para gates A–E) vs modelo local mayor (7B Q4 ≈4.7GB no cabe con seguridad en ~3.2Gi disponibles; CPU ~5–8 tok/s → 10h+).

## 2026-12-09 — Sesión 17 — CAMBIO ESTRATÉGICO: AION ZERO (v0.5, ADR-014)
### Estrategia
- Nuevo mandato del promotor: reducir el consumo de tokens de las APIs de IA "casi a 0" + compatibilidad universal. Diseño: `docs/AION_ZERO_ARCHITECTURE.md` + ADR-014. El modelo deja de escribir/leer código: emite ops JSON sobre defs direccionadas por hash; expansión local determinista (0 API). Núcleo v0.4 CONGELADO intacto (capa superior `aionzero/`).
### Implementado
- `aionzero/`: store.py (HashStore cumulativo verificado, load_as_units, run local), ops.py (zero-ops/v1: add/replace/remove/call/query/list; refs por hash O por nombre con verificación de integridad hash↔nombre; atomicidad por sombra + replay determinista; semántica de ESTADO FINAL del lote), expand.py (expansión determinista + expand_and_run), interop.py (CBOR↔JSON mismo hash, ops sin pérdida), units.py (onboarding módulo→unidades).
- Suite `aionzero/test_zero.py`: **27/27 PASS** (incluye hash_mismatch, atomicidad, determinismo de expansión, interop).
### Gates Z (resultados honestos)
- **Z1 PASS 12/12** (E1 6/6 + E3 6/6): protocolo ops end-to-end. Defectos corregidos por el gate: validación de estado final del lote (era intermedia), @cap hoisting, 2 defectos de DATOS de E3 (nesting `upto` C3/C4; imports Ok/Err C5 — corregidos, offline previo preservado como `e3_offline_predatos_v1.json` y re-medido).
- **Z2 PASS** (determinismo de expansión), **Z4 PASS** (interop).
- **Z3 MEDIDO — resultado adverso parcial**: protocolo v1 (contrato expandido + hashes 64 chars) DESFAVORADO (0.53–0.87×). v2 (contrato compacto + refs por nombre): generación 0.62–0.67× (DESVENTAJA DEMOSTRADA), modificación 1.33–1.41×, ciclo-vida 1.08–1.16×, composición 1.08–1.15×, escala 10 defs 1.55–1.59×, 50 defs 2.60–2.65× (VENTAJA DEMOSTRADA, crece con escala). Estable en 5 tokenizadores. **"Casi a 0" REFUTADO en sentido literal**: el piso es O(esquemas+delta). Evidencia: `experiments/zero/results/measure_z3.{json,csv}`.
- Z5 (modelo real emite ops válidas ≥80%) pendiente de credencial.
### Brazos ZERO en el harness E1/E3 (continuación del mandato)
- `tasks_e1.py`: representación "zero" (ops JSON). `run_e1.py`: `ZERO_SYSTEM` + rama zero en prompts/graduación (`grade_zero`, intento único sin reparación — condiciones equivalentes; `ops_valid` = métrica Z5) + selfcheck extendido. `run_e3.py`: 4 brazos (regen/diff/delta/zero) con graduación REAL en los cuatro — diff cableado a `diffutil`, delta/zero vía `grade_via_store` sobre HashStore; helpers movidos a nivel de módulo (`grade_source`, `_parse_ops_json`, `_derive_delta_ops`, `grade_via_store`) para verificación offline directa.
- **2 defectos reales del brazo delta corregidos** (habrían degradado Z5 injustamente con una salida perfecta del modelo): (1) los `@use` del texto del modelo se descartaban al reconstruir unidades (C5: Ok/Err → unbound); (2) los efectos de cada def (`TFun.effs`) no se unían al `@cap` de la unidad (C6: io → missing_capability). Ahora se preservan/derivan determinísticamente.
- **`experiments/e15/verify_arms.py` (nuevo): PASS 6/6 cambios × 4 brazos** ejecutando las funciones reales del harness con verdad terreno determinista + **4/4 controles negativos rechazados** (basura, call desconocido, sintaxis rota, mismatch detectado). Evidencia: `experiments/e15/results/arms_offline.json`.
### Shim OpenAI-compatible (compatibilidad universal — cierre del ítem 4 de NEXT_ACTIONS)
- `aionzero/shim.py` (nuevo): endpoint `GET /v1/models` + `POST /v1/chat/completions` que sirve el resolvedor ZERO determinista. Protocolo estructural (`ops`/`call`/`query`/`list`) sobre la forma OpenAI `chat.completion`; `usage=0` honesto (coste API cero — el shim es computación local, no un LLM); contenido no estructural rechazado explícitamente (`non_structural`); errores de ops `{code,message,repair}` en el content para el loop de reparación; HTTP 400 solo de transporte. CLI `python3 -m aionzero.shim --port P [--base modulo.aion]`.
- `aionzero/test_shim.py` (nuevo): **12/12 PASS** — servidor local efímero (puerto 0), sin red externa: forma OpenAI, ejecución local (`double(21)=42`), esquema sin cuerpo, errores estructurados, ids deterministas, 400/404. Smoke CLI verificado con curl (base cargada + call + models).
### E5 modo G-aion-zero (ítem 2 de NEXT_ACTIONS — relevo multiagente con ops ZERO)
- `run_e5.py`: modo **G-aion-zero** añadido (A–F existentes intactos): el relevo multiagente se comunica con zero-ops/v1 refs por nombre sobre HashStore cumulativo. `zero_relay_pass()` aplica las 3 transferencias del escenario (crear v1 → modificar evens v2 → añadir cube/cubes v3) como ops REALES, mide payload por transferencia (ops JSON + snapshot de esquemas en el envío) y **verifica comportamiento en cada paso** (typecheck + tests por ejecución, locales: verificación/reparación cero API §6 F5.2).
- Dry-run ejecutado: **`zero_relay_verified=True`** (v1/v2/v3 aplicados + tests OK). Payloads (proxy bytes declarado): G tx=[725, 320, 423] total 1468B vs D-aion-t 1795B, F-aion-deltas 1200B (mejor), E-aion-refs 1285B, A-prose 2099B; contrato compacto **417B una vez por sesión**. Lectura honesta: sin ventaja en creación (overhead del envelope ops, consistente con Z3 generación 0.62–0.67×), ventaja en modificación quirúrgica (320B vs 565B de D). El coste total de agentes con modelos es E5-real (credencial + GATE D).
### Cierre de instrumentación Z5 + reparación documental (BENCHMARKS)
- `experiments/zero/gate_z5.py` (nuevo): **instrumento de veredicto del GATE Z5** — umbral pre-registrado ≥80% ops válidas sin reparación; agrega `ops_valid` de las corridas de campaña reales (E1 `rep="zero"` + E3 `arm∈{zero,delta}`) con desglose por modelo y por fuente; líneas malformadas se cuentan, no se descartan en silencio. Selftest del instrumento **6/6** (datos sintéticos, stdout-only, sin escribir resultados; cubre borde exacto 80%→PASS y 70%→FAIL). Veredicto real: **INCONCLUSO** (sin corridas de modelos — jamás fabrica datos).
- **Gap documental detectado y reparado**: `AION_BENCHMARKS.md` NO tenía la sección ZERO pese a que el commit `4e09b46` la anunciaba — añadida con Z3 medido (v1/v2 × 6 escenarios × 5 tokenizadores + lectura honesta), payloads E5-G y estado de gates Z1–Z5.
### Hardening adversarial + concurrencia (1 defecto REAL detectado y corregido)
- **Batería adversarial `aionzero/test_zero_adversarial.py` (nueva, 17 tests)** — precedido del núcleo (su batería adversarial destapó 5 defectos en la auditoría): inyección de cabeceras/@use en src, shapes malformados, lotes conflictivos, profundidad recursiva extrema, tipos basura. **Destapó un defecto REAL**: `def_hash` excluye el nombre (núcleo congelado) → dos defs con mismo tipo+cuerpo y nombres distintos colisionan en hash; el store las indexaba por hash → `base1` DESAPARECÍA de `available()` (reemplazado por `p1`) y el direccionado por hash quedaba ambiguo. **Fix**: rechazo estructurado `content_collision` + reparación en las 5 rutas de entrada (add/replace vía `_apply_all` — sombra y replay —, `add_fragment`, `replace_fragment`, `load_as_units`/`add_module` con duplicados internos). Test de datos ajustado en `test_shim.py` (inc chocaba con addone — el fix funcionaba).
- **Concurrencia `aionzero/test_shim_concurrency.py` (nueva)**: 16 writers paralelos (barrier) sobre el shim — detectó `ConnectionResetError` (backlog por defecto de `socketserver` = 5). **Fix**: `_ZeroServer` con `request_queue_size=64` + `daemon_threads`. Ahora: 0 fallos, 0 dead-locks, estado final consistente (16/16 defs).
### Segunda batería de intersecciones (núcleo congelado × supuestos aionzero): defecto REAL de `typ` corregido
- **Defecto detectado por sondeo sistemático**: `module_to_units` construía las unidades con `types=()` — las declaraciones `typ` del módulo se PERDÍAN. Repro exacto: `load_as_units(ex_adts.aion)` → `OpError [unknown_type] zero/cum: tipo desconocido: Shape` (ninguna unidad contenía `typ`). **Fix**: los `typ` viajan en cada unidad (el hoisting del cumulativo los deduplica por línea); docstring de alcance actualizado.
- **`aionzero/test_onboarding.py` (nuevo, 3 tests)**: (1) `typ` viaja en cada unidad + determinismo; (2) repro exacto corregido — ex_adts da de alta y expone `area`/`total` con `Shape` en el esquema; (3) barrido de las 32 unidades del corpus congelado: **28/32 de alta independiente**; los 4 únicos fallos son `s3/shop/{cart,inventory,main,pricing}.aion` con `check:unknown_module` (`@use ex/shop/base`) — dependencia legítima entre módulos, pinneada como alcance documentado (onboarding multi-módulo fuera de `load_as_units`).
- **Limitación de protocolo documentada (no corregida — fuera del alcance de un defecto)**: los valores ADT NO son representables en ops `call` (args = JSON crudo; el codificado `$c` solo lo decodifica el harness de conformidad congelado). El comportamiento ADT lo cubre la suite congelada 144+2; extender zero-ops a valores ADT (`$c`) sería un cambio de contrato v1.1 que exige decisión propia, no un fix.
### Batería 3 de intersecciones (superficie de ops sobre defs tipadas): SIN defectos nuevos — comportamientos verificados pineados
- Sonda dirigida (replace con typ vía ops · call con args str · remove con/ sin referencias colgantes · re-add tras remove): **0 defectos nuevos**. El fix `typ` queda verificado end-to-end en la superficie del modelo (replace OK); la conversión JSON↔AION de args str funciona; el remove con referencia colgante se rechaza atómicamente (cumulativo intacto — integridad correcta, no defecto); la pérdida de typ es estructuralmente imposible (toda unidad lo lleva).
- `aionzero/test_onboarding.py` ampliado a **7 tests** (+4: replace con typ vía ops · remove de defs independientes con typ · remove colgante atómico · call con args str). aionzero **64/64**.
- `docs/AION_CURRENT_STATE.md` actualizado (decía 39/39 — anterior a las baterías adversarial/concurrencia/onboarding; ahora 64/64 con desglose y estado de hardening).
### Runbook de activación sincronizado con ZERO (cierra la tarea diferida de docs)
- `docs/AION_PHASE_5_4_REPORT.md` (runbook, anterior a AION ZERO) actualizado quirúrgicamente: E1 3 reps (python/aion-t/zero) · E3 4 brazos · E5 7 modos A–G con `zero_relay_verified` · **nueva sección "Veredicto del GATE Z5"** (post-campaña, umbral ≥80% pre-registrado) · re-verificación offline previa (gate_z1/verify_arms/selfcheck/offline/dry-run) · superficie de compatibilidad universal (`aionzero/shim.py`, fuera de campaña) · tabla §4 y gates §5 con estado ZERO honesto (Z3 medido adverso parcial; Z5 INCONCLUSO). Todos los comandos documentados verificados contra los flags reales de los scripts (mandato F5.3 §4).
### Contrato de datos post-campaña verificado (de-risking sin credencial)
- **Riesgo real detectado por inspección y eliminado con evidencia**: si `gate_z5.py`/`aggregate.py` no lean los campos exactos que escriben `run_e1.py`/`run_e3.py`, la campaña completaría y la agregación/veredicto fallarían DESPUÉS de quemar tokens. Verificado: `as_rec` (E1) escribe `provider`+`model`+`rep`+`task`+`category` y añade `ops_valid` solo en rep=zero; el rec de E3 (run_e3.py:188-196) escribe `arm` y `ops_valid` solo en delta/zero; `gate_z5.collect` filtra exactamente `rep=="zero"` / `arm∈{zero,delta}` + `ops_valid` + `model` ✓; `aggregate.py` solo consume `e1_raw.jsonl` (keys presentes; filas rep=zero fluyen al CSV; sin riesgo KeyError) ✓.
- **Sonda offline con el escritor REAL** (`as_rec` importado + forma exacta del rec E3): 4/4 filas extraídas correctamente, python/regen/diff excluidos, 0 malformadas, veredicto end-to-end sobre datos sintéticos 2/4→FAIL (0.50 < 0.80, umbral aplicado al total pooled).
- **Pineado permanente**: caso 7 del selftest de `gate_z5.py` (`contrato_writer_reader`, in-memory, sin escribir ficheros) — detecta deriva futura del shape de registros. Selftest **PASS 7/7**.
### Evaluación del GATE C documentada en el runbook (consulta probada, sin infraestructura nueva)
- Gap detectado por inspección: GATE C (pre-registrado en la congelación: "tokens del ciclo completo de modificación sin regresiones, regen vs diff vs delta") no tenía consulta documentada — solo E1 tenía agregación (`aggregate.py`/`run_e1.aggregate`); E2/E3/E4 quedan en JSONL crudo.
- **Resolución conforme a F5.3 §2 (cero infraestructura nueva)**: consulta de una pasada documentada en el runbook (`AION_PHASE_5_4_REPORT.md` §3), probada offline con la forma exacta pineada del rec E3: celdas `ok=True` (nuevos+regresión) suman `tokens_in+tokens_out` por (modelo, brazo); sin fichero → INCONCLUSO. Verificado: brazo válido 150/1, dos celdas 100/2, inválidas excluidas; rama sin-corridas OK.
### Evaluación del GATE B documentada en el runbook (misma política: consulta probada, cero infraestructura)
- GATE B pre-registrado ("tokens totales hasta primera solución correcta por modelo y representación"): `aggregate.py` da pass_rate/CI95/intentos/coste por celda pero no la métrica primaria exacta. Consulta de una pasada añadida al runbook: celda = model×task×rep, acumula tokens por `i` hasta el primer `ok`; celdas nunca correctas cuentan en `n` pero no en `ok` (honestidad).
- Probada offline con la forma pineada del rec E1 (`as_rec` REAL importado): python 150 tokens hasta correcto (fallo 100 + acierto 50), zero 50 con celdas_ok=1/2 (una tarea nunca correcta excluida de la media pero contada en n). Transparencia: el primer fixture de prueba tenía un bug mío (tid repetido fusionaba celdas → FAIL artificial); corregido el fixture, PASS.
- Mapa de gates post-campaña completo en el runbook: **A** (estático, medido en BENCHMARKS) · **B** (consulta + `aggregate.py`) · **C** (consulta tokens-sin-regresiones) · **D** (E5-real, GATE D) · **E** (honestidad) · **Z5** (`gate_z5.py`).
### Verificado tras los cambios
Suite congelada 144+2skip intacta · tag aion-v0.4.0-exp intacto · campaña E1–E5 reanudable · selfcheck E1 **PASS 6/6** (`zero_ref_grades` y `zero_ops_valid` = true en las 6 tareas) · aionzero **64/64** (27 protocolo + 12 shim + 17 adversarial + 1 concurrencia + 7 onboarding) · gate_z1 PASS · verify_arms PASS · E5 dry-run con G `zero_relay_verified=True` · gate_z5 selftest 7/7 + veredicto INCONCLUSO honesto · E3 offline OK · preflight auto_resume `launch_ok: true`, estado WAITING_CREDENTIAL.

## 2026-11-06 — Sesión 16 — FASE 5.4: auditoría de disponibilidad + runbook de activación
- Credenciales re-verificadas: NINGUNA (sin revelar valores). Congelación intacta, suite 144.
- `docs/AION_PHASE_5_4_REPORT.md`: **runbook de activación completo** — tabla proveedor/variable/endpoint, comandos exactos de activación y lanzamiento por experimento, condiciones GATE D de E5, cómo verificar que una corrida fue REAL (usage provider-first + sha + coste), cómo reanudar por celda.
- Sin modificaciones adicionales del harness (§7: nada que no aporte valor directo a la campaña).
- NOTA DE AUDITORÍA (reparación): las entradas de las sesiones 11–15 se perdieron del fichero por deriva de cwd en las actualizaciones (el git add -A posterior commiteó la reversión). Reconstruidas íntegras en esta entrada.

## 2026-11-06 — Sesión 15 — FASE 5.3: WAITING_CREDENTIAL (informe breve de bloqueo)
- Estado verificado: tag intacto, suite 144, credenciales NINGUNA → **campaña no ejecutable; cero corridas de modelos; cero resultados fabricados**.
- Defecto de harness corregido (justificado §2): auto-resume no lanzaba E2 ni E4-model — cableados y verificados (E2 selfcheck PASS, E4 corpus PASS, preflight PASS, suite 144).
- Informe breve: `docs/AION_PHASE_5_3_REPORT.md` — bloqueo único: 1 variable de entorno del promotor; comando de reanudación documentado.

## 2026-11-06 — Sesión 14 — FASE 5.2: preparación completada, corridas con modelos BLOQUEADAS
### Añadido
- **diffutil.py**: parser+aplicador de diffs unificados (brazo diff de E3) — round-trip 6/6 con los cambios de E3, parches corruptos rechazados.
- **run_e2.py modo modelo completo**: prompts por representación, parsing objetivo, contabilidad, reanudación.
- **aggregate.py**: CSV resumen + matriz de ratios AION/Python (sin filas fabricadas si no hay corridas).
- **AION_PHASE_5_2_REPORT.md**: gates INCONCLUSO (honesto), bloqueo único documentado, comando exacto de reanudación.
- F4 auditoría refinado: detección perezosa de @mod duplicado.

## 2026-11-06 — Sesión 13 — orden del promotor: auto-reanudación + AION_MEMORY_RESEARCH
### Añadido
- **Auto-reanudación E1–E5**: `experiments/e15/auto_resume.py` (--check/--run/--watch) con preflight de integridad (tag congelado intacto, lenguaje sin cambios, suite 144, mocks del adaptador) → estado actual WAITING_CREDENTIAL.
- **`docs/AION_MEMORY_RESEARCH.md`**: estudio independiente (sin implementar en AION CORE) de reducción de RAM/VRAM/latencia, fundado en SOTA con fuentes. Propuesta AION-MEMORY gated: solo tras GATE D; idea propia [X]: contenido del módulo como clave de caché de prefijos multiagente.
- Congelación verificada por segunda vez: `aion-v0.4.0-exp` → `a5cd854`, cero diffs.

## 2026-11-06 — Sesión 12 — FASE 5.1: validación de infraestructura con modelos reales
### Añadido (experimentos/e15/)
- **Compatibilidad de adaptadores verificada contra servidor HTTP mock** (3/3): petición/headers/payload, parsing provider-first, coste, trazabilidad sha, 401 trazable.
- **Reanudación de campañas**: celdas completas se saltan al re-ejecutar.
- **E2 implementado**: protocolo de comprensión con gradadores 100% objetivos — PASS.
- **E5 aplicador de deltas**: emisor→receptor sin contexto compartido verificado END-TO-END — PASS.
- **`AION_PHASE_5_REAL_WORLD_REPORT.md`**: parada en credencial.

### Ejecución detenida (§2 del mandato)
CERO credenciales `AION_E1_*` → E1–E5 con modelos no se ejecutan ni se simulan.

## 2026-11-06 — Sesión 11 — AUDITORÍA TÉCNICA INDEPENDIENTE
- Informe completo: `docs/AION_AUDIT_INDEPENDENT.md` — **VEREDICTO: NO ACEPTADO como terminado** (TRL≈4); aceptado como prototipo FASE 4 + FASE 3 formalizada.
- **5 defectos encontrados y corregidos** (tests de regresión, suite 144): D-1 ciclos/auto-import RecursionError (CRÍTICA) · D-2 std/core@99 sin verificar · D-3 recursión profunda crash→trampa limpia (Python) · D-4 @mod duplicado · D-5 divergencia IEEE fdiv Python/Rust.
- **D-6 detectado**: registry.json fantasma (nunca commiteado) — resuelto en `a5cd854`.
- Batería adversarial permanente: `tests/test_audit_adversarial.py` (13 tests).

## 2026-11-06 — Sesión 10 — ciclo 9: conformance semántica plena Python↔Rust
### Añadido
- **Puerto Rust completo**: typechecker HM (unificación, schemes, efectos≡capacidades, recursión, instanciación) + intérprete (closures Rc, presupuestos, gates de capacidad, `agent_eval` con evaluador hijo, 30 builtins) — `src/check.rs` + `src/interp.rs`.
- **Verificación diferencial SEMÁNTICA** (`experiments/differential/semantic.py`): **PASS sobre 31 módulos** — hash del esquema de cada definición + resultados de todos los tests meta renderizados canónicamente, idénticos entre implementaciones. Con el PASS sintáctico previo (2.032/2.032), el puerto Rust está conforme en sintaxis, hashes y SEMÁNTICA.
- Subcomando `proto-rs check <fichero> <dir-fuentes>`: carga recursiva multi-módulo, typecheck, ejecución de tests meta.

### Corregido
- 12 iteraciones: visibility Rust, aridades de patrones, binders del caso app, VHasTy.vclo con dominio empujado, `$c` en metas, resolución def→builtin→ctor, lambda como valor.

### Estado
FASE 1–4 ✅ · FASE 3 ✅ · FASE 5 🟡 (solo E1–E5 con modelos) · G4 "≥1 implementación independiente" demostrado en sintaxis, hashes Y semántica.

## 2026-11-06 — Sesión 9 — ciclo 8: segunda implementación (Rust) + verificación diferencial PASS
### Añadido
- **`prototype-rs/`**: segunda implementación independiente del núcleo en Rust (CBOR canónico, lexer, parser completo T v0.4, impresor canónico, SHA-256 de defs/módulos; crate `sha2`; toolchain Rust instalada).
- **Verificación diferencial Python↔Rust** (`experiments/differential/`): corpus de **2.032 módulos** (29 reales + 2.000 fuzz) — **PASS: 0 divergencias** en T canónico byte-a-byte, hash de módulo y hashes por definición. Es el ensayo real del criterio de conformance de FASE 8 (implementaciones independientes que acuerdan).
- El harness cazó y permitió corregir 3 divergencias reales del puerto: orden de entidades por NOMBRE (no por bytes codificados), efectos opcionales tras `->`, prefijo `%` del dedup.

### Estado
Suite **132+1skip**. FASE 1–4 ✅ · FASE 3 ✅ · FASE 5 🟡 (E1–E5 con modelos) · FASES 6–9 según gates. El requisito "≥2 implementaciones independientes" del gate G4 tiene ya su primera demostración.

## 2026-11-06 — Sesión 8 — ciclo 7: P1 soundness demostrada en Lean — FASE 3 COMPLETA
### Añadido
- **P1 DEMOSTRADA MECÁNICAMENTE**: `prototype/formal/CoreSoundness.lean` (Lean 4.35.0) — soundness big-step del núcleo puro (enteros/bools/funciones/let/if; De Bruijn; closures; EnvHasTy/VHasTy mutuas estilo cons; lema envGet por inducción en el índice). `#print axioms soundness` = **[propext]**, sin `sorry`. Alcance declarado: núcleo puro; efectos/trampas siguen cubiertos por esbozo + conformance (documentado).
- **FASE 3 (M2) COMPLETA**: P1 ✅ mecánica (núcleo puro) · P2 ✅ evidencia E6 700k · P3 ✅ mecánica · P4/P5 ✅ argumentadas con alcance declarado.

### Corregido
- 10 iteraciones de compilación: List.get?→getElem? notación, docstrings antes de `mutual`, aridades de patrones en familias indexadas, binder alignment del caso app, VHasTy.vclo con dominio empujado (HasTy (a::Γ) b r).

### Estado
Suite **132+1skip**. FASE 1–4 ✅, FASE 3 ✅ completa, FASE 5 🟡 (E1–E5 con modelos = único bloqueante), FASES 6–9 según gates.

## 2026-11-06 — Sesión 7 — ciclo 6: E0 multi-fabricante + P3 demostrada en Lean
### Añadido
- **E0 v5 multi-fabricante (prompt §4)**: 5 tokenizadores REALES — cl100k/o200k (tiktoken) + Qwen2.5-7B, DeepSeek-V3, Phi-3-mini (ficheros públicos tokenizer.json vía lib `tokenizers`). **Hallazgo nuevo**: el ratio AION/Python es estable entre fabricantes (1,328–1,370) → independencia de tokenizador del diseño confirmada empíricamente. ATU: 147,5 vs 109,0. Ficheros de tokenizadores en `experiments/E0/tokenizers/`.
- **P3 DEMOSTRADA MECÁNICAMENTE**: `prototype/formal/DeltaCommutativity.lean` (Lean 4.35.0 vía elan) — `upd_comm`, `replace_rejects`, `replace_accepts`, **`guarded_comm`** (ops disjuntas con guardas de hash conmutan); `#print axioms` = solo `propext, Quot.sound`; sin `sorry`. Estado de P3 en FORMAL_SEMANTICS: demostrada.
- Toolchain Lean instalada (~/.elan).

### Corregido
- Iteraciones de la prueba (7): BEq/DecidableEq instances, reducción de matches, `by_contra` (no existe en core), unfold de do-notation (reemplazado por bind explícito).

### Estado
Suite **132+1skip** (sin cambios de código del prototipo). **P3 cierra mecánicamente; P1 (soundness) queda como único abierto de FASE 3.** Bloqueante intacto: acceso a modelos (E1–E5 / G1.3).

## 2026-11-06 — Sesión 6 — ciclo 5: ADR-013 polimorfismo + dial fino por modelo
### Añadido
- **ADR-013 (T v0.4)**: generalización HM de defs sin anotación (las variables libres se cuantifican; cada llamada instancia tipos frescos). Anotadas siguen monomórficas. Soundness sin value restriction argumentado (sin refs mutables, efectos trazados) con condición de revisión registrada si llegan refs.
- **Serializador**: renombrado canónico de TVars por primera aparición → hashes independientes de nombres internos de variables. E6 revalidado: **200.000 PASS, 0 fallos**.
- **Dial fino por modelo (ADR-006 completado)**: `tools/pick_profile.py` — evalúa las 6 variantes ({canon,lite}×{c,kw,r}) para un tokenizador dado y elige la mínima; tests de semántica (todas las variantes parsean a la misma S) y de no-empeoramiento.
- Tests: doble instanciación de `id2` con i64 y [i64] en un módulo; verificación instancia-of en el perfil sin esquema.

### Corregido
- `_build_std` entregaba TFun donde el nuevo sistema exige Schemes; acceso a esquemas en EHash y agent_eval.

### Estado
Suite **132 passed + 1 skipped** (tiktoken no disponible en el pytest del sistema; los tests de tokens corren con el venv). Bloqueante intacto: acceso a modelos (E1–E5 / G1.3).

## 2026-11-06 — Sesión 5 — ciclo 4: ADR-012 anotaciones opcionales
### Añadido
- **ADR-012 (T v0.3)**: anotación de esquema opcional en `fn`. Inferencia topológica de esquemas con reglas estrictas: `recursive_needs_annotation` (ciclo sin anotación), `polymorphic_needs_annotation` (esquema abierto; defs monomórficas en v0.3), aridad = máximo `$n` usado (parámetro sin usar se elimina — diferencia semántica documentada). El canónico siempre imprime anotaciones; nuevo **perfil de generación sin esquema** (`A.module(m, schema=False)`) que solo elimina las prescindibles; verificación cierra por hash del S resuelto.
- **Medición (E0 v3)**: perfil sin esquema = **0,91× del canónico** (media 25 tareas; clamp 0,76×; módulos puramente recursivos 1,0×). Combinado con ADR-011: perfil de generación de main ≈ **0,92× vs Python** — bajo paridad con esquema verificable por hash.
- Tests ADR-012: equivalencia de S resuelto canónico↔sin-esquema en 25 tareas, rechazo de recursión directa y mutua sin anotación, ejecución sin esquema.
- E0 ampliado con métricas lite por tarea y totales S2.

### Corregido (hallazgos de los tests)
- `is_recursive`: detección de ciclos (auto-bucle nunca se detectaba).
- Los tipos de defs anotadas entraban en el contexto DESPUÉS de inferir las no anotadas.
- Esquema abierto sin anotación ahora se rechaza (soundness de defs monomórficas).

### Estado
Suite **131/131 PASS** · E6 500k PASS · E0 v3 (25 tareas + lite). **La cola offline queda oficialmente CERRADA** (NEXT_ACTIONS): todo lo restante requiere acceso a modelos (E1–E5, decisión G1) o instrucción específica del usuario.

## 2026-11-06 — Sesión 4 — ciclo 3: respuesta de diseño medida a E0
### Añadido
- **Suite S2** (4 utilidades medianas): sorti (ordenación por inserción con recursión sobre listas), bsearch (búsqueda binaria con let+match anidado), fizzbuzz (con itos), roman (13 ramas de umbral — caso de amortización). Referencias Python incluidas.
- **Stdlib ampliada**: `tail : ([a]) -> [a]` (total: vacío → []) e `itos : (i64) -> str`.
- **ADR-011 — canonicidad ligera v0.2**: el canónico omite `&{}` vacío y `@cap{}` vacío (defaults seguros). Medido: −6,3% tokens en las mismas 21 tareas; main 1,082×→1,011×; suite 103/103 PASS; hashes B inalterados.
- **E0 v2**: 25 tareas sobre artefacto canónico impreso + análisis de participación de cabecera (62% S1 · 46% main · 34% S2) → hipótesis de amortización confirmada (S2 1,27–1,46×).

### Corregido
- Imports de `Ok`/`Err` en sorti/bsearch; llaves de cierre de roman (12 niveles de else).

### Estado
Suite **103/103 PASS**. Bloqueante intacto: acceso a modelos para E1–E5 (G1.3 decide). Siguientes acciones offline priorizadas en NEXT_ACTIONS (firmeza v0.3: parámetros nombrados — solo si E3 lo justifica).

## 2026-11-06 — Sesión 3 — ciclo 2 offline (suites, perfiles, D v0.2, S3, P1/P3)
### Añadido
- **Suite S1 ampliada**: 17 tareas nuevas de funciones puras (absi, max2/min2, clamp, gcd, fib, powi, sumlist, revl, counttrue, anytrue, sumevens, rangesum, cat3, dup, axpy, countneg) con referencias Python y metas → conformance descubierta automáticamente.
- **Sistema multi-módulo S3 `ex/shop`** (6 módulos + std/core): ADTs cross-módulo, imports encadenados, checkout con metas; tests de carga recursiva y de estabilidad de hashes entre módulos.
- **Perfiles de presentación (ADR-006) v0**: `ast.transcode` con perfiles `c`/`kw`/`r`; alias léxicos `and`/`or`; testeado que los 3 perfiles parsean a la misma S en toda la suite.
- **D v0.2**: diff de subárboles con paths mixtos (índices + escalares etiquetados por tipo), reconstrucción verificada por hash del receptor, fallback correcto a def completa; test de conmutabilidad por permutaciones (P3); **firmas ed25519** de payloads (verify/tamper).
- **E0 ampliado a 21 tareas**: total 1,42× tokens cl100k (S1 1,68×; main 1,08×; agents 0,83×) — hallazgo de estructura fija registrado; consecuencia: dial de redundancia y amortización de canonicidad suben a prioridad FASE 6.
- **E4-parcial offline** (`experiments/E4_offline/`): payload de parche Python-diff vs AION-D en 4 casos — Python gana 3/4 en módulos pequeños con receptor templado (overhead de hashes); AION gana en bytes crudos al eliminar. Implicaciones de diseño (hashes truncados, delta binario sin b64) registradas.
- **Herramientas**: `tools/emit_grammar.py` (Lark EBNF para decodificación restringida), `delta_demo.py` con casos A (raíz) y B (profundo, 1 edit escalar, ratio 0,44).
- **Formalización**: P1 (progresión+preservación) con esbozo estructurado completo (lemas L1/L2, casos por regla, trampas etiquetadas); P3 con argumento inductivo + evidencia de tests; todo etiquetado honestamente como no-demostrado mecánicamente.

### Corregido
- Importación de nombres de TIPO ADT entre módulos (build_ctx).
- `factor` en pricing con tipo erróneo (llamada con Item); expectativa de checkout 503 (aritmética con factor 2).
- Diff de subárboles: guardia de tipo entre nodos, claves escalares etiquetadas, comparación de op (k[0]).

### Estado
Suite **95/95 PASS** · E6 500k PASS · E0 medido en 21 tareas (negativo en tokens, registrado). Bloqueante intacto: acceso a modelos para E1–E5 (decisión G1).

## 2026-11-06 — Sesión 2 — M0–M3 completados, M4 parcial
### Añadido
- **Prototipo `prototype/aion-core` v0.1** (Python): CBOR canónico (RFC 8949, floats f64 estrictos), AST S + impresor canónico T, lexer/parser (descenso recursivo, retroceso ≤1), typechecker HM con efectos≡capacidades e igualdad estricta de efectos, intérprete con gas y gates de capacidad, serialización B + SHA-256 de definiciones/módulos, motor de deltas D (diff/apply/verificación), capa agentiva P local (`agent_eval` con presupuesto), registro minteado por tooling (`mint_registry.py` → `registry.json`).
- 5 programas de ejemplo ejecutando con tests meta: ex_arith (+v2 para deltas), ex_adts, ex_collections, ex_agents (delegación+budget+spincheck).
- Suite de conformance: **30/30 PASS** (incluye: denegación de capacidad estática y runtime, hash_mismatch, unknown_import_name, hash refs, overflow/div0, presupuesto, deltas con verificación del receptor).
- Documentación M1/M2: `AION_GRAMMAR.md` (EBNF implementada + reglas canónicas), `AION_SEMANTICS.md` v0.2 (esquema B), `AION_PROTOCOL.md` (D/P v0.1), `AION_FORMAL_SEMANTICS.md` (operacional + tipado + P1–P5 con estado honesto).
- Experimentos: E6 fuzzing — **500.000 iteraciones PASS, 0 fallos**; E0-parcial — mediciones reales (bytes 0,85× / tokens 1,08×–1,12× vs Python en 4 tareas pequeñas) con lectura honesta.
- ADRs: 002a (Python prototipo), 008 (GC host), 009 (linealidad aplazada), 010 (numéricos/unicode).

### Corregido (hallazgos del fuzzing E6 antes del PASS)
Literales negativos (plegado canónico), unescape de cadenas, tuplas de 1 elemento no expresables, TVars sueltos no expresables, anidación de tipos función (agrupación), patrones constructores nulos (`Err()`), precedencia del unario tras la corrección, canonicidad de B (ordenación estructural).

### Resultados clave
- E6: equivalencia canónica T↔B verificada empíricamente a escala (registro en AION_BENCHMARKS).
- E0: **H1 falla en el subconjunto medido** (más tokens que Python en tareas pequeñas) — la hipótesis de valor se mantiene en H3 (relevos/deltas), aún sin medir con modelos. Bloqueante de acceso a modelos registrado.

### Pendiente
E1–E5 (acceso a modelos) · pruebas formales P1/P3 · perfiles ADR-006 · sandbox WASM · suites S1–S3 ampliadas · git init.

## 2026-11-06 — Sesión 1 — FASE 1 completada (M0)
### Añadido
- Estructura del proyecto: `docs/`, `fase1-investigacion/`, `estado-del-arte/`, `experiments/`.
- Investigación web verificada: MoonBit, TOON (+arXiv 2603.03306), XGrammar/Outlines/llguidance, A2A→Linux Foundation, Unison 1.0 — `estado-del-arte/fuentes.md`.
- FASE 1 completa: 12 entregables en `fase1-investigacion/`:
  01 limitaciones (P1–P7 + paradoja de redundancia) · 02 matriz de tecnologías (con clasificación [E/A/I/X]) · 03 diez arquitecturas radicales evaluadas · 04 arquitectura candidata (7 capas, MVP acotado) · 05 representación semántica S/T/B/D + minting de hashes por herramientas · 06 modelo matemático de eficiencia (coste de ciclo de vida con fiabilidad; ATU; hipótesis H1–H6) · 07 interoperabilidad (capa de carga útil sobre MCP/A2A; cuña de adopción) · 08 compilación/ejecución (HIR multinivel + validación de traducción; runtime WASM) · 09 plan de experimentación E0–E7 (sin resultados) · 10 roadmap M0–M8 · 11 gates de continuidad G1–G4 con criterios de cancelación · 12 autocrítica A1–A10 (cambios integrados).
- Sistema de continuidad: 16 documentos en `docs/` (incluye ADRs 001–007, limitaciones conocidas, estado, próximas acciones).

### Decisiones
ADRs 001–007 adoptados (ver `docs/AION_DECISIONS.md`).

### Pruebas ejecutadas
Ninguna (FASE 1 documental; la aceptación de M0 es la existencia/coherencia de los entregables).

### Pendiente
FASE 2 (gramática EBNF, esquema CBOR, D/P v0.1) — ver `docs/AION_NEXT_ACTIONS.md`.
