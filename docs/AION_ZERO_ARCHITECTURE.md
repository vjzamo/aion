# AION ZERO — Arquitectura de consumo de tokens casi-cero (v0.5)

> Mandato del promotor (2026-12-09): "El lenguaje de programación debe reducir casi a 0 el consumo de tokens al usar APIs de inteligencia artificial. Debe ser universalmente compatible."
> Contrato: ADR-014. Núcleo v0.4 **congelado e intacto** (`aion-v0.4.0-exp` → `a5cd854`); ZERO es una **capa superior** (`aionzero/`) que reutiliza el núcleo verificado sin modificarlo. ~~La campaña E1–E5 sigue reanudable cuando exista credencial.~~ **ACTUALIZACIÓN 2026-12-09**: campaña ejecutada y cerrada; el "casi-cero" quedó **literalmente refutado por medición** (piso O(esquemas+delta); Z3, Z5 FAIL 32.8%, GATE D NO CUMPLE) — ver **ADR-015**. La arquitectura descrita aquí permanece vigente como capa operativa determinista verificada (Z1/Z2/Z4, relevo `zero_relay_verified`), pero no como vía de ahorro de tokens demostrado.

## 1. El problema que resuelve

En el desarrollo asistido por IA convencional, el tráfico de tokens es O(fuente):
cada prompt re-envía código, cada completion genera código, cada modificación
repite el ciclo. Medido en v0.4 (E0): el texto estático de AION cuesta
1,33–1,37× el de Python — optimizar el léxico no basta; el coste es **estructural**.

**ZERO invierte la estructura**: el modelo nunca recibe ni produce código fuente.
Recibe **esquemas + referencias hash** y produce **operaciones JSON**. La
expansión hash→código es local y determinista: **coste de API cero**.

| | Convencional | ZERO |
|---|---|---|
| Prompt | código fuente completo (O(fuente)) | esquemas + `#hash` (O(firmas)) |
| Completion | código nuevo/modificado (O(fuente)) | ops JSON (O(deltas)) |
| Expansión a código | el modelo la escribe | **runtime local, 0 API** |
| Verificación | el humano revisa texto | hash from→to + typecheck + contrato |

## 2. Componentes (todos nuevos, en `aionzero/`, sin tocar el núcleo)

1. **`store.py` — HashStore**: catálogo de definiciones por hash de contenido
   (`def_hash` del núcleo). Resuelve `#hex` → def, typecheckea (typesys del
   núcleo), ejecuta (interp del núcleo). Cada inserción verifica que el hash
   declarado coincide con el minado localmente (ADR-004: el modelo nunca computa).
2. **`ops.py` — formato de operaciones JSON** (la superficie que ve el modelo):
   - `{"op":"add","name":...,"src":...}` — nueva def (el modelo escribe SOLO defs nuevas/changes, nunca módulos completos).
   - `{"op":"replace","hash":"#...","src":...}` — reemplazo verificado: el hash del original debe coincidir con el del store (protección contra edits a ciegas).
   - `{"op":"remove","hash":"#..."}`.
   - `{"op":"call","hash":"#...","args":[...]}` — hash-echo: componer defs existentes.
   - `{"op":"query","hash":"#..."}` — el tooling devuelve el esquema (no el cuerpo) bajo demanda.
   Aplicación: validar → aplicar vía `delta.apply_deltas`/`parse` del núcleo →
   typecheck → contrato (tests) → resultado con hashes from/to.
3. **`expand.py` — expansión determinista**: dado un spec (lista de hashes +
   entry), el runtime construye el módulo ejecutable localmente. Cero API.
   Es la pieza que hace que el Gate A (amortización) tienda a 100% local.
4. **`interop.py` — compatibilidad universal**: CBOR↔JSON (serial del núcleo),
   bridge Python (envolver funciones existentes como defs AION con esquema),
   y contrato de ops JSON puro (cualquier LLM lo emite sin adapter específico).
5. **`shim.py` — endpoint OpenAI-compatible** (HECHO, 12/12 tests): expone el
   resolvedor ZERO en `GET /v1/models` + `POST /v1/chat/completions` para que
   cualquier app/SDK (OpenAI, DeepSeek, vLLM, Ollama, LM Studio, LangChain,
   curl…) maneje un store AION sin adaptación. El shim es determinista y **no
   es un LLM**: consume mensajes estructurales (`{"ops":[...]}`,
   `{"call":{name|hash,args}}`, `{"query":{...}}`, `{"list":true}`) y responde
   con forma `chat.completion` y `usage=0` (coste API cero, honesto); contenido
   no estructural se rechaza explícitamente (`non_structural` — no finge
   generación). Errores de ops estructurados `{code,message,repair}` en el
   content (para el loop de reparación del app); HTTP 400 solo de transporte.
   CLI: `python3 -m aionzero.shim --port 8765 [--base modulo.aion]`.
   Tests: `aionzero/test_shim.py` (servidor local efímero, sin red externa).
   **Changelog XIV (2026-12-09)**: arranque desde snapshot (`--snapshot`,
   excluyente con `--base`) + persistencia tras cada lote ops exitoso
   (`--persist`, best-effort: fallo de IO → `persist_error` sin rollback) +
   telemetría de sesión (`{"telemetry":true}` → 10 contadores exactos,
   usage=0). Tests: `aionzero/test_shim_snapshot.py` (T1–T4).
