#!/usr/bin/env python3
"""AH2 (changelog XXXVII) — fuzzer determinista de la capa operativa aionzero.

Gate pre-registrado (NO tunable): 0 excepciones NO controladas desde
`verify` / `canonicalize` / `handle` sobre N entradas adversariales
deterministas (seed 42) — el criterio I1 ("NUNCA lanza excepciones por
contenido del artefacto") se sostiene bajo fuzzing. Exit 0 ⇔ gate PASS.

Generadores (stream único de `random.Random(seed)` — reproducible):
  G1 mutaciones de muestras válidas (python/aion/ops/json/prose/fenced)
  G2 Unicode arbitrario (surrogados sueltos, control, NUL, uso privado)
  G3 JSON con escapes \\udXXXX (válidos y malformados)
  G4 anidamiento profundo variable (100–2000)
  G5 bytes aleatorios decodificados (surrogatepass/replace/ignore)
  G6 oversized esporádico (MAX_INPUT_CHARS+10 → rechazo O(1) esperado)
  G7 JSON-RPC malformado para handle() (tipos/campos/params incorrectos)

Cada veredicto se comprueba además JSON-serie Y UTF-8 representable
(criterio de la suite: `json.dumps(..., ensure_ascii=False)` + encode).

Uso:  python3 experiments/robustness/fuzz_aionzero.py [--n N] [--seed S]
Por defecto: N=50_000, seed=42 → experiments/robustness/results/ah2_fuzz.json
El smoke de CI (aionzero/test_robustness_fuzz.py) reutiliza `run()` con
N=2_000 — mismos generadores, misma seed.
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "prototype"))  # aioncore — núcleo CONGELADO (solo lectura)

from aionzero import intake, mcp_server  # noqa: E402

SAMPLES = [
    "def square(i):\n    return i * i\n",
    "import os\n\ndef f(x):\n    return x + 1\n",
    "@use std/core@1 (add)\nfn inc : (i64) -> i64 &{} = add($1, 100)\n",
    json.dumps({"ops": [{"op": "add",
                         "src": "@use std/core@1 (add)\n"
                                "fn inc : (i64) -> i64 &{} = add($1, 100)"}]}),
    '{"b": 1, "a": [1, 2, {"c": null}]}',
    "Hola, esto es prosa libre sin ningún código fuente.",
    "Texto\n```python\ndef f():\n    return 1\n```\nmás texto\n```json\n{\"a\": 1}\n```",
    "fn broken : ( -> &{} = ",
    "def broken(:\n    pass\n",
]

_ALPHA = "abcéñÑ_ \n\t0()[]{}:,.<>=+-*/&$#@\"'\\|"


def _g1_mutate(rng):
    s = rng.choice(SAMPLES)
    for _ in range(rng.randint(1, 5)):
        if not s:
            break
        op = rng.randrange(4)
        p = rng.randrange(len(s))
        if op == 0:    # reemplazo por unicode arbitrario
            s = s[:p] + _g2_unicode(rng, 1) + s[p + 1:]
        elif op == 1:  # inserción
            s = s[:p] + _g2_unicode(rng, rng.randint(1, 8)) + s[p:]
        elif op == 2:  # borrado
            s = s[:p] + s[p + 1:]
        else:          # truncado
            s = s[:p]
    return s


def _g2_unicode(rng, n=None):
    n = n if n is not None else rng.randint(0, 200)
    out = []
    for _ in range(n):
        c = rng.randrange(6)
        if c == 0:
            out.append(chr(0xD800 + rng.randrange(0x400)))   # surrogate suelto
        elif c == 1:
            out.append(chr(rng.randrange(0, 32)))            # control / NUL
        elif c == 2:
            out.append(chr(0xE000 + rng.randrange(0x100)))   # uso privado
        elif c == 3:
            out.append(chr(rng.randrange(0x20, 0x2FF)))
        else:
            out.append(rng.choice(_ALPHA))
    return "".join(out)


def _g3_json_escapes(rng):
    frag = ['"\\ud800"', '{"a": "\\udc00\\udfff"}',
            '{"ops": [{"op": "query"}], "x": "\\ud800"}',
            '{"a": "\\ud800', '{"ops": []} extra \\udffff',
            '{"k": "\\ud800\\ud800\\ud800"}', '[1, "\\ud800", 2]']
    s = rng.choice(frag)
    if rng.random() < 0.3:                      # mutación adicional
        p = rng.randrange(len(s)) if s else 0
        s = s[:p] + _g2_unicode(rng, 1) + s[p + 1:]
    return s


def _g4_nested(rng):
    d = rng.randint(100, 2000)
    if rng.random() < 0.5:
        return "[" * d + "]" * d
    return '{"a":' * d + "1" + "}" * d


def _g5_randbytes(rng):
    b = rng.randbytes(rng.randint(0, 500))
    err = rng.choice(["surrogatepass", "replace", "ignore"])
    try:
        return b.decode("utf-8", errors=err)
    except UnicodeDecodeError:
        # CAZADO por el smoke antes de commitear (XXXVII): "surrogatepass" NO
        # sanitiza bytes inválidos generales (0xbf…) — sólo surrogates; el
        # fallback determinista preserva la intención del generador (bytes
        # arbitrarios → texto raro) sin romper el harness. Gate INTACTO.
        return b.decode("utf-8", errors="replace")


def _g6_oversized(rng):
    return "x" * (intake.MAX_INPUT_CHARS + 10)


def _g7_rpc_garbage(rng, i):
    """Mensaje JSON-RPC malformado (handle no debe lanzar NUNCA)."""
    kind = rng.randrange(8)
    text = _g1_mutate(rng) if rng.random() < 0.5 else "x = 1\n"
    if kind == 0:
        return rng.choice([None, 42, "str", ["lista"], {"jsonrpc": "2.0"}])
    if kind == 1:
        return {"jsonrpc": "2.0", "id": i}                       # sin method
    if kind == 2:
        return {"jsonrpc": "2.0", "id": i, "method": 42}         # method tipo mal
    if kind == 3:
        return {"jsonrpc": "2.0", "id": i, "method": "tools/call",
                "params": ["lista"]}                             # params no-dict
    if kind == 4:
        return {"jsonrpc": "2.0", "id": i, "method": "tools/call",
                "params": {"name": "verify_artifact",
                           "arguments": "texto-no-dict"}}
    if kind == 5:
        return {"jsonrpc": "2.0", "id": i, "method": "tools/call",
                "params": {"name": "verify_artifact",
                           "arguments": {"text": 42}}}           # text no-str
    if kind == 6:
        return {"jsonrpc": "2.0", "id": i, "method": "tools/call",
                "params": {"name": "no_existe", "arguments": {"text": text}}}
    return {"jsonrpc": "2.0", "id": i, "method": rng.choice(
        ["initialize", "ping", "tools/list", "metodo_inexistente"]),
        "params": {"cualquiera": text}}


def _rpc_wrap(rng, i, text):
    """tools/call bien formado envolviendo el texto generado (+ variantes)."""
    r = rng.random()
    if r < 0.15:
        return {"jsonrpc": "2.0", "id": i, "method": "tools/call",
                "params": {"name": "canonicalize_artifact",
                           "arguments": {"text": text}}}
    if r < 0.20:
        return None                                    # handle(None) también
    return {"jsonrpc": "2.0", "id": i, "method": "tools/call",
            "params": {"name": "verify_artifact",
                       "arguments": {"text": text}}}


def run(seed=42, n=50000, out_path=None):
    """Ejecuta el fuzz determinista; devuelve stats y (opcional) escribe JSON."""
    rng = random.Random(seed)
    crashes = []
    per_gen = {}
    t0 = time.time()
    for i in range(n):
        if i and i % 10000 == 9999:
            g = "G6"
        else:
            g = rng.choice(["G1", "G2", "G3", "G4", "G5", "G7"])
        per_gen[g] = per_gen.get(g, 0) + 1
        text = None
        if g == "G1":
            text = _g1_mutate(rng)
        elif g == "G2":
            text = _g2_unicode(rng)
        elif g == "G3":
            text = _g3_json_escapes(rng)
        elif g == "G4":
            text = _g4_nested(rng)
        elif g == "G5":
            text = _g5_randbytes(rng)
        elif g == "G6":
            text = _g6_oversized(rng)

        def _record(fn_name, exc, inp):
            crashes.append({"iter": i, "gen": g, "fn": fn_name,
                            "exc": f"{type(exc).__name__}: {exc}"[:200],
                            "input_head": repr(inp)[:120]})

        if text is not None:
            for fn_name, fn in (("verify", intake.verify),
                                ("canonicalize", intake.canonicalize)):
                try:
                    r = fn(text)
                    json.dumps(r, ensure_ascii=False).encode("utf-8")
                except Exception as e:  # noqa: BLE001 — el fuzz CAZA, no cura
                    _record(fn_name, e, text)
        msg = _g7_rpc_garbage(rng, i) if g == "G7" else _rpc_wrap(rng, i, text)
        try:
            mcp_server.handle(msg)
        except Exception as e:  # noqa: BLE001
            _record("handle", e, msg)

    dur = time.time() - t0
    stats = {
        "gate": "AH2 (changelog XXXVII) — 0 excepciones NO controladas "
                "desde verify/canonicalize/handle (criterio I1 bajo fuzzing)",
        "seed": seed, "n": n, "python": sys.version.split()[0],
        "platform": sys.platform,
        "duration_s": round(dur, 2),
        "iterations_total": i + 1 if n else 0,
        "crashes_count": len(crashes),
        "crashes_sample": crashes[:20],
        "per_generator": per_gen,
        "verdict": "PASS" if not crashes else "FAIL",
        "nota": "determinista: misma seed ⇒ misma secuencia ⇒ mismo veredicto; "
                "re-ejecutable por un tercero (reproducibilidad = falsable)",
    }
    if out_path:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n",
                     encoding="utf-8")
    return stats


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=50000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default=str(REPO / "experiments" / "robustness"
                                         / "results" / "ah2_fuzz.json"))
    a = ap.parse_args()
    stats = run(seed=a.seed, n=a.n, out_path=a.out)
    print(json.dumps({k: stats[k] for k in
                      ("seed", "n", "duration_s", "crashes_count", "verdict",
                       "per_generator")}, ensure_ascii=False, indent=2))
    if stats["crashes_sample"]:
        print(json.dumps(stats["crashes_sample"][:5], ensure_ascii=False, indent=2))
    sys.exit(0 if stats["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()