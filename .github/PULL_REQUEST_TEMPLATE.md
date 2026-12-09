## Qué cambia / What changes

<descripción concisa · clasificación [E]/[A]/[I]/[X] / concise description · classification [E]/[A]/[I]/[X]>

## Pre-registro (si el cambio no es trivial) / Pre-registration (if non-trivial)

- [ ] Sección en `docs/AION_CHANGELOG.md` con alcance IN/OUT y criterios de aceptación escritos ANTES del código / Scope and acceptance-criteria section written BEFORE the code

## Verificación — salida REAL, no simulada / Verification — REAL output, not simulated

- [ ] Suite congelada: `cd prototype && python3 -m pytest tests/ -q` → \_\_\_\_ passed, \_\_\_\_ skipped
- [ ] Suite aionzero: `python3 -m pytest aionzero/ -q` → \_\_\_\_ passed
- [ ] Rust: `cd aionzero-rs && cargo test --locked` → \_\_\_\_ passed
- [ ] Sandbox WASM (si se modificó `prototype/sandbox/`): \_\_\_\_ passed / skip declarado
- [ ] Núcleo congelado intacto: cero cambios en `prototype/` (salvo slices aditivos posteriores documentados) / Frozen core intact: zero changes under `prototype/` (except documented later additive slices)

## Integridad / Integrity

- [ ] Sin claims sin medición (regla de oro del repo) / No claims without measurement (repo golden rule)
- [ ] Fallos, desviaciones y limitaciones divulgados en esta descripción / Failures, deviations and limitations disclosed in this description
- [ ] Este PR cumple el [Contributor Covenant v2.1](../CODE_OF_CONDUCT.md) / This PR follows the [Contributor Covenant v2.1](../CODE_OF_CONDUCT.md)