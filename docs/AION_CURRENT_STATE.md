# AION_CURRENT_STATE

> Última actualización: **2026-11-06, sesión 5** (ciclo 4: ADR-012). **Cola offline CERRADA** — lo restante requiere modelos o instrucción.

## Dónde estamos
- FASE 1–2: ✅ (M0, M1) · FASE 3: 🟡 (M2 — esbozos P1–P5 completos; sin prueba mecánica) · FASE 4: ✅ (M3) · FASE 5: 🟡 (M4 — E6 500k PASS; E0 v3 en 25 tareas con perfiles; E4-parcial offline; E1–E5 bloqueados por acceso a modelos).
- Gramática T **v0.3** (ADR-011 canonicidad ligera + ADR-012 anotaciones opcionales). Suite: **131/131 PASS**.

## Resultado acumulado de la línea de compactitud (medido)
| Perfil | main (4) | S1 (17) | S2 (4) |
|---|---|---|---|
| Canónico v0.3 | 1,011× | 1,576× | 1,27–1,46× |
| + perfil sin esquema | **≈0,92×** | ≈1,43× | ≈1,16–1,33× |

## Qué existe
```
/home/raul/AION/
├── prompt, README.md
├── docs/                    # 18 documentos de continuidad
├── fase1-investigacion/     # 12 entregables FASE 1
├── estado-del-arte/fuentes.md
├── experiments/             # E0 v3 (25 tareas + lite) · E4_offline · E6 (500k PASS) · .venv
└── prototype/
    ├── aioncore/            # núcleo v0.3 (inferencia de esquemas incluida)
    ├── examples/            # 4 main + s1/ (17) + s2/ (4) + s3/shop/ (6)
    ├── tests/               # 131 tests ✅ (conformance, delta_v2, s3_shop, adr012, fuzz_e6)
    ├── tools/               # delta_demo, mint_registry, emit_grammar, aion_t_v01.lark
    └── registry.json
```

## Decisiones vigentes
ADRs 001–012.

## Pruebas ejecutadas (sesión 5)
1. Suite **131/131 PASS** (8 tests nuevos de ADR-012).
2. E0 v3: perfil sin esquema 0,91× del canónico (medido por tarea).
3. E6 500k PASS (sin cambios).

## Problemas pendientes
1. **Bloqueante único**: acceso a modelos para E1–E5 → G1.3 decide la continuidad del proyecto.
2. Pruebas mecánicas P1/P3 (Lean) o aceptación formal del esbozo.
3. Polimorfismo de defs (v0.4 potencial) — requiere decisión de value-restriction.
4. Sandbox WASM, sesiones, contratos por definición, ruta semántica fina, dial fino por modelo.

## Próxima tarea técnica
Ninguna offline de valor sin instrucción. Ver `docs/AION_NEXT_ACTIONS.md`.
