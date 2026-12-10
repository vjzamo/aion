# 02 — Relevo de agente con provenance (cadena de hashes tamper-evident)

**Un comando** (desde la raíz del repo, 0 llamadas API):

```bash
python3 examples/02_agent_relay/relay.py    # 5/5 PASS — exit 0
```

Cada salto (agente → artefacto) se verifica y canonicaliza en el relevo; la
cadena registra la identidad de cada estado. Cualquier cambio en un artefacto
rompe la continuidad de los hashes (tamper-evident por re-verificación — sin
firmas criptográficas; alcance honesto en
[docs/AION_INTEGRATION.md](../../docs/AION_INTEGRATION.md) §4).

## Qué comprueba (pre-registrado, no tunable)

1. Ambos saltos verifican con hash · 2. Salto 1 = identidad publicada
`2d566bee…` (cross-impl: Python = Rust = pip = MCP) · 3. La edición quirúrgica
cambia la identidad (hashes distintos) · 4. Canonicalizar ×2 → byte-idéntico ·
5. Edición inválida → rechazo estructurado y la cadena **no continúa**.

## Divulgación

Los "agentes" son fixtures deterministas: salto 1 =
`prototype/examples/ex_arith.aion`, salto 2 = `ex_arith_v2.aion` (edición
quirúrgica real de la primera: `mul($1,$1)` → `add(mul($1,$1),$1)` con sus
tests), artefacto rechazado = `hop_bad.aion` (incluido aquí; hábito Z5 real).
Este patrón demuestra el MECANISMO de relevo, NO calidad de modelo (ops
válidas de modelos reales sin reparación: 32.8% medido — Z5 FAIL, divulgado).