# E — Introducción para GitHub Discussions

> **PRE-PUBLICATION CHECKLIST — not published, y además bloqueado.**
> **Discussions está DESACTIVADO en `vjzamo/aion`** (medido el 2026-12-11 vía
> `gh api repos/vjzamo/aion` → `has_discussions: false`). Activarlo es una
> decisión del promotor: Settings → Features → Discussions.
>
> Este material queda preparado para el momento en que se active. No se puede
> publicar antes.

---

## Título propuesto

    Welcome: what AION is, what it is not, and how to test it in 2 minutes

## Cuerpo

### What this is

AION gives every artifact an AI hands you a deterministic identity and a
structural verdict you can gate on.

- **Identity**: SHA-256 over the canonical form of the artifact. The same text
  gives the same hash on every run, in the Python library, over MCP and in the
  Rust port.
- **Verdict**: a structured answer about whether the artifact is what it claims
  to be, with a code, a message and a suggested repair when it is not.

Zero dependencies. MIT. No API, no model.

### What this is not

- It does **not** tell you which model produced a text. Nothing can, from the
  text alone.
- It does **not** type-check, lint, or find logic bugs. Use it next to `mypy`,
  `ruff` and your tests.
- It does **not** repair what it rejects. A rejected artifact gets a structured
  rejection and **no hash**.

### The one trap to know about

```python
verify('{"name": "svc", "replicas": 2,}')
# {'class': 'prose', 'ok': True, 'verdict': 'non_structural'}
```

That JSON has a trailing comma. AION classifies it honestly as prose, and prose
is `ok=True`. **A gate that only checks `ok` lets a broken config through.**
Gate on `class` and `hash`:

```python
v = verify(text)
assert v["class"] == "json", v
assert v["ok"] is True, v
assert v["hash"] == reviewed_hash
```

### Test it in 2 minutes (no install, no API calls)

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 examples/04_ai_code_verification/verify_loop.py   # 6/6, exit 0
python3 experiments/interop/identity_demo.py               # 4/4, exit 0
```

### Where to start reading

| Question | Document |
|---|---|
| What does it verify, and what does it refuse? | [README](https://github.com/vjzamo/aion#what-it-verifies-and-what-it-does-not) |
| How do I use it from an MCP client? | [MCP quickstart](https://github.com/vjzamo/aion/blob/master/docs/AION_F7_MCP.en.md) |
| How do I integrate it as a trust oracle? | [Integration guide](https://github.com/vjzamo/aion/blob/master/docs/AION_INTEGRATION.en.md) |
| What are the known limits? | [Benchmarks](https://github.com/vjzamo/aion/blob/master/docs/AION_BENCHMARKS.md) |
| What has been withdrawn and why? | [Changelog](https://github.com/vjzamo/aion/blob/master/docs/AION_CHANGELOG.md) |
| What is the security posture? | [Threat model](https://github.com/vjzamo/aion/blob/master/docs/AION_THREAT_MODEL.md) |

### Honest status

- Verified: 176 + 1 skipped tests, 144 + 2 skipped in the frozen core, 68 in
  Rust, a 571-case parity corpus, Lean 4 proofs without `sorry`.
- Not on PyPI. Install from the release wheel.
- Tested on Linux x86-64 only.
- **No external adoption yet.** This is the first public introduction.

If something in the README or the docs is unclear or wrong, open an issue — that
is the most useful thing you can do for the project right now.