"""Genera los goldens diferenciales de intake para aionzero-rs (revisión XLIII).

La verdad terreno del contrato de verificación es la implementación Python
(`aionzero.intake`): los goldens se generan DESDE ella, nunca se escriben a
mano. Regenerar con:

    python3 aionzero-rs/tools/gen_intake_goldens.py \
        > aionzero-rs/tests/goldens_intake.json

(ejecutable desde cualquier CWD: la raíz del repo se resuelve desde __file__).
Comprobación en Rust: aionzero-rs/tests/differential_intake.rs.

Qué contiene
------------
cases      corpus de verificación. Por cada texto, lo que Python espera de
           `verify` (clase, estado, hash, código de error) y de `canonicalize`.
           El campo `mode` dice qué debe reproducir el puerto Rust:
             full        clase + estado + hash + código de error (+ canonicalize):
                         prose, json, vallas de bloques soportados, rechazos
                         ops-envelope/bad_op y guardas
             class       solo la clase: python y aion (núcleo/AST), ops-json cuyo
                         destino decide el replay, vallas con bloques python
             gap:bigint  Python acepta; el puerto declara Unsupported (entero
                         fuera de i64) — brecha conocida y acotada, sin hash
           Fuentes: corpus real E5 (39 respuestas de modelo), corpus manual de
           frontera y corpus pseudoaleatorio con semilla fija.
floats     pares (literal, canon) — fuzz del formato de flotantes vs repr()
json_canon pares (texto JSON, canon) — fuzz de parseo + canonicalización

Determinismo: semillas fijas; nada depende del reloj ni del entorno salvo de
la propia versión de Python (registrada en `meta`).
"""
import json
import random
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from aionzero.intake import INTAKE_VERSION, canonicalize, extract_fenced, verify  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
E5_RAW = REPO / "experiments" / "e15" / "results" / "e5_real_raw.jsonl"
EX_ARITH = REPO / "prototype" / "examples" / "ex_arith.aion"
I64_MIN, I64_MAX = -(2 ** 63), 2 ** 63 - 1
SUPPORTED = {"prose", "json"}


# ------------------------------------------------------------------ corpus