6. **`snapshot.py` — snapshots del store cumulativo** (HECHO, 11 tests,
   changelog XIII, 2026-12-09): formato determinista `aionzero-snapshot/v1`
   (JSON: módulos explícitos + units + unit_defs). Restaurar = re-verificar
   TODO (re-validación de módulos vía `add_module`, verificación cruzada
   unit_defs↔units anti-manipulación, re-typecheck del cumulativo): errores
   estructurados `snapshot:*`, nunca un store inválido. Alcance declarado:
   estado VIVO (no histórico de defs reemplazadas); sin firma criptográfica.
   Tests: `aionzero/test_snapshot.py` (criterios S1–S7).
7. **`aionzero-rs/` — puerto Rust de la capa ZERO, slice 1** (HECHO, 13
   tests Rust, changelog XV, 2026-12-09): contrato de ops v1.1
   (validación JSON con mensajes byte-idénticos al Python congelado) +
   construcción determinista del cumulativo + parser JSON estricto, con
   CERO dependencias externas y verificación diferencial contra goldens
   generados desde la implementación Python congelada
   (`tools/gen_goldens.py`). Restricción arquitectónica documentada: el
   puerto COMPLETO (hashing/parse/ejecución) requiere exponer
   `prototype-rs` como librería (crate binario congelado) = decisión del
   promotor (slice futuro). Tests: `cargo test` en `aionzero-rs/`.

## 3. Protocolo de uso con un modelo real (flujo completo)

```
1. store: subir módulo base → hashes (tooling mina, no el modelo)
2. prompt al modelo: esquemas + hashes + instrucción de ops (JSON)
3. modelo emite: ops JSON (add/replace/call/query)
4. tooling: valida ops → aplica → typecheck → contrato → hashes to
5. si contrato falla: structured error (code+ruta+esperado) → 1 iteración
6. expansión local: spec por hashes → programa ejecutable (0 API)
```

El coste de API por tarea queda acotado por O(esquemas + ops), no por O(código).
En cambios quirúrgicos medidos (E3-offline): deltas 0,49× vs regeneración —
ZERO elimina además el re-envío del cuerpo completo.

## 4. Medición obligatoria (integridad científica)

`experiments/zero/measure.py` compara, sobre el corpus de tareas de E0 y los
**5 tokenizadores reales** ya validados:
- **Workflow A (convencional)**: prompt con fuente completo + completion con fuente modificado.
- **Workflow B (ZERO)**: prompt con esquemas+hashes + completion con ops JSON.
- Reporte: factor de reducción por tarea y por tokenizer. **La afirmación
  "casi a 0" solo se hará si la medición lo sustenta**; si el factor es 10×,
  se dirá 10×. Sin datos no hay afirmación.

## 5. Gates de ZERO — ESTADO (actualizado tras la medición Z3, 2026-12-09)

- **GATE Z1 — PASS (12/12)**: ops JSON validadas end-to-end (add/replace/remove/call/query) con typecheck cumulativo + graduación por ejecución, sobre las 6 tareas de E1 y los 6 cambios de E3 (`experiments/zero/gate_z1.py`, resultados en `experiments/zero/results/gate_z1.json`). Requirió corregir 3 defectos reales: validación por estado intermedio → estado final del lote; `@cap` hoisting; 2 defectos de datos de tarea (nesting `upto` en C3/C4; imports `Ok/Err` faltantes en C5 — corregidos y documentados, resultados offline previos preservados como `e3_offline_predatos_v1.json`).
- **GATE Z2 — PASS**: expansión determinista verificada en tests (mismo spec → mismo hash en 2 corridas y con orden invertido; `test_expand_determinism`). Sin llamadas de red por construcción (todo local sobre el núcleo congelado).
- **GATE Z3 — MEDIDO (resultado adverso parcial, honesto)**: ver §5.1. Protocolo v1 (contrato expandido + refs hash de 64 chars) **DESFAVORADO** (0.53–0.87×). Protocolo v2 (contrato compacto + refs por nombre con verificación de integridad hash↔nombre): resultados por escenario en §5.1.
- **GATE Z4 — PASS**: interop CBOR↔JSON round-trip con mismo module_hash + ops JSON sin pérdida (tests `test_interop_*`). El bridge Python runtime queda fuera de alcance (requiere mecanismo host-defs del núcleo congelado — documentado en KNOWN_LIMITATIONS).
- **GATE Z5 — PENDIENTE DE CREDENCIAL**: un modelo real emite ops válidas ≥80% sin reparación (umbral predefinido aquí, antes de la corrida).

### 5.1 Resultados Z3 (5 tokenizadores reales; rangos = min–max entre tokenizadores)

