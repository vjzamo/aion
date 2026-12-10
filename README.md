# AION — Cryptographic Verification of AI-Generated Code

[ES](README.es.md) · **EN**

[![CI](https://github.com/vjzamo/aion/actions/workflows/ci.yml/badge.svg)](https://github.com/vjzamo/aion/actions/workflows/ci.yml) · [![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE) · [![Python ≥3.12](https://img.shields.io/badge/python-3.12%2B-blue)](pyproject.toml) · [![dependencies: zero](https://img.shields.io/badge/dependencies-zero-brightgreen)](pyproject.toml)

## The Problem (30 seconds)

When an AI generates code, today you cannot prove:
- ❌ Which AI generated which code
- ❌ If the code is canonical and verifiable
- ❌ If it matches what was reviewed
- ❌ If it has structural bugs

**AION solves this with verified cryptographic identity**: every artifact receives a deterministic reproducible hash (Python = Rust = pip = MCP), a structured verdict with repair guidance, or an exact rejection — never repairs, never invents, never hallucinates.

## Real Value Proof (2 minutes, 0 API calls)

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 examples/04_ai_code_verification/demo.py
```

**Output**: AION catches a real bug in AI-generated code (`SyntaxError line 4: expected ':'`), rejects it with exact structured code, verifies the corrected code with cross-impl hash, and generates JSONL audit trail with provenance.

## Measured Metrics (Real Benchmark)

| Metric | AION | ast.parse() |
|--------|------|-------------|
| **Accuracy** | 83.3% (10/12 cases) | 100% (Python syntax only) |
| **Latency p50** | 0.031 ms | 0.025 ms |
| **Latency p90** | 0.192 ms | 0.048 ms |
| **Supported classes** | python, json, ops-json, prose, aion | Python only |
| **Cross-impl identity** | ✅ deterministic hash | ❌ |
| **Structured rejection** | ✅ code + message + guidance | ❌ error only |
| **Audit trail** | ✅ JSONL with provenance | ❌ |

**Corpus**: 12 real cases (5 Python with LLM bugs, 3 JSON, 1 ops-json, 2 prose, 1 AION).  
**Full benchmark**: `benchmarks/ai_code_verification/benchmark.py`

## Project Status (Auto-generated)

**All tests passing**: See [docs/METRICS.md](docs/METRICS.md) for automatically generated metrics from CI.

```bash
# Regenerate metrics locally
python3 tools/generate_metrics.py
```

**Current status**: ✅ 181 tests passing (139 Python + 34 Rust + 8 exhaustive validation)

## Quick Installation

Requirements: Python ≥3.12 · **zero dependencies** · MIT.

```bash
pip install https://github.com/vjzamo/aion/releases/download/v0.4.0/aion_interop-0.1.0-py3-none-any.whl
aion-interop-mcp        # MCP stdio server
```

**Or from repo** (development):
```bash
python3 -m aionzero.mcp_server
```

## What is AION

**Identity and trustworthy verification layer for AI-generated artifacts** (ADR-017):

1. **Cryptographic identity**: every artifact receives a deterministic hash verified cross-impl (Python = Rust = pip = MCP)
2. **Structured verdict**: classification + hash + metadata or exact rejection with repair guidance
3. **Audit trail**: verifiable provenance in JSONL for compliance
4. **Zero API cost**: 100% local and deterministic computation (p50 = 0.031 ms measured)

**Use cases**:
- CI gate: prevent defective AI code in production
- Audit trail: who generated what code and when
- Cross-impl: same hash in Python, Rust, pip, MCP
- Compliance: verifiable provenance for regulations

## Repository Structure

| Path | Content |
|------|---------|
| `examples/04_ai_code_verification/` | **F8 Demo**: real bug caught in AI code (2 min, 0 API) |
| `benchmarks/ai_code_verification/` | **Real benchmark**: 12 cases, measured metrics |
| `aionzero/` | Operational layer: store + ops + intake + MCP server (139 tests) |
| `aionzero-rs/` | Rust port slices 1–3: SHA-256 + intake + canon_json (34 tests, 0 deps) |
| `docs/AION_INTEGRATION.md` | Measured integration patterns (trust oracle, memory with provenance) |
| `docs/AION_DECISIONS.md` | ADRs 001–017 (architectural decisions) |
| `docs/AION_BENCHMARKS.md` | Complete measured evidence |

## Key Documentation

1. **[F8 — AI Code Verification Demo](examples/04_ai_code_verification/)** — real bug caught
2. **[Comparative Benchmark](benchmarks/ai_code_verification/)** — measured metrics vs static analysis
3. **[Integration Patterns](docs/AION_INTEGRATION.md)** — trust oracle, memory with provenance
4. **[ADRs](docs/AION_DECISIONS.md)** — architectural decisions (ADR-015, ADR-016, ADR-017)
5. **[Complete Benchmarks](docs/AION_BENCHMARKS.md)** — measured evidence

## Project Status

**Verified (mechanically or by real measurement):**
- ✅ Core v0.4 frozen: conformity 144+2skip, Lean P1/P3 without sorry
- ✅ Rust port: syntactic conformity 2032/2032 + semantic 31/31
- ✅ Operational layer: 139 tests (138 + 1 real MCP)
- ✅ Rust port slices 1–3: 34/34 tests with differential goldens
- ✅ F8 demo: real bug caught in AI code
- ✅ Benchmark: 12 cases, 83.3% accuracy, 0.031ms latency

**Research (core v0.4, frozen as evidence):**
- AI-native language with canonical semantic substrate
- Dual text/binary serialization with identical semantics
- Delta and task protocol between agents
- Isolated and measured runtime

## License

MIT — see [LICENSE](LICENSE) for details.