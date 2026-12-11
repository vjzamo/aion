# A — Show HN (Hacker News)

> **PRE-PUBLICATION CHECKLIST — not published.** Verified 2026-12-11 against
> <https://news.ycombinator.com/showhn.html> and
> <https://news.ycombinator.com/newsguidelines.html>:
> - The prefix "Show HN" is for something you made that others can try, and it
>   must be non-trivial and ready to use.
> - **A patch release is "too incremental"** ("Foo 1.3.1 is out"). The post must
>   be about the project, not about version 0.1.1.
> - No asking for upvotes or comments. No marketing language, no uppercase, no
>   exclamation points. No generated text. Submit the original source.
> - The submitter must be the creator and be around to discuss it.
>
> Publication requires the promoter's explicit authorization.

---

**Title**

    Show HN: AION – deterministic identity and structural verdicts for AI output

**Body**

An AI hands you a file. Later you cannot tell whether it is the version that was
reviewed, whether it is structurally valid before anything runs it, or what
changed between two versions. A filename and a timestamp answer none of those.

AION gives every artifact a deterministic identity and a verdict you can gate on.
It classifies the artifact (`python`, `json`, `ops-json`, `aion`, `prose`),
canonicalizes it, and returns a SHA-256 identity over the canonical form plus a
structured verdict. No API, no model, zero dependencies.

Three design decisions that shape everything else:

- **It never repairs.** A rejected artifact gets a structured rejection
  (code, message, suggested repair) and **no hash**. Repairing would change the
  identity of the thing you were trying to verify.
- **The verdict is fail-closed.** The Rust port returns `Unsupported` rather
  than a hash it cannot verify.
- **It says what it cannot do.** It does not tell you which model wrote a text.
  Nothing can, from the text alone, and it does not pretend to.

The trap it is designed around: a JSON config with a trailing comma is not
rejected as JSON. It is honestly classified as `prose`, and prose is `ok=True`.
A gate that only checks `ok` lets a broken config through, so you gate on
`class` and `hash`.

Try it (no install, no API calls, deterministic):

    git clone https://github.com/vjzamo/aion && cd aion
    python3 examples/04_ai_code_verification/verify_loop.py   # 6/6, exit 0

Measured, one desktop, CPython 3.14.4 — `verify()` against the cheapest
standard-library equivalent: prose 39 B 3.85 µs vs `hashlib.sha256` 0.44 µs;
prose 1 MB 1.70 ms vs 0.48 ms; JSON 1 MB 29.9 ms vs `json.loads` 8.6 ms;
Python 100 KB 49.5 ms vs `ast.parse` 25.0 ms. A verdict costs more than hashing
because it classifies, canonicalizes and returns a structured result.

What is verified: 176 + 1 skipped tests in the operational layer, 144 + 2
skipped in a frozen research core, 68 in the Rust port, a 571-case Python↔Rust
parity corpus, mechanized Lean 4 proofs (no `sorry`) for soundness, delta
commutativity and the binary round trip. Every public claim in the README is
exercised against the real artifacts in CI, and a claim that cannot be checked
is reported as SKIP, never as a pass.

What is not verified, stated plainly:

- No accuracy comparison against any other tool. An earlier version of the
  README claimed "83.3 % accuracy vs 100 % for `ast.parse`"; that came from 12
  hand-written cases and was withdrawn.
- The efficiency thesis (that constrained decoding saves tokens for
  general-purpose models) was measured and refuted: one-shot generation is at
  0.62–0.67×.
- Valid operations from real models without repair: 32.8 % against a
  pre-registered gate of 80 %. The gate failed and is reported as failed.
- Tested on Linux x86-64 with CPython 3.14.4 (local) and 3.12 (CI). No
  Windows, no macOS, no concurrent load.
- Not on PyPI. Install is from the release wheel:
  `pip install https://github.com/vjzamo/aion/releases/download/v0.4.1/aion_interop-0.1.1-py3-none-any.whl`
- No external adoption yet: 0 stars, 0 forks, 0 unique visitors as of
  2026-12-11. That is the honest starting point.

Repo: <https://github.com/vjzamo/aion> · MIT · docs, threat model and the full
changelog (including the withdrawn claims) are in the repository.