def manual_corpus():
    """Casos de frontera escritos a mano (el veredicto lo da Python)."""
    cases = [
        # --- prosa
        ("prose_word", "hola"),
        ("prose_sentence", "Esto es prosa simple."),
        ("prose_period_digit", "In 2026 the AI sector grew."),
        ("prose_multiline", "uno\ndos\ntres"),
        ("prose_trailing_nl", "uno\ndos\n"),
        ("prose_leading_ws", "   \n  texto con sangría  \n"),
        ("prose_unicode", "áéíóúñ ümlaut 中文 😀 — «comillas»"),
        ("prose_note_colon", "nota: esto no es una asignación"),
        ("prose_pct", "1.5 por ciento de mejora"),
        ("prose_define", "define esto y aquello"),
        ("prose_print_call", "print('hola')"),
        ("prose_return", "return 1"),
        ("prose_expr", "x + 1"),
        ("prose_code_after_line40", "\n".join(["línea de prosa"] * 40 + ["x = 1"])),
        ("prose_code_at_line40", "\n".join(["línea de prosa"] * 39 + ["x = 1"])),
        ("prose_vt_boundary", "prosa\x0bx = 1"),          # splitlines corta en \v
        ("prose_u2028_boundary", "prosa\u2028x = 1"),
        ("prose_x85_boundary", "prosa\x85import os"),
        # --- lo que parece código y Python manda a la clase python/aion
        ("py_assign", "x = 1"),
        ("py_eqeq", "x == 1"),
        ("py_dotted", "  a.b.c = f()"),
        ("py_decorator", "@decorador\ndef f(): pass"),
        ("py_fn_prefix", "fn esto empieza por fn"),
        ("aion_lone_def", "fn square : ( -> &{} = mul($1, $1)"),
        ("aion_fn_prose_colon", "fn esto es prosa: realmente"),
        ("aion_mod_newline", "texto\n@mod m\nmás"),
        # --- JSON: top-level y literales
        ("json_null_top", "null"),
        ("json_nan_top", "NaN"),
        ("json_inf_top", "Infinity"),
        ("json_ninf_top", "-Infinity"),
        ("json_true", "true"),
        ("json_false", "false"),
        ("json_int", "42"),
        ("json_neg", "-3.5"),
        ("json_string", "\"quoted string\""),
        ("json_single_quoted", "'single quoted'"),
        ("json_brace_word", "{unquoted}"),
        ("json_empty_obj", "{}"),
        ("json_empty_arr", "[]"),
        ("json_ws_around", "  \n\t{\"a\": 1} \r\n"),
        # --- JSON: números
        ("json_i64_max", json.dumps(I64_MAX)),
        ("json_i64_min", json.dumps(I64_MIN)),
        ("json_bigint", '{"n": 12345678901234567890123}'),
        ("json_bigint_in_arr", "[1, 9223372036854775808, 2]"),
        ("json_neg_bigint", '{"n": -9223372036854775809}'),
        ("json_floats", '{"a": 1.0, "b": 1e5, "c": 1e21, "d": 1e-7}'),
        ("json_float_edge", "[0.0, -0.0, 1e15, 1e16, 1e400, -1e400, 1e-400, 0.1, 0.3]"),
        ("json_float_int_val", "[100000.0, 3.0, -2.50, 1E+2, 0e5, 1.7976931348623157e308]"),
        ("json_tie_zone", "[1000000000000000.25, 118860293375883.625, 9007199254740992.0]"),
        ("json_exponent_forms", "[1e2, 1E2, 1e+2, 1.0e2, 100.0]"),
        ("json_nonfinite_nested", '[NaN, Infinity, -Infinity, {"x": NaN}]'),
        ("json_int_zero_forms", "[0, -0, 0e0]"),
        # --- JSON: inválidos para json.loads (no son JSON → caen a otra clase)
        ("json_trailing_comma", '{"a": 1,}'),
        ("json_leading_zero", '{"n": 01}'),
        ("json_neg_leading_zero", '[-01]'),
        ("json_dot_no_digits", '{"n": 1.e5}'),
        ("json_trailing_dot", '{"n": 1.}'),
        ("json_plus_sign", '[+1]'),
        ("json_exp_no_digits", '[1e]'),
        ("json_nan_garbage", 'NaNx'),
        ("json_inf_double", 'InfinityInfinity'),
        ("json_unquoted_key", '{a: 1}'),
        ("json_raw_tab_in_string", '{"a": "\t"}'),
        ("json_raw_nl_in_string", '{"a": "uno\ndos"}'),
        ("json_bom_prefix", '\ufeff{"a": 1}'),
        ("json_garbage_after", '{"a": 1} x'),
        ("json_unclosed", '[1, 2'),
        ("json_bad_escape", '{"a": "\\x41"}'),
        ("json_empty_string_text", ""),
        # --- JSON: cadenas y escapes
        ("json_escapes_short", r'"\/\"\b\f\n\r\t"'),
        ("json_escapes_u", r'{"a": "\u0001\u001f\u007f\u0085\u2028\u2029"}'),
        ("json_surrogate_pair", r'"😀 \ud83d\ude00"'),
        ("json_lone_high", r'["\ud800"]'),
        ("json_lone_low", r'["\udc00"]'),
        ("json_lone_high_then_char", r'["\ud800\u0041"]'),
        ("json_lone_high_bad_follow", r'["\ud800 x"'),
        ("json_del_raw", '"a\x7fb"'),
        ("json_c1_raw", '"a\u0085b"'),
        ("json_backslash_wall", '"' + "\\" * 40 + '"'),
        ("json_unicode_keys", '{"Z": 1, "a": 2, "é": 3, "Ä": 4, "😀": 5, "aa": 6}'),
        ("json_dup_keys", '{"a": 1, "b": 0, "a": 2}'),
        ("json_dup_keys_three", '{"a": 1, "a": 2, "a": 3}'),
        ("json_dup_key_diff_types", '{"a": {"x": 1}, "a": [1], "a": null}'),
        ("json_dup_nested", '{"o": {"b": 1, "a": 2, "b": 3}, "a": [1, 2]}'),
        ("json_deep_ok_900", "[" * 900 + "]" * 900),
        ("json_deep_obj_ok_600", '{"a":' * 600 + "1" + "}" * 600),
        # --- sobres ops (zero-ops/v1.1)
        ("ops_not_list_int", '{"ops": 5}'),
        ("ops_not_list_str", '{"ops": "x"}'),
        ("ops_not_list_obj", '{"ops": {"a": 1}}'),
        ("ops_not_list_null", '{"ops": null}'),
        ("ops_empty_list", '{"ops": []}'),
        ("ops_list_op", '{"ops": [{"op": "list"}]}'),
        ("ops_add_op", '{"ops": [{"op": "add", "src": "fn f : (i64) -> i64 &{} = $1"}]}'),
        ("ops_unknown_op", '{"ops": [{"op": "bogus"}]}'),
        ("ops_non_obj", '{"ops": [5]}'),
        ("ops_empty_obj", '{"ops": [{}]}'),
        ("ops_add_missing_src", '{"ops": [{"op": "add"}]}'),
        ("ops_bad_second", '{"ops": [{"op": "list"}, {"op": "nope"}]}'),
        ("ops_long_bad_message", '{"ops": [{"op": "' + "z" * 400 + '"}]}'),
        ("ops_surrogate_shaped", r'{"ops": [{"op": "list", "note": "\ud800"}]}'),
        ("ops_bigint_shaped", '{"ops": [{"op": "add", "n": 99999999999999999999}]}'),
        ("ops_nested_key_not_top", '{"wrapper": {"ops": [1]}, "ops": "no"}'),
        ("ops_extra_keys", '{"ops": [{"op": "list"}], "extra": [1, 2]}'),
        # --- vallas
        ("fence_json", '```json\n{"b": 1, "a": 2}\n```'),
        ("fence_text", '```text\nhola mundo\n```'),
        ("fence_json_text", '```json\n{"b": 1, "a": 2}\n```\n```text\nhola\n```\n'),
        ("fence_python", '```python\nprint(1)\n```'),
        ("fence_py_alias", '```py\nx = 1\n```'),
        ("fence_upper_lang", '```PYTHON\nx = 1\n```'),
        ("fence_no_lang", '```\nhola\n```'),
        ("fence_empty_body", '```\n```'),
        ("fence_midline", 'intro con ```python\nprint(1)\n``` y sigue'),
        ("fence_first_close", '```\nabc```def\n```'),
        ("fence_lang_with_space", '```python title=x\ncode\n```'),
        ("fence_glued", '```python```'),
        ("fence_unclosed", '```python\nprint(1)'),
        ("fence_crlf", '```json\r\n{"a": 1}\r\n```'),
        ("fence_invalid_json_block", '```json\n{"a": 1,}\n```'),
        ("fence_rejected_block", '```json\n{"ops": 5}\n```\n```text\nhola\n```'),
        ("fence_aion_block", '```aion\n#aion 1\n@mod m\n```\n'),
        ("fence_bigint_block", '```json\n{"n": 12345678901234567890123}\n```'),
        ("fence_text_with_intro", 'Explicación previa:\n\n```json\n[1, 2.5, "ñ"]\n```\n\nCierre.'),
        ("fence_three_blocks", '```text\na\n```\n```json\n{"x": 1.0}\n```\nmid\n```text\nb\nc\n```'),
        ("json_backticks_in_string", '{"code": "```"}'),
        ("text_triple_backtick_alone", "```"),
        # --- guardas
        ("guard_spaces", "   "),
        ("guard_tabs_nl", "\t\n"),
        ("guard_file_separators", "\x1c\x1d\x1e\x1f"),
        ("guard_nbsp", "\u00a0\u3000"),
    ]
    if EX_ARITH.exists():
        cases.append(("aion_valid_module", EX_ARITH.read_text(encoding="utf-8")))
    cases.append(("aion_invalid_module", "#aion 1\n@mod m\nfn broken : ( -> &{} = ))"))
    cases.append(("aion_header_only", "#aion 1\n"))
    return cases


