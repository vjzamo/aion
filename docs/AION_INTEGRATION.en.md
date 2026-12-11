# AION — Integration patterns (EN)

> Changelog XXXIV (FASE 9 slice 1). Faithful translation of the ES document — zero new claims. This document contains **only measured claims** — every figure cites its measurement (`docs/AION_CHANGELOG.md` or the `experiments/interop/` scripts that produce it). ES: [AION_INTEGRATION.md](AION_INTEGRATION.md).

## 0. What AION INTEROP is (and what it is not)

The trusted identity & verification layer for AI-generated artifacts (ADR-017): every artifact gets a verified cross-impl cryptographic hash (Python = Rust = pip = MCP), a deterministic zero-API-cost verdict (p50 = 0.324 ms measured), or an exact structured rejection with repair guidance. Never repairs. Never invents.

Honest reading (ADR-015): verified semantic substrate with a **measured** cost model — advantage in surgical modification (1.33–1.41×) and scale (2.65× with 50 defs); one-shot generation at a **disadvantage** (0.62–0.67×, thesis closed); valid ops from real models without repair: 32.8% (Z5 FAIL, pre-registered threshold); GATE D NOT MET. This document claims nothing that contradicts that reading.

## 1. Installation (measured)

Requirements: Python ≥3.12 · **zero dependencies** · MIT. Wheel with published sha256 in the [v0.4.1 Release](https://github.com/vjzamo/aion/releases/tag/v0.4.1) (installation from that URL verified in a throwaway venv on 2026-12-11, changelog XLIV; the v0.4.0 wheel predates the security fixes):

```bash
pip install https://github.com/vjzamo/aion/releases/download/v0.4.1/aion_interop-0.1.1-py3-none-any.whl
aion-interop-mcp        # MCP stdio server — or from the repo: python3 -m aionzero.mcp_server
```

## 2. Pattern: Trust oracle (verify→gate)

**Reproducible demo (exit 0, 0 API)**: `python3 experiments/interop/trust_oracle_demo.py` — honest decision layer in **three ways** over real artifacts:

| Way | Meaning | Measured case (6/6 PASS) |
|---|---|---|
| `ACCEPT` | structurally verified + hash | ex_arith → hash `2d566bee…` (cross-impl identity) · Python → hash |
| `REJECT` | structured error: code + guidance | Z5 habit `->` → `aion-syntax` + guidance · invalid ops-json → `syntax` + guidance |
| `NON_STRUCTURAL` | free text: honest hash, no feigned semantics | prose → honest classification |

- Library: `aionzero.intake.verify(text)` → `{class, ok, hash, error{code,message,repair}}` — never crashes on artifact content, never repairs (F6/ADR-016).
- Same verdict over MCP transport (library↔subprocess identity verified, XX; SLA p50 = 0.324 ms / p95 = 3.026 ms over 39 real calls, XXV).
- **Honest executor boundary**: the oracle emits verdicts; it does **not execute** artifacts. Execution (`HashStore.run` / ops `call`) is a separate, explicit step. Verifying ≠ executing.

## 3. Pattern: Constrained decoding for ops (JSON Schema) — with its measured limit

**Artifact**: `experiments/interop/zero_ops_v1_1.schema.json` (draft 2020-12) — the zero-ops/v1.1 contract made into a portable schema, **faithful** to the frozen contract (`aionzero/ops.py`), zero invented rules, measured structural quirks documented (null refs, untyped `src`, co-present hash+name: the semantic layer rejects them with structured errors — measured).

**Measured equivalence (AE1)**: `python3 experiments/interop/validate_schema.py` (exit 0) — **72 cases, 0 discrepancies** between the schema verdict and `ops.validate_op`: 43 fixtures (13 good / 24 bad / 6 quirk) + 24 candidates from the real campaign corpus + 5 envelope cases. The schema is the structural layer of the contract; **semantic** validity (src syntax, ref resolution, typecheck) belongs to `apply_ops` (shadow validation + deterministic replay).

**The measured limit (honest, non-negotiable)**: over the real corpus (`experiments/e15/results/e5_real_raw.jsonl`, G-aion-zero arm of E5-real):

- The 24 real candidates are **structurally valid 24/24** — and the G arm produced extractable ops JSON in **9/9** records with text: in that corpus the format gap was **zero**.
- Measured **semantic** validity (exact Z5 mechanism: `apply_ops` in shadow) is **7/24 (29.2%)** — consistent with Z5's 32.8% (different slice, same bottleneck): rejections are `syntax` ×14, `check:type_mismatch`, `check:unbound_var`, `check:fn_requires_call`.
- **Measured conclusion**: constrained decoding by itself **does not fix Z5** — the real bottleneck is semantic (src habits), not format. What the schema contributes, measured: (1) a machine-readable portable contract for the first time (before it was only Python code + prose), (2) drift prevention — the 0-discrepancy equivalence demonstrates the schema **is** the structural contract, (3) defense in depth (structure enforcable by any provider; semantics verified by the frozen core).
- The real semantic gate is **verification + structured repair** (intake/apply_ops errors fed back to the model — the shim does this) and the Z6-style gate with constrained decoding, **pre-registered and non-tunable** (Z6-P executed locally 2026-12-10 — changelog XXXV: verdict INOPERABLE-schema, measured limitation of the llama-cpp-python 0.3.38 provider; still open with a provider that APPLIES the schema — cloud credential pending).

**Providers (documented pattern, artifact not committed)**: OpenAI structured outputs (JSON schema) · vLLM `guided_json` · llama.cpp GBNF (conversion pending — not committed). Adaptation: draft 2020-12 → each provider's subset (e.g. `prefixItems` → tuple `items`).

## 4. Pattern: Memory with provenance (tamper-evident)

**Reproducible demo (exit 0, 0 API)**: `python3 experiments/interop/memory_provenance_demo.py` — agent memory that can be persisted, restored and audited (7/7 PASS measured):

1. Verified store: `add` ops of ground truth (`area(Circle(3.0)) = 9.0`, fixture from `test_zero_v11.py`) → 3 defs with hash.
2. Deterministic snapshot: 585 bytes, **byte-identical ×2**.
3. Intact restore: full re-verification → verified call again = 9.0 → restored snapshot ≡ original (byte-identical).
4. **2/2 tampering detected** as `snapshot:tampered`: hash manipulation (flip in `unit_defs`) and content manipulation (parseable edit → recomputed hash ≠ stored).

- **Validation without restore**: `validate_snapshot(data)` → `{valid, format, units_count, modules_count, error, message}` — checks integrity (format + cross-check of unit_defs) WITHOUT reconstructing the store. Useful for agents that want to check snapshots before loading. Never raises; returns the validation result.
- What it means for agents: nothing is accepted on trust — divergence is detected and reported with a structured code (`snapshot:tampered` / `snapshot:format` / `snapshot:malformed`).
- **Honest scope (XIII)**: integrity = re-parse + cross-check + re-typecheck — **no cryptographic signature** (tamper-evident ≠ signed); captures live state, not the history of replaced defs.

## 5. Pattern: Replay and audit

- Deterministic snapshots (XIII) + verified ops replay (shadow → deterministic replay that cannot fail) + campaign records with shas (E1–E5: 255+ authentic records, 0 dry-runs).
- Measured advantage in modification (E3, real model): diff 66.7% > regen 44.4% > zero 11.1% > delta 0% (fences).

## 6. Pattern: Attestation (in-toto Statement v1, unsigned)

**Library** (changelog XXXIX, R2 — promoter's option (a): unsigned + disclosure): `aionzero.attest.attest(text, name=None)` emits any verifiable artifact as an **in-toto Statement v1** — the industrial-language portable provenance format — with AION's verdict inside the `predicate`:

```python
from aionzero.attest import attest
st = attest(open("artifact.py").read(), name="artifact.py")
# st["_type"]                 == "https://in-toto.io/Statement/v1"
# st["subject"][0]["digest"]  == {"sha256": <PLAIN sha256 of the exact input>}
# st["predicateType"]         == "https://github.com/vjzamo/aion/attestation/aion-verdict/v1"
# st["predicate"]             == {"signed": False, "intake_version": …, "verdict": <intake.verify as-is>}
```

- **Spec fidelity** (re-verified against the primary source 2026-12-10 — `in-toto/attestation` `spec/v1`: statement.md · digest_set.md · field_types.md): `subject.digest` = **plain sha256** of the exact input (reproducible with `sha256sum`; the spec RECOMMENDS sha256 for compatibility). AION's canonical identity (domain separation over the canonical payload — NOT the sha256 of the raw content) lives in `predicate.verdict.hash`, never labeled `sha256` in the DigestSet (it would mislead consumers). For EX_ARITH: the verdict hash = published identity `2d566bee…` (the attestation anchors to the cross-impl identity; no parallel hash).
- **Honest rejections (I1)**: guard rejections (`empty`/`input-too-large`/`non-utf8-text`) → structured mirror of intake, NO statement (no fabricated digest); content rejections (`aion-syntax`…) → statement with `verdict.ok=false` + exact code. Never raises on content.
- **Determinism**: `attest` ×2 → byte-identical JSON (no wall-clock timestamp — the timestamp is the responsibility of a future signed-envelope layer/caller).
- **Honest scope (disclosed, not corrected)**: **unsigned** — bare Statement without in-toto Envelope; tamper-evident only by re-verification (stance XIII: tamper-evident ≠ signed); **in-toto tooling that requires a signed envelope will reject it** (signing policy = promoter's option (a)). **SLSA Provenance out of semantic scope**: AION does not observe builds — there are no honest `buildDefinition`/`runDetails` to fill. **No MCP tool** (`attest_artifact` = future v0.5 with selector; MCP contract frozen). Zero runtime deps (stdlib: hashlib).

## 7. Real MCP clients (measured)

Compatibility measured with **two** clients from independent stacks: official MCP SDK 2.3.0 (Python) and MCP Inspector 2.18.0 (npm/TS, headless). Tools: `verify_artifact` / `canonicalize_artifact`. Quickstarts with exact commands: [EN](AION_F7_MCP.en.md) · [ES](AION_F7_MCP.md).

## 8. What is NOT claimed (honest — ADR-015/ADR-017)

| NOT (prohibited) | Measurement that supports it |
|---|---|
| "Guaranteed token reduction" | one-shot 0.62–0.67× (disadvantage); thesis CLOSED (ADR-015) |
| "Demonstrated end-to-end advantage" | GATE D NOT MET (39 authentic calls) |
| "Models generate valid ops" | Z5 FAIL 32.8%; E5-real G semantics 7/24 (29.2%) measured |
| "Constrained decoding fixes Z5" | format gap already 9/9 met in the corpus; bottleneck = semantic (§3) |
| "Signed/unchallengeable memory" | no signature — tamper-evident by re-verification (XIII) |
| "Production-ready" | TRL≈4–5; real adoption = gate F8 (falsifiable) |
| "Signed/cryptographically verifiable attestation" | unsigned — portable format + tamper-evident by re-verification (XIII/XXXIX) |

## 9. Exact reproduction (verified commands)

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 experiments/interop/validate_schema.py         # schema≡contract equivalence — exit 0 (requires jsonschema; experiments/ only)
python3 experiments/interop/trust_oracle_demo.py       # trust oracle 6/6 — exit 0
python3 experiments/interop/memory_provenance_demo.py  # memory with provenance 7/7 — exit 0
python3 experiments/interop/identity_demo.py                 # identity demo 4/4 — exit 0
python3 -m pytest aionzero/ -q                         # expected counts: docs/METRICS.md (generated)
cd prototype && python3 -m pytest tests/ -q && cd ..   # frozen: 144 passed, 2 skipped
```