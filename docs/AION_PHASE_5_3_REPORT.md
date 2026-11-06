# AION — PHASE 5.3 REPORT: CAMPAÑA EXPERIMENTAL E1–E5

> Fecha: 2026-11-06. **ESTADO: WAITING_CREDENTIAL — campaña no ejecutable.**
> Informe BREVE de bloqueo según §3 del mandato. Sin resultados fabricados.

## 1. Estado de congelación y auditoría (§9.1)
- `aion-v0.4.0-exp` → `a5cd85415d3e7ea1003a8f95a2b53ed735cb9b14` — verificado, cero diffs en `prototype/aioncore` y `prototype-rs/src`.
- Suite: **144 passed + 2 skipped**. Rust: **32/32 módulos**. Diferenciales: **2.032/2.032 sintáctico, 31/31 semántico**.
- Auditoría independiente previa: 5 defectos corregidos (144 tests la incluyen).

## 2. Proveedores y modelos (§9.2)
Verificados SIN mostrar valores: **NINGUNA credencial `AION_E1_*` en el entorno.** Adaptadores listos para OpenAI, Anthropic, Google, DeepSeek, Z.ai, vLLM local (compatibilidad verificada contra servidor mock: petición, parsing, usage, coste, trazabilidad, 401).

## 3. Experimentos ejecutados realmente con modelos (§9.3)
**NINGUNO.** Por §3: sin credenciales se declara WAITING_CREDENTIAL y se termina — no se simula, no se fabrica, no se sustituye con mocks.

## 4. Defecto de harness detectado y corregido (§4, justificado y aislado)
`auto_resume.py --run` NO lanzaba E2 ni el modo modelo de E4 — la campaña habría quedado incompleta al llegar la credencial. Corregido: auto-resume ejecuta ahora E1 → E3 → E4-model → E2-model; E5-real permanece tras GATE D (E1) por diseño, con su aplicador de deltas ya verificado (`delta_apply.py`, PASS end-to-end). Verificado tras el cambio: E2 selfcheck PASS, E4 corpus PASS, preflight PASS, suite 144.

## 5. Bloqueo exacto (§9.10 y lista de bloqueos)
**ÚNICO BLOQUEO**: configurar UNA variable de entorno por parte del promotor:
```
export AION_E1_DEEPSEEK_API_KEY=<clave>   # u OpenAI/Anthropic/Google/Z.ai/VLLM_BASE_URL
```
(no en el chat; por entorno seguro). Con ella: `python3 experiments/e15/auto_resume.py --run` ejecuta automáticamente E1 (piloto implícito: primera celda valida llamadas+contabilidad+gradadores antes de continuar) → E3 → E4 → E2, con reanudación por celda, resultados individuales JSONL, agregados CSV/IC95 y registro de fallos. E5 se lanza tras validar E1 (GATE D).

## 6. Gates (§9.11) — todos INCONCLUSO por ausencia de corridas
A INCONCLUSO · B INCONCLUSO · C INCONCLUSO · D INCONCLUSO · E aplicado (no se fuerza conclusión positiva).

## 7. Conclusión científica (§9.12)
**EVIDENCIA INSUFICIENTE** en todos los escenarios E1–E5 (§10 del mandato). Lo único demostrado sigue siendo: conformance dual (2 implementaciones), formalización P1/P3, coste estático desfavorable (1,33–1,37× vs Python) y protocolo emisor→receptor verificado sin contexto compartido. La campaña E1–E5 es la única vía para demostrar o refutar la tesis central, y está lista para ejecutarse en el momento en que exista la credencial.

## 8. Recomendación de siguiente fase (§9.13)
1. Promotor: configurar credencial (único bloqueo).
2. Operator: `auto_resume.py --run` → piloto E1 → campaña completa.
3. Tras resultados: evaluación GATE A–E → decisión de continuidad/rediseño.
