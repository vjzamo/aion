"""Tests de AION INTEROP (aionzero/intake.py) — FASE 6 / ADR-016.

Cubren los criterios I1–I3 del changelog XXIV: veredictos estructurados por
clase, canonicalización determinista, separación de dominio de hashes,
identidad cross-impl del hash AION (núcleo congelado) y fidelidad Z5 de la
verificación ops (apply_ops en store sombra). Sin llamadas API, sin red.
"""
import hashlib
import json
from pathlib import Path

from aionzero.intake import (INTAKE_VERSION, MAX_INPUT_CHARS, _domain,
                             canonicalize, extract_fenced, verify)

EX_ARITH = (Path(__file__).resolve().parents[1]
            / "prototype" / "examples" / "ex_arith.aion")


# ---------------------------------------------------------------- python

def test_python_valid_canonicalizes_and_hashes():
    v = verify("def square(i):\n    return i * i\n")
    assert v["class"] == "python" and v["ok"] is True
    assert len(v["hash"]) == 64
    assert v["metadata"]["defs"] == ["square"]


def test_python_invalid_is_structured_rejection_not_crash():
    v = verify("def broken(:\n    pass\n")
    assert v["ok"] is False and v["class"] == "python"
    err = v["error"]
    assert err["code"] == "python-syntax" and err["message"] and err["repair"]


def test_python_verdict_is_deterministic():
    src = "import os\n\ndef f(x):\n    return x + 1\n"
    assert verify(src) == verify(src)


# ---------------------------------------------------------------- aion (núcleo congelado)

def test_aion_valid_with_cross_impl_hash_identity():
    src = EX_ARITH.read_text(encoding="utf-8")
    v = verify(src)
    assert v["class"] == "aion" and v["ok"] is True
    # identidad cross-impl: el hash del intake ES el module_hash del núcleo
    # congelado (proto-rs produce el mismo — auditado en changelog XXIII)
    from aioncore import serial
    from aioncore.parser import parse
    assert v["hash"] == serial.module_hash(parse(src))
    assert v["metadata"] == {"module": "ex/arith", "defs": 2}


def test_aion_invalid_habit_z5_is_structured_rejection():
    # el hábito real medido en la campaña (GATE D/Z5): '->' donde no toca
    v = verify("fn broken : ( -> &{} = ")
    assert v["ok"] is False and v["class"] == "aion"
    err = v["error"]
    assert err["code"] in ("aion-syntax", "aion-load")
    assert err["message"] and err["repair"]


# ---------------------------------------------------------------- ops-json (fidelidad Z5)

def test_ops_valid_envelope_applies_on_shadow_store():
    v = verify(json.dumps({"ops": [
        {"op": "add",
         "src": "@use std/core@1 (add)\nfn inc : (i64) -> i64 &{} = add($1, 100)"}]}))
    assert v["class"] == "ops-json" and v["ok"] is True
    assert v["metadata"] == {"ops": 1, "version": "zero-ops/v1.1"}
    assert len(v["hash"]) == 64


def test_ops_invalid_real_pattern_structured_rejection():
    # patrón REAL del corpus E5 (G-aion-zero): 'lambda (x) ->' en el src
    v = verify(json.dumps({"ops": [
        {"op": "add",
         "src": "@use std/core@1 (mul, map)\n"
                "fn squares : ([i64]) -> [i64] &{} = map($1, lambda (x) -> mul(x, x))"}]}))
    assert v["ok"] is False and v["class"] == "ops-json"
    err = v["error"]
    assert err["code"] and err["message"]
    assert "repair" in err  # guía estructurada, nunca reparación automática


def test_ops_unknown_op_rejected():
    v = verify(json.dumps({"ops": [{"op": "delete", "src": "x"}]}))
    assert v["ok"] is False
    assert v["error"]["code"]


# ---------------------------------------------------------------- json / prosa

def test_json_generic_canonical_hash():
    v = verify('{"b": 1, "a": [1, 2]}')
    assert v["class"] == "json" and v["ok"] is True
    expected = hashlib.sha256(b"aion-intake/json-v1\x00"
                              + b'{"a":[1,2],"b":1}').hexdigest()
    assert v["hash"] == expected


def test_prose_is_honest_non_structural():
    v = verify("Hola, esto es prosa libre sin ningún código fuente.")
    assert v["class"] == "prose" and v["ok"] is True
    assert v["verdict"] == "non_structural"
    assert v["metadata"]["chars"] > 0


# ---------------------------------------------------------------- dominios / fences / degenerate

