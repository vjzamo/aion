# 01 — CI gate: verificar código generado por IA antes de merge

**Un comando** (desde la raíz del repo, 0 llamadas API):

```bash
python3 examples/01_ci_gate/gate.py                        # self-test samples incluidos — exit 0
python3 examples/01_ci_gate/gate.py ruta/al/artefacto.py   # gatear un fichero real
```

Códigos de salida: `0` = verificado (el veredicto incluye `hash` cross-impl) ·
`1` = rechazo estructurado (`error.code` + `error.repair` — el gate **nunca
repara** el artefacto, F6/ADR-016) · el artefacto se trata como entrada no
confiable: nunca crashea por contenido (criterio I1).

## GitHub Actions

```yaml
- name: AION gate (código generado por IA)
  run: python3 examples/01_ci_gate/gate.py generated_artifact.py
```

## Qué usa

`aionzero.intake.verify(text)` → `{class, ok, hash | error{code, message, repair}}`
— veredicto determinista, coste cero de API. API completa:
[docs/AION_INTEGRATION.md](../../docs/AION_INTEGRATION.md).

## Divulgación

Samples incluidos y deterministas: `sample_valid.py` (Python válido) y
`sample_invalid.aion` (rechazo `aion-syntax` — reproduce un hábito real medido
en la campaña Z5: `->` dentro de la lista de parámetros). 0 llamadas API,
0 red, stdlib puro.