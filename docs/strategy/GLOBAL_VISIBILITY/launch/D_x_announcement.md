# D — Anuncio para X

> **PRE-PUBLICATION CHECKLIST — not published.** No se verificó la política de
> X desde este entorno. Publicar solo con autorización del promotor.
> Restricciones que sí aplican y no se deben violar: no inventar métricas,
> testimonios, logos de empresas ni integraciones.

---

## Post único (≤ 280 caracteres)

```
AION: identidad determinista y veredicto estructural para artefactos de IA.

Claude/GPT te dan un fichero. ¿Es la versión revisada? ¿Parsea? ¿Qué cambió?

SHA-256 sobre forma canónica + veredicto. Cero deps. Nunca repara.

github.com/vjzamo/aion
```

## Variante en inglés (recomendada para alcance internacional)

```
AION: deterministic identity + structural verdict for AI artifacts.

An AI hands you a file. Is it the reviewed version? Does it parse? What changed?

SHA-256 over the canonical form + a verdict you can gate on. Zero deps.
Never repairs what it rejects.

github.com/vjzamo/aion
```

## Thread (4 posts)

**1/5**

```
Every AI tool hands you a string. None of them tell you:

— is this the version that was reviewed?
— is it structurally valid before you run it?
— what changed between the two versions?

A filename and a timestamp answer none of those. AION does.
```

**2/5**

```
How it works: classify (python/json/ops-json/aion/prose) → canonicalize →
SHA-256 over the canonical form → structured verdict.

The same text gives the same hash on every run, in Python, over MCP and in Rust.
No API. No model. Zero dependencies.
```

**3/5**

```
The trap it is built around:

verify('{"replicas": 2,}')  →  class: prose, ok: True

A trailing comma. AION does not call it JSON and does not fix it.
A gate that only checks `ok` lets a broken config through.
Gate on class + hash, never on ok alone.
```

**4/5**

```
What it does NOT do: tell you which model wrote a text.
Nothing can, from the text alone.

And an earlier version of our README claimed "83.3% accuracy".
That came from 12 hand-written cases. We withdrew it.
The changelog says so.
```

**5/5**

```
Try it, no install, no API calls:

git clone https://github.com/vjzamo/aion && cd aion
python3 examples/04_ai_code_verification/verify_loop.py

MIT · zero deps · Lean 4 proofs · 571-case parity corpus
github.com/vjzamo/aion
```

## Notas

- El post 4/5 es el de mayor valor diferencial: la retractación pública es más
  creíble que cualquier cifra. No eliminarla por brevedad.
- No añadir «10k stars», «used by», ni comparativas de precisión: no existen.
- Si se quiere mostrar el hash real: `82773781d2ea7fe4…` (identidad publicada
  de `def square(i): return i * i`).