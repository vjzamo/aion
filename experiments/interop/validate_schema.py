"""Validador de equivalencia: JSON Schema zero-ops/v1.1 ≡ contrato congelado.

Criterios AE1/AE2 (changelog XXXIV — PRE-REGISTRADOS antes de este fichero):
el veredicto del schema (`zero_ops_v1_1.schema.json`, derivado fielmente de
`aionzero/ops.py`) debe coincidir EXACTAMENTE con `ops.validate_op` — 0
discrepancias — sobre:

  1. **Corpus REAL de campaña**: candidatos con forma de ops extraídos de
     `experiments/e15/results/e5_real_raw.jsonl` (registros E5 auténticos):
     extracción determinista — bloques fence ```json + texto completo, solo
     lo parseable por `json.loads`.
  2. **Fixtures de esquinas** (good/bad/quirk) cubriendo todas las reglas de
     `validate_op`/`_require_ref`/`_validate_c`, incluidos los quirks medidos
     del contrato (refs null, `src` sin tipo, hash+name co-presentes).
  3. **Sobre y punto de entrada semántico**: casos de envelope (espejo de los
     pre-cheques de `apply_ops`: bad_payload/bad_op) + quirks estructurales
     rechazados por la capa SEMÁNTICA con error estructurado (medido con
     `apply_ops` real sobre un store con ground truth verificado).

Requiere `jsonschema` (dependencia de DESARROLLO de este script únicamente —
`experiments/` nunca entra en la wheel; `aionzero` sigue en cero dependencias).
Salida determinista: sin reloj, sin red.

Ejecutar: python3 experiments/interop/validate_schema.py   (exit 0 = equivalencia 100%)
"""
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from jsonschema import Draft202012Validator  # noqa: E402

from aionzero.ops import apply_ops, validate_op  # noqa: E402
from aionzero.store import HashStore  # noqa: E402

SCHEMA_PATH = Path(__file__).resolve().parent / "zero_ops_v1_1.schema.json"
CORPUS_PATH = REPO / "experiments" / "e15" / "results" / "e5_real_raw.jsonl"
FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)

# Ground truth verificado (fixture real de `aionzero/test_zero_v11.py`, ex_adts)
_SRC_SHAPE = """@use std/core@1 (fadd, fmul)
typ Shape = Circle(f64) | Rect(f64, f64)
fn area : (Shape) -> f64 &{} = match $1 { case Circle(r) -> fmul(r, r), case Rect(w, h) -> fmul(w, h) }
fn total : (Shape, Shape) -> f64 &{} = fadd(area($1), area($2))
fn id_shape : (Shape) -> Shape &{} = $1
"""

