# AION — Patrones de integración (ES)

> Changelog XXXIV (FASE 9 slice 1). Este documento contiene **solo claims medidos** — cada cifra cita su medición (`docs/AION_CHANGELOG.md` o los scripts de `experiments/interop/` que la producen). Traducción fiel EN: [AION_INTEGRATION.en.md](AION_INTEGRATION.en.md).

## 0. Qué es AION INTEROP (y qué no es)

La capa de identidad y verificación confiable para artefactos generados por IA (ADR-017): cada artefacto recibe un hash criptográfico verificado cross-impl (Python = Rust = pip = MCP), un veredicto determinista a coste cero de API (p50 = 0.324 ms medido) o un rechazo estructurado exacto con guía de reparación. Nunca repara. Nunca inventa.

Lectura honesta (ADR-015): sustrato semántico verificado con modelo de coste **medido** — ventaja en modificación quirúrgica (1.33–1.41×) y escala (2.65× con 50 defs); generación one-shot en **desventaja** (0.62–0.67×, tesis cerrada); ops válidas de modelos reales sin reparación: 32.8% (Z5 FAIL, umbral pre-registrado); GATE D NO CUMPLE. Este documento no afirma nada que contradiga esa lectura.

## 1. Instalación (medida)

Requisitos: Python ≥3.12 · **cero dependencias** · MIT. Wheel con sha256 publicado en la [Release v0.4.1](https://github.com/vjzamo/aion/releases/tag/v0.4.1) (instalación desde esa URL verificada en un venv desechable el 2026-12-11, changelog XLIV; la wheel de v0.4.0 es anterior a los arreglos de seguridad):

```bash
pip install https://github.com/vjzamo/aion/releases/download/v0.4.1/aion_interop-0.1.1-py3-none-any.whl
aion-interop-mcp        # servidor MCP stdio — o desde el repo: python3 -m aionzero.mcp_server
```

## 2. Patrón: Trust oracle (verify→gate)

**Demo reproducible (exit 0, 0 API)**: `python3 experiments/interop/trust_oracle_demo.py` — capa de decisión honesta en **tres vías** sobre artefactos reales:

| Vía | Significado | Caso medido (6/6 PASS) |
|---|---|---|
| `ACCEPT` | estructural verificado + hash | ex_arith → hash `2d566bee…` (identidad cross-impl) · Python → hash |
| `REJECT` | error estructurado: código + guía | hábito Z5 `->` → `aion-syntax` + guía · ops-json inválida → `syntax` + guía |
| `NON_STRUCTURAL` | texto libre: hash honesto, sin semántica fingida | prosa → clasificación honesta |

- Biblioteca: `aionzero.intake.verify(text)` → `{class, ok, hash, error{code,message,repair}}` — nunca crashea por contenido del artefacto, nunca repara (F6/ADR-016).
- Mismo veredicto por transporte MCP (identidad biblioteca↔subprocess verificada, XX; SLA p50 = 0.324 ms / p95 = 3.026 ms sobre 39 llamadas reales, XXV).
- **Frontera honesta del executor**: el oráculo emite veredictos; **no ejecuta** artefactos. La ejecución (`HashStore.run` / ops `call`) es un paso separado y explícito. Verificar ≠ ejecutar.

## 3. Patrón: Decodificación restringida para ops (JSON Schema) — con su límite medido

**Artefacto**: `experiments/interop/zero_ops_v1_1.schema.json` (draft 2020-12) — el contrato zero-ops/v1.1 hecho esquema portable, **fiel** al contrato congelado (`aionzero/ops.py`), cero reglas inventadas, quirks estructurales medidos documentados (refs null, `src` sin tipo, hash+name co-presentes: la capa semántica los rechaza con error estructurado — medido).

**Equivalencia medida (AE1)**: `python3 experiments/interop/validate_schema.py` (exit 0) — **72 casos, 0 discrepancias** entre el veredicto del schema y `ops.validate_op`: 43 fixtures (13 good / 24 bad / 6 quirk) + 24 candidatos del corpus real de campaña + 5 casos de envelope. El schema es la capa estructural del contrato; la validez **semántica** (sintaxis de `src`, resolución de refs, typecheck) pertenece a `apply_ops` (validación en sombra + replay determinista).

**El límite medido (honesto, no negociable)**: sobre el corpus real (`experiments/e15/results/e5_real_raw.jsonl`, brazo G-aion-zero de E5-real):

- Los 24 candidatos reales son **estructuralmente válidos 24/24** — y el brazo G produjo JSON de ops extraíble en **9/9** registros con texto: en ese corpus la brecha de formato era **cero**.
- La validez **semántica** medida (mecanismo exacto de Z5: `apply_ops` en sombra) es **7/24 (29.2%)** — consistente con el 32.8% de Z5 (rebanada distinta, mismo cuello): los rechazos son `syntax` ×14, `check:type_mismatch`, `check:unbound_var`, `check:fn_requires_call`.
- **Conclusión medida**: la decodificación restringida por sí sola **no arregla Z5** — el cuello de botella real es semántico (hábitos de `src`), no de formato. Lo que el schema aporta, medido: (1) contrato portable legible por máquinas por primera vez (antes solo era código Python + prosa), (2) prevención de deriva — la equivalencia 0-discrepancias demuestra que el schema **es** el contrato estructural, (3) defensa en profundidad (estructura restrinjible por cualquier proveedor; semántica verificada por el núcleo congelado).
- El gate semántico real es la **verificación + reparación estructurada** (errores de `intake`/`apply_ops` devueltos al modelo — el shim lo hace) y el gate tipo Z6 con decodificación restringida **pre-registrado y no tunable** (Z6-P ejecutado localmente 2026-12-10 — changelog XXXV: veredicto INOPERABLE-schema, limitación medida del proveedor llama-cpp-python 0.3.38; sigue abierto con un proveedor que aplique el schema — credencial en la nube pendiente).

**Proveedores (patrón documentado, artefacto no commiteado)**: OpenAI structured outputs (JSON schema) · vLLM `guided_json` · llama.cpp GBNF (conversión pendiente — no commiteada). Adaptación: draft 2020-12 → subconjuntos de cada proveedor (p. ej. `prefixItems` → `items` tupla).

## 4. Patrón: Memoria con provenance (tamper-evident)

**Demo reproducible (exit 0, 0 API)**: `python3 experiments/interop/memory_provenance_demo.py` — memoria de agente que se puede persistir, restaurar y auditar (7/7 PASS medido):

1. Store verificado: ops `add` de ground truth (`area(Circle(3.0)) = 9.0`, fixture de `test_zero_v11.py`) → 3 defs con hash.
2. Snapshot determinista: 585 bytes, **byte-idéntico ×2**.
3. Restauración intacta: re-verificación completa → call verificado de nuevo = 9.0 → snapshot del restaurado ≡ original (byte-idéntico).
4. **2/2 tampering detectados** como `snapshot:tampered`: manipulación de hash (flip en `unit_defs`) y de contenido (edición parseable → hash re-computado ≠ almacenado).

- **Validación sin restauración**: `validate_snapshot(data)` → `{valid, format, units_count, modules_count, error, message}` — verifica integridad (formato + verificación cruzada de unit_defs) SIN reconstruir el store. Útil para agentes que quieren chequear snapshots antes de cargarlos. No lanza excepciones; retorna el resultado de validación.
- Qué significa para agentes: nada se acepta por confianza — la divergencia se detecta y se reporta con código estructurado (`snapshot:tampered` / `snapshot:format` / `snapshot:malformed`).
- **Alcance honesto (XIII)**: integridad = re-parseo + verificación cruzada + re-typecheck — **sin firma criptográfica** (tamper-evident ≠ firmado); captura el estado vivo, no el histórico de defs reemplazadas.

## 5. Patrón: Replay y auditoría

- Snapshots deterministas (XIII) + replay de ops verificado (sombra → replay determinista que no puede fallar) + registros de campaña con shas (E1–E5: 255+ registros reales, 0 dry-run).
- Ventaja medida en modificación (E3, modelo real): diff 66.7% > regen 44.4% > zero 11.1% > delta 0% (fences).

## 6. Patrón: Atestación (in-toto Statement v1, sin firmar)

**Biblioteca** (changelog XXXIX, R2 — opción (a) del promotor: sin firmar + divulgación): `aionzero.attest.attest(text, name=None)` emite cualquier artefacto verificable como **in-toto Statement v1** — el formato portable de provenance del lenguaje industrial — con el veredicto de AION dentro del `predicate`:

```python
from aionzero.attest import attest
st = attest(open("artifact.py").read(), name="artifact.py")
# st["_type"]                 == "https://in-toto.io/Statement/v1"
# st["subject"][0]["digest"]  == {"sha256": <sha256 PLANO del input exacto>}
# st["predicateType"]         == "https://github.com/vjzamo/aion/attestation/aion-verdict/v1"
# st["predicate"]             == {"signed": False, "intake_version": …, "verdict": <intake.verify tal cual>}
```

- **Fidelidad a la spec** (re-verificada contra fuente primaria 2026-12-10 — `in-toto/attestation` `spec/v1`: statement.md · digest_set.md · field_types.md): `subject.digest` = sha256 **plano** del input exacto (reproducible con `sha256sum`; la spec RECOMIENDA sha256 para compatibilidad). La identidad canónica AION (separación de dominio sobre el payload canónico — NO el sha256 del crudo) vive en `predicate.verdict.hash`, nunca etiquetada `sha256` en el DigestSet (engañaría a consumidores). Para EX_ARITH: el hash del veredicto = identidad publicada `2d566bee…` (la atestación se ancla a la identidad cross-impl; sin hash paralelo).
- **Rechazos honestos (I1)**: rechazos de guarda (`empty`/`input-too-large`/`non-utf8-text`) → espejo estructurado de intake, SIN statement (no se fabrica digest); rechazos de contenido (`aion-syntax`…) → statement con `verdict.ok=false` + código exacto. Nunca lanza excepciones por contenido.
- **Determinismo**: `attest` ×2 → JSON byte-idéntico (sin timestamp de reloj — el timestamp es responsabilidad de una futura capa de sobre firmado/llamante).
- **Alcance honesto (divulgado, no corregido)**: **sin firma** — Statement pelado sin sobre in-toto; tamper-evident solo por re-verificación (postura XIII: tamper-evident ≠ firmado); **la tooling in-toto que exija sobre firmado lo rechazará** (política de firma = opción (a) del promotor). **SLSA Provenance fuera de alcance semántico**: AION no observa builds — no hay `buildDefinition`/`runDetails` honestos que llenar. **Sin herramienta MCP** (`attest_artifact` = futura v0.5 con selector; contrato MCP congelado). Cero deps runtime (stdlib: hashlib).

## 7. Clientes MCP reales (medido)

Compatibilidad medida con **dos** clientes de pilas independientes: SDK oficial MCP 2.3.0 (Python) y MCP Inspector 2.18.0 (npm/TS, headless). Herramientas: `verify_artifact` / `canonicalize_artifact`. Quickstarts con comandos exactos: [ES](AION_F7_MCP.md) · [EN](AION_F7_MCP.en.md).

## 8. Lo que NO se afirma (honesto — ADR-015/ADR-017)

| NO (prohibido) | Medición que lo sostiene |
|---|---|
| "Reduce tokens garantizado" | one-shot 0.62–0.67× (desventaja); tesis CERRADA (ADR-015) |
| "Ventaja end-to-end demostrada" | GATE D NO CUMPLE (39 llamadas auténticas) |
| "Los modelos generan ops válidas" | Z5 FAIL 32.8%; semántica E5-real G 7/24 (29.2%) medido |
| "Decodificación restringida arregla Z5" | brecha de formato 9/9 ya cumplida en el corpus; cuello = semántico (§3) |
| "Memoria firmada/inalterable criptográficamente" | sin firma — tamper-evident por re-verificación (XIII) |
| "Listo para producción" | TRL≈4–5; adopción real = gate F8 (falsable) |
| "Atestación firmada/verificable criptográficamente" | sin firma — formato portable + tamper-evident por re-verificación (XIII/XXXIX) |

## 9. Reproducción exacta (comandos verificados)

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 experiments/interop/validate_schema.py         # equivalencia schema≡contrato — exit 0 (requiere jsonschema; solo experiments/)
python3 experiments/interop/trust_oracle_demo.py       # trust oracle 6/6 — exit 0
python3 experiments/interop/memory_provenance_demo.py  # memoria con provenance 7/7 — exit 0
python3 experiments/interop/identity_demo.py                 # demo de identidad 4/4 — exit 0
python3 -m pytest aionzero/ -q                         # conteos esperados: docs/METRICS.md (generados)
cd prototype && python3 -m pytest tests/ -q && cd ..   # congelada: 144 passed, 2 skipped
```