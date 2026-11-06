# AION — PHASE 5.4 REPORT: AUDITORÍA DE DISPONIBILIDAD Y RUNBOOK DE ACTIVACIÓN

> Fecha: 2026-11-06. **ESTADO: WAITING_CREDENTIAL — cero corridas de modelos; cero resultados simulados.**
> Congelación verificada: `aion-v0.4.0-exp` → `a5cd854…` (git diff del lenguaje: vacío). Suite: **144 passed + 2 skipped**. Rust: 32/32. Diferenciales: 2.032/2.032 y 31/31 (de sesiones previas, intactas).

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
| vllm | `AION_E1_VLLM_BASE_URL` | local | `<BASE_URL>/v1/chat/completions` |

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

### Verificar que el proveedor quedó activo
```bash
python3 experiments/e15/providers.py     # "available": true en el proveedor elegido
```

### Lanzar la campaña (una sola orden)
```bash
python3 experiments/e15/auto_resume.py --run
```
Esto ejecuta automáticamente: **preflight de integridad** (tag intacto + lenguaje sin cambios + 144 tests + mocks del adaptador; si algo falla, NO lanza nada) → **E1** (6 tareas × python/aion-t × 5 reps, orden aleatorizado) → **E3** (6 cambios × regen/diff/delta) → **E4-model** (3 defectos × 2 brazos de diagnóstico) → **E2-model** (6 módulos × 2 lenguajes × 7 preguntas objetivas). Reanudación por celda: interrumpir y re-ejecutar es seguro.

### Lanzar experimentos individuales (opcional)
```bash
python3 experiments/e15/run_e1.py --models deepseek --reps 5
python3 experiments/e15/run_e2.py --model deepseek --reps 3
python3 experiments/e15/run_e3.py --model deepseek --reps 3
python3 experiments/e15/run_e4.py --model deepseek --reps 3
```

### E5 (GATE D) — condiciones de entrada
Se ejecuta **solo tras validar E1** (piloto correcto) porque sus brazos requieren que los modelos produzcan artefactos aplicables. Componentes ya verificados: aplicador de deltas emisor→receptor end-to-end (`delta_apply.py`, PASS: from/to_hash + typecheck + contrato), contabilidad por modo A–F (dry-run disponible). Lanzamiento posterior: `python3 experiments/e15/run_e5.py --real <proveedor>`.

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
| E1 (6 tareas × 2 repr × 5 reps) | ✅ validada (6/6 referencias gradúan) | ⛔ credencial |
| E2 (6 módulos × 2 lenguajes × 7 preguntas) | ✅ gradadores objetivos verificados | ⛔ credencial |
| E3 (6 cambios × 3 brazos; diffutil aplicador incluido) | ✅ | ⛔ credencial |
| E4 (3 defectos × 2 brazos de diagnóstico; graduación por ejecución) | ✅ | ⛔ credencial |
| E5 (5 roles × 6 modos; delta-apply verificado) | ✅ (GATE D: tras E1) | ⛔ credencial + GATE D |

## 5. Gates (§8) — INCONCLUSOS por ausencia de corridas
A INCONCLUSO · B INCONCLUSO · C INCONCLUSO · D INCONCLUSO (protocolo verificado) · E aplicado.

## 6. Decisión científica (§8, §10)
**Evidencia insuficiente en E1–E5.** Lo demostrado hasta hoy (conformance dual, Lean P1/P3, coste estático 1,33–1,37× desfavorable, protocolo emisor→receptor) permanece. **No se declara AION superior a Python en ningún escenario.** La campaña completa queda a una orden y una credencial de distancia.

## 7. Siguiente acción recomendada
El promotor configura UNA variable de entorno (§3) y ejecuta `auto_resume.py --run`. Todo lo demás está preparado, versionado y con preflight de integridad.
