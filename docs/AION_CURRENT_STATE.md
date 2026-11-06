# AION_CURRENT_STATE

> Última actualización: **2026-11-06, sesión 4** (ciclo 3: respuesta de diseño medida a E0).

## Dónde estamos
- FASE 1–2: ✅ (M0, M1) · FASE 3: 🟡 (M2 — esbozos P1/P3 completos + evidencia; sin prueba mecánica) · FASE 4: ✅ (M3) · FASE 5: 🟡 (M4 — E6 500k PASS; E0 v2 en 25 tareas; E4-parcial offline; E1–E5 bloqueados por acceso a modelos).
- Suite: **103/103 PASS**. Suites de tareas: 4 main + 17 S1 + 4 S2 + S3 multi-módulo (ex/shop).
- Gramática T **v0.2** (ADR-011: canonicidad ligera). D v0.2 (subárbol + firmas). Perfiles ADR-006 v0.

## Qué existe
```
/home/raul/AION/
├── prompt, README.md
├── docs/                    # 18 documentos de continuidad
├── fase1-investigacion/     # 12 entregables FASE 1
├── estado-del-arte/fuentes.md
├── experiments/             # E0 v2 (25 tareas) · E4_offline (4 casos) · E6 (500k PASS) · .venv
└── prototype/
    ├── aioncore/            # núcleo completo v0.2 (+ tail/itos)
    ├── examples/            # 4 main + s1/ (17) + s2/ (4) + s3/shop/ (6)
    ├── tests/               # 103 tests ✅
    ├── tools/               # delta_demo, mint_registry, emit_grammar, aion_t_v01.lark
    └── registry.json
```

## Decisiones vigentes
ADRs 001–011 (nuevo: ADR-011 canonicidad ligera, medida).

## Pruebas ejecutadas (sesión 4)
1. Suite completa **103/103 PASS** (incluye las 4 tareas S2 nuevas).
2. E0 v2 medido (25 tareas, artefacto canónico v0.2): total 1,344× tokens; main 1,011×; S1 1,576×; S2 1,27–1,46×; análisis de cabecera 62%/46%/34%.
3. E6 500k PASS (sin cambios).

## Problemas pendientes
1. **Bloqueante M4**: acceso a modelos para E1–E5 — G1.3 (relevos) decide la continuidad; G1.1 (compacidad estática) hoy no se superaría.
2. Pruebas mecánicas P1/P3 (Lean) o aceptación formal del esbozo.
3. Coste fijo residual en micro-tareas: parámetros nombrados (v0.3) e imports implícitos — solo si E3 justifica.
4. Sandbox WASM, sesiones, contratos por definición, ruta semántica fina.

## Próxima tarea técnica
Ver `docs/AION_NEXT_ACTIONS.md`.