def real_corpus():
    """Corpus real E5: 39 respuestas de modelo (changelogs XXIV/XXV)."""
    if not E5_RAW.exists():
        return []
    rows = [json.loads(line) for line in E5_RAW.read_text(encoding="utf-8").splitlines()
            if line.strip()]
    return [(f"e5_real_{i:02d}", r["response_text"])
            for i, r in enumerate(rows) if r.get("response_text")]


def random_corpus(n=400, seed=20261210):
    """Textos pseudoaleatorios con semilla fija a partir de un vocabulario de
    frontera (líneas de código, fragmentos JSON, vallas, prosa, separadores)."""
    rng = random.Random(seed)
    tokens = [
        "def f():", "x = 1", "import os", "from a import b", "class C:", "@dec",
        "fn g :", "#aion 1", "@mod m", '{"a": 1}', "[1, 2, 3]", '"str"', "null",
        "NaN", "true", "42", "1.5e3", '{"ops": [', '{"op": "list"}', "]}",
        "```", "```python", "```json", "```py", "plain words here.",
        "In 2026 things grew.", "nota: valor", "}", "{", "", "  indented",
        "\tx=1", "hola mundo", "emoji 😀 ñ", "\\", '"', "'", "ends with colon:",
        "x == 1", "1.5 percent", "a.b.c = 1", "print('hi')", "return 0",
        '{"b": 1, "a": 2}', '{"n": 12345678901234567890123}', r'"\ud800"',
        "\u2028", "\x0b", "\x1c", "é", "  ", "(", ")", "[", "]", ",", ":",
    ]
    seps = ["\n", "\r\n", " ", "\n\n", ""]
    out = []
    for i in range(n):
        k = rng.randint(1, 12)
        text = ""
        for _ in range(k):
            text += rng.choice(tokens) + rng.choice(seps)
        out.append((f"random_{i:03d}", text))
    return out


