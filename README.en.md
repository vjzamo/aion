# AION — AI-Native Programming Language & Universal AI Execution Infrastructure

[ES](README.md) · **EN**

[![CI](https://github.com/vjzamo/aion/actions/workflows/ci.yml/badge.svg)](https://github.com/vjzamo/aion/actions/workflows/ci.yml) · [![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE) · [![Python ≥3.12](https://img.shields.io/badge/python-3.12%2B-blue)](pyproject.toml) · [![dependencies: zero](https://img.shields.io/badge/dependencies-zero-brightgreen)](pyproject.toml)

**The problem (30 seconds)**: when an AI generates code, today you cannot prove which AI generated what, whether it is canonical, or whether it matches what was reviewed. **AION INTEROP** is the usable front door today: verified cross-impl cryptographic identity (Python = Rust = pip = MCP), a deterministic zero-API-cost verdict (p50 = 0.324 ms measured), or an exact structured rejection with repair guidance — it never repairs, never invents. The language research (core v0.4, frozen as evidence) lives in `docs/`.

> **The trusted identity & verification layer for AI-generated artifacts** (ADR-017): every artifact gets a verified cross-impl cryptographic hash (Python = Rust = pip = MCP), a deterministic zero-API-cost verdict (p50 = 0.324 ms measured), or an exact structured rejection with repair guidance — verification never repairs and never hallucinates (100% local deterministic computation). Reproducible 2-minute demo: `python3 experiments/interop/f8_demo.py` (0 API calls).

> Project governed by `prompt` (master directive). Status: **M0–M4 completed — 2026-12-09**: validation campaign E1–E5 executed with a real credential (255 authentic records, 0 dry-runs); gates measured and **ADR-015 adopted** — it closes the efficiency-vs-Python thesis for general-purpose LLMs (refuted by measurement) and repositions AION toward its verified assets: frozen core v0.4 (conformance 144+2skip, Lean P1/P3 without `sorry`, Rust 2032/2032 + 31/31) and the deterministic operational layer `aionzero/` (123 tests: 122 + 1 measured real-MCP-client compatibility via the official SDK — honest skip without it; verified relay, verification at zero API cost; Rust port slice 1 with differential verification).

## Quick install (MCP interop layer)

Requirements: Python ≥3.12 · **zero dependencies** · MIT. Wheel with published sha256 in the [v0.4.0 Release](https://github.com/vjzamo/aion/releases/tag/v0.4.0) (installation from that URL verified):

```bash
pip install https://github.com/vjzamo/aion/releases/download/v0.4.0/aion_interop-0.1.0-py3-none-any.whl
aion-interop-mcp        # MCP stdio server — or from the repo: python3 -m aionzero.mcp_server
```

### Verify it in 2 minutes (0 API calls)

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 experiments/interop/f8_demo.py   # demo 4/4 · 0 API calls · exit 0
python3 -m aionzero.mcp_server           # MCP stdio server (zero dependencies)
```

Real MCP client configuration (official SDK 2.3.0 and MCP Inspector 2.18.0 measured): [EN quickstart](docs/AION_F7_MCP.en.md) · [ES](docs/AION_F7_MCP.md) · reproducible 2-minute demo (0 API calls): `python3 experiments/interop/f8_demo.py` · measured integration patterns (trust oracle · constrained decoding · memory with provenance): [docs/AION_INTEGRATION.en.md](docs/AION_INTEGRATION.en.md) / [ES](docs/AION_INTEGRATION.md).

## What is AION (thesis in one sentence)
A **semantically canonical, content-addressed substrate** with **dual text/binary serialization** of identical semantics, a **delta and task protocol between agents**, and an **isolated, measured runtime** — where effects and capabilities are the same mechanism, and where every error, contract and task is a typed value of the language. Designed exclusively so that AIs can program, understand, modify and verify software at minimal total cost (tokens × reliability) and independent of vendors.

## Structure
| Path | Contents |
|---|---|
| `prompt` | Original master directive (intact) |
| `docs/` | Continuity system: `AION_MASTER_SPEC`, `AION_DECISIONS` (ADRs 001–017), `AION_CURRENT_STATE`, `AION_NEXT_ACTIONS`, `AION_BENCHMARKS`, phase 5.2–5.4 reports + activation runbook, … |
| `fase1-investigacion/` | The 12 deliverables of FASE 1 (spec §22): 01 limitations · 02 matrix · 03 ten architectures · 04 candidate · 05 representation · 06 token model · 07 interoperability · 08 compilation/execution · 09 experimentation · 10 roadmap · 11 continuity gates · 12 self-critique |
| `estado-del-arte/fuentes.md` | Verified external sources (dated) |
| `experiments/` | E0 (static baseline, measured) · E6 (T↔B fuzzing, 500k PASS) · `e15/` (real E1–E5 campaign: 255 records) · `zero/` (gates Z1–Z5) · `.venv` |
| `prototype/` | aion-core v0.4 (Python, **FROZEN** — tag `aion-v0.4.0-exp`): parser, typechecker, interpreter, B serialization, deltas, agentic layer; `tests/` conformance 144+2skip; `tools/` |
| `prototype-rs/` | Second implementation (Rust): syntactic conformance 2032/2032 + semantic 31/31 vs Python |
| `aionzero/` | AION ZERO operational layer (ADR-014): cumulative store + ops zero-ops/v1.1 (ADT `$c`) + deterministic expansion + CBOR↔JSON interop + snapshots (`aionzero-snapshot/v1`) + OpenAI-compatible shim with telemetry + canonical intake/verification of AI artifacts (`intake`, ADR-016 F6) + stdio MCP server (`mcp_server`, F7 slice 1 — quickstart EN: `docs/AION_F7_MCP.en.md` · ES: `docs/AION_F7_MCP.md`; measured compatibility with official MCP SDK 2.3.0 and MCP Inspector 2.18.0; pip-installable, wheel verified locally) — 123 tests (122 + 1 optional real-client test) |
| `aionzero-rs/` | Rust port of the ZERO layer, slice 1 (changelog XV): ops v1.1 contract + deterministic cumulativo + strict JSON parser — ZERO external dependencies, 13/13 tests with differential verification against goldens from the frozen Python implementation |
| `examples/` | reusable integration patterns (changelog XXXVIII, R4): CI gate for AI-generated code · agent relay with provenance · JSONL audit trail — 0 API calls, deterministic, CI-verified (`examples` job) |

## Where to look first
1. `docs/AION_CURRENT_STATE.md` — the real state today.
2. `docs/AION_DECISIONS.md` — ADR-015 (current direction) and the rest of the ADRs.
3. `docs/AION_PHASE_5_4_REPORT.md` §5 — verdicts of the gates measured in the real campaign.
4. `docs/AION_NEXT_ACTIONS.md` — repositioning backlog (to be prioritized by the promoter).
5. `docs/AION_INTEGRATION.en.md` — measured integration patterns (trust oracle, constrained decoding, memory with provenance).

## Measured evidence: what AION demonstrates — and what it does not

The project's golden rule is that **no claim without measurement**. Summary of the measured state (full evidence in `docs/AION_BENCHMARKS.md`, ADR-015 in `docs/AION_DECISIONS.md` and `docs/AION_CHANGELOG.md`):

**Verified (mechanically or by real measurement):**
- Frozen core v0.4: syntactic conformance 144+2skip; second implementation (Rust) 2032/2032 + semantic 31/31 vs Python.
- Mechanized proofs in Lean 4 without `sorry`: P1 (soundness), P3 (delta commutativity) and the B-fragment of the round-trip (7 theorems).
- Deterministic ZERO layer with expansion verified at zero API cost: measured advantage in **surgical modification** (1.33–1.41×), **life-cycle** (1.08–1.16×), **composition** (1.08–1.15×) and **scale** (1.58× with 10 defs → 2.65× with 50 — it grows with module size).
- Effects sandboxing behind a WASM boundary with an ABI gated by capabilities (3 effects; structural denial).

**NOT demonstrated (honest, measured — the contrary is not claimed):**
- **Guaranteed per-token cost reduction for any AI**: one-shot generation is at a **disadvantage** (0.62–0.67× — the contract overhead does not amortize on greenfield) and the cost floor is O(schemas + delta), not zero.
- Valid ops by real models without repair ≥80%: **measured 32.8%** (GATE Z5 FAIL — pre-registered threshold, not tuned after the result).
- End-to-end advantage demonstrated over the Python baseline with a real model: **GATE D NOT MET** (39 authentic calls, E1–E5 campaign closed with 255+ real records).

**Honest reading**: AION is a verified semantic substrate with a deterministic operational layer whose cost model is **measured** (advantageous in surgical modification of existing code, with an advantage that grows at scale) — not a guaranteed "universal multiplier of AIs". The repository publishes both sides of the evidence: that is its engineering edge, not a contradiction.

## Reproduce the evidence

Prerequisites: `python3` + `pytest` + `cryptography`, and a Rust toolchain (`cargo`). (`cryptography` is required for published-baseline parity: without it, `test_delta_v2` skips honestly and the suite reports 143+3 instead of 144+2 — parity verified under Python 3.12 and 3.14, changelog XXII.) The WASM sandbox is optional (requires WABT `wat2wasm` and `wasmtime` in an external venv — see `prototype/sandbox/README.md`; without them, its tests skip honestly). The real-MCP-client test is also optional (requires the `mcp` SDK in an external venv — command 5; it skips honestly without it). All commands were run in a fresh pass on 2026-12-09:

```bash
# 1) FROZEN conformance suite — core v0.4 (expected: 144 passed, 2 skipped)
cd prototype && python3 -m pytest tests/ -q && cd ..

# 2) AION ZERO operational layer (expected: 122 passed, 1 skipped — the real-MCP-client test is optional; see #5)
python3 -m pytest aionzero/ -q

# 3) Rust port with differential goldens (expected: 13 passed; zero external deps)
cd aionzero-rs && cargo test --locked && cd ..

# 4) WASM sandbox (optional, expected: 16 passed)
python3 -m venv ~/.cache/aion-sandbox/venv
~/.cache/aion-sandbox/venv/bin/pip install wasmtime pytest
~/.cache/aion-sandbox/venv/bin/python -m pytest prototype/sandbox/tests -q

# 5) Real MCP client with the official SDK (optional, expected: 1 passed; skips honestly without the SDK)
python3 -m venv ~/.cache/aion-mcp/venv
~/.cache/aion-mcp/venv/bin/pip install mcp pytest
~/.cache/aion-mcp/venv/bin/python -m pytest aionzero/test_mcp_real_client.py -q
```

## License and CI

- **MIT** (see `LICENSE`) · vulnerability policy in `SECURITY.md`.
- CI (`.github/workflows/ci.yml`): on every push it runs the frozen conformance suite, the `aionzero/` suite and the Rust differential tests (`cargo test` over goldens generated from the frozen Python implementation).

## Golden rules of the project
No invented results · no benchmarks without scripts+logs · mandatory classification [E)xisting/[A)daptation/[I)nnovation/[X)perimental · phases with objective gates G1–G4 that can **cancel** the project · no phase closes without passing its tests.