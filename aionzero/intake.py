"""AION INTEROP — FASE 6 (ADR-016): ingestión canónica y verificación de
artefactos generados por IA.

AION va donde está la IA: ingiere artefactos reales (AION, Python, ops-JSON,
JSON, prosa), los clasifica, los canonicaliza de forma determinista
(sha256 con separación de dominio por clase) y devuelve veredictos
estructurados. La IA nunca necesita aprender AION para obtener valor de la
capa. Coste de API cero: todo es computación local determinista, sin llamadas
externas.

Canonicalización (NO transpilación — OUT divulgado en ADR-016):
- python    : `ast.parse` → `ast.unparse` (texto normalizado estable) +
              metadata (defs/imports). Rechazo estructurado si no compila.
- ops-json  : contrato zero-ops/v1.1 con `HashStore()`+`apply_ops` en sombra —
              fidelidad EXACTA a la graduación Z5 de la campaña E1 (mismo
              mecanismo, mismo store vacío). JSON canónico (claves ordenadas,
              compacto) para el hash del sobre.
- aion      : núcleo CONGELADO (`parse` + `Program.load`) y `module_hash`
              congelado — identidad cross-implementación (proto-rs da el mismo
              hash, auditado en changelog XXIII).
- json      : parse estricto + JSON canónico.
- prose     : veredicto `non_structural` HONESTO — la capa no finge entender
              texto libre; hash de los bytes crudos.

Los bloques de código cercados (```lang … ```) se extraen deterministas
(extracción, no reparación). El campo `repair` de los errores es una GUÍA
estructurada para la IA llamante; la capa NUNCA repara artefactos (criterio
I1, changelog XXIV).
"""
import ast
import hashlib
import json
import re

from aionzero.ops import apply_ops
from aionzero.store import HashStore

INTAKE_VERSION = "aion-intake/v1"

# AH1 (changelog XXXVII) — política de tamaño PRE-REGISTRADA (no tunable tras
# el resultado): artefactos > 8M chars → rechazo estructurado `input-too-large`.
# Antes se procesaban (segundos de cómputo); el cambio de política está
# divulgado en el changelog. Comportamiento ≤ límite: INVARIANTE.
MAX_INPUT_CHARS = 8_000_000

# XLV (AN4) — umbral de anidación PRE-REGISTRADO, elegido ANTES de la medición
# y no tunable después: los 50 ficheros de artefactos reales del repositorio
# (`experiments/`, `benchmarks/`) alcanzan una profundidad máxima de 14; 1_000
# queda ~70× por encima de lo observado y por debajo de cualquier límite de
# recursión razonable.
#
# Por qué existe: el veredicto de un artefacto con anidación patológica
# dependía del intérprete. Medido en CI el 2026-12-11, CPython 3.14.10 eleva un
# error de parseo normal donde CPython 3.14.4 y 3.12 elevan RecursionError; con
# lo primero el artefacto caía a `prose` (ok=True) y con lo segundo salía
# `input-too-complex`. Mismo texto, veredicto distinto según la versión: eso
# contradice la promesa central del proyecto. La guarda fija el veredicto sin
# depender de qué error lance el intérprete.
MAX_NESTING_DEPTH = 1_000

# Clases de artefacto reconocidas por la capa.
AION = "aion"
PYTHON = "python"
OPS_JSON = "ops-json"
JSON = "json"
PROSE = "prose"

# Fences ```lang\n…``` — extracción determinista (no reparación).
_FENCE_RE = re.compile(r"```([a-zA-Z0-9_+*-]*)[ \t]*\r?\n(.*?)```", re.DOTALL)
# Heurística divulgada: si alguna de las primeras 40 líneas parece código,
# el artefacto se verifica como Python (rechazo estructurado si no compila);
# si no, se clasifica como prosa honesta.
_CODE_LINE_RE = re.compile(r"^\s*(def |class |import |from |fn |@|\w[\w\.]*\s*=)")
# Marcador distintivo de def AION SIN cabecera (#aion/@mod): 'fn nombre :' no
# puede ser Python válido — cazado por test antes del cierre (changelog XXIV).
_AION_DEF_RE = re.compile(r"^fn \w+\s*:")


