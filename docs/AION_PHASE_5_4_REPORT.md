# AION — PHASE 5.4 REPORT: AUDITORÍA DE DISPONIBILIDAD Y RUNBOOK DE ACTIVACIÓN

> Fecha: 2026-11-06 · actualizado 2026-12-09. **ESTADO: CAMPAÑA REAL COMPLETADA (E1–E4, qwen3.8-27b vía nodeclub, 216 registros auténticos; E5-real pendiente de autorización). Cero resultados simulados.**
> Congelación verificada: `aion-v0.4.0-exp` → `a5cd854…` (git diff del lenguaje: vacío). Suite: **144 passed + 2 skipped**. Rust: 32/32. Diferenciales: 2.032/2.032 y 31/31 (de sesiones previas, intactas).
> **RUNBOOK SINCRONIZADO 2026-12-09** con AION ZERO (ADR-014): E1 gana la representación `zero`, E3 el 4.º brazo `zero`, E5 el modo `G-aion-zero`, el veredicto del GATE Z5 (`gate_z5.py`) y la superficie de compatibilidad universal (`aionzero/shim.py`). Núcleo congelado intacto (diff 0); campaña E1–E5 reanudable sin cambios de preflight.

## 1. Auditoría del estado inicial (§1)
- Tag congelado intacto, cero diffs en `prototype/aioncore` y `prototype-rs/src`.
- Último commit del harness: `2e7b2cd` (coincide con lo comunicado).
- `campaign_state.json` sin iniciar; JSONL de modelos inexistentes (no hubo corridas).

## 2. Credenciales (§2) — verificadas SIN revelar valores
- Variables `AION_E1_*` presentes en el entorno: **NINGUNA**.
- Nombres EXACTOS que admite cada adaptador (`providers.py`):

| Proveedor | Variable de entorno | Modelo por defecto | Endpoint |
|---|---|---|---|
| openai | `AION_E1_OPENAI_API_KEY` | gpt-4o-mini | api.openai.com/v1/chat/completions |
| anthropic | `AION_E1_ANTHROPIC_API_KEY` | claude-3-5-haiku-latest | api.anthropic.com/v1/messages |
| google | `AION_E1_GOOGLE_API_KEY` | gemini-1.5-flash | generativelanguage.googleapis.com/v1beta |
| deepseek | `AION_E1_DEEPSEEK_API_KEY` | deepseek-chat | api.deepseek.com/chat/completions |
| zai | `AION_E1_ZAI_API_KEY` | glm-4-flash | open.bigmodel.cn/api/paas/v4/chat/completions |
| vllm | `AION_E1_VLLM_BASE_URL` (+ `AION_E1_VLLM_API_KEY` opcional para auth remota; + `AION_E1_VLLM_MODEL` para el modelo por defecto) | local | `<BASE_URL>/v1/chat/completions` |

- Contabilidad: **provider-first** (usage del proveedor cuando existe; si no, se marca `missing` — nunca se inventa). Coste: `pricing.json` versionado (tabla 2026-11-06).

## 3. RUNBOOK DE ACTIVACIÓN (§7 — comandos exactos, copiar/pegar)

### Activar un proveedor (elige UNO; se recomienda deepseek por coste)
```bash
# DeepSeek (coste mínimo para campaña completa)
export AION_E1_DEEPSEEK_API_KEY="sk-..."        # clave del proveedor, SOLO en el entorno

# OpenAI / Anthropic / Google / Z.ai (equivalentes)
export AION_E1_OPENAI_API_KEY="sk-..."
export AION_E1_ANTHROPIC_API_KEY="sk-ant-..."
export AION_E1_GOOGLE_API_KEY="AIza..."
export AION_E1_ZAI_API_KEY="..."

# Modelo local sin coste por token (requiere servidor vLLM en marcha)
export AION_E1_VLLM_BASE_URL="http://localhost:8000"
```

