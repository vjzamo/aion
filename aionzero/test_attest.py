"""Tests de la atestación R2 (changelog XXXIX, criterios AJ1–AJ4).

Statement in-toto v1 SIN firmar (opción (a) del promotor): formato fiel a la
spec primaria (`in-toto/attestation` `spec/v1`, re-verificada 2026-12-10),
determinismo byte-idéntico, anclaje a la identidad publicada cross-impl,
rechazos honestos de guarda/contenido (criterio I1).
"""
import hashlib
import json
from pathlib import Path

from aionzero import intake
from aionzero.attest import (
    PREDICATE_TYPE,
    STATEMENT_TYPE,
    attest,
)

REPO = Path(__file__).resolve().parents[1]
EX_ARITH = REPO / "prototype" / "examples" / "ex_arith.aion"
EX_ARITH_TEXT = EX_ARITH.read_text(encoding="utf-8")
HOP_BAD = REPO / "examples" / "02_agent_relay" / "hop_bad.aion"
# Identidad publicada de EX_ARITH (identity_demo.py / relay — cross-impl).
PUBLISHED_IDENTITY_PREFIX = "2d566bee"


def test_statement_structure_faithful_to_spec():
    """AJ1: los cuatro campos del Statement v1, cero campos inventados;
    `name` omitido si no es meaningful (spec: 'leave the field unset');
    digest = sha256 PLANO del input exacto (reproducible con sha256sum)."""
    st = attest(EX_ARITH_TEXT)
    assert st["_type"] == STATEMENT_TYPE == "https://in-toto.io/Statement/v1"
    assert st["predicateType"] == PREDICATE_TYPE
    assert isinstance(st["predicate"], dict)
    assert len(st["subject"]) == 1
    subj = st["subject"][0]
    assert "name" not in subj
    assert set(subj["digest"]) == {"sha256"}
    assert subj["digest"]["sha256"] == hashlib.sha256(
        EX_ARITH_TEXT.encode("utf-8")).hexdigest()
    named = attest(EX_ARITH_TEXT, name="ex_arith.aion")
    assert named["subject"][0]["name"] == "ex_arith.aion"


def test_attest_determinism_byte_identical():
    """AJ2: attest ×2 → JSON byte-idéntico (sort_keys; SIN timestamp de reloj
    — divulgado: el timestamp es responsabilidad de una futura capa firmada)."""
    a = json.dumps(attest(EX_ARITH_TEXT), sort_keys=True, ensure_ascii=False)
    b = json.dumps(attest(EX_ARITH_TEXT), sort_keys=True, ensure_ascii=False)
    assert a == b


def test_anchored_to_published_identity_not_parallel_hash():
    """AJ2: `predicate.verdict.hash` == identidad publicada `2d566bee…`
    (la atestación se ancla a la identidad cross-impl, NO crea un hash
    paralelo); el digest del subject es el sha256 PLANO del crudo — distintos
    por diseño: la identidad canónica AION no es el sha256 del contenido."""
    st = attest(EX_ARITH_TEXT)
    identity = st["predicate"]["verdict"]["hash"]
    assert identity.startswith(PUBLISHED_IDENTITY_PREFIX)
    raw = st["subject"][0]["digest"]["sha256"]
    assert raw != identity
    assert len(raw) == 64


def test_predicate_signed_flag_and_intake_version():
    """AJ4: `signed: false` legible por máquinas (opción (a) del promotor —
    sin firma, tamper-evident solo por re-verificación) + procedencia."""
    pred = attest(EX_ARITH_TEXT)["predicate"]
    assert pred["signed"] is False
    assert pred["intake_version"] == intake.INTAKE_VERSION
    assert set(pred) == {"signed", "intake_version", "verdict"}


def test_invalid_artifact_still_statement_with_rejection_verdict():
    """AJ3: rechazo de CONTENIDO (`aion-syntax`) → SÍ statement (el contenido
    existe y es hasheable: sha256 plano del crudo) con verdict ok=false y el
    código exacto — cero semántica fingida."""
    bad = HOP_BAD.read_text(encoding="utf-8")
    st = attest(bad, name="hop_bad.aion")
    assert st["_type"] == STATEMENT_TYPE
    v = st["predicate"]["verdict"]
    assert v["ok"] is False
    assert v["error"]["code"] == "aion-syntax"
    assert st["subject"][0]["digest"]["sha256"] == hashlib.sha256(
        bad.encode("utf-8")).hexdigest()


def test_guard_rejections_mirrored_without_statement():
    """AJ3: rechazos de GUARD (`empty` / `input-too-large` / `non-utf8-text`)
    → rechazo estructurado espejo de intake, SIN statement: no se fabrica
    digest para contenido que la capa no procesa (I1)."""
    assert attest("")["error"]["code"] == "empty"
    assert attest("   ")["error"]["code"] == "empty"
    assert attest("\ud800")["error"]["code"] == "non-utf8-text"
    oversized = attest("x" * (intake.MAX_INPUT_CHARS + 1))
    assert oversized["error"]["code"] == "input-too-large"
    for out in (attest(""), attest("\ud800"), oversized):
        assert "_type" not in out
        assert out["ok"] is False
        assert out["error"]["code"]


def test_non_textual_input_mirrors_empty_never_crashes():
    """AJ3/I1: entrada no textual (None, int, bytes) → espejo 'empty',
    NUNCA excepción por contenido."""
    for bad in (None, 42, b"bytes", ["lista"]):
        out = attest(bad)
        assert "_type" not in out
        assert out["ok"] is False
        assert out["error"]["code"] == "empty"


def test_prose_statement_honest_non_structural():
    """AJ1: prosa → statement con veredicto honesto `non_structural` (la capa
    no finge entender texto libre); la identidad vive en el predicate."""
    st = attest("Notas libres del agente. Nada estructural aquí.\n",
                name="notes.md")
    v = st["predicate"]["verdict"]
    assert v["class"] == "prose"
    assert v["verdict"] == "non_structural"
    assert v["ok"] is True
    assert v["hash"]
    assert st["subject"][0]["name"] == "notes.md"


def test_json_roundtrip_utf8_with_accents_and_symbols():
    """AJ1: el statement es JSON estándar — serializa y reparsea intacto,
    conservando los diacríticos/símbolos de los mensajes de veredicto en
    español (p. ej. el `repair` de aion-syntax: 'sintaxis AION válida…')."""
    st = attest(HOP_BAD.read_text(encoding="utf-8"), name="hop_bad.aion")
    s = json.dumps(st, ensure_ascii=False, sort_keys=True)
    assert json.loads(s) == st
    assert "válida" in s  # no-ASCII preservado (ensure_ascii=False)