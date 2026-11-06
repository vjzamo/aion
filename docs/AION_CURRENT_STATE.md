# AION_CURRENT_STATE

> Última actualización: **2026-11-06, sesión 6** (ciclo 5: ADR-013 + dial fino). Cola offline: cerrada salvo instrucción específica.

## Dónde estamos
- FASE 1–2: ✅ · FASE 3: 🟡 (esbozos P1–P5; sin prueba mecánica) · FASE 4: ✅ · FASE 5: 🟡 (E6 200k+500k PASS; E0 v4; E4-parcial; E1–E5 bloqueados por acceso a modelos).
- Gramática T **v0.4** (ADR-011/012/013). Suite: **132 passed + 1 skipped** (tests de tokens requieren venv).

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
└── prototype/
    ├── aioncore/            # núcleo v0.4 (generalización HM + renombrado TVars)
    ├── examples/            # 4 main + s1/ (17) + s2/ (4) + s3/shop/ (6)
    ├── tests/               # 132 ✅ + 1 skip (conformance, delta_v2, s3_shop, adr012, picker, fuzz_e6)
    ├── tools/               # delta_demo, mint_registry, emit_grammar, pick_profile, aion_t_v01.lark
    └── registry.json
```

## Decisiones vigentes
ADRs 001–013.

## Pruebas ejecutadas (sesión 6)
1. Suite **132 passed + 1 skipped**.
2. E6 revalidación post-serializador: **200.000 PASS** (además del 500k previo).
3. E0 v4: números canónicos estables; métricas lite por tarea.

## Problemas pendientes
1. **Bloqueante único**: acceso a modelos (E1–E5) → G1.3 decide la continuidad.
2. Pruebas mecánicas P1/P3 (Lean) o aceptación formal del esbozo.
3. **Condición de revisión ADR-013**: refs mutables en el futuro exigirán value restriction.
4. Sandbox WASM, sesiones, contratos por definición, ruta semántica fina, S2 completa.

## Próxima tarea técnica
Ninguna offline de valor sin instrucción. Ver `docs/AION_NEXT_ACTIONS.md`.