# ------------------------------------------------------------------ modos

def has_bigint(text):
    """¿Contiene un entero literal fuera de i64? (json.loads lo acepta.)"""
    hits = []

    def hook(digits):
        value = int(digits)
        if not I64_MIN <= value <= I64_MAX:
            hits.append(digits)
        return value

    try:
        json.loads(text, parse_int=hook)
    except Exception:  # noqa: BLE001 — no es JSON → no hay entero que tratar
        return False
    return bool(hits)


def case_mode(verdict, text):
    cls = verdict.get("class")
    if cls is None:
        return "full"                       # guardas (empty / input-too-large)
    if cls in ("python", "aion"):
        return "class"                      # núcleo CONGELADO / AST de Python
    if cls == "ops-json":
        err = verdict.get("error") or {}
        if not verdict["ok"] and err.get("code") in ("ops-envelope", "bad_op"):
            return "full"                   # rechazos de forma, reproducibles
        return "class"                      # el destino lo decide el replay
    if cls == "prose":
        return "full"
    # json o documento de vallas con bloques json/prose
    blocks = verdict.get("blocks")
    if blocks is not None and not all(b.get("class") in SUPPORTED for b in blocks):
        return "class"                      # hay bloques python/aion/ops
    bodies = [body for _, body in extract_fenced(text)] if blocks is not None else [text]
    if any(has_bigint(body) for body in bodies):
        return "gap:bigint"
    return "full"


# --------------------------------------------------------------- expectativas

def _status(v):
    return "verified" if v.get("ok") else "rejected"


def _canon_block(c):
    out = {"class": c.get("class"), "status": _status(c),
           "canonical": c.get("canonical"), "hash": c.get("hash"),
           "error": (c.get("error") or {}).get("code")}
    if c.get("blocks") is not None:
        out["blocks"] = [_canon_block(b) for b in c["blocks"]]
    return out



def build_cases():
    sources = manual_corpus() + real_corpus() + random_corpus()
    cases = []
    for cid, text in sources:
        verdict = verify(text)
        mode = case_mode(verdict, text)
        err = verdict.get("error") or {}
        case = {
            "id": cid,
            "text": text,
            "mode": mode,
            "expect": {"class": verdict.get("class"), "ok": verdict.get("ok"),
                       "hash": verdict.get("hash"), "error_code": err.get("code")},
        }
        if mode == "full":
            case["expect"]["canon"] = _canon_block(canonicalize(text))
        cases.append(case)
    return cases


# -------------------------------------------------------------------- fuzz

def _num_lit(x):
    """Literal JSON del float (json.dumps emite NaN/Infinity/-Infinity)."""
    if x != x:
        return "NaN"
    if x == float("inf"):
        return "Infinity"
    if x == float("-inf"):
        return "-Infinity"
    return repr(x)


