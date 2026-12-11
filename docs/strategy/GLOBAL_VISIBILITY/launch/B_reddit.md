# B — Introducción técnica para Reddit

> **PRE-PUBLICATION CHECKLIST — not published.**
> **No se pudieron verificar las reglas de los subreddits desde este entorno:**
> `old.reddit.com` devuelve una página genérica sin reglas (comprobado el
> 2026-12-11). Antes de publicar hay que leerlas a mano en:
> - <https://www.reddit.com/r/LocalLLaMA/about/rules/>
> - <https://www.reddit.com/r/MachineLearning/about/rules/>
> - <https://www.reddit.com/r/Python/about/rules/>
> - <https://www.reddit.com/r/rust/about/rules/>
>
> Comprobar además: requisitos mínimos de cuenta/karma, si el subreddit permite
> autopromoción y con qué formato, y si exige flair específico. **No se
> afirma aquí ningún requisito**: no se pudo verificar.
>
> Reglas generales de Reddit que sí aplican y no deben violarse: no voto
> solicitado, no spam, no contenido generado automáticamente presentado como
> propio.

---

## Candidate post — r/LocalLLaMA or r/MachineLearning

**Title**

    I built a zero-dependency tool that gives AI-generated artifacts a
    deterministic identity and a structural verdict

**Body**

Every time an AI writes you code or a config, you get a string. You cannot tell
later whether it is the version you reviewed, whether it parses, or what changed
between two runs.

I built AION to answer exactly that. It takes any artifact, classifies it
(`python`, `json`, `ops-json`, `aion`, `prose`), canonicalizes it, and returns a
SHA-256 hash over the canonical form plus a structured verdict. No API, no
model, zero dependencies, MIT.

The part I think is interesting for this community:

**It never repairs what it rejects.** A rejected artifact gets a code, a message
and a suggested repair — and no hash. If it repaired the input, the hash would
no longer describe the thing you handed it.

**It is honest about prose.** This is the trap:

```python
verify('{"name": "svc", "replicas": 2,}')
# {'class': 'prose', 'ok': True, 'verdict': 'non_structural'}
```

That JSON has a trailing comma. AION does not claim it is JSON and does not fix
it: it classifies it as prose, and prose is `ok=True`. So a gate that only checks
`ok` lets a broken config through. You have to gate on `class` and `hash`.

**What it is not:** it does not tell you which model wrote a text. Nothing can,
from the text alone.

Measured on one desktop, CPython 3.14.4, against the cheapest stdlib equivalent:
a 39-byte prose artifact costs 3.85 µs versus 0.44 µs for `hashlib.sha256`;
1 MB of prose 1.70 ms versus 0.48 ms. A verdict costs more than hashing because
it classifies, canonicalizes and returns structure.

There is also a Rust port and a frozen research core with Lean 4 proofs
(no `sorry`) for soundness and delta commutativity. A 571-case parity corpus
checks the two implementations agree.

What I would like criticism on: **the naming of the classes.** `ops-json` and
`aion` are self-referential and probably confusing to anyone outside the
project.

Try it without installing anything:

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 examples/04_ai_code_verification/verify_loop.py   # 6/6, exit 0
```

Honest status: not on PyPI, install is from the release wheel; tested on Linux
only; no external adoption yet (0 stars, 0 visitors as of 2026-12-11). The
repo's changelog includes the claims I had to withdraw — including an "83.3 %
accuracy" figure that came from 12 hand-written cases.

Repo: <https://github.com/vjzamo/aion>

---

## Notas de adaptación por subreddit

- **r/LocalLLaMA**: enfocar en la inferencia local y en la verificación de
  salida; quitar la parte de Lean.
- **r/MachineLearning**: enfatizar el gate pre-registrado que falló (Z5, 32.8 %
  frente a 80 %) — la comunidad valora más el gate fallido que el éxito.
- **r/Python**: enfatizar cero dependencias y la suite de 176 tests.
- **r/rust**: enfatizar el puerto sin dependencias y el corpus de paridad 571.