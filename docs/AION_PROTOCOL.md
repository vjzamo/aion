# AION_PROTOCOL

> **v0.2** (2026-11-06) — protocolo D (deltas con dos granularidades + firmas) y P (capa agentiva local). Implementación: `prototype/aioncore/delta.py` e `interp.py`. Transporte delegado (MCP/A2A/HTTP/ficheros); AION define la **carga útil**.

## 1. D — deltas semánticos v0.2 (dos granularidades + firmas)

```
delta := {"op":"add",      "name":N, "to":H₂, "def":def_b}
       | {"op":"replace",  "name":N, "from":H₁, "to":H₂,
            ("def":def_b | "edits":[[path, ("t"|«p»|"s"), valor]…])}
       | {"op":"deprecate","name":N, "from":H₁}
```

- **Granularidad fina (nueva en v0.2)**: si solo cambia parte del cuerpo (y el tipo es igual), el emisor envía un *edit script* con paths mixtos (índices de hijos + claves escalares etiquetadas por tipo, p. ej. `[["v","EInt"]] → 1`). El receptor **reconstruye y verifica contra el hash destino** — si los edits no reconstruyen exactamente H₂, el delta se rechaza (seguridad por contenido, no por fe). Evidencia: cambiar el IVA 121→122 en ex/shop/tax = **1 edit escalar**; cambiar la raíz de `square` = def completa (fallback correcto).
- **Emisión**: `diff_modules(v1, v2)` compara hashes por definición; `defs_unchanged` viaja como 0 bytes.
- **Recepción verificable**: typecheck + meta-tests locales antes de aceptar; `from` debe coincidir con el estado del receptor.
- **Conmutabilidad (P3)**: una op por nombre ⇒ cualquier orden produce el mismo módulo — argumento inductivo + test de permutaciones (ver `AION_FORMAL_SEMANTICS.md` §P3).
- **Firmas ed25519** (dependencia opcional `cryptography`): `sign(payload, priv) → {alg, payload, sig}` sobre el CBOR canónico del payload; `verify(signed, pub)`. Testeado: verificar OK; payload manipulado → rechazo. Integra el requisito de integridad de cadena de suministro (prompt §9).
- v0.2 cubre defs; metadatos de módulo e importaciones viajan por aparte (declarado).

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
