# AION — identity and structural verification for AI-generated artifacts

**EN** · [ES](README.es.md)

[![CI](https://github.com/vjzamo/aion/actions/workflows/ci.yml/badge.svg)](https://github.com/vjzamo/aion/actions/workflows/ci.yml) · [![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE) · [![Python ≥3.12](https://img.shields.io/badge/python-3.12%2B-blue)](pyproject.toml) · [![dependencies: zero](https://img.shields.io/badge/dependencies-zero-brightgreen)](pyproject.toml)

Give every artifact an AI hands you a deterministic identity and a verdict you
can gate on. The same text gives the same hash on every run, in the Python
library, over MCP and in the Rust port. No API, no model, and it never repairs
what it rejects.

**The problem.** An AI hands you a file. Later:

- **Is this the version that was reviewed?** A filename and a timestamp cannot tell you; a content hash can.
- **Is it structurally valid before anything runs it?** Does it parse, and is it the format it claims to be?
- **What changed between the two versions?** Not "a diff", but "a different identity".

AION answers those three. It does **not** tell you which model produced a text: nothing can, from the text alone.

**How it works.** AION classifies the artifact (`python`, `json`, `ops-json`, `aion`, `prose`), canonicalizes
it, and returns a SHA-256 identity over the canonical form plus a structured verdict.

**Why trust it.** `python3 tools/check_claims.py` exercises every public claim in this README against the real
artifacts, in CI. A check that cannot run is reported as SKIP and never counts as a pass.

**Try it in 2 minutes** (0 API calls, no install):

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 examples/04_ai_code_verification/verify_loop.py    # 6/6 expectations, exit 0
python3 experiments/interop/identity_demo.py                # 4/4, exit 0
```

Both are deterministic and make no network calls. Neither involves a model:
the artifacts are fixed strings that stand in for model output. What they show
is what a verdict looks like and how to gate on it.

## What a verdict looks like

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

A rejected artifact never gets a hash, and a hash is only ever computed over a
canonical form, so formatting that Python ignores does not change the identity.

**Gate on `class` and `hash`, never on `ok` alone.** This is the trap:

```python
verify('{"name": "svc", "replicas": 2,}')
# {'class': 'prose', 'ok': True, 'verdict': 'non_structural'}
```

That JSON has a trailing comma. AION does not repair it and does not claim it
is JSON: it is classified honestly as prose, and prose is `ok=True`. A gate
that only checks `ok` lets a broken config through.

```python
v = verify(text)
assert v["class"] == "json", v          # it is what it claims to be
assert v["ok"] is True, v
assert v["hash"] == reviewed_hash       # and it is the version that was reviewed
```

## What it verifies, and what it does not

| Artifact class | AION verifies | AION does not |
|---|---|---|
| `python` | that it parses; normalizes it with `ast.unparse`; hashes the result | type-check, lint, or find logic bugs |
| `json` | strict parse; canonical form (sorted keys, Python's float layout) | validate it against a schema |
| `ops-json` | each operation against the `zero-ops/v1.1` contract, replayed in a throwaway store | touch your real store |
| `aion` | the module with the frozen core's parser and type checker | run it |
| `prose` | nothing structural; returns an honest `non_structural` verdict and a hash of the bytes | understand the text |
| anything | a SHA-256 identity that changes when the content changes | say which model wrote it, or who ran it |

Use it next to `mypy`, `ruff` and tests, not instead of them.

## Install

Python ≥ 3.12. Zero dependencies. MIT.

```bash
pip install https://github.com/vjzamo/aion/releases/download/v0.4.1/aion_interop-0.1.1-py3-none-any.whl
aion-interop-mcp             # MCP server over stdio — or: python3 -m aionzero.mcp_server
```

Or from a clone: `pip install .`. The sha256 of the wheel is in the
[release notes](https://github.com/vjzamo/aion/releases/tag/v0.4.1) and in the
`SHA256SUMS` file attached to it.

Verified in a fresh venv on 2026-12-11, installing from that URL: it brings in
`aionzero` and `aioncore` and nothing else, and the installed package returns the
same verdicts as the repository.

> The wheel of the earlier [v0.4.0 release](https://github.com/vjzamo/aion/releases/tag/v0.4.0)
> predates the security fixes; v0.4.1 is the corrected one.

### Use it from an MCP client

The server exposes two tools, `verify_artifact` and `canonicalize_artifact`,
and returns exactly the library's verdict. Configuration for real clients:
[EN quickstart](docs/AION_F7_MCP.en.md) · [ES](docs/AION_F7_MCP.md). It has been
run against the official MCP SDK and MCP Inspector; other clients are untested.

## Measured

Test counts are generated by running the suites into
[docs/METRICS.md](docs/METRICS.md); CI fails if a committed number stops
matching. The public claims are exercised against the real artifacts by
`python3 tools/check_claims.py` (10 checks; a check that cannot run is reported
as SKIP and never counts as a pass).

Latency of one `verify()` call, against the cheapest standard-library
equivalent (one desktop, CPython 3.14.4; full method and tables in
[benchmarks](benchmarks/ai_code_verification/README.md)):

| Workload | AION `verify` | Baseline | AION / baseline |
|---|---:|---:|---:|
| prose, 39 B | 3.85 µs | 0.44 µs (`hashlib.sha256`) | 8.7× |
| prose, 1 MB | 1.70 ms | 0.48 ms (`hashlib.sha256`) | 3.5× |
| JSON, 1 MB | 29.9 ms | 8.6 ms (`json.loads`) | 3.5× |
| Python, 100 KB | 49.5 ms | 25.0 ms (`ast.parse`) | 2.0× |

A verdict costs more than hashing because it classifies, canonicalizes and
returns a structured result. The Python workload is dominated by the parser it
delegates to. The Rust port is 4–5× faster than Python under about 2 KB. Above
that it is 2–3× slower on prose and 1.2–1.7× faster on JSON
([why](docs/PARITY_PYTHON_RUST.md)).

**There is no accuracy comparison against other tools**, because none has been
run. An earlier version of this README showed "83.3 % accuracy versus 100 % for
`ast.parse`": that came from 12 hand-written cases and was withdrawn.

## Status

**Verified:**

- Frozen core v0.4: conformance suite at 144 passed, 2 skipped; a second
  implementation in Rust matching it on 2032/2032 syntactic and 31/31 semantic
  checks.
- Mechanized proofs in Lean 4 without `sorry`: soundness (P1), delta
  commutativity (P3) and the binary round trip (7 theorems).
- Operational layer, Rust port and parity corpus: see
  [docs/METRICS.md](docs/METRICS.md).
- The frozen core is byte-identical to its tag `aion-v0.4.0-exp`.

**Not demonstrated** (measured; the contrary is not claimed):

- **A per-token cost reduction for general-purpose models.** One-shot
  generation is at a disadvantage (0.62–0.67×). The efficiency thesis was
  refuted by measurement and is closed ([ADR-015](docs/AION_DECISIONS.md)).
- **Valid operations from real models without repair:** 32.8 % against a
  pre-registered 80 % (gate Z5, FAIL).
- **An end-to-end advantage over the Python baseline with a real model:** gate
  D, not met.
- **External adoption:** gate F8 asks for at least one real external
  integration with evidence. It is open; none is documented yet.

Full evidence, both directions: [docs/AION_BENCHMARKS.md](docs/AION_BENCHMARKS.md).

## Repository

| Path | Contents |
|---|---|
| `aionzero/` | The layer you use: `intake` (verification), `ops` and `store`, `mcp_server`, `snapshot`, `attest`, `shim` |
| `aionzero-rs/` | Zero-dependency Rust port of what can be certified without Python or the core |
| `examples/` | Four reusable patterns, 0 API calls: CI gate · agent relay · audit trail · verify loop |
| `prototype/` | The research core (Python, **frozen**): parser, type checker, interpreter, serialization |
| `prototype-rs/` | Second implementation of the core (Rust) |
| `benchmarks/ai_code_verification/` | Latency against standard-library baselines |
| `tools/` | `check_claims.py`, `generate_metrics.py` |
| `experiments/` | E0–E6 and the real E1–E5 campaign (255 records) |
| `docs/` | Decisions, state, evidence, changelog |

## Reproduce the evidence

Prerequisites: `python3`, `pytest`, `cryptography`, and a Rust toolchain.
Expected counts are in [docs/METRICS.md](docs/METRICS.md).

```bash
python3 -m pytest aionzero/ -q                                   # operational layer
cd prototype && python3 -m pytest tests/ -q && cd ..             # frozen core
cd aionzero-rs && cargo test --locked && cd ..                    # Rust port + parity corpus
python3 tools/check_claims.py                                    # the public claims
```

Optional suites skip honestly when their tools are absent: the WASM sandbox
(needs `wat2wasm` and `wasmtime`) and the real-MCP-client test (needs the
`mcp` SDK); commands in [CONTRIBUTING.md](CONTRIBUTING.md).

## Documentation

- [Python ↔ Rust parity](docs/PARITY_PYTHON_RUST.md) — what the Rust port certifies, and what it refuses
- [Threat model](docs/AION_THREAT_MODEL.md) — what AION's security posture covers, item by item
- [Integration guide](docs/AION_INTEGRATION.en.md) ([ES](docs/AION_INTEGRATION.md)) — trust oracle, constrained decoding, memory with provenance
- [MCP quickstart](docs/AION_F7_MCP.en.md) ([ES](docs/AION_F7_MCP.md))
- [Decisions](docs/AION_DECISIONS.md) — ADR 001–017 · [Current state](docs/AION_CURRENT_STATE.md)
- [Changelog](CHANGELOG.md) · [full history](docs/AION_CHANGELOG.md)
- [Citation](CITATION.cff) — Citation File Format metadata for citing this repository

Most documents under `docs/` are written in Spanish. English versions exist for
this README, the MCP quickstart, the integration guide and the parity document.

## License

MIT — see [LICENSE](LICENSE). Vulnerability policy in [SECURITY.md](SECURITY.md).

Project rule: no claim without a measurement, and no gate tuned after seeing
its result.
