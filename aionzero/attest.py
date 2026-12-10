"""AION INTEROP — R2 (changelog XXXIX): atestación compatible con in-toto
Statement v1, SIN firmar (opción (a) del promotor).

Un Statement pelado sin sobre in-toto; tamper-evident solo por re-verificación
(postura XIII: tamper-evident ≠ firmado). La tooling in-toto que exija sobre
firmado lo rechazará — divulgado, no corregido (política de firma = opción (a)
del promotor, XXXIX).

Diseño fiel a la spec primaria (`in-toto/attestation` `spec/v1`, re-verificada
contra fuente primaria el 2026-12-10 — statement.md · digest_set.md ·
field_types.md):

- `subject.digest` = `{"sha256": <sha256 PLANO de los bytes UTF-8 exactos del
  input>}` — reproducible con cualquier herramienta (`sha256sum`); la spec
  RECOMIENDA sha256 para compatibilidad y los consumidores MUST ignorar claves
  no reconocidas. La identidad canónica AION (sha256 con separación de dominio
  `aion-intake/<clase>-v1` sobre el payload canónico — NO es el sha256 del
  contenido crudo) vive en el PREDICATE (objeto de productor definido por la
  spec), NUNCA etiquetada `sha256` en el DigestSet: hacerlo engañaría a
  consumidores que intenten reproducirlo. Sin claves custom inventadas.
- `predicateType` = TypeURI válido según spec (scheme/authority lowercase,
  versionado, resoluble al repo, no registrado — "TypeURIs are not
  registered").
- SLSA Provenance queda FUERA de alcance semántico: AION no observa builds —
  no hay `buildDefinition`/`runDetails` honestos que llenar; fabricarlos
  violaría la integridad del repo (divulgado, AJ4).

`attest(text, name=None)` → dict:
- artefacto verificable (válido O rechazado de contenido) → in-toto Statement
  v1: `{_type, subject, predicateType, predicate{signed: false,
  intake_version, verdict: <intake.verify tal cual>}}` — el veredicto viaja
  TAL CUAL (fuente única: `intake.verify`; cero lógica duplicada).
- rechazo de guarda (`empty` / `input-too-large` / `non-utf8-text`) →
  rechazo estructurado ESPEJO de intake, SIN statement: no se fabrica digest
  para contenido que la capa no procesa (criterio I1 / AJ3).

NUNCA lanza excepciones por contenido del artefacto (criterio I1). 0 llamadas
API: todo es computación local determinista (stdlib puro: hashlib).
"""
import hashlib

from aionzero.intake import INTAKE_VERSION, verify

ATTEST_VERSION = "aion-attest/v1"

# in-toto Statement v1 (spec/v1/statement.md — re-verificado 2026-12-10).
STATEMENT_TYPE = "https://in-toto.io/Statement/v1"

# predicateType custom de AION — TypeURI válido según field_types.md
# (lowercase, versionado, resoluble al repo; los TypeURI no se registran).
PREDICATE_TYPE = "https://github.com/vjzamo/aion/attestation/aion-verdict/v1"

# Códigos de rechazo de GUARD de intake: estos NO producen statement —
# no se fabrica digest para contenido que la capa no procesa (AJ3).
_GUARD_REJECTION_CODES = frozenset({"empty", "input-too-large", "non-utf8-text"})


def _raw_sha256(text: str) -> str:
    """sha256 PLANO de los bytes UTF-8 exactos del input (sin canonicalizar —
    el digest del subject identifica el contenido tal cual se recibió)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def attest(text, name=None) -> dict:
    """Atestar un artefacto como in-toto Statement v1 SIN firmar.

    `name` (opcional): identificador ResourceDescriptor del subject (nombre de
    fichero, URI…) — se OMITE si no es meaningful (spec: "leave the field
    unset"). Devuelve el Statement, o el rechazo estructurado espejo de intake
    para los rechazos de guarda (`empty` / `input-too-large` / `non-utf8-text`).
    Nunca lanza excepciones por contenido del artefacto (criterio I1).
    """
    verdict = verify(text)
    error = verdict.get("error") or {}
    if error.get("code") in _GUARD_REJECTION_CODES:
        # AJ3: rechazo de guarda → espejo exacto, SIN statement (sin digest
        # fabricado para contenido que la capa no procesa).
        return verdict
    subject = {"digest": {"sha256": _raw_sha256(text)}}
    if name:
        subject["name"] = name
    return {
        "_type": STATEMENT_TYPE,
        "subject": [subject],
        "predicateType": PREDICATE_TYPE,
        "predicate": {
            # Sin firma (opción (a), XXXIX) legible por máquinas: el valor es
            # FORMATO portable de provenance; la integridad es tamper-evident
            # por re-verificación del artefacto — NO firma criptográfica.
            "signed": False,
            "intake_version": INTAKE_VERSION,
            "verdict": verdict,
        },
    }