def test_domain_separation_no_cross_class_collisions():
    payload = b"contenido-equivalente"
    hashes = {_domain(c, payload) for c in ("python", "json", "ops-json", "aion", "prose")}
    assert len(hashes) == 5  # 5 clases → 5 hashes distintos
    v = verify("x = 1")
    assert v["hash"] != hashlib.sha256(b"x = 1").hexdigest()  # dominio aplicado


def test_fenced_python_block_extracted_and_verified():
    text = "Aquí está el código:\n```python\ndef f():\n    return 1\n```\nListo."
    assert extract_fenced(text) == [("python", "def f():\n    return 1\n")]
    v = verify(text)
    assert v["class"] == "python" and v["ok"] is True
    assert v["metadata"]["blocks"] == 1
    assert v["blocks"][0]["lang"] == "python" and v["blocks"][0]["ok"] is True


def test_empty_and_non_textual_inputs_never_crash():
    for bad in ("", "   \n ", None, 42, ["lista"]):
        v = verify(bad)
        assert v["ok"] is False and v["error"]["code"] == "empty"


def test_all_verdicts_are_json_serializable():
    samples = [
        "def f():\n    return 1\n",
        EX_ARITH.read_text(encoding="utf-8"),
        json.dumps({"ops": []}),
        '{"a": 1}',
        "prosa libre cualquiera",
        "```python\nx = 1\n```",
        "",
    ]
    for s in samples:
        blob = json.dumps(verify(s), ensure_ascii=False)  # no lanza
        assert isinstance(blob, str) and blob


# ---------------------------------------------------------------- canonicalize (F7)

def test_canonicalize_python_normalized_text():
    c = canonicalize("def f( x ):\n  return x+1\n")
    assert c["ok"] is True and c["class"] == "python"
    assert c["canonical"] == "def f(x):\n    return x + 1"
    assert c["hash"] == verify("def f( x ):\n  return x+1\n")["hash"]


def test_canonicalize_json_sorted_compact():
    c = canonicalize('{"b": 1, "a": [2, 1]}')
    assert c["ok"] is True and c["canonical"] == '{"a":[2,1],"b":1}'


def test_canonicalize_aion_roundtrips_through_frozen_core():
    src = EX_ARITH.read_text(encoding="utf-8")
    c = canonicalize(src)
    assert c["ok"] is True and "#aion 1" in c["canonical"]
    # el canónico re-parsea al MISMO hash del núcleo congelado
    from aioncore import serial
    from aioncore.parser import parse
    assert serial.module_hash(parse(c["canonical"])) == c["hash"]


def test_canonicalize_prose_is_honest_null_and_fenced_per_block():
    c = canonicalize("prosa libre, sin estructura de código")
    assert c["ok"] is True and c["canonical"] is None and "honesto" in c["note"]
    f = canonicalize("texto\n```python\nx = 1\n```\nmás texto\n```json\n{\"a\": 1}\n```")
    assert f["class"] == "fenced" and f["ok"] is True and len(f["blocks"]) == 2
    assert f["blocks"][0]["canonical"] == "x = 1"
    assert f["blocks"][1]["canonical"] == '{"a":1}'


def test_canonicalize_invalid_and_empty_are_structured():
    assert canonicalize("def broken(:")[ "ok"] is False
    assert canonicalize("")["ok"] is False
    assert canonicalize(None)["ok"] is False


# ------------------------------------------------- AH1 guardas (XXXVII)

def test_oversized_artifact_is_structured_rejection():
    """AH1 gate falsable: 10M chars > MAX_INPUT_CHARS → `input-too-large`
    exacto en verify Y canonicalize, con repair — sin crash (criterio I1)."""
    huge = "x = 1\n" * 1_700_000          # 10.2M chars
    assert len(huge) > MAX_INPUT_CHARS
    for fn in (verify, canonicalize):
        r = fn(huge)
        assert r["ok"] is False
        assert r["error"]["code"] == "input-too-large"
        assert "repair" in r["error"]


