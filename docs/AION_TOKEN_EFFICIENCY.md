# AION_TOKEN_EFFICIENCY

> Estado: v0.1 — modelo definido en FASE 1. **ACTUALIZACIÓN 2026-12-09 (campaña real cerrada)**: los resultados medidos existen y cierran la tesis de eficiencia-vs-Python para LLM generales — ver **ADR-015** (`AION_DECISIONS.md`), veredictos de gates en `AION_PHASE_5_4_REPORT.md` §5 y `AION_CHANGELOG.md` secciones IV–VIII. Fuente del modelo: `fase1-investigacion/06-modelo-eficiencia-tokens.md`.

## Qué se optimiza
Coste de **ciclo de vida con fiabilidad**: `C = Σ_op Σ_m c_m(op) · E[n_op] (+ latencia + coste)` — los tokens de entrada+salida por operación multiplicados por intentos esperados, sobre crear/entender/verificar/modificar/depurar/transmitir/mantener. **No** se optimiza `tokens(programa)` aislado.

## Mecanismos y su efecto (hipótesis H1–H6, falsables)
| Mecanismo | Efecto | Hipótesis |
|---|---|---|
| Gramática minimal T | ↓ coste generación | H1 |
| Decodificación restringida | ↑ fiabilidad r | H2 |
| Direccionamiento por contenido | ↓ transmitir/mantener (O(ref) vs O(def)) | H3a |
| Deltas D | ↓ modificar (O(cambio)) | H3b |
| Errores/contratos tipados | ↓ ciclos de depuración | H4 |
| Dedup local, perfiles | ↓ según repetición/modelo | H3c, H6 |

## Reglas anti-trampa
- ATU = media sobre ≥5 tokenizadores + peor caso + tabla completa; jamás un solo tokenizador.
- Nunca reportar caracteres como tokens; bytes, chars y tokens por separado.
- Compactitud sin fiabilidad no es un resultado.
- Solo cuentan deduplicaciones que ocurren de verdad en las tareas del benchmark.
