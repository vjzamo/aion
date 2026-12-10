# F8 — Verificación de código generado por IA

**Demostración de valor**: AION previene que código IA defectuoso entre a producción.

## Escenario

Una IA genera código Python con un bug sintáctico. AION lo detecta con rechazo estructurado exacto (nunca repara, nunca inventa). La IA corrige el bug, AION verifica de nuevo con hash cross-impl consistente. Audit trail JSONL registra todo el ciclo con provenance verificable.

## Ejecución

```bash
cd examples/04_ai_code_verification
python3 demo.py
```

**Salida esperada**:
- ✅ AION catcha el bug (`SyntaxError línea 4: expected ':'`)
- ✅ Rechazo estructurado exacto (código `python-syntax`, mensaje preciso, guía de reparación)
- ✅ Código corregido pasa verificación con hash cross-impl
- ✅ Audit trail JSONL con provenance verificable
- ✅ 0 llamadas API, determinista, reproducible

## Valor demostrado

| Antes de AION | Con AION |
|---------------|----------|
| Código IA defectuoso entra a producción | AION catcha el bug con rechazo exacto |
| Sin audit trail verificable | Audit trail JSONL con provenance |
| Hash no reproducible entre implementaciones | Hash cross-impl: Python = Rust = pip = MCP |
| Reparación manual o improvisada | Guía de reparación estructurada (la capa no repara) |

## Criterios cumplidos

- **Falsable**: si AION no catcha el bug, el demo falla (exit 1)
- **No tunable**: rechazo estructurado exacto, sin parámetros ajustables
- **Reproducible**: 0 dependencias externas, determinista
- **Cross-impl**: mismo hash en Python, Rust, pip, MCP

## Archivos

- `demo.py` — script ejecutable (exit 0 = éxito, exit 1 = bug no catchado)
- `audit_trail.jsonl` — provenance del ciclo de verificación (generado por demo.py)

## Referencias

- [AION INTEGRATION](../../docs/AION_INTEGRATION.md) — patrones de integración
- [ADR-016](../../docs/AION_DECISIONS.md) — ingestión canónica y verificación (FASE 6)
- [Ejemplo 01: CI gate](../01_ci_gate/) — patrón similar para CI/CD