def _domain(cls: str, payload: bytes) -> str:
    """sha256 con separación de dominio por clase: el mismo payload bajo
    clases distintas produce hashes distintos (criterio I3)."""
    h = hashlib.sha256()
    h.update(("aion-intake/" + cls + "-v1").encode("utf-8"))
    h.update(b"\x00")
    h.update(payload)
    return h.hexdigest()


# XLIII (revisión) — variables de tipo del núcleo CONGELADO («[t272]»). El núcleo
# las numera con un contador por proceso cuyo valor depende del orden de
# iteración de conjuntos (PYTHONHASHSEED): el mismo texto, solo, en dos procesos
# recién arrancados, daba «[t137]» o «[t138]». El desenlace (clase, ok, código,
# hash) era estable; el mensaje no, y el mensaje forma parte del veredicto y del
# rastro de auditoría. El núcleo no se modifica (ADR-014): la capa renumera los
# IDs por orden de primera aparición dentro de cada mensaje.
_TYPE_ID_RE = re.compile(r"\[(t\d+)\]")


def _stable_ids(message: str) -> str:
    """«… [t272] ~ (i64) -> i64 ; [t272] ≠ [t280]» → «… [t1] ~ … ; [t1] ≠ [t2]».

    Solo se aplica a mensajes que emiten variables de tipo del núcleo (chequeo
    de tipos); los mensajes de validación, que citan valores del usuario, se
    dejan intactos."""
    names: dict[str, str] = {}

    def repl(m: "re.Match") -> str:
        return "[" + names.setdefault(m.group(1), f"t{len(names) + 1}") + "]"

    return _TYPE_ID_RE.sub(repl, message)


