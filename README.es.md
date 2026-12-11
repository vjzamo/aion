# AION — identidad y verificación estructural para artefactos generados por IA

[EN](README.md) · **ES**

[![CI](https://github.com/vjzamo/aion/actions/workflows/ci.yml/badge.svg)](https://github.com/vjzamo/aion/actions/workflows/ci.yml) · [![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE) · [![Python ≥3.12](https://img.shields.io/badge/python-3.12%2B-blue)](pyproject.toml) · [![dependencies: zero](https://img.shields.io/badge/dependencies-zero-brightgreen)](pyproject.toml)

Da a cada artefacto que te entrega una IA una identidad determinista y un
veredicto sobre el que poner una puerta. El mismo texto da el mismo hash en
todas las ejecuciones, en la biblioteca Python, por MCP y en el puerto Rust.
Sin API, sin modelo, y nunca repara lo que rechaza.

**El problema.** Una IA te entrega un fichero. Más tarde:

- **¿Es esta la versión que se revisó?** Un nombre de fichero y una marca de tiempo no lo dicen; un hash de contenido, sí.
- **¿Es estructuralmente válido antes de que nada lo ejecute?** ¿Se parsea, y es el formato que dice ser?
- **¿Qué cambió entre las dos versiones?** No «un diff», sino «otra identidad».

AION responde a esas tres. **No** dice qué modelo produjo un texto: nadie puede saberlo a partir del texto solo.

**Cómo funciona.** AION clasifica el artefacto (`python`, `json`, `ops-json`, `aion`, `prose`), lo canoniza
y devuelve una identidad SHA-256 sobre la forma canónica más un veredicto estructurado.

**Por qué fiarse.** `python3 tools/check_claims.py` ejercita cada afirmación pública de este README contra los
artefactos reales, en CI. Una comprobación que no puede ejecutarse se reporta como SKIP y nunca cuenta como aprobada.

**Pruébalo en 2 minutos** (0 llamadas API, sin instalar nada):

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 examples/04_ai_code_verification/verify_loop.py    # 6/6 expectativas, exit 0
python3 experiments/interop/identity_demo.py                # 4/4, exit 0
```

Ambos son deterministas y no hacen ninguna llamada de red. Ninguno involucra un
modelo: los artefactos son cadenas fijas que hacen de salida de modelo. Lo que
muestran es cómo es un veredicto y cómo poner una puerta sobre él.

## Cómo es un veredicto

```python
from aionzero.intake import verify

verify("def square(i):\n    return i * i\n")
# {'class': 'python', 'ok': True,
#  'hash': '82773781d2ea7fe4bb79861f7a99ecfd63c81135359243e13554a8df297efcce',
#  'canonical_bytes': 31, 'metadata': {'defs': ['square'], 'imports': []}}

verify("def broken(:\n    pass\n")
# {'class': 'python', 'ok': False,
#  'error': {'code': 'python-syntax', 'message': 'SyntaxError línea 1: invalid syntax',
#            'repair': 'corregir la sintaxis señalada; …'}}
```

Un artefacto rechazado nunca recibe un hash, y el hash solo se calcula sobre una
forma canónica: el formato que Python ignora no cambia la identidad.

**Pon la puerta en `class` y en `hash`, nunca solo en `ok`.** Esta es la trampa:

```python
verify('{"name": "svc", "replicas": 2,}')
# {'class': 'prose', 'ok': True, 'verdict': 'non_structural'}
```

Ese JSON tiene una coma final. AION no lo repara ni afirma que sea JSON: lo
clasifica, con honestidad, como prosa, y la prosa es `ok=True`. Una puerta que
solo comprueba `ok` deja pasar una configuración rota.

```python
v = verify(text)
assert v["class"] == "json", v          # es lo que dice ser
assert v["ok"] is True, v
assert v["hash"] == reviewed_hash       # y es la versión que se revisó
```

## Qué verifica y qué no

| Clase de artefacto | AION verifica | AION no |
|---|---|---|
| `python` | que se parsea; lo normaliza con `ast.unparse`; calcula el hash del resultado | tipos, lint ni errores de lógica |
| `json` | parseo estricto; forma canónica (claves ordenadas, formato de flotantes de Python) | validación contra un esquema |
| `ops-json` | cada operación contra el contrato `zero-ops/v1.1`, repetida en un store desechable | tocar tu store real |
| `aion` | el módulo con el parser y el chequeador de tipos del núcleo congelado | ejecutarlo |
| `prose` | nada estructural; devuelve un veredicto honesto `non_structural` y el hash de los bytes | entender el texto |
| cualquiera | una identidad SHA-256 que cambia cuando cambia el contenido | decir qué modelo lo escribió, ni quién lo ejecutó |

Úsalo junto a `mypy`, `ruff` y los tests, no en su lugar.

## Instalación

Python ≥ 3.12. Cero dependencias. MIT.

```bash
pip install https://github.com/vjzamo/aion/releases/download/v0.4.1/aion_interop-0.1.1-py3-none-any.whl
aion-interop-mcp             # servidor MCP por stdio — o: python3 -m aionzero.mcp_server
```

O desde un clon: `pip install .`. El sha256 de la wheel está en las
[notas de la release](https://github.com/vjzamo/aion/releases/tag/v0.4.1) y en el
fichero `SHA256SUMS` que lleva adjunto.

Verificado el 2026-12-11 en un venv recién creado, instalando desde esa URL: trae
`aionzero` y `aioncore` y nada más, y el paquete instalado devuelve los mismos
veredictos que el repositorio.

> La wheel de la [release v0.4.0](https://github.com/vjzamo/aion/releases/tag/v0.4.0)
> es anterior a los arreglos de seguridad; v0.4.1 es la corregida.

### Úsalo desde un cliente MCP

El servidor expone dos herramientas, `verify_artifact` y `canonicalize_artifact`,
y devuelve exactamente el veredicto de la biblioteca. Configuración para clientes
reales: [quickstart ES](docs/AION_F7_MCP.md) · [EN](docs/AION_F7_MCP.en.md). Se ha
probado contra el SDK oficial de MCP y MCP Inspector; el resto de clientes no
está probado.

## Medido

Los conteos de tests se generan ejecutando las suites en
[docs/METRICS.md](docs/METRICS.md); CI falla si un número commiteado deja de
coincidir. Las promesas públicas se ejercitan contra los artefactos reales con
`python3 tools/check_claims.py` (10 comprobaciones; la que no puede ejecutarse
se informa como SKIP y nunca cuenta como aprobada).

Latencia de una llamada a `verify()`, contra el equivalente más barato de la
biblioteca estándar (un escritorio, CPython 3.14.4; método completo y tablas en
[benchmarks](benchmarks/ai_code_verification/README.md)):

| Carga | AION `verify` | Línea base | AION / línea base |
|---|---:|---:|---:|
| prosa, 39 B | 3.85 µs | 0.44 µs (`hashlib.sha256`) | 8.7× |
| prosa, 1 MB | 1.70 ms | 0.48 ms (`hashlib.sha256`) | 3.5× |
| JSON, 1 MB | 29.9 ms | 8.6 ms (`json.loads`) | 3.5× |
| Python, 100 KB | 49.5 ms | 25.0 ms (`ast.parse`) | 2.0× |

Un veredicto cuesta más que un hash porque clasifica, canoniza y devuelve un
resultado estructurado. La carga de Python la domina el parser al que delega. El
puerto Rust es 4–5× más rápido que Python por debajo de unos 2 KB. Por encima
es 2–3× más lento en prosa y 1.2–1.7× más rápido en JSON
([por qué](docs/PARITY_PYTHON_RUST.md)).

**No hay comparación de precisión contra otras herramientas**, porque no se ha
hecho ninguna. Una versión anterior de este README mostraba «83.3 % de precisión
frente al 100 % de `ast.parse`»: salía de 12 casos escritos a mano y se retiró.

## Estado

**Verificado:**

- Núcleo congelado v0.4: suite de conformidad en 144 passed, 2 skipped; una
  segunda implementación en Rust que coincide en 2032/2032 comprobaciones
  sintácticas y 31/31 semánticas.
- Pruebas mecanizadas en Lean 4 sin `sorry`: soundness (P1), conmutatividad de
  deltas (P3) y el round-trip binario (7 teoremas).
- Capa operativa, puerto Rust y corpus de paridad: ver
  [docs/METRICS.md](docs/METRICS.md).
- El núcleo congelado es byte-idéntico a su tag `aion-v0.4.0-exp`.

**No demostrado** (medido; no se afirma lo contrario):

- **Una reducción del coste por token para modelos de propósito general.** La
  generación desde cero está en desventaja (0.62–0.67×). La tesis de eficiencia
  quedó refutada por medición y está cerrada ([ADR-015](docs/AION_DECISIONS.md)).
- **Operaciones válidas de modelos reales sin reparación:** 32.8 % frente al
  80 % pre-registrado (puerta Z5, FAIL).
- **Una ventaja de extremo a extremo sobre la línea base Python con un modelo
  real:** puerta D, no cumplida.
- **Adopción externa:** la puerta F8 pide al menos una integración externa real
  con evidencia. Está abierta; no hay ninguna documentada todavía.

Evidencia completa, en ambas direcciones: [docs/AION_BENCHMARKS.md](docs/AION_BENCHMARKS.md).

## Repositorio

| Ruta | Contenido |
|---|---|
| `aionzero/` | La capa que usas: `intake` (verificación), `ops` y `store`, `mcp_server`, `snapshot`, `attest`, `shim` |
| `aionzero-rs/` | Puerto Rust sin dependencias de lo que puede certificarse sin Python ni el núcleo |
| `examples/` | Cuatro patrones reutilizables, 0 llamadas API: puerta de CI · relevo de agentes · rastro de auditoría · bucle de verificación |
| `prototype/` | El núcleo de investigación (Python, **congelado**): parser, chequeador de tipos, intérprete, serialización |
| `prototype-rs/` | Segunda implementación del núcleo (Rust) |
| `benchmarks/ai_code_verification/` | Latencia contra líneas base de la biblioteca estándar |
| `tools/` | `check_claims.py`, `generate_metrics.py` |
| `experiments/` | E0–E6 y la campaña real E1–E5 (255 registros) |
| `docs/` | Decisiones, estado, evidencia, changelog |

## Reproduce la evidencia

Requisitos previos: `python3`, `pytest`, `cryptography` y una toolchain de Rust.
Los conteos esperados están en [docs/METRICS.md](docs/METRICS.md).

```bash
python3 -m pytest aionzero/ -q                                   # capa operativa
cd prototype && python3 -m pytest tests/ -q && cd ..             # núcleo congelado
cd aionzero-rs && cargo test --locked && cd ..                    # puerto Rust + corpus de paridad
python3 tools/check_claims.py                                    # las promesas públicas
```

Las suites opcionales se saltan con honestidad cuando faltan sus herramientas:
el sandbox WASM (necesita `wat2wasm` y `wasmtime`) y el test con un cliente MCP
real (necesita el SDK `mcp`); comandos en [CONTRIBUTING.md](CONTRIBUTING.md).

## Documentación

- [Paridad Python ↔ Rust](docs/PARITY_PYTHON_RUST.md) — qué certifica el puerto Rust y qué se niega a certificar (EN)
- [Modelo de amenazas](docs/AION_THREAT_MODEL.md) — qué cubre la postura de seguridad de AION, ítem a ítem
- [Guía de integración](docs/AION_INTEGRATION.md) ([EN](docs/AION_INTEGRATION.en.md)) — oráculo de confianza, decodificación restringida, memoria con procedencia
- [Quickstart MCP](docs/AION_F7_MCP.md) ([EN](docs/AION_F7_MCP.en.md))
- [Decisiones](docs/AION_DECISIONS.md) — ADR 001–017 · [Estado actual](docs/AION_CURRENT_STATE.md)
- [Changelog](CHANGELOG.md) · [historial completo](docs/AION_CHANGELOG.md)
- [Cómo citar](CITATION.cff) — metadatos en Citation File Format para citar este repositorio

La mayoría de los documentos de `docs/` están escritos en español. Hay versiones
en inglés de este README, el quickstart de MCP, la guía de integración y el
documento de paridad.

## Licencia

MIT — ver [LICENSE](LICENSE). Política de vulnerabilidades en [SECURITY.md](SECURITY.md).

Regla del proyecto: ninguna afirmación sin medición, y ninguna puerta ajustada
después de ver su resultado.
