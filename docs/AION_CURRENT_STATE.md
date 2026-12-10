# AION_CURRENT_STATE

> Última actualización: **2026-12-09, sesión 17 cierre — CAMPAÑA REAL COMPLETADA + ADR-015 ADOPTADO**: campaña E1–E5 ejecutada con credencial real (qwen3.8-27b/nodeclub; **255 registros auténticos** = E1 90 + E3 72 + E4 18 + E2 36 + E5-real 39; 0 dry-run, autenticidad provider-usage + shas). Gates medidos: A desfavorable · B AION pierde (2.3–3.2× tokens hasta lo correcto) · C sin ventaja concluyente · D NO CUMPLE (B-python-refs 2441.3 tok/rep 3/3; G-aion-zero 0/3) · Z5 FAIL (32.8% < 80% pre-registrado, no tunado). **ADR-015 adoptado 2026-12-09**: cierra la tesis de eficiencia-vs-Python para LLM generales y reposiciona AION hacia los activos verificados (núcleo congelado, capa determinista aionzero, instrumento de medición honesto). Suite de conformidad verde (144+2skip); barrido de secretos en todo el historial git = 0 coincidencias; servidor local detenido.
> Harness de campaña: `experiments/e15/auto_resume.py` (estado en `results/campaign_state.json`, campaña COMPLETADA); E5-real re-evaluable sin llamadas: `python3 experiments/e15/run_e5.py --agg`.
> Auditoría independiente: `AION_AUDIT_INDEPENDENT.md` — veredicto NO ACEPTADO como terminado; 5 defectos corregidos; D-6 resuelto y verificado en la inspección de FASE 5.

## Dónde estamos
- FASE 1–2: ✅ · **FASE 3: ✅ COMPLETA** (P1 y P3 mecánicas en Lean, P2 evidencia 700k, P4/P5 argumentadas) · FASE 4: ✅ · **FASE 5: ✅ COMPLETA** (E1–E5 ejecutados con credencial real; veredictos de gates medidos — ADR-015).
- Gramática T **v0.4** (ADR-011/012/013). Suite congelada: **144 passed + 2 skipped** (los 2 skips requieren venv de tokens). Capa ZERO `aionzero/` y puerto `aionzero-rs`: conteos generados en `docs/METRICS.md` (no se escriben a mano).
- **Formalización**: `prototype/formal/` — CoreSoundness.lean (P1, [propext]) + DeltaCommutativity.lean (P3, [propext, Quot.sound]).
- **Segunda implementación**: `prototype-rs/` (Rust) — conformance SINTÁCTICA (2.032/2.032: T canónico + hashes) y **SEMÁNTICA (31/31: esquemas + resultados de tests)** con Python; toolchain Rust y Lean instaladas.

## Resultado acumulado de compactitud (medido, cl100k)
| Perfil | main (4) | S1 (17) | S2 (4) |
|---|---|---|---|
| Canónico v0.4 | 1,011× | 1,576× | 1,27–1,46× |
| + sin esquema (ADR-012/013) | ≈0,92× | ≈1,4× | ≈1,16–1,33× |
| Dial fino por modelo | ≤ canónico siempre (picker) | idem | idem |

## Qué existe
```
AION/                         # raíz del repo
├── prompt, README.md
├── docs/                    # 18 documentos
├── fase1-investigacion/     # 12 entregables
├── estado-del-arte/fuentes.md
├── experiments/             # E0 v4 (25 tareas + lite) · E4_offline · E6 (200k+500k PASS) · .venv
│   ├── e15/                 # campaña E1–E5 (harness + brazos ZERO verificados offline)
│   └── zero/                # gates Z1–Z5 (gate_z1, measure, results)
├── aionzero/                # AION ZERO (ADR-014): store+ops+expand+interop+shim+intake+MCP (ver docs/METRICS.md)
└── prototype/
    ├── aioncore/            # núcleo v0.4 (generalización HM + renombrado TVars)
    ├── examples/            # 4 main + s1/ (17) + s2/ (4) + s3/shop/ (6)
    ├── tests/               # 144 ✅ + 2 skip (conformance, delta_v2, s3_shop, adr012, picker, fuzz_e6, adversarial)
    ├── tools/               # delta_demo, mint_registry, emit_grammar, pick_profile, aion_t_v01.lark
    └── registry.json
```

## Decisiones vigentes
ADRs 001–015 (ADR-014: AION ZERO como capa operativa sobre el núcleo congelado; **ADR-015: cierre de la tesis eficiencia-vs-Python para LLM generales + reposicionamiento**, adoptado 2026-12-09).

## Pruebas ejecutadas (sesiones 6-8)
1. Suite **132 passed + 1 skipped**.
2. E6 revalidación post-serializador: **200.000 PASS** (además del 500k previo).
3. E0 v4/v5: multi-fabricante (5 tokenizadores, ratio estable) + métricas lite.
4. **Lean 4.35**: CoreSoundness.lean + DeltaCommutativity.lean compilan sin errores, sin sorry.

## Problemas pendientes
1. ~~Bloqueante único: acceso a modelos (E1–E5)~~ ✅ Resuelto: campaña ejecutada con credencial real; G1.3/GATE E decididos con datos (**ADR-015**). Pendientes actuales: rotar la clave nodeclub (expuesta en chat; acción del usuario); backlog del reposicionamiento a priorizar por el promotor.
2. Pruebas mecánicas P1/P3 (Lean) o aceptación formal del esbozo.
2. ~~Pruebas mecánicas P1/P3~~ ✅ Hechas (Lean 4.35). Restante opcional: ampliar P1 a efectos/trampas.
3. **Condición de revisión ADR-013**: refs mutables en el futuro exigirán value restriction.
4. Sandbox WASM, sesiones, contratos por definición, ruta semántica fina, S2 completa.

## Próxima tarea técnica
Ejecución del reposicionamiento ADR-015: backlog de `Decisiones pendientes` + `Opción B` en `docs/AION_NEXT_ACTIONS.md`, a priorizar por el promotor.
