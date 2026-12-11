# AION — baseline facts for the visibility campaign

Queried 2026-12-11 between 07:05 and 07:10 UTC, from the repository
<https://github.com/vjzamo/aion> and its APIs. Everything below was read from the
repository or its APIs in this session. Research documents in this folder must
treat these as the only authoritative facts about AION.

## What AION is

AION INTEROP is a zero-runtime-dependency Python package (`aionzero`, distribution
name `aion-interop`, version 0.1.1, MIT licence) with a zero-dependency Rust port
of a verified subset, on top of a frozen research core.

- **Verification and identity of AI-generated artifacts.** `verify(text)` classifies
  the artifact (`python`, `json`, `ops-json`, `aion`, `prose`), builds a canonical
  form, returns a domain-separated SHA-256 identity and a structured verdict, or a
  structured rejection with a code, a message and a repair hint. It never repairs
  the artifact and never executes it. `canonicalize(text)` returns the canonical
  form. The same text gives the same hash across processes, in Python, over MCP and
  in the Rust port for the classes it certifies.
- **MCP server over stdio** (`aion-interop-mcp`, or `python3 -m aionzero.mcp_server`)
  exposing two tools: `verify_artifact` and `canonicalize_artifact`. Run against the
  official MCP SDK 2.3.0 and MCP Inspector 2.18.0 on 2026-12-09; other clients
  untested.
- **AION ZERO store**: a cumulative store driven by a JSON operation protocol
  (`zero-ops/v1.1`) with deterministic expansion from a content hash back to code,
  served by an OpenAI-compatible local HTTP shim (`python3 -m aionzero.shim`).
- **Unsigned in-toto Statement v1 attestation** (`aionzero.attest`) and
  tamper-evident snapshots.
- **Research core** (frozen at tag `aion-v0.4.0-exp`): the AION language v0.4, a
  second implementation in Rust, and mechanized proofs in Lean 4.

## What AION does not do

- It does not tell which model produced a text. It proves the identity of content.
- For Python it checks that the source parses; it does not type-check, lint, or
  find logic bugs. For JSON it does not validate against a schema.
- Attestations are not signed.
- No guaranteed token saving: the efficiency thesis for general-purpose models was
  refuted by measurement (one-shot generation at 0.62–0.67×). Valid operations from
  real models without repair measured 32.8% against a pre-registered 80% (gate Z5,
  not met). No end-to-end advantage over a Python baseline with a real model (gate
  D, not met).
- No accuracy comparison against other tools has ever been run.

## Measured state (release v0.4.1, commit 7e038f9)

| Item | Value |
|---|---|
| Python suite (`aionzero`) | 176 passed, 1 skipped (the skipped test needs the official MCP SDK) |
| Frozen core conformance | 144 passed, 2 skipped |
| Rust port (`aionzero-rs`) | 68 passed, zero dependencies |
| Python↔Rust parity corpus | 571 cases: 276 full parity, 291 class-only, 4 declared gaps |
| Public claims checked in CI | 10 of 10, strict mode (a skipped check fails) |
| CI | 5 jobs green on every push |
| Verdict latency (one Linux desktop, CPython 3.14.4) | 3.85 µs for 39 bytes of prose (bare `sha256`: 0.44 µs) · 1.70 ms for 1 MB of prose · 29.9 ms for 1 MB of JSON · 49.5 ms for 100 KB of Python (`ast.parse` alone: 25 ms) |
| MCP call latency | p50 0.32 ms over 39 real artifacts (scales with artifact size) |
| Rust port vs Python | 4–5× faster under 2 KB; 2–3× slower on large prose; 1.2–1.7× faster on large JSON |

## Platforms and versions actually tested

- Linux x86-64 only. CPython 3.14.4 locally and CPython 3.12 in CI.
- Installation from the release URL verified only on Linux with CPython 3.14.4.
- Not tested: Windows, macOS, other interpreters, CPython 3.13, concurrent load.
- The local HTTP shim was checked with the project's own tests and `curl`; not
  with a pentest, and not with real browsers.

## Distribution

- Release <https://github.com/vjzamo/aion/releases/tag/v0.4.1> (published
  2026-12-11T06:55Z, marked latest): `aion_interop-0.1.1-py3-none-any.whl`
  (sha256 `377663c35c43ec30009f66ae12a4d9f7f3e8a0b205cf675de59fb5ad3065f7e2`) and
  `SHA256SUMS`.
- Install: `pip install https://github.com/vjzamo/aion/releases/download/v0.4.1/aion_interop-0.1.1-py3-none-any.whl`
- **Not on PyPI.** The name `aion-interop` and the version have not been registered.

## Adoption and visibility (queried 2026-12-11T07:07Z)

| Metric | Value | Classification |
|---|---|---|
| Repository age | created 2026-12-10T09:21Z (about 22 hours) | — |
| Stars · forks · watchers | 0 · 0 · 0 | available, zero |
| Open issues and pull requests | 0 | available, zero |
| Views, last 14 days | 0 total, 0 unique visitors | available, zero |
| Clones, last 14 days | 0 total, 0 unique cloners | available, zero |
| Referring sites · popular paths | empty lists | available, zero |
| Downloads of the v0.4.1 wheel | 2 | consistent with the release verification itself |
| GitHub Discussions | disabled | — |
| Community profile health | 100% | — |
| Commits | about 127 | — |
| Contributors shown by GitHub | 0 — confirmed cause: the e-mail used in the commits is not linked to the GitHub account, so the commits are not attributed. Fixing it is a user decision (changing the commit identity rewrites history). | available, zero |
| External integrations documented | 0 (adoption gate F8 open) | — |
| Languages by size | Python 701 KB · Rust 233 KB · Lean 50 KB · WebAssembly 3.6 KB | — |

## Repository security settings (as of 2026-12-11)

- Private vulnerability reporting: enabled (2026-12-10).
- Secret scanning and push protection: enabled. Non-provider secret patterns: not
  enabled (the API accepts the request but does not apply it).
- Dependabot alerts: enabled (2026-12-10); automatic security updates: disabled.
