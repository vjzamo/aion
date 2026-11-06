# AION_PROTOCOL

> M1 — protocolo D (deltas) y P (capa agentiva) v0.1, implementados en `prototype/aioncore/delta.py` e `interp.py`. Transporte delegado (MCP/A2A/HTTP/ficheros); AION define la **carga útil**.

## 1. D — deltas semánticos v0.1

Valor serializable (CBOR) con operaciones sobre definiciones referenciadas por hash:

```
delta := {"op":"add",      "name":N, "to":H₂, "def":def_b}
       | {"op":"replace",  "name":N, "from":H₁, "to":H₂, "def":def_b}
       | {"op":"deprecate","name":N, "from":H₁}
```

- **Emisión**: `diff_modules(v1, v2)` compara hashes por definición → solo cambia lo que cambió (`defs_unchanged` viaja como 0 bytes).
- **Recepción verificable**: el receptor aplica y **re-comprueba localmente** (typecheck + tests meta) antes de aceptar; `from` debe coincidir con su estado (anti-desincronización).
- Evidencia (demo `tools/delta_demo.py`): v1→v2 de ex/arith = 298 bytes de delta vs 431 del módulo completo; `sumsq` conserva hash exacto (no se retransmite).
- Conmutabilidad sobre defs disjuntas: conjetura P3 (formal-semantics §4).
- v0.1 cubre defs; metadatos de módulo e importaciones viajan por aparte (declarado).

## 2. P — capa agentiva v0.1 (local)

Primitiva única del MVP: `agent_eval(nombre, [args], presupuesto) : Result<valor, str> &{agent}`.

| Aspecto | Mecanismo |
|---|---|
| Delegación | evaluador hijo aislado lógicamente (propio gas, sin caps) |
| Presupuesto | pasos de ejecución; agotado → `Err("budget_exceeded")` (valor, no excepción) |
| Verificación previa | el hijo debe ser puro (`&{}`); si no → `Err`/error estructurado |
| Resultado | `Ok(valor)` \| `Err("budget_exceeded" \| "trap:código")` — siempre tipado |
| Capacidades | efecto `agent` exige `@cap {agent}` en el módulo delegador (estático+runtime) |
| Trazabilidad | pasos consumidos medibles por evaluador (evidencia de gasto) |

Demo ejecutable: `examples/ex_agents.aion` — `delegate(5)=285` vía 2 subagentes; `spincheck` verifica corte por presupuesto.

**Honestidad v0.1**: hijos locales y síncronos (no red, no paralelismo real); tipos de sesión completos, descubrimiento de capacidades y tareas con contrato declarativo → Fase 7. Sandbox real → WASM (ADR-003).

## 3. Negociación de capacidades y registro

- Manifiesto del módulo = `@mod/@use/@cap` + pins — mínimo viable de negociación (qué efectos requiere, qué versiones acepta).
- Registro: hash de std/core minteado por tooling (`registry.json`); pin incorrecto → `hash_mismatch` estructurado (protección de cadena de suministro verificada en tests).
- Perfiles de presentación (ADR-006): pendiente de implementar (Fase 6/7) — el dial de redundancia no existe aún en el prototipo.

## 4. Errores como valores

Estáticos: `{code, path, cause, constraint, repairs[]}` (p. ej. `unbound_var` con reparación "¿lo importaste?"). Runtime: `AionError{code}` con códigos estables: `int_overflow, div_by_zero, capability_denied, match_failure, budget_exceeded (como valor de tarea), hash_unknown, unknown_child, child_not_pure`. La ruta semántica por hash+nodo fina → Fase 7.
