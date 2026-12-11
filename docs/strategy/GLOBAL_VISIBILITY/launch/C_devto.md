# C — Artículo técnico para Dev.to

> **PRE-PUBLICATION CHECKLIST — not published.** Dev.to permite autopromoción;
> no se verificó su política desde este entorno (2026-12-11). Comprobar antes de
> publicar: <https://dev.to/dashboard/settings> y las normas de la comunidad a
> la que se envía. No se afirma nada sobre ella.
>
> Sugerencia: publicar con URL canónica propia y enlazar el repositorio como
> fuente, no como destino de tráfico.

---

**Title**

    Verifying AI output without trusting the model: identity, structure, and the
    fail-closed rule

**Tags**: `python`, `rust`, `ai`, `security`, `opensource`

---

## The problem nobody shipped a tool for

An AI gives you a file. Six hours later you need to know three things:

1. Is this the version that was reviewed?
2. Is it structurally valid before anything runs it?
3. What changed between the two versions?

A filename and a timestamp answer none of them. A content hash answers the
first, a parser answers the second, and a hash comparison answers the third.

Most tooling in this space does one of two things: it **restricts generation**
(so the output cannot be invalid), or it **validates and repairs** (so the
output becomes valid). Neither gives you a stable identity for the artifact you
actually received.

## What AION does instead

AION takes an artifact and returns a verdict:

```python
from aionzero.intake import verify

verify("def square(i):\n    return i * i\n")
# {'class': 'python', 'ok': True,
#  'hash': '82773781d2ea7fe4bb79861f7a99ecfd63c81135359243e13554a8df297efcce',
#  'canonical_bytes': 31, 'metadata': {'defs': ['square'], 'imports': []}}
```

It classifies the artifact (`python`, `json`, `ops-json`, `aion`, `prose`),
canonicalizes it, and computes a SHA-256 identity **over the canonical form**.
Formatting that the language ignores does not change the identity.

### Three rules that matter

**1. It never repairs.** A rejected artifact gets a structured rejection — code,
message, suggested repair — and no hash:

```python
verify("def broken(:\n    pass\n")
# {'class': 'python', 'ok': False,
#  'error': {'code': 'python-syntax', 'message': 'SyntaxError línea 1: invalid syntax',
#            'repair': 'corregir la sintaxis señalada; …'}}
```

If it repaired the input, the hash would describe something other than what you
handed it.

**2. The verdict is fail-closed.** The Rust port returns `Unsupported` rather
than a hash it cannot verify. An unverifiable answer is never dressed up as a
verified one.

**3. It classifies honestly, including when the honest answer is "I don't know
structurally".** This is the trap the whole design is built around:

```python
verify('{"name": "svc", "replicas": 2,}')
# {'class': 'prose', 'ok': True, 'verdict': 'non_structural'}
```

That JSON has a trailing comma. AION does not claim it is JSON, and it does not
fix it. It is prose, and prose is `ok=True`. **A gate that only checks `ok`
lets a broken config through.** The correct gate is:

```python
v = verify(text)
assert v["class"] == "json", v          # it is what it claims to be
assert v["ok"] is True, v
assert v["hash"] == reviewed_hash       # and it is the version that was reviewed
```

## What it is not

It does not tell you which model produced a text. Nothing can, from the text
alone, and claiming otherwise is the single most common mistake in this space.

It does not type-check, lint, or find logic bugs. Use it next to `mypy`, `ruff`
and your tests, not instead of them.

## Measured, not asserted

One desktop, CPython 3.14.4. `verify()` against the cheapest standard-library
equivalent:

| Workload | AION | Baseline | Ratio |
|---|---:|---:|---:|
| prose, 39 B | 3.85 µs | 0.44 µs (`hashlib.sha256`) | 8.7× |
| prose, 1 MB | 1.70 ms | 0.48 ms | 3.5× |
| JSON, 1 MB | 29.9 ms | 8.6 ms (`json.loads`) | 3.5× |
| Python, 100 KB | 49.5 ms | 25.0 ms (`ast.parse`) | 2.0× |

A verdict costs more than hashing because it classifies, canonicalizes and
returns structure. The Python workload is dominated by the parser it delegates
to.

### The claim that was withdrawn

An earlier version of the project's README claimed *"83.3 % accuracy versus
100 % for `ast.parse`"*. That number came from 12 hand-written cases. It was
withdrawn and the withdrawal is documented in the repository's changelog.

Two other gates were pre-registered before the code was written, and both
**failed**:

- A per-token cost reduction for general-purpose models: one-shot generation
  measured at 0.62–0.67×. The efficiency thesis was refuted.
- Valid operations from real models without repair: 32.8 % against a
  pre-registered gate of 80 %.

Reporting the failed gates is the reason the passing ones mean anything.

## Evidence, not vibes

- 176 passed + 1 skipped (operational layer)
- 144 passed + 2 skipped (frozen research core, byte-identical to its tag)
- 68 passed (Rust port)
- 571-case Python↔Rust parity corpus
- Mechanized Lean 4 proofs without `sorry`: soundness, delta commutativity,
  binary round trip
- 10 public claims exercised against the real artifacts in CI; a claim that
  cannot be checked is a SKIP and never counts as a pass

## Try it

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 examples/04_ai_code_verification/verify_loop.py   # 6/6, exit 0
```

Zero dependencies, MIT. Not on PyPI yet; install from the release wheel:

```bash
pip install https://github.com/vjzamo/aion/releases/download/v0.4.1/aion_interop-0.1.1-py3-none-any.whl
```

Repository: <https://github.com/vjzamo/aion>