### Ruta local verificada (sesión 17 cont. — piloto E1 REAL ejecutado)
Stack operativo probado end-to-end con Qwen2.5-Coder-1.5B (CPU, ~35 tok/s):
```bash
# 1) venv py3.12 fuera del repo + wheel prebuiltd (py3.14 del sistema no tiene wheel)
uv venv ~/.cache/aion-models/venv312 --python 3.12
uv pip install --python ~/.cache/aion-models/venv312/bin/python "llama-cpp-python[server]"
# 2) GGUF público a directorio dedicado (ej. Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF, Q4_K_M ~1.1GB)
# 3) servidor OpenAI-compatible (plantilla ChatML del GGUF; chat_format=None)
~/.cache/aion-models/venv312/bin/python -m llama_cpp.server \
  --model ~/.cache/aion-models/qwen2.5-coder-1.5b-instruct-q4_k_m/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf \
  --host 127.0.0.1 --port 8088 --n_ctx 4096 --n_threads 8
# 4) apuntar el harness (provider vllm nativo — cero cambios de harness)
export AION_E1_VLLM_BASE_URL="http://127.0.0.1:8088"
```
Lectura honesta del piloto (datos en `experiments/e15/results/e1_local_pilot_raw.jsonl`, aislado de campaña): python 6/6, aion-t 0/6, zero 0/6 `ops_valid` — el modelo 1.5B no conoce la sintaxis AION (hallucina OCaml en aion-t; ecuaciones en vez de defs AION en los `src` de ops). El pipeline funciona end-to-end; los gates A–E/Z5 requieren un modelo capaz (credencial API o modelo local mayor).

### Ruta remota OpenAI-compatible verificada (nodeclub.ai, 2026-12-09)
El provider `vllm` acepta cualquier endpoint OpenAI-compatible **con auth opcional**: `AION_E1_VLLM_API_KEY` (header `Authorization: Bearer`, ausente ⇒ comportamiento local original intacto) y `AION_E1_VLLM_MODEL` (modelo por defecto en runtime — necesario porque `auto_resume`/E2-E4 pasan el nombre del proveedor sin sufijo `:modelo`). Verificado: `/v1/models` 200 + completion real (`qwen3.8-27b`, usage del proveedor, ~3s/llamada). Cambio aditivo en `providers.py` + test de mocks `vllm-remote-compat` (4/4). Coste: nodeclub es flat-rate (no tabulado en `pricing.json` ⇒ `cost_usd: None` honesto).

### Verificar que el proveedor quedó activo
```bash
python3 experiments/e15/providers.py     # "available": true en el proveedor elegido
```

