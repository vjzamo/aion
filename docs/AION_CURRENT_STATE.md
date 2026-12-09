# AION_CURRENT_STATE

> Última actualización: **2026-12-09, sesión 17 (continuación) — cola offline ZERO cerrada**: capa zero-token implementada y medida (Z1/Z2/Z4 PASS; Z3 medido: v2 modificación 1.33–1.41×, escala 50 defs 2.60–2.65×; generación 0.62–0.67× DESFAVORABLE; "casi a 0" refutado literalmente). Brazos ZERO de E1/E3 verificados offline (`verify_arms.py` PASS 6/6×4 + 4/4 negativos, `d1bb290`); shim OpenAI-compatible `aionzero/shim.py` (12/12 + smoke CLI, `b2e9e61`); modo **G-aion-zero** de E5 cableado y verificado por paso (`zero_relay_verified=True`). Hardening: 2 defectos Reales de intersección corregidos (colisión de contenido `aa26fac`; `typ` perdido en unidades `d057939`) + batería 3 sin defectos nuevos (replace/remove/str pineados); runbook de activación sincronizado con ZERO (`ae14226`). Z5, E5-real y campaña E1–E5 pendientes de credencial (único bloqueo externo).
> Auto-reanudación: `experiments/e15/auto_resume.py --run|--watch|--check` — preflight PASS (lenguaje intacto, 144 tests, mocks); estado actual: WAITING_CREDENTIAL.
> Auditoría independiente: `AION_AUDIT_INDEPENDENT.md` — veredicto NO ACEPTADO como terminado; 5 defectos corregidos; D-6 resuelto y verificado en la inspección de FASE 5.

## Dónde estamos
- FASE 1–2: ✅ · **FASE 3: ✅ COMPLETA** (P1 y P3 mecánicas en Lean, P2 evidencia 700k, P4/P5 argumentadas) · FASE 4: ✅ · FASE 5: 🟡 (E1–E5 bloqueados por acceso a modelos).
- Gramática T **v0.4** (ADR-011/012/013). Suite congelada: **144 passed + 2 skipped** (los 2 skips requieren venv de tokens). Capa ZERO `aionzero/`: **64/64** (27 protocolo + 12 shim + 17 adversarial + 1 concurrencia + 7 onboarding).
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
/home/raul/AION/
├── prompt, README.md
├── docs/                    # 18 documentos
├── fase1-investigacion/     # 12 entregables
├── estado-del-arte/fuentes.md
├── experiments/             # E0 v4 (25 tareas + lite) · E4_offline · E6 (200k+500k PASS) · .venv
│   ├── e15/                 # campaña E1–E5 (harness + brazos ZERO verificados offline)
│   └── zero/                # gates Z1–Z5 (gate_z1, measure, results)
├── aionzero/                # AION ZERO (ADR-014): store+ops+expand+interop+shim — 64/64 tests
└── prototype/
    ├── aioncore/            # núcleo v0.4 (generalización HM + renombrado TVars)
    ├── examples/            # 4 main + s1/ (17) + s2/ (4) + s3/shop/ (6)
    ├── tests/               # 144 ✅ + 2 skip (conformance, delta_v2, s3_shop, adr012, picker, fuzz_e6, adversarial)
    ├── tools/               # delta_demo, mint_registry, emit_grammar, pick_profile, aion_t_v01.lark
    └── registry.json
```

## Decisiones vigentes
ADRs 001–013.

## Pruebas ejecutadas (sesiones 6-8)
1. Suite **132 passed + 1 skipped**.
2. E6 revalidación post-serializador: **200.000 PASS** (además del 500k previo).
3. E0 v4/v5: multi-fabricante (5 tokenizadores, ratio estable) + métricas lite.
4. **Lean 4.35**: CoreSoundness.lean + DeltaCommutativity.lean compilan sin errores, sin sorry.

## Problemas pendientes
1. **Bloqueante único**: acceso a modelos (E1–E5) → G1.3 decide la continuidad.
2. Pruebas mecánicas P1/P3 (Lean) o aceptación formal del esbozo.
2. ~~Pruebas mecánicas P1/P3~~ ✅ Hechas (Lean 4.35). Restante opcional: ampliar P1 a efectos/trampas.
3. **Condición de revisión ADR-013**: refs mutables en el futuro exigirán value restriction.
4. Sandbox WASM, sesiones, contratos por definición, ruta semántica fina, S2 completa.

## Próxima tarea técnica
Ninguna offline de valor sin instrucción. Ver `docs/AION_NEXT_ACTIONS.md`.