| Escenario | v1 (hashes) | **v2 (nombres)** | Clasificación |
|---|---|---|---|
| M1 generación one-shot | 0.52–0.61× | **0.62–0.67×** | **Desventaja demostrada** |
| M2 modificación (turno único, módulo pequeño) | 0.66–0.78× | **1.33–1.41×** | **Ventaja demostrada** |
| M2b ciclo de vida (3 turnos acumulados) | 0.53–0.62× | **1.08–1.16×** | Ventaja probable |
| M3 composición (hash-echo, lcm desde gcd) | 0.84–0.88× | **1.08–1.15×** | Ventaja probable |
| M4 escala 10 defs | 0.52–0.64× | **1.55–1.59×** | **Ventaja demostrada** |
| M4 escala 50 defs | 0.61–0.74× | **2.60–2.65×** | **Ventaja demostrada, crece con escala** |

Lectura científica (evidencia en `experiments/zero/results/measure_z3.json` + CSV):
1. **"Casi a 0" está REFUTADO en sentido literal**: el piso de ZERO es O(esquemas + delta), no cero. La reducción medida es 1.3–2.7× según escenario y escala.
2. **La generación one-shot es una desventaja demostrada** (0.62–0.67×): el overhead del contrato no se amortiza cuando el modelo ha de escribir código de todas formas. ZERO no debe usarse para greenfield.
3. **La ventaja crece con el tamaño del módulo** (M4: 1.58×→2.65× entre 10 y 50 defs): el brazo convencional re-envía O(fuente) por turno; ZERO re-envía O(esquemas por nombre) + O(delta). Extrapolación a codebases reales: NO afirmada (fuera del rango medido).
4. **Estable entre los 5 tokenizadores/fabricantes** (rangos estrechos por escenario) — consistente con E0.
5. La propia iteración v1→v2 está medida: refs por nombre + contrato compacto mejoran +0.5–1.9× sobre v1.

Limitaciones de la medición: artifacts deterministas derivados de la verdad terreno (con modelo real el contenido lo emite el modelo y los bucles de reparación añaden tokens — medible solo con credencial, GATE Z5); coste del contrato por turno es el peor caso (en sesiones reales con caché de prefijos del proveedor el overhead se amortiza — no medido aquí); M4 usa módulos sintéticos uniformes.

**Limitación de protocolo descubierta por la batería adversarial (y verificada con test)**: `def_hash` del núcleo EXCLUYE el nombre (direccionado por contenido) — dos defs con mismo tipo+cuerpo y nombres distintos colisionarían en hash, haciendo ambiguo el direccionado por hash (replace/query/call) y mostrando el nombre equivocado en `available()`. El protocolo ZERO las rechaza con error estructurado `content_collision` + reparación (reutilizar la def existente o cambiar el cuerpo); el lenguaje congelado las permite dentro de un módulo, pero el indexado por hash de ZERO exige unicidad. Corazón del store y de `_apply_all` verificados (sombra→replay atómico); base modules con duplicados internos se rechazan en el onboarding.

**Límites de alcance del onboarding (verificados con `aionzero/test_onboarding.py`)**: (1) los `typ` del módulo viajan en cada unidad (fix del defecto REAL `unknown_type: Shape` con el ejemplo congelado `ex_adts.aion`); (2) `load_as_units` es por módulo autocontenido — los 4 ficheros `s3/shop` con `@use ex/shop/base` dependen de otro módulo y requieren onboarding multi-módulo (fuera de alcance actual, pinneado en el test); (3) los valores ADT NO son representables en ops `call` (args = JSON crudo; el codificado `$c` solo lo decodifica el harness de conformidad congelado) — extender zero-ops a valores ADT sería un cambio de contrato (v1.1) que exige decisión propia; el comportamiento ADT lo cubre la suite congelada 144+2. **Estado (2026-12-09, changelog XII)**: resuelto por zero-ops v1.1 (decisión documentada y pre-registrada): args `{"$c":[nombre,[args]]}` en `call` con semántica idéntica al j2v del harness congelado + salida estructurada de `VAdt` (antes degeneraba a `$repr`); criterios C1–C6 con ground truth congelado (`ex_adts`: 9.0/19.0) en `aionzero/test_zero_v11.py`; suite aionzero 76 passed.

## 6. Compatibilidad universal (definición operativa)

1. **Modelos**: cualquier proveedor que emita JSON (OpenAI, Anthropic, Google, DeepSeek, Z.ai, vLLM, Ollama, locales) — el harness E1–E5 ya cubre 6; el shim cubre el resto por compatibilidad OpenAI.
2. **Ecosistema**: CBOR canónico (ya verificado) + JSON; bridge Python para código existente (envolver como defs); WASM (ADR-003) como destino de expansión portable.
3. **Herramientas**: ops JSON = contrato neutro versionado (`zero-ops/v1.1`, superset estricto aditivo de v1), validado con JSON Schema.

## 7. Lo que NO cambia

- Núcleo v0.4 congelado: ni una línea (`prototype/`, `prototype-rs/`).
- Tag `aion-v0.4.0-exp` y campaña E1–E5: intactos, reanudables con credencial.
- Honestidad: ninguna afirmación de reducción sin medición; los resultados
  desfavorables se conservan.
