# AION sandbox WASM — slice de la superficie de efectos (ADR-003; changelog X)

Slice mínimo verificable de "sandbox WASM real" (backlog de ADR-015, "Decisiones pendientes"; ROADMAP M6; activación parcial de ADR-003).

**Alcance honesto**: NO sandboxea el intérprete AION (sigue corriendo in-process en Python). Aísla la **superficie de efectos** tras una frontera WASM con ABI declarada y gateada por capacidades. P4 gana aislamiento parcial demostrado, NO aislamiento real completo (ver `docs/AION_FORMAL_SEMANTICS.md` §4 P4 y `docs/AION_CHANGELOG.md` sección X).

## Contenido

| Fichero | Rol |
|---|---|
| `rand.wat` | Guest cómputo puro: LCG idéntico a `aioncore.builtins._rand`; imports ∅ (criterio A3: inalcanzable por construcción para el host) |
| `now.wat` | Guest del efecto `time`: importa `aion.host.now` — única vía al host, definida solo si la capacidad está declarada |
| `host.py` | Host vía wasmtime 51: `sandboxed_rand(seed)` / `sandboxed_now()`; `time` no declarado → import ausente en la ABI → denegación estructural → `AionError("capability_denied")` |
| `tests/test_sandbox_wasm.py` | Criterios de aceptación A1–A6 pre-registrados (changelog X) |

## Build y test (herramientas fuera del repo — criterio A6)

```bash
# venv externo (patrón ~/.cache/aion-models; el repo NO declara dependencias nuevas)
python3 -m venv ~/.cache/aion-sandbox/venv
~/.cache/aion-sandbox/venv/bin/pip install wasmtime pytest

# tests del slice (runner del sandbox)
~/.cache/aion-sandbox/venv/bin/python -m pytest /home/raul/AION/prototype/sandbox/tests -q
```

Requisito del sistema: `wat2wasm`/`wasm-validate` (WABT). Skips honestos: sin wasmtime/wat2wasm los tests se saltan; el runner de la suite congelada (`python3 -m pytest tests/` desde `prototype/`) no recoge este directorio → 144+2skip intacto.

## OUT declarado (changelog X)

Component Model/WIT · runtime completo · WASI · sandbox de `agent_eval` · rendimiento · semántica de `now` más allá del timestamp (el guest reenvía el valor del import; la fuente de tiempo sigue siendo el host, que es el punto: sin capacidad declarada no existe la función).

## Dominio honesto

`sandboxed_rand` acepta semillas en rango i64; `_rand` del núcleo acepta enteros Python arbitrarios — la equivalencia es exacta en el rango i64 (verificada en A2 con ≥1000 semillas incl. extremos).