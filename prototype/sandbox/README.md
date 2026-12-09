# AION sandbox WASM — slice de la superficie de efectos (ADR-003; changelog X)

Slice mínimo verificable de "sandbox WASM real" (backlog de ADR-015, "Decisiones pendientes"; ROADMAP M6; activación parcial de ADR-003).

**Alcance honesto**: NO sandboxea el intérprete AION (sigue corriendo in-process en Python). Aísla la **superficie de efectos** tras una frontera WASM con ABI declarada y gateada por capacidades. P4 gana aislamiento parcial demostrado, NO aislamiento real completo (ver `docs/AION_FORMAL_SEMANTICS.md` §4 P4 y `docs/AION_CHANGELOG.md` sección X).

## Contenido

| Fichero | Rol |
|---|---|
| `rand.wat` | Guest cómputo puro: LCG idéntico a `aioncore.builtins._rand`; imports ∅ (criterio A3: inalcanzable por construcción para el host) |
| `now.wat` | Guest del efecto `time`: importa `aion.host.now` — única vía al host, definida solo si la capacidad está declarada |
| `agent.wat` | Guest del efecto `agent_eval` (delegación con presupuesto): importa `aion.host.eval` — nombre/args vía memoria lineal del guest, canal `(status, payload)` tipado; gate estructural de `agent` (changelog XI) |
| `host.py` | Host vía wasmtime 51: `sandboxed_rand(seed)` / `sandboxed_now()` / `sandboxed_agent_eval(ev, store, name, argvals, budget)`; capacidad no declarada → import ausente en la ABI → denegación estructural → `AionError("capability_denied")` |
| `tests/test_sandbox_wasm.py` | Criterios A1–A6 (changelog X) + B1–B7 (changelog XI), pre-registrados — 16 tests |

## Build y test (herramientas fuera del repo — criterio A6)

```bash
# venv externo (patrón ~/.cache/aion-models; el repo NO declara dependencias nuevas)
python3 -m venv ~/.cache/aion-sandbox/venv
~/.cache/aion-sandbox/venv/bin/pip install wasmtime pytest

# tests del slice (runner del sandbox)
~/.cache/aion-sandbox/venv/bin/python -m pytest prototype/sandbox/tests -q  # desde la raíz del repo
```

Requisito del sistema: `wat2wasm`/`wasm-validate` (WABT). Skips honestos: sin wasmtime/wat2wasm los tests se saltan; el runner de la suite congelada (`python3 -m pytest tests/` desde `prototype/`) no recoge este directorio → 144+2skip intacto.

## OUT declarado (changelog X + XI)

Component Model/WIT · runtime completo · WASI · rendimiento · semántica de `now` más allá del timestamp (el guest reenvía el valor del import; la fuente de tiempo sigue siendo el host, que es el punto: sin capacidad declarada no existe la función) · desviaciones XI de `agent_eval`: el string de error NO cruza la frontera WASM (solo status; fidelidad Res(I64,STR) preservada del lado host en el vadt devuelto) · payload i64 (fiel al esquema `agent_eval`: Ok porta I64) · límites nombre ≤256 B / args ≤32 · el cómputo delegado sigue in-process (`bi_agent_eval` del núcleo): lo sandboxeado es el canal, no el evaluador.

## Dominio honesto

`sandboxed_rand` acepta semillas en rango i64; `_rand` del núcleo acepta enteros Python arbitrarios — la equivalencia es exacta en el rango i64 (verificada en A2 con ≥1000 semillas incl. extremos).