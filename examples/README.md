# AION — Ejemplos de integración (0 llamadas API)

> Changelog XXXVIII (R4 — superficie de adopción). Tres patrones reusables para
> integrar AION INTEROP en pipelines de CI y sistemas de agentes. Todos:
> **0 llamadas API · 0 red · deterministas · stdlib puro** (`aionzero` +
> `json`/`pathlib`/`argparse`). Cada patrón ejecuta con UN comando desde la
> raíz del repo y termina `exit 0` si su mecanismo funciona.

| Patrón | Qué demuestra | Ejecutar |
|---|---|---|
| [01_ci_gate](01_ci_gate/) | Gate de CI para código generado por IA: `exit 0` con hash verificado, `exit 1` con rechazo estructurado (nunca repara) | `python3 examples/01_ci_gate/gate.py` |
| [02_agent_relay](02_agent_relay/) | Relevo de agente con provenance: cadena de hashes verificados por salto, tamper-evident | `python3 examples/02_agent_relay/relay.py` |
| [03_audit_trail](03_audit_trail/) | Audit trail: veredictos como datos JSONL deterministas (byte-idéntico entre runs) | `python3 examples/03_audit_trail/audit.py` |

Requisitos: clonar el repo · Python ≥3.12 · cero dependencias.

```bash
python3 examples/01_ci_gate/gate.py      # self-test 2/2 — exit 0
python3 examples/02_agent_relay/relay.py # cadena 2 saltos + rechazo — exit 0 (5/5)
python3 examples/03_audit_trail/audit.py # trail JSONL determinista — exit 0
```

**Divulgaciones**: los "agentes" de 02 son fixtures deterministas (artefactos
reales del repo + una edición inválida incluida): enseñan el mecanismo de
relevo/identidad, NO calidad de modelo. Los ejemplos consumen la API pública
(`intake.verify` / `intake.canonicalize`) y NO modifican `aionzero/` ni el
núcleo congelado. Claims medidos y su procedencia:
[docs/AION_CHANGELOG.md](../docs/AION_CHANGELOG.md) ·
[docs/AION_INTEGRATION.md](../docs/AION_INTEGRATION.md).