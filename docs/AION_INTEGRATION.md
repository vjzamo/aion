# AION — Patrones de integración (ES)

> Changelog XXXIV (FASE 9 slice 1). Este documento contiene **solo claims medidos** — cada cifra cita su medición (`docs/AION_CHANGELOG.md` o los scripts de `experiments/interop/` que la producen). Traducción fiel EN: [AION_INTEGRATION.en.md](AION_INTEGRATION.en.md).

## 0. Qué es AION INTEROP (y qué no es)

La capa de identidad y verificación confiable para artefactos generados por IA (ADR-017): cada artefacto recibe un hash criptográfico verificado cross-impl (Python = Rust = pip = MCP), un veredicto determinista a coste cero de API (p50 = 0.324 ms medido) o un rechazo estructurado exacto con guía de reparación. Nunca repara. Nunca inventa.

Lectura honesta (ADR-015): sustrato semántico verificado con modelo de coste **medido** — ventaja en modificación quirúrgica (1.33–1.41×) y escala (2.65× con 50 defs); generación one-shot en **desventaja** (0.62–0.67×, tesis cerrada); ops válidas de modelos reales sin reparación: 32.8% (Z5 FAIL, umbral pre-registrado); GATE D NO CUMPLE. Este documento no afirma nada que contradiga esa lectura.

## 1. Instalación (medida)

Requisitos: Python ≥3.12 · **cero dependencias** · MIT. Wheel con sha256 publicado en la [Release v0.4.0](https://github.com/vjzamo/aion/releases/tag/v0.4.0) (instalación desde la URL verificada en venv desechable, XXII/XXXII):

```bash
pip install https://github.com/vjzamo/aion/releases/download/v0.4.0/aion_interop-0.1.0-py3-none-any.whl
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

- Qué significa para agentes: nada se acepta por confianza — la divergencia se detecta y se reporta con código estructurado (`snapshot:tampered` / `snapshot:format` / `snapshot:malformed`).
- **Alcance honesto (XIII)**: integridad = re-parseo + verificación cruzada + re-typecheck — **sin firma criptográfica** (tamper-evident ≠ firmado); captura el estado vivo, no el histórico de defs reemplazadas.

## 5. Patrón: Replay y auditoría

- Snapshots deterministas (XIII) + replay de ops verificado (sombra → replay determinista que no puede fallar) + registros de campaña con shas (E1–E5: 255+ registros reales, 0 dry-run).
- Ventaja medida en modificación (E3, modelo real): diff 66.7% > regen 44.4% > zero 11.1% > delta 0% (fences).

## 6. Clientes MCP reales (medido)

Compatibilidad medida con **dos** clientes de pilas independientes: SDK oficial MCP 2.3.0 (Python) y MCP Inspector 2.18.0 (npm/TS, headless). Herramientas: `verify_artifact` / `canonicalize_artifact`. Quickstarts con comandos exactos: [ES](AION_F7_MCP.md) · [EN](AION_F7_MCP.en.md).

## 7. Lo que NO se afirma (honesto — ADR-015/ADR-017)

| NO (prohibido) | Medición que lo sostiene |
|---|---|
| "Reduce tokens garantizado" | one-shot 0.62–0.67× (desventaja); tesis CERRADA (ADR-015) |
| "Ventaja end-to-end demostrada" | GATE D NO CUMPLE (39 llamadas auténticas) |
| "Los modelos generan ops válidas" | Z5 FAIL 32.8%; semántica E5-real G 7/24 (29.2%) medido |
| "Decodificación restringida arregla Z5" | brecha de formato 9/9 ya cumplida en el corpus; cuello = semántico (§3) |
| "Memoria firmada/inalterable criptográficamente" | sin firma — tamper-evident por re-verificación (XIII) |
| "Listo para producción" | TRL≈4–5; adopción real = gate F8 (falsable) |

## 8. Reproducción exacta (comandos verificados)

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 experiments/interop/validate_schema.py         # equivalencia schema≡contrato — exit 0 (requiere jsonschema; solo experiments/)
python3 experiments/interop/trust_oracle_demo.py       # trust oracle 6/6 — exit 0
python3 experiments/interop/memory_provenance_demo.py  # memoria con provenance 7/7 — exit 0
python3 experiments/interop/f8_demo.py                 # demo de identidad 4/4 — exit 0
python3 -m pytest aionzero/ -q                         # 122 passed, 1 skipped
cd prototype && python3 -m pytest tests/ -q && cd ..   # congelada: 144 passed, 2 skipped
```