def test_boundary_at_max_input_chars_is_not_size_rejected():
    """AH1: el límite es estricto (>) — exactamente MAX_INPUT_CHARS NO se
    rechaza por tamaño (prosa honesta: la capa no finge entenderlo)."""
    text = "hola " * (MAX_INPUT_CHARS // 5)      # exactamente MAX_INPUT_CHARS
    assert len(text) == MAX_INPUT_CHARS
    r = verify(text)
    assert r.get("error", {}).get("code") != "input-too-large"
    assert r["class"] == "prose"


def test_lone_surrogate_is_structured_rejection_never_crash():
    """AH1 fix defecto #1 (cazado por sonda forense pre-results, XXXVII):
    criterio I1 se sostiene — rechazo estructurado, NUNCA excepción."""
    r = verify("\ud800")
    assert r["ok"] is False
    assert r["error"]["code"] == "non-utf8-text"
    assert canonicalize("\ud800")["error"]["code"] == "non-utf8-text"
    # variante escapes: texto ASCII crudo; el surrogate lo produce json.loads
    r2 = verify('{"a": "\\ud800"}')
    assert r2["ok"] is False
    assert r2["error"]["code"] == "non-utf8-text"


def test_valid_artifact_verdict_and_hash_invariant_under_guards():
    """AH1: las guardas NO cambian artefactos válidos — identidad publicada
    intacta (la suite existente la fija; esto es regresión del camino sano)."""
    src = EX_ARITH.read_text(encoding="utf-8")
    r = verify(src)
    assert r["ok"] is True and r["class"] == "aion" and r["hash"]
    rc = canonicalize(src)
    assert rc["ok"] is True and rc["hash"] == r["hash"]

# ------------------------------------------------------------------
# I1 (revisión XLIII): el límite de recursión de Python es un rechazo
# estructurado, no una excepción.
#
# Hallazgo de la revisión: `verify()` elevaba RecursionError —no capturado por
# los `except ValueError` / `except SyntaxError`— con anidación JSON extrema y
# con fuentes Python patológicas. Criterio I1: NUNCA lanza por contenido.
# ------------------------------------------------------------------

def test_i1_deep_json_nesting_is_structured_rejection():
    v = verify("[" * 100_000)
    assert v["ok"] is False and "hash" not in v
    assert v["error"]["code"] == "input-too-complex"


def test_i1_deep_nesting_verdict_does_not_depend_on_the_parser_error(monkeypatch):
    """XLV/AN4: el veredicto de la anidación patológica NO depende de qué error
    lance el intérprete.

    Medido en CI el 2026-12-11: CPython 3.14.10 elevaba un error de parseo
    normal donde CPython 3.14.4 y 3.12 elevan RecursionError, y el veredicto
    variaba entre versiones — `input-too-complex` frente a `prose` con
    `ok=True`. Este test simula el parser de 3.14.10 y exige el mismo veredicto
    que el real: la guarda `MAX_NESTING_DEPTH` es la responsable.
    """
    import json as _json

    from aionzero import intake as _intake

    texto = "[" * 100_000
    original = _json.loads

    def _faux(text, *a, **k):
        if text == texto:
            raise _json.JSONDecodeError("simulado: sin RecursionError", doc=text, pos=0)
        return original(text, *a, **k)

    monkeypatch.setattr(_json, "loads", _faux)
    v = _intake.verify(texto)
    assert v["ok"] is False and "hash" not in v
    assert v["error"]["code"] == "input-too-complex"


def test_i1_rejected_fenced_document_has_no_hash_key():
    """XLV (regresión C1): un documento fenced con un bloque rechazado no lleva
    la clave "hash" — ni siquiera con valor None, ni siquiera cuando otro
    bloque es válido (el documento es ok sólo si TODOS los bloques lo son).

    La rama fenced de `verify()` emitía `"hash": None` en los documentos
    rechazados; C1 comprueba la PRESENCIA de la clave, así que la promesa
    «nunca fabricar una identidad para un artefacto rechazado» exigía omitirla.
    """
    # Anidación patológica en un bloque json (la entrada de C1, en escala menor).
    v = verify("```json\n" + '{"a": 1, ' * 5_000 + "}\n```")
    assert v["ok"] is False and "hash" not in v
    assert v["blocks"][0]["error"]["code"] == "input-too-complex"

    # Documento mixto: un bloque válido + uno rechazado → sin identidad global.
    m = verify("```python\nx = 1\n```\n```python\ndef (\n```\n")
    assert m["ok"] is False and "hash" not in m
    assert m["blocks"][0]["ok"] is True and "hash" in m["blocks"][0]
    assert m["blocks"][1]["error"]["code"] == "python-syntax"

    # El camino positivo no se toca: documento ok → hash de 64 caracteres.
    ok_doc = verify("```python\nx = 1\n```")
    assert ok_doc["ok"] is True and len(ok_doc["hash"]) == 64


def test_i1_pathological_python_source_is_structured_rejection():
    v = verify("x = 1" + "+1" * 200_000)
    assert v["class"] == "python" and v["ok"] is False and "hash" not in v
    assert v["error"]["code"] == "input-too-complex"


def test_i1_too_complex_verdict_is_deterministic():
    # El mensaje no debe depender del texto (variables) de la excepción.
    assert verify("[" * 100_000) == verify("[" * 100_000)


def test_i1_unparse_recursion_error_is_structured(monkeypatch):
    import ast
    src = "def f():\n    return 1"

    def _boom(_tree):
        raise RecursionError("inyectado por el test")

    monkeypatch.setattr(ast, "unparse", _boom)
    v = verify(src)
    assert v["ok"] is False and v["error"]["code"] == "input-too-complex"
    c = canonicalize(src)
    assert c["ok"] is False and c["error"]["code"] == "input-too-complex"


# ------------------------------------------------------------------
# Determinismo entre procesos (revisión XLIII).
#
# Hallazgo: el núcleo CONGELADO numera sus variables de tipo («[t272]») con un
# contador por proceso cuyo valor depende del orden de iteración de conjuntos,
# que a su vez depende de PYTHONHASHSEED. Medido sobre una respuesta real del
# corpus E5: el mismo texto daba «[t137]» o «[t138]» según el proceso. El
# desenlace (clase, ok, código, hash) era estable, pero el mensaje no, y el
# mensaje forma parte del veredicto y del rastro de auditoría.
# El núcleo no se toca (ADR-014): la capa operativa renumera los IDs por orden
# de aparición dentro de cada mensaje.
#
# Límite divulgado: en el corpus real y en 40.000 programas sintéticos ningún
# mensaje del núcleo trajo DOS variables de tipo distintas (el chequeo aborta
# en la primera disparidad). El camino «≥2 IDs» solo lo cubre el test unitario.
# ------------------------------------------------------------------

# Sonda mínima que hace llegar una variable de tipo fresca hasta el mensaje
# (`map` sobre un escalar): «[tN] ~ i64», con N dependiente del proceso.
PROBE_TVAR_SRC = (
    "#aion 1\n@mod probe/x\n@use std/core@1 (mul, map)\n@cap {}\n\n"
    "fn square : (i64) -> i64 &{} = mul($1, $1)\n"
    "fn p : (i64) -> i64 &{} = map($1, (x) -> square(x))\n"
)


def test_stable_ids_renumbers_by_first_appearance():
    from aionzero.intake import _stable_ids
    msg = "los tipos no unifican | restricción: [t272] ~ (i64) -> i64 ; [t272] ≠ [t280]"
    assert _stable_ids(msg) == ("los tipos no unifican | restricción: [t1] ~ (i64) -> i64"
                                " ; [t1] ≠ [t2]")
    assert _stable_ids("sin identificadores [x1] (t3) [t]") == "sin identificadores [x1] (t3) [t]"
    assert _stable_ids("[t9]") == "[t1]"


def test_core_type_ids_are_stable_within_and_across_messages():
    import re
    v = verify(PROBE_TVAR_SRC)
    assert v["class"] == "aion" and v["ok"] is False
    err = v["error"]
    assert err["code"] == "aion-load" and "[type_mismatch]" in err["message"]
    assert not re.search(r"\[t(?!1\])\d+\]", err["message"]), err["message"]
    # El historial del proceso no cambia el resultado: cada llamada instancie
    # variables nuevas (el contador del núcleo avanza) y el veredicto es el mismo.
    assert verify(PROBE_TVAR_SRC) == verify(PROBE_TVAR_SRC) == v


def test_verdict_is_identical_across_processes_and_hash_seeds():
    import subprocess
    import sys

    repo = Path(__file__).resolve().parents[1]
    texts = [PROBE_TVAR_SRC]
    e5_raw = repo / "experiments" / "e15" / "results" / "e5_real_raw.jsonl"
    assert e5_raw.exists(), "corpus E5 ausente: la prueba perdería su caso real"
    texts += [json.loads(line)["response_text"]
              for line in e5_raw.read_text(encoding="utf-8").splitlines()
              if line.strip() and json.loads(line).get("response_text")]
    code = ("import json, sys; sys.path.insert(0, sys.argv[1]);"
            "from aionzero.intake import verify, canonicalize;"
            "texts = json.loads(sys.argv[2]);"
            "print(json.dumps([[verify(t), canonicalize(t)] for t in texts],"
            " sort_keys=True, ensure_ascii=True))")
    outputs = set()
    for seed in ("0", "7", "13", "99"):          # PYTHONHASHSEED distinto por proceso
        import os
        env = dict(os.environ, PYTHONHASHSEED=seed)
        proc = subprocess.run([sys.executable, "-c", code, str(repo), json.dumps(texts)],
                              capture_output=True, text=True, env=env)
        assert proc.returncode == 0, proc.stderr[-300:]
        outputs.add(proc.stdout)
    assert len(outputs) == 1, "el veredicto depende de la semilla de hash del proceso"
    assert "[t1] ~" in outputs.pop()             # la sonda llegó: el caso no es vacío
