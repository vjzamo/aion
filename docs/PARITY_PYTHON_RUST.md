# Python ↔ Rust parity: what the Rust port certifies

Measured 2026-12-10. Source of truth: `aionzero/intake.py` (Python). Port:
`aionzero-rs/src/intake.rs`. Corpus: `aionzero-rs/tests/goldens_intake.json`,
generated from Python and never edited by hand.

## One contract, two implementations, one rule

Both implementations speak the `aion-intake/v1` contract: classify an artifact,
return a structured verdict, and give it a domain-separated SHA-256 identity
when, and only when, it verifies.

The port follows a **fail-closed** rule: it never emits a hash that has not
been verified equal to Python's. Everything it cannot certify comes back as
`Status::Unsupported`, which is not a rejection of the artifact and carries no
hash. A caller can never mistake "the port could not check this" for "this is
valid" or for "this is broken".

| Status | Meaning |
|---|---|
| `Verified` | Same class and same hash as Python, on a case covered by the corpus |
| `Rejected` | Python rejects it too; same error code (and, where it applies, the same message) |
| `Unsupported` | The port cannot certify it. Use the Python implementation |

## Coverage by artifact class

| Class | Python | Rust port | What is compared against Python |
|---|---|---|---|
| `prose` | complete | complete | class, status, hash, metadata, `canonicalize` |
| `json` | complete | complete | class, status, hash, error code, canonical bytes |
| fenced code blocks | complete | complete when every block is of a class the port certifies (`prose`, `json`); a `py`/`python` block makes the document `Unsupported` | block extraction, per-block verdict, aggregate status |
| `ops-json` | complete | two rejections only | `ops-envelope` and `bad_op`, messages byte-identical. Any other envelope → `Unsupported` (`ops-replay-requires-core`) |
| `python` | complete | classification and guard rejections | class and status only; hash → `Unsupported` (`python-ast-required`) |
| `aion` | complete | classification and guard rejections | class and status only; hash → `Unsupported` (`aion-core-required`) |
| JSON integers outside `i64` | complete | `Unsupported` | declared gap (`bigint-unsupported`) |

What "complete" costs the port for `json`: it reproduces `json.dumps` with
`sort_keys=True`, compact separators and `ensure_ascii=False`, including the
layout Python's `repr()` gives to floats (shortest digits that round-trip,
fixed or exponential notation by exponent, and even-last-digit choice on exact
ties). Rust's own float formatting differs from Python on those exact ties: 8
of 63,282 fuzzed values. The port resolves them with exact integer arithmetic
instead of trusting the standard formatter.

## How it is verified

```bash
python3 aionzero-rs/tools/gen_intake_goldens.py        # prints the corpus as JSON (from Python)
cd aionzero-rs && cargo test --test differential_intake
python3 tools/check_claims.py                          # C4: regenerates the corpus and compares
```

- **571 cases**: 132 hand-written boundary cases, 39 real model responses from
  the E5 corpus, 400 seeded random inputs. 276 are full parity (class, status,
  hash, error code, `canonicalize`), 291 are class-only, 4 are declared gaps.
- **3,720 float vectors** and **800 JSON documents** for canonical-form fuzzing.
- `tools/check_claims.py` (C4) regenerates the corpus from the current Python
  and fails if the committed file differs, so the port cannot pass against a
  contract that no longer exists.

**The check is falsifiable.** The port published before this review was
verified against 6 hand-picked cases. Run against the same 571-case corpus it
disagreed with Python on the class of 108 cases, produced a different hash on
80 of 252 comparable cases, and accepted 17 artifacts that Python rejects. The
causes were real defects, not rounding: a code heuristic broader than Python's
(any sentence with a full stop was "Python"), `null` and `NaN` treated as JSON,
`{"ops": 5}` accepted as JSON, ops envelopes accepted without the replay, and a
line-based fence extractor that did not match the regex. The first run of the
differential suite against the rewritten port failed 209 cases; it went
209 → 2 → 0 during the fix.

## Limits, disclosed

- **Not a second implementation of the language.** The port has no Python AST
  and no AION core, so it cannot hash `python` or `aion` artifacts or replay ops
  envelopes. `prototype-rs` (syntactic conformance 2032/2032 against the core)
  is a separate, frozen binary crate.
- **Lone surrogates.** A Rust `&str` is always valid UTF-8, so the raw-surrogate
  input that Python rejects as `non-utf8-text` cannot reach the port. The JSON
  escape form (`"\ud800"`) is rejected with the same code.
- **Depth.** Nesting beyond 1000 levels is rejected as `input-too-complex`, the
  same code Python returns after this review's fix; it never overflows the
  stack.
- **Messages.** The port reproduces Python's messages where they are static
  (`ops-envelope`, `bad_op`, guard rejections). It does not reproduce the
  frozen core's type-checker messages.

## Performance

From [the latency benchmark](../benchmarks/ai_code_verification/README.md)
(one desktop, CPython 3.14.4, Rust release build): the port is 4–5× faster than
Python for artifacts under about 2 KB. Above that it depends on the class: 2–3×
**slower** on prose, where its own SHA-256 dominates (written without
dependencies, criterion R1: roughly 0.26 GB/s against 2.1 GB/s for
OpenSSL-backed `hashlib`), and 1.2–1.7× faster on JSON, where Python pays most
of the cost in canonicalization. Use the port for many small artifacts or for
large JSON, or where no Python runtime is available.