def _canon_json(obj) -> bytes:
    """JSON canónico determinista: claves ordenadas, separadores compactos."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def _non_utf8_rejection(cls=None) -> dict:
    """Rechazo estructurado AH1 (fix defecto #1, changelog XXXVII): texto no
    representable en UTF-8 — surrogados sueltos crudos O producidos por
    escapes `\\udXXXX` de json.loads. Criterio I1: NUNCA excepción por
    contenido. Los hashes de artefactos válidos NO cambian (solo inputs que
    antes CRASHABAN pasan a rechazo estructurado)."""
    return {"class": cls, "ok": False,
            "error": {"code": "non-utf8-text",
                      "message": "texto no representable en UTF-8 (surrogados "
                                 "sueltos — p. ej. escapes \\udXXXX huérfanos)",
                      "repair": "re-emitir el artefacto como texto UTF-8 válido"}}


def _guard_size(text: str):
    """Guarda de tamaño AH1 — O(1) sobre len(); rechazo estructurado exacto."""
    if len(text) > MAX_INPUT_CHARS:
        return {"class": None, "ok": False,
                "error": {"code": "input-too-large",
                          "message": f"artefacto de {len(text)} chars excede el "
                                     f"límite pre-registrado de {MAX_INPUT_CHARS}",
                          "repair": "dividir el artefacto en partes ≤ límite o "
                                    "verificarlo por bloque"}}
    return None


def _guard_utf8(text: str):
    """Guarda de representabilidad UTF-8 AH1 (fix defecto #1): surrogados
    sueltos crudos → rechazo estructurado en vez de UnicodeEncodeError.
    Coste: un pase de encode O(n), del mismo orden que el procesado posterior."""
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return _non_utf8_rejection()
    return None


def _nesting_depth(text: str) -> int:
    """Profundidad máxima de corchetes/llaves. O(n), un solo pase, sin estado.

    Cuenta también los corchetes que van dentro de cadenas. Es deliberado: la
    guarda solo se aplica a artefactos que YA fallaron el parseo y cuyo objetivo
    es detectar anidación patológica, no medir JSON válido. Un artefacto válido
    nunca llega aquí.
    """
    depth = 0
    deepest = 0
    for ch in text:
        if ch == "[" or ch == "{":
            depth += 1
            if depth > deepest:
                deepest = depth
        elif ch == "]" or ch == "}":
            depth -= 1
    return deepest


def _too_complex(cls=None) -> dict:
    """Rechazo estructurado por límite de recursión de Python (revisión XLIII,
    criterio I1): `json.loads`, `ast.parse` y `ast.unparse` elevan
    RecursionError ante anidación o complejidad extrema. El mensaje es fijo
    (el de la excepción depende de la pila → rompería el determinismo).
    Hermano de `input-too-large`; los hashes de artefactos válidos NO cambian."""
    return {"class": cls, "ok": False,
            "error": {"code": "input-too-complex",
                      "message": "anidación excesiva para el verificador "
                                 "(límite de recursión)",
                      "repair": "reducir la anidación o dividir el artefacto "
                                "en partes verificables"}}


def extract_fenced(text: str) -> list:
    """Extrae bloques (lang, cuerpo) de fences ```lang … ``` en orden."""
    return [(m.group(1).lower(), m.group(2)) for m in _FENCE_RE.finditer(text)]


def _py_meta(tree) -> dict:
    defs, imports = [], []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defs.append(node.name)
        elif isinstance(node, ast.Import):
            imports.extend(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.append(node.module or "")
    return {"defs": defs, "imports": imports}


def _verify_python(src: str) -> dict:
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return {"class": PYTHON, "ok": False,
                "error": {"code": "python-syntax",
                          "message": f"SyntaxError línea {e.lineno}: {e.msg}",
                          "repair": "corregir la sintaxis señalada; el artefacto "
                                    "no es Python válido (la capa no lo repara)"}}
    except RecursionError:               # XLIII: fuente patológica — I1
        return _too_complex(PYTHON)
    try:
        canon = ast.unparse(tree).encode("utf-8")
    except RecursionError:               # XLIII: idem (profundidad del árbol)
        return _too_complex(PYTHON)
    return {"class": PYTHON, "ok": True,
            "hash": _domain("python", canon),
            "canonical_bytes": len(canon),
            "metadata": _py_meta(tree)}


def _verify_aion(src: str) -> dict:
    """Verificación AION sobre el núcleo CONGELADO (sin modifications):
    parse + Program.load (typecheck y @use) + module_hash canónico."""
    from aioncore import serial
    from aioncore.interp import Program
    from aioncore.parser import parse
    try:
        m = parse(src)
    except Exception as e:  # noqa: BLE001 — ParseError y variantes del núcleo
        return {"class": AION, "ok": False,
                "error": {"code": "aion-syntax",
                          "message": f"{type(e).__name__}: {e}"[:200],
                          "repair": "sintaxis AION válida: #aion 1 / @mod / "
                                    "fn nombre : (tipos) -> tipo &{{}} = cuerpo"}}
    try:
        prog = Program({m.name: src})
        prog.load(m.name)
    except Exception as e:  # noqa: BLE001 — CheckError/AionError del núcleo
        return {"class": AION, "ok": False,
                "error": {"code": "aion-load",
                          "message": _stable_ids(f"{type(e).__name__}: {e}")[:200],
                          "repair": "resolver tipos y @use antes del load"}}
    return {"class": AION, "ok": True,
            "hash": serial.module_hash(m),  # identidad cross-impl (proto-rs)
            "metadata": {"module": m.name, "defs": len(m.defs)}}


def _verify_ops_json(obj) -> dict:
    """Sobre ops: verificación de fidelidad Z5 — `apply_ops` en store sombra
    vacío (mismo mecanismo que graduó la campaña E1). Nunca repara."""
    ops = obj.get("ops")
    if not isinstance(ops, list):
        return {"class": OPS_JSON, "ok": False,
                "error": {"code": "ops-envelope",
                          "message": "'ops' debe ser una lista JSON",
                          "repair": 'sobre válido: {"ops": [ … ]} (zero-ops/v1.1)'}}
    st = HashStore()
    try:
        r = apply_ops(st, ops)
    except Exception as e:  # noqa: BLE001
        return {"class": OPS_JSON, "ok": False,
                "error": {"code": "ops-apply",
                          "message": f"{type(e).__name__}: {e}"[:200],
                          "repair": "validar cada op contra el contrato "
                                    "zero-ops/v1.1 (add/replace/remove/call/query/list)"}}
    if not r.get("ok"):
        err = r.get("error") or {}
        code = str(err.get("code", "ops-invalid"))[:120]
        message = str(err.get("message", ""))
        if code.startswith("check:"):       # mensaje del núcleo (store._check_err)
            message = _stable_ids(message)
        return {"class": OPS_JSON, "ok": False,
                "error": {"code": code,
                          "message": message[:200],
                          "repair": str(err.get("repair", ""))[:200]},
                "metadata": {"ops": len(ops)}}
    try:
        canon = _canon_json(obj)
    except UnicodeEncodeError:          # AH1: escapes \udXXXX en el sobre
        return _non_utf8_rejection(OPS_JSON)
    return {"class": OPS_JSON, "ok": True,
            "hash": _domain("ops-json", canon),
            "metadata": {"ops": len(ops), "version": "zero-ops/v1.1"}}


def _verify_prose(text: str) -> dict:
    return {"class": PROSE, "ok": True, "verdict": "non_structural",
            "hash": _domain("prose", text.encode("utf-8")),
            "metadata": {"chars": len(text), "lines": text.count("\n") + 1},
            "note": "la capa no finge entender texto libre: clasificación "
                    "no estructural honesta (patrón del shim)"}


def _classify_raw(text: str) -> dict:
    s = text.lstrip()
    if (s.startswith("#aion") or s.startswith("@mod") or "\n@mod " in text
            or _AION_DEF_RE.match(s)):
        return _verify_aion(text)
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        obj = None
        # XLV (AN4): el veredicto de la anidación patológica no debe depender de
        # qué error lance el intérprete. Si el texto empieza como estructura y
        # su anidación supera el umbral pre-registrado, el rechazo es el mismo en
        # todas las versiones. Medido: CPython 3.14.10 elevaba un error de
        # parseo normal (→ prose, ok=True) donde 3.14.4 y 3.12 elevan
        # RecursionError (→ input-too-complex).
        if text.lstrip()[:1] in ("[", "{") and _nesting_depth(text) > MAX_NESTING_DEPTH:
            return _too_complex(None)
    except RecursionError:               # XLIII: anidación extrema — I1
        return _too_complex(None)
    if isinstance(obj, dict) and "ops" in obj:
        return _verify_ops_json(obj)
    if obj is not None:
        try:
            canon = _canon_json(obj)
        except UnicodeEncodeError:      # AH1: escapes \udXXXX → surrogate suelto
            return _non_utf8_rejection(JSON)
        return {"class": JSON, "ok": True, "hash": _domain("json", canon),
                "canonical_bytes": len(canon)}
    looks_code = any(_CODE_LINE_RE.match(ln)
                     for ln in text.splitlines()[:40])
    if looks_code:
        return _verify_python(text)
    return _verify_prose(text)


def verify(text) -> dict:
    """Veredicto estructurado de ingestión para un artefacto real.

    Devuelve {class, ok, hash?, metadata?, error{code,message,repair?},
    verdict?, note?} — JSON-serie siempre. NUNCA lanza excepciones por
    contenido del artefacto (criterio I1: cero crashes); NUNCA repara.
    """
    if not isinstance(text, str) or not text.strip():
        return {"class": None, "ok": False,
                "error": {"code": "empty",
                          "message": "artefacto vacío o no textual",
                          "repair": "proporcionar contenido textual"}}
    guard = _guard_size(text) or _guard_utf8(text)   # AH1 (XXXVII)
    if guard is not None:
        return guard
    fenced = extract_fenced(text)
    if fenced:
        blocks = []
        hashes = []
        all_ok = True
        all_python = True
        for i, (lang, body) in enumerate(fenced):
            v = _verify_python(body) if lang in ("py", "python") else _classify_raw(body)
            v = dict(v, block=i, lang=lang or "none")
            blocks.append(v)
            if v.get("hash"):
                hashes.append(v["hash"])
            all_ok = all_ok and bool(v.get("ok"))
            all_python = all_python and v.get("class") == PYTHON
        # XLV (C1): un documento rechazado NO lleva la clave "hash" — ni siquiera
        # con valor None. La promesa pública es «nunca fabricar una identidad
        # para un artefacto rechazado» y C1 comprueba la PRESENCIA de la clave.
        # El documento es ok sólo si todos los bloques lo son; en ese caso
        # `hashes` es no vacío y la clave existe con el hash del documento
        # (orden de claves idéntico al histórico para los documentos ok).
        verdict = {"class": PYTHON if all_python else "fenced-mixed",
                   "ok": all_ok, "blocks": blocks}
        if all_ok and hashes:
            verdict["hash"] = _domain("fenced", "\x00".join(hashes).encode())
        verdict["metadata"] = {"blocks": len(blocks)}
        return verdict
    return _classify_raw(text)


def canonicalize(text):
    """Texto canónico determinista de un artefacto (F7 slice 1, ADR-016).

    Devuelve {class, ok, canonical?, hash?, blocks?}:
    - python    → `ast.unparse` (texto normalizado estable)
    - json      → JSON canónico (claves ordenadas, compacto)
    - ops-json  → JSON canónico del sobre
    - aion      → módulo canónico del núcleo CONGELADO (`A.module`)
    - prosa     → `canonical: None` — la prosa NO tiene forma canónica
                  (veredicto honesto; la capa no lo inventa)
    - fenced    → canonicalización POR BLOQUE (slice 1; el hash del documento
                  completo queda en `verify`)
    No modifica el artefacto (criterio I1: cero reparaciones).
    """
    if not isinstance(text, str) or not text.strip():
        return {"class": None, "ok": False,
                "error": {"code": "empty", "message": "artefacto vacío o no textual",
                          "repair": "proporcionar contenido textual"}}
    guard = _guard_size(text)   # AH1 (XXXVII); UTF-8 lo aplica verify()
    if guard is not None:
        return guard
    fenced = extract_fenced(text)
    if fenced:
        blocks = [canonicalize(body) for _, body in fenced]
        return {"class": "fenced", "ok": all(b.get("ok") for b in blocks),
                "blocks": blocks,
                "note": "canonicalización por bloque (slice 1); el hash del "
                        "documento completo lo da verify()"}
    v = verify(text)
    cls = v.get("class")
    if not v.get("ok"):
        return {"class": cls, "ok": False, "error": v.get("error")}
    if cls == PROSE:
        return {"class": cls, "ok": True, "canonical": None,
                "note": "la prosa no tiene forma canónica (veredicto honesto)"}
    if cls == PYTHON:
        try:
            canon = ast.unparse(ast.parse(text))
        except RecursionError:           # XLIII — I1
            return _too_complex(cls)
        return {"class": cls, "ok": True, "canonical": canon, "hash": v.get("hash")}
    if cls in (JSON, OPS_JSON):
        obj = json.loads(text)
        return {"class": cls, "ok": True,
                "canonical": _canon_json(obj).decode("utf-8"),
                "hash": v.get("hash")}
    if cls == AION:
        from aioncore import ast as A
        from aioncore.parser import parse
        return {"class": cls, "ok": True, "canonical": A.module(parse(text)),
                "hash": v.get("hash")}
    return {"class": cls, "ok": True, "canonical": None,
            "note": "sin forma canónica en slice 1 (divulgado)"}