# (etiqueta, op, expected) — expected ∈ {"good","bad","quirk"}: cada fixture se
# contrasta contra `validate_op` (referencia congelada): el schema debe COINCIDIR
# con su veredicto. "quirk" = aceptación estructural medida del contrato que la
# capa semántica rechaza (§3 lo mide con apply_ops real).
FIXTURES = [
    # ---- good: las 6 kinds + variantes de ref + $c (todas válidas) ----
    ("good add mínimo", {"op": "add", "src": "fn f : (f64) -> f64 &{} = $1"}, "good"),
    ("good replace por name", {"op": "replace", "name": "f", "src": "fn f : (f64) -> f64 &{} = $1"}, "good"),
    ("good replace por hash #hex", {"op": "replace", "hash": "#abc12345", "src": "fn f : (f64) -> f64 &{} = $1"}, "good"),
    ("good replace hash+name", {"op": "replace", "hash": "#deadbeef", "name": "f", "src": "fn f : (f64) -> f64 &{} = $1"}, "good"),
    ("good remove por name", {"op": "remove", "name": "f"}, "good"),
    ("good remove por hash hex≥8", {"op": "remove", "hash": "0123456789abcdef"}, "good"),
    ("good call args vacíos", {"op": "call", "name": "f", "args": []}, "good"),
    ("good call hash+$c ADT", {"op": "call", "hash": "#abc12345", "name": "f", "args": [{"$c": ["Circle", [3.0]]}]}, "good"),
    ("good call $c anidado", {"op": "call", "name": "f", "args": [{"$c": ["W", [{"$c": ["C", [1, "x"]]}]]}]}, "good"),
    ("good call $c con campos extra (ignorados)", {"op": "call", "name": "f", "args": [{"$c": ["C", [1]], "nota": "extra"}]}, "good"),
    ("good call args escalares+lista", {"op": "call", "name": "f", "args": [1, "s", True, None, [1, 2]]}, "good"),
    ("good query por name", {"op": "query", "name": "f"}, "good"),
    ("good list", {"op": "list"}, "good"),
    # ---- bad: cada regla de validate_op/_require_ref/_validate_c ----
    ("bad op no-dict", "add", "bad"),
    ("bad kind desconocido", {"op": "frobnicate"}, "bad"),
    ("bad sin campo op", {"src": "x"}, "bad"),
    ("bad add sin src", {"op": "add"}, "bad"),
    ("bad add con campo extra", {"op": "add", "src": "x", "hash": "#abc"}, "bad"),
    ("bad replace sin ref", {"op": "replace", "src": "x"}, "bad"),
    ("bad remove sin ref", {"op": "remove"}, "bad"),
    ("bad call sin ref", {"op": "call", "args": []}, "bad"),
    ("bad call sin args", {"op": "call", "name": "f"}, "bad"),
    ("bad call args no-lista", {"op": "call", "name": "f", "args": 42}, "bad"),
    ("bad call args dict sin $c", {"op": "call", "name": "f", "args": [{"a": 1}]}, "bad"),
    ("bad $c no-lista", {"op": "call", "name": "f", "args": [{"$c": "Circle"}]}, "bad"),
    ("bad $c len 1", {"op": "call", "name": "f", "args": [{"$c": ["Circle"]}]}, "bad"),
    ("bad $c len 3", {"op": "call", "name": "f", "args": [{"$c": ["C", [1], 2]}]}, "bad"),
    ("bad $c[0] no-str", {"op": "call", "name": "f", "args": [{"$c": [5, []]}]}, "bad"),
    ("bad $c[1] no-lista", {"op": "call", "name": "f", "args": [{"$c": ["C", "x"]}]}, "bad"),
    ("bad $c anidado inválido (nieto sin $c)", {"op": "call", "name": "f", "args": [{"$c": ["C", [{}]]}]}, "bad"),
    ("bad hash corto sin #", {"op": "remove", "hash": "abc123"}, "bad"),
    ("bad hash hex mayúsculas", {"op": "remove", "hash": "ABCDEF12"}, "bad"),
    ("bad hash 7 hex", {"op": "remove", "hash": "abcdef1"}, "bad"),
    ("bad name no-str", {"op": "remove", "name": 42}, "bad"),
    ("bad hash no-str no-null", {"op": "remove", "hash": 42}, "bad"),
    ("bad list con campo extra", {"op": "list", "name": "f"}, "bad"),
    ("bad query con args extra", {"op": "query", "name": "f", "args": []}, "bad"),
    # ---- quirk: aceptación estructural MEDIDA del contrato (la semántica rechaza) ----
    ("quirk remove hash null", {"op": "remove", "hash": None}, "quirk"),
    ("quirk remove name null", {"op": "remove", "name": None}, "quirk"),
    ("quirk remove hash '#' sin hex", {"op": "remove", "hash": "#zz"}, "quirk"),
    ("quirk add src no-string", {"op": "add", "src": 42}, "quirk"),
    ("quirk replace src dict", {"op": "replace", "name": "area", "src": {"a": 1}}, "quirk"),
    ("quirk hash+name co-presentes (early-return sin chequeo)", {"op": "remove", "hash": "#abc", "name": 42}, "quirk"),
]

# Casos de envelope: (objeto, espejo_esperado) — el espejo reproduce los
# pre-cheques de apply_ops: 'ops' debe ser lista y cada elemento pasar
# validate_op (bad_payload / bad_op).
ENVELOPE_CASES = [
    ({"ops": []}, True),
    ({"ops": [{"op": "list"}]}, True),
    ({"ops": "x"}, False),
    ({}, False),
    ({"ops": [{"op": "frobnicate"}]}, False),
]


def extract_candidates(text):
    """Extracción determinista de candidatos con forma de ops de un texto real:
    bloques fence ```json + texto completo; solo blobs parseables por json.loads.
    Misma lógica medida en el sondeo del corpus (51 regs → 9 blobs → 24 candidatos)."""
    out = []
    blobs = FENCE_RE.findall(text) or [text]
    for b in blobs:
        b = b.strip()
        if not (b.startswith("{") or b.startswith("[")):
            continue
        try:
            v = json.loads(b)
        except Exception:  # noqa: BLE001 — corpus real: no-parseable = fuera
            continue
        if isinstance(v, dict) and isinstance(v.get("ops"), list):
            out.extend(v["ops"])
        elif isinstance(v, dict) and "op" in v:
            out.append(v)
        elif isinstance(v, list):
            out.extend(v)
    return out


def envelope_mirror(obj):
    """Espejo estructural de los pre-cheques de apply_ops (sin ejecutar nada)."""
    if not isinstance(obj, dict):
        return False, None
    ops = obj.get("ops")
    if not isinstance(ops, list):
        return False, None
    return all(validate_op(o) is None for o in ops), ops


