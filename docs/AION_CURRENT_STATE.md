# AION_CURRENT_STATE

> Última actualización: **2026-11-06, sesión 2** (M0–M3 completados; M4 parcial).

## Dónde estamos
- **FASE 1 (Investigación): COMPLETADA** (M0).
- **FASE 2 (Arquitectura detallada): COMPLETADA** (M1) — EBNF T v0.1, esquema B v0.1, D/P v0.1, ADRs hasta 010.
- **FASE 3 (Formalización): PARCIAL** (M2) — semántica operacional + reglas tipado escritas; P2 con evidencia empírica fuerte; P1/P3 sin prueba mecánica (declarado).
- **FASE 4 (Prototipo): COMPLETADA** (M3) — `prototype/` en Python: lexer, parser, typechecker HM+efectos, intérprete con gas y capacidades, serialización B + hashes, deltas D, capa agentiva P local, 5 ejemplos ejecutando, **conformance 30/30 verde**.
- **FASE 5 (Validación): PARCIAL** (M4) — E6 PASS 500k; E0 parcial medido (resultado negativo en tokens de tareas pequeñas — ver BENCHMARKS); E1–E5 bloqueados por acceso a modelos.

## Qué existe
```
/home/raul/AION/
├── prompt, README.md
├── docs/                    # 17 documentos de continuidad (añadido AION_PROTOCOL.md, AION_FORMAL_SEMANTICS.md)
├── fase1-investigacion/     # 12 entregables
├── estado-del-arte/fuentes.md
├── experiments/
│   ├── .venv/               # venv (tiktoken)
│   ├── E0/                  # measure.py + python_refs/ + results.json (medido)
│   └── E6/results.json      # 500k iter PASS
└── prototype/
    ├── aioncore/            # cbor, ast+printer, lexer, parser, typesys, builtins, interp, serial, delta, registry
    ├── examples/            # ex_arith(.aion/_v2), ex_adts, ex_collections, ex_agents
    ├── tests/               # test_conformance.py (30/30 ✅), fuzz_e6.py, conftest.py
    ├── tools/               # delta_demo.py, mint_registry.py
    └── registry.json        # hashes minteados por tooling (ADR-004)
```

## Decisiones vigentes
ADRs 001–010 (`docs/AION_DECISIONS.md`).

## Pruebas ejecutadas (esta sesión)
1. Conformance: **30/30 PASS** (round-trips, ejemplos+metas, capacidades estáticas y runtime, pins de hash, deltas, hash-refs, overflow/div0, presupuesto).
2. E6 fuzzing: **500.000 módulos aleatorios, 0 fallos** (`experiments/E6/results.json`).
3. E0 parcial: mediciones reales bytes/chars/tokens (resultado negativo en tokens — registrado tal cual).
4. Delta demo: verificación receptor-side OK; 298 B de delta vs 431 B de módulo (2 defs).

## Problemas pendientes
1. **Bloqueante M4**: acceso a modelos con decodificación restringida para E1–E5 (API o vLLM local).
2. P1 (soundness) y P3 (conmutabilidad) sin prueba mecánica.
3. Sandbox WASM real, perfiles ADR-006, sesiones, contratos por definición — Fase 6/7.

## Próxima tarea técnica
Ver `docs/AION_NEXT_ACTIONS.md`.