### Lanzar la campaña (una sola orden)
```bash
python3 experiments/e15/auto_resume.py --run
```
Esto ejecuta automáticamente: **preflight de integridad** (tag intacto + lenguaje sin cambios + 144 tests + mocks del adaptador; si algo falla, NO lanza nada) → **E1** (6 tareas × python/aion-t/**zero** × 5 reps, orden aleatorizado) → **E3** (6 cambios × regen/diff/delta/**zero**) → **E4-model** (3 defectos × 2 brazos de diagnóstico) → **E2-model** (6 módulos × 2 lenguajes × 7 preguntas objetivas). Reanudación por celda: interrumpir y re-ejecutar es seguro.

### Veredicto del GATE Z5 (inmediatamente tras la campaña)
```bash
python3 experiments/zero/gate_z5.py            # veredicto real → results/gate_z5.json
python3 experiments/zero/gate_z5.py --selftest # instrumento con datos sintéticos (no escribe)
```
Umbral **pre-registrado antes de la corrida**: un modelo real emite ops válidas **≥80% sin reparación**. Recopila `ops_valid` de E1 (`rep="zero"`) y E3 (`arm∈{zero,delta}`) con desglose por modelo y fuente; sin datos → **INCONCLUSO** (jamás fabrica veredicto).

### Evaluación del GATE C (métrica primaria E3, pre-registrada en la congelación)
"Métrica primaria E3: tokens del ciclo completo de modificación **sin regresiones** (regen vs diff vs delta)" — consulta documentada y probada offline sobre la forma pineada del rec (`ok=True` = tests nuevos + regresión pasaron):
```bash
python3 - << 'EOF'
import json
from collections import defaultdict
from pathlib import Path
p = Path("experiments/e15/results/e3_model_raw.jsonl")
if not p.exists():
    print("SIN CORRIDAS — GATE C INCONCLUSO")
else:
    agg = defaultdict(lambda: [0, 0])
    for l in p.read_text().splitlines():
        if l.strip():
            r = json.loads(l)
            if r["ok"]:  # celda sin regresiones
                a = agg[(r["model"], r["arm"])]
                a[0] += r["tokens_in"] + r["tokens_out"]
                a[1] += 1
    for (m, arm), (tok, n) in sorted(agg.items()):
        print(f"{m:20s} {arm:6s} tokens_ok={tok:7d} celdas_ok={n}")
EOF
```
Lectura: comparar `tokens_ok` por brazo (celdas excluidas si `ok=False` — regresión). Sin fichero → INCONCLUSO (no se fabrica). E2/E4 quedan inspeccionables en su JSONL crudo (gradadores objetivos; E4 es diagnóstico).

### Evaluación del GATE B (métrica primaria E1, pre-registrada: tokens hasta primera solución correcta)
"Comparar tokens totales (con reintentos) hasta primera solución correcta por modelo y representación". Consulta probada offline con la forma pineada del rec E1 (`as_rec` real; celda = model×task×rep, acumula por `i` hasta el primer `ok`; celdas nunca correctas cuentan en `n` pero no en `ok` — honestidad):
```bash
python3 - << 'EOF'
import json
from collections import defaultdict
from pathlib import Path
p = Path("experiments/e15/results/e1_raw.jsonl")
if not p.exists():
    print("SIN CORRIDAS — GATE B INCONCLUSO")
else:
    cells = defaultdict(list)
    for l in p.read_text().splitlines():
        if l.strip():
            r = json.loads(l)
            cells[(r["model"], r["task"], r["rep"])].append(r)
    agg = defaultdict(lambda: [0, 0, 0])  # (model, rep) → [tokens_hasta_ok, ok, n]
    for (model, task, rep), rs in cells.items():
        tok = 0; ok = False
        for r in sorted(rs, key=lambda x: x["i"]):
            tok += r["tokens_in"] + r["tokens_out"]
            if r["ok"]:
                ok = True
                break
        a = agg[(model, rep)]
        a[2] += 1
        if ok:
            a[0] += tok; a[1] += 1
    for (model, rep), (tok, n_ok, n) in sorted(agg.items()):
        mean = round(tok / n_ok, 1) if n_ok else None
        print(f"{model:20s} {rep:8s} tokens_hasta_correcto_media={mean} celdas_ok={n_ok}/{n}")
EOF
```
Complemento por celda (pass_rate, media+CI95 bootstrap, intentos-al-correcto, latencia, coste) y matriz de ratios Python/AION: `python3 experiments/e15/aggregate.py` (estado sin-datos verificado: declara "SIN CORRIDAS", no fabrica filas).

### Re-verificación offline previa (opcional, sin credencial)
```bash
python3 experiments/zero/gate_z1.py        # protocolo ops end-to-end (12/12 PASS)
python3 experiments/e15/verify_arms.py     # 4 brazos × 6 cambios + 4 controles negativos
python3 experiments/e15/run_e1.py --validate   # selfcheck E1 (6/6, zero_ops_valid)
python3 experiments/e15/run_e3.py --offline    # graduación E3 offline
python3 experiments/e15/run_e5.py            # dry-run E5 (zero_relay_verified=True)
```

### Superficie de compatibilidad universal (fuera de la campaña; opcional)
```bash
python3 -m aionzero.shim --port 8765 [--base modulo.aion]
```
Endpoint OpenAI-compatible (`GET /v1/models` + `POST /v1/chat/completions`) que sirve el resolvedor ZERO determinista: cualquier app/SDK (OpenAI, DeepSeek, vLLM, Ollama, LangChain, curl) maneja un store AION sin adaptación. Protocolo estructural (`ops`/`call`/`query`/`list`), `usage=0` honesto (el shim es computación local, no un LLM), contenido no estructural rechazado explícitamente. Tests: `python3 -m pytest aionzero/ -q` (60/60).

### Lanzar experimentos individuales (opcional)
```bash
python3 experiments/e15/run_e1.py --models deepseek --reps 5
python3 experiments/e15/run_e2.py --model deepseek --reps 3
python3 experiments/e15/run_e3.py --model deepseek --reps 3
python3 experiments/e15/run_e4.py --model deepseek --reps 3
```

### E5 (GATE D) — CONSTRUIDO Y MEDIDO (2026-12-09, autorizado por el promotor)
Runner `experiments/e15/e5_real.py` (protocolo pre-registrado en changelog sesiones V–VI ANTES de la corrida; `run_e5.py --real` delega en él). Cadena: 3 llamadas relevo + integrador (solo A-prose); 4 modos acotados (A-prose, B-python-refs, D-aion-t, G-aion-zero); graduación 100% local por paso y final; store cumulativo local en G (verificación coste cero API); reanudación por llamada. Corrida real: **39 llamadas** (3 reps × 4 modos), autenticidad 39/39 provider-usage. **GATE D NO CUMPLE** (criterio pre-registrado: media tokens < ambas baselines Y corrección ≥2/3): B-python-refs 2441.3 tok/rep 3/3 · D-aion-t 3418.3 (1.40× B) 2/3 · G-aion-zero 3856.0 **0/3** (9/9 ops inválidas — hábitos `->` en lambdas, mismo patrón que Z5) · A-prose 8577.7 3/3. Veredicto: `results/e5_real_agg.json`. Re-evaluación sin llamadas: `run_e5.py --agg`.

### Comprobar que una ejecución fue REAL (§7)
1. Existe `experiments/e15/results/e1_raw.jsonl` con registros que contienen `tokens_in_source: "provider"` (no `missing`/estimación).
2. Cada registro trae `prompt_sha` y `response_sha` (sha256) — reproducibles por el proveedor.
3. `cost_usd` ≠ null cuando el modelo está tabulado en pricing.json.
4. El JSONL crece por celda y NO contiene registros `dry_run: true`.

### Reanudar una campaña interrumpida
Re-ejecutar el mismo comando: las celdas completas (clave `model|task|rep|i`) se saltan automáticamente; solo se ejecutan las pendientes. Los fallos quedan registrados (no se eliminan).

## 4. Experimentos y estado (§3, §4, §8)

| Experimento | Preparación | Corrida real |
|---|---|---|
| E1 (6 tareas × 3 repr [python/aion-t/zero] × 5 reps) | ✅ validada (6/6 referencias gradúan; selfcheck `zero_ops_valid` PASS) | ✅ **90/90** (python 100 %, aion-t 76.7 %, zero 63.3 %) |
| E2 (6 módulos × 2 lenguajes × 7 preguntas) | ✅ gradadores objetivos verificados | ✅ **36/36** (aion-t 0.284 vs python 0.194 accuracy) |
| E3 (6 cambios × 4 brazos [regen/diff/delta/zero]; diffutil aplicador incluido; `verify_arms.py` PASS 6/6×4 + 4/4 negativos) | ✅ | ✅ **72/72** (diff 66.7 %, regen 44.4 %, zero 11.1 %, delta 0 %) |
| E4 (3 defectos × 2 brazos de diagnóstico; graduación por ejecución) | ✅ | ✅ **18/18** post-fix (texto 3/9 = estructurado 3/9; pre-fix 0/18 aislado) |
| E5 (5 roles × 7 modos A–G; delta-apply verificado; modo G `zero_relay_verified=True`) | ✅ runner construido + protocolo pre-registrado (changelog V–VI) | ✅ **39 llamadas reales** (4 modos × 3 reps): A 8577.7 tok 3/3 · B 2441.3 3/3 · D 3418.3 2/3 · G 3856.0 0/3 — **GATE D NO CUMPLE** |

## 5. Gates (§8) — MEDIDOS en campaña real 2026-12-09 (qwen3.8-27b vía nodeclub, 216 registros auténticos)
A **DESFAVORABLE** (estático pre-existente: 1.33–1.37×; Z3: generación 0.62–0.67×, escala 50 defs 2.65×) · B **MEDIDO — AION pierde en generación** (tokens hasta correcto: python 524.7 | zero 1190.8 = 2.3× | aion-t 1683.2 = 3.2×; causa dominante = verbosidad de la representación, matriz 1.70–4.59×) · C **MEDIDO — sin ventaja concluyente** (E3: diff 66.7% > regen 44.4% > zero 11.1% > delta 0%; E2 comprensión: aion-t 0.284 vs python 0.194, absolutas bajas por formato estricto) · D **MEDIDO — NO CUMPLE** (E5-real 39 llamadas: ningún modo AION bate a ambas baselines con corrección ≥2/3 — D 1.40× el coste de B con 2/3; G 0/3 con 9/9 ops inválidas) · E **APLICADO**: ninguna combinación demuestra ventaja real con qwen3.8-27b; documentado como medido, sin forzar conclusión positiva (changelog sesión 17 cont. VI).

**Gates ZERO**: Z1 PASS 12/12 · Z2 PASS · Z3 **MEDIDO** (v2: modificación 1.33–1.41×, composición 1.08–1.15×, escala 50 defs 2.60–2.65×; generación one-shot 0.62–0.67× **desfavorable** — "casi a 0" refutado literalmente; piso O(esquemas+delta)) · Z4 PASS · **Z5 FAIL (MEDIDO**: 21/64 = 32.8% < umbral ≥80% pre-registrado; desglose E1-zero 63.3%, E3-zero/delta 5.9% — `experiments/zero/results/gate_z5.json`).

## 6. Decisión científica (§8, §10)
**Evidencia medida en campaña real (2026-12-09): ninguna combinación demuestra ventaja de AION con qwen3.8-27b.** Generación: 2.3–3.2× más tokens hasta la primera solución correcta que Python. Modificación: zero/delta inutilizables para este modelo (fences, hábitos `->`); diff/regen mixtos. Comprensión: ventaja relativa leve aion-t con absolutas bajas. Estático: desfavorable (pre-existente, consistente). Lo demostrado previamente (conformance dual, Lean P1/P3, protocolo emisor→receptor) permanece. **No se declara AION superior a Python en ningún escenario** (GATE E aplicado).

## 7. Siguiente acción recomendada
1. **Rotar la clave nodeclub.ai** (fue expuesta en el chat el 2026-12-09 contra las reglas del proyecto; vive solo en `~/.bashrc`).
2. ~~Replanteamiento estratégico (GATE E)~~ ✅ **ADR-015 ADOPTADO 2026-12-09** (confirmado por el promotor en chat con "continúa" tras la recomendación explícita de la opción de reposicionamiento; procedencia registrada en el propio ADR y en changelog sección VIII): cierra la tesis de eficiencia-vs-Python para LLM generales y reposiciona AION hacia los activos verificados — `docs/AION_DECISIONS.md` (ADR-015).
3. Limitación conocida documentada: `run_e3.py` sin reanudación por celda (re-ejecutar `auto_resume --run` duplicaría las 72 llamadas de E3); no corregido sin autorización.
4. Re-evaluación E5-real sin llamadas: `python3 experiments/e15/run_e5.py --agg`.