def main():
    ok = True
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    # 0) El schema en sí debe ser JSON Schema válido (draft 2020-12)
    Draft202012Validator.check_schema(schema)
    print("0) schema válido como JSON Schema draft 2020-12 (check_schema)")

    op_val = Draft202012Validator({"$ref": "#/$defs/op", "$defs": schema["$defs"]})
    env_val = Draft202012Validator(schema)

    mismatches = []

    def check(label, cand):
        nonlocal ok
        s = op_val.is_valid(cand)
        c = validate_op(cand)
        if s != (c is None):
            mismatches.append((label, s, c))
        return s, c

    # 1) Fixtures de esquinas (good/bad/quirk) — contraste contra validate_op
    counts = {"good": 0, "bad": 0, "quirk": 0}
    for label, cand, kind in FIXTURES:
        s, c = check(label, cand)
        counts[kind] += 1
        if kind != "good" and s:
            # bad/quirk estructuralmente válidos: solo los quirk DEBEN pasar estructura
            if kind == "bad":
                mismatches.append((label + " [bad pasó estructura]", s, c))
    n_fix = len(FIXTURES)
    print(f"1) fixtures: {n_fix} ({counts['good']} good / {counts['bad']} bad / "
          f"{counts['quirk']} quirk) — veredicto schema ≡ validate_op")

    # 2) Corpus REAL de campaña (e5_real_raw.jsonl)
    recs = [json.loads(l) for l in CORPUS_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    with_text = [r for r in recs if r.get("response_text")]
    cands = []
    for r in with_text:
        cands.extend(extract_candidates(r["response_text"]))
    n_real_valid = 0
    for i, cand in enumerate(cands):
        s, c = check(f"corpus[{i}]", cand)
        if c is None:
            n_real_valid += 1
    print(f"2) corpus real: {len(recs)} regs E5 · {len(with_text)} con response_text · "
          f"{len(cands)} candidatos ops extraídos (estructuralmente válidas: {n_real_valid})")

    # 2b) Capa SEMÁNTICA sobre los candidatos reales — apply_ops en sombra
    # (mecanismo EXACTO de graduación Z5/E1): mide la validez que de verdad
    # importa (estructura ≠ semántica: los hábitos Z5 son de src, no de forma).
    sem_valid = 0
    sem_codes = {}
    for cand in cands:
        r = apply_ops(HashStore(), [cand])
        if r.get("ok"):
            sem_valid += 1
        else:
            code = str((r.get("error") or {}).get("code", "?"))
            sem_codes[code] = sem_codes.get(code, 0) + 1
    print(f"2b) semántica real (apply_ops sombra — mecanismo Z5): válidas "
          f"{sem_valid}/{len(cands)} · códigos de rechazo: {sem_codes}")

    # 2c) Brecha de formato (lo que la decodificación restringida evita): regs
    # del brazo G-aion-zero que NO produjeron JSON de ops extraíble.
    g_regs = [r for r in with_text if r.get("mode") == "G-aion-zero"]
    g_with = sum(1 for r in g_regs if extract_candidates(r["response_text"]))
    print(f"2c) brecha de formato (G-aion-zero): {g_with}/{len(g_regs)} regs con ops "
          f"JSON extraíble · {len(g_regs) - g_with} sin JSON parseable = clase que el "
          f"schema restringido previene (validez sintáctica bajo restricción es trivial)")

    # 3) Envelope + punto de entrada semántico (apply_ops REAL)
    for obj, expected in ENVELOPE_CASES:
        mirror, ops_list = envelope_mirror(obj)
        s = env_val.is_valid(obj)
        if s != mirror or mirror != expected:
            mismatches.append((f"envelope {obj!r}", s, f"mirror={mirror} esperado={expected}"))
    print(f"3) envelope: {len(ENVELOPE_CASES)} casos — veredicto schema ≡ espejo de "
          f"pre-cheques de apply_ops (bad_payload/bad_op)")

    st = HashStore()
    r_add = apply_ops(st, [{"op": "add", "src": _SRC_SHAPE}])
    if not r_add.get("ok"):
        print("DEFECTO: el store base con ground truth no construye — aborta")
        return 1
    sem_checked = 0
    for label, cand, kind in FIXTURES:
        if kind != "quirk":
            continue
        r = apply_ops(st, [cand])
        err = r.get("error") or {}
        sem_ok = r.get("ok") is False and bool(err.get("code")) and bool(err.get("message"))
        sem_checked += 1
        print(f"   semántica: {label} → ok={r.get('ok')} code={err.get('code')} "
              f"| {str(err.get('message'))[:60]}")
        if not sem_ok:
            mismatches.append((label + " [quirk NO rechazado por la semántica]", None, r))
    # punto de entrada semántico: lote no-lista y op desconocida
    r1 = apply_ops(st, "no-es-lista")
    r2 = apply_ops(st, [{"op": "frobnicate"}])
    entry_ok = (r1.get("ok") is False and (r1.get("error") or {}).get("code") == "bad_payload"
                and r2.get("ok") is False and (r2.get("error") or {}).get("code") == "bad_op")
    if not entry_ok:
        mismatches.append(("entrada semántica bad_payload/bad_op", None, (r1, r2)))
    print(f"   semántica: {sem_checked} quirks estructurales rechazados con error estructurado + "
          f"bad_payload/bad_op medidos: {entry_ok}")

    # Resumen
    total = n_fix + len(cands) + len(ENVELOPE_CASES)
    print(f"RESUMEN: {total} casos ({n_fix} fixtures + {len(cands)} corpus real + "
          f"{len(ENVELOPE_CASES)} envelope) · discrepancias: {len(mismatches)}")
    for m in mismatches[:10]:
        print(f"   DISCREPANCIA: {m}")
    verdict = "PASS" if not mismatches else "FAIL"
    print(f"EQUIVALENCIA schema≡contrato {verdict} — 0 discrepancias requerido (AE1) · "
          f"quirks semánticamente rechazados medidos (AE2) · jsonschema solo en experiments/")
    return 0 if not mismatches else 1


if __name__ == "__main__":
    sys.exit(main())