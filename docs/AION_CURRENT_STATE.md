# AION_CURRENT_STATE

> Última actualización: **2026-11-06, sesión 3** (ciclo 2 offline completado).

## Dónde estamos
- FASE 1–2: ✅ (M0, M1) · FASE 3: 🟡 (M2 — esbozos estructurados P1/P3 + evidencia empírica; sin prueba mecánica) · FASE 4: ✅ (M3) · FASE 5: 🟡 (M4 — E6 500k PASS; E0 en 21 tareas; E1–E5 bloqueados por acceso a modelos).
- Suite de conformance: **95/95 PASS**. S1: 21 tareas. S3 multi-módulo: ex/shop (7 módulos cargados).
- D v0.2: subárbol + firmas ed25519 + conmutabilidad testeada. Perfiles ADR-006 v0 (c/kw/r) implementados.

## Qué existe
```
/home/raul/AION/
├── prompt, README.md
├── docs/                    # 18 documentos (nuevo: AION_PROTOCOL.md, AION_FORMAL_SEMANTICS.md)
├── fase1-investigacion/     # 12 entregables
├── estado-del-arte/fuentes.md
├── experiments/             # E0 (21 tareas, medido) · E6 (500k PASS) · .venv (tiktoken, cryptography)
└── prototype/
    ├── aioncore/            # cbor, ast+printer+transcode, lexer, parser, typesys, builtins, interp, serial, delta v0.2, registry
    ├── examples/            # 4 main + s1/ (17) + s3/shop/ (6 módulos)
    ├── tests/               # 95 tests ✅ (conformance, delta_v2, s3_shop, fuzz_e6)
    ├── tools/               # delta_demo.py, mint_registry.py, emit_grammar.py, aion_t_v01.lark
    └── registry.json
```

## Decisiones vigentes
ADRs 001–010 + estados actualizados (ADR-006 parcialmente implementado: perfiles v0).

## Pruebas ejecutadas (sesión 3)
1. Conformance completa: **95/95 PASS** (incluye perfiles, S1 descubierta, S3 multi-módulo, deltas con edits+firmas, conmutabilidad por permutaciones, fuzz de edits 2.000 casos).
2. E0 ampliado: 21 tareas medidas (total 1,42× tokens; S1 1,68×; main 1,08×; agents 0,83×).
3. E6: 500k PASS (sin cambios esta sesión).

## Problemas pendientes
1. **Bloqueante M4**: acceso a modelos para E1–E5 (decisión del usuario: API o vLLM local). El gate G1.1 (compacidad estática) NO se superaría hoy; la decisión de continuar dependerá de G1.3 (relevos).
2. Pruebas mecánicas de P1/P3 (Lean/Coq).
3. Dial de redundancia fino + amortización de estructura fija (prioridad FASE 6 tras el hallazgo E0).
4. Sandbox WASM, sesiones, contratos por definición, ruta semántica fina.

## Próxima tarea técnica
Ver `docs/AION_NEXT_ACTIONS.md`.