def float_vectors(n_random=2500, n_ties=1200, seed=20261210):
    """(literal, canon de Python) para cada flotante.

    n_random: patrones de bits aleatorios (todo el rango del double).
    n_ties:   zona de empates exactos (2^49–2^53 dividido entre 1, 2, 4 u 8):
              seis de cada ocho fracciones son punto medio exacto de dos
              decimales igual de cortos, y Python elige el de dígito par.
    """
    rng = random.Random(seed)
    vals = []
    while len(vals) < n_random:
        x = struct.unpack("<d", rng.randbytes(8))[0]
        if x == x and abs(x) != float("inf"):
            vals.append(x)
    for _ in range(n_ties):
        vals.append(rng.randrange(2 ** 49, 2 ** 53) / rng.choice([1, 2, 4, 8]))
    curated = [0.0, -0.0, 1.0, 0.1, 0.3 - 0.2, 1e-4, 1e-5, 1e15, 1e16, 1e21, 1e-7,
               1.5e300, 5e-324, 2.2250738585072014e-308, float("1e400"),
               -float("1e400"), 1000000000000000.25, 118860293375883.625,
               9007199254740992.0, 123456789012345680.0]
    return [[_num_lit(x), json.dumps(x)] for x in vals + curated]



def _json_value(rng, depth):
    kind = rng.randrange(7 if depth < 5 else 4)
    if kind == 0:
        return rng.choice([None, True, False])
    if kind == 1:
        return rng.randrange(I64_MIN, I64_MAX) if rng.random() < 0.3 else rng.randrange(-10 ** 6, 10 ** 6)
    if kind == 2:
        return struct.unpack("<d", rng.randbytes(8))[0] if rng.random() < 0.2 else rng.random() * 10 ** rng.randrange(-20, 20)
    if kind == 3:
        pool = ["", "a", "ñ", "😀", "tab\there", "nl\nhere", "quote\"q", "back\\slash",
                "\x00\x1f", "\x7f\x85", "\u2028\u2029", "Z", "é", "Ä", "key with spaces",
                "{\"nested\": \"looking\"}", "```"]
        return "".join(rng.choice(pool) for _ in range(rng.randint(1, 3)))
    if kind == 4:
        return [_json_value(rng, depth + 1) for _ in range(rng.randint(0, 4))]
    if kind == 5:                            # objeto con claves únicas
        keys = rng.sample(["a", "b", "Z", "é", "Ä", "😀", "aa", "A", "z", "0", "ñ"],
                          rng.randint(0, 5))
        return {k: _json_value(rng, depth + 1) for k in keys}
    return rng.choice(["NaN", "Infinity", "-Infinity"])


def _dump(value, rng):
    """Texto JSON con formato aleatorio: espacios, ensure_ascii, orden de
    claves y, a veces, una clave duplicada (gana la última)."""
    def enc(v):
        if isinstance(v, list):
            return "[" + rng.choice([",", ", ", " , "]).join(enc(x) for x in v) + "]"
        if isinstance(v, dict):
            if not v:
                return "{}"
            items = list(v.items())
            if rng.random() < 0.5:
                rng.shuffle(items)
            if rng.random() < 0.25:
                key = items[rng.randrange(len(items))][0]
                items.append((key, _json_value(rng, 3)))
            head = rng.choice([":", ": "])
            body = (json.dumps(k, ensure_ascii=rng.random() < 0.5) + head + enc(x)
                    for k, x in items)
            return "{" + rng.choice([",", ", "]).join(body) + "}"
        if isinstance(v, str):
            return json.dumps(v, ensure_ascii=rng.random() < 0.5)
        if isinstance(v, float):
            return _num_lit(v)
        return json.dumps(v)

    return rng.choice(["", " ", "\n"]) + enc(value) + rng.choice(["", " ", "\n"])



def json_canon_vectors(n=800, seed=20261210):
    """(texto JSON, canon) — json.loads + json.dumps(sort_keys, compacto)."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        text = _dump(_json_value(rng, 0), rng)
        canon = json.dumps(json.loads(text), sort_keys=True,
                           separators=(",", ":"), ensure_ascii=False)
        out.append([text, canon])
    return out


def main():
    cases = build_cases()
    goldens = {
        "meta": {
            "generator": "aionzero-rs/tools/gen_intake_goldens.py",
            "source": "aionzero.intake (Python) — verdad terreno del contrato",
            "intake_version": INTAKE_VERSION,
            "python": sys.version.split()[0],
            "cases": len(cases),
            "full": sum(c["mode"] == "full" for c in cases),
            "class": sum(c["mode"] == "class" for c in cases),
            "gap_bigint": sum(c["mode"] == "gap:bigint" for c in cases),
        },
        "cases": cases,
        "floats": float_vectors(),
        "json_canon": json_canon_vectors(),
    }
    json.dump(goldens, sys.stdout, ensure_ascii=True, sort_keys=True, indent=None)


if __name__ == "__main__":
    main()
