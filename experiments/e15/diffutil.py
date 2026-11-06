"""Parser y aplicador de diffs unificados (brazo diff de E3).

Completa el mandato §4-E3: "Completar el parser y aplicador de diffs para las
modificaciones generadas por modelos reales". El modelo produce un parche
unificado; el tooling lo aplica al texto actual y el resultado se gradúa con
los tests ocultos. Errores: contexto no coincidente, hunk fuera de rango.
"""
import difflib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


@dataclass
class Hunk:
    old_start: int
    old_lines: list   # líneas del original que toca (contexto + removed)
    new_lines: list   # líneas del resultado (contexto + added)


def parse_unified_diff(patch: str) -> list:
    """Parsea un diff unificado (múltiples ficheros/hunks) → [(old_start, old, new)]."""
    hunks = []
    cur = None
    for raw in patch.splitlines():
        m = HUNK_RE.match(raw)
        if m:
            if cur:
                hunks.append((cur["start"], cur["old"], cur["new"]))
            cur = {"start": int(m.group(1)), "old": [], "new": []}
            continue
        if cur is None:
            continue  # cabeceras ---/+++ o ruido
        if raw.startswith("---") or raw.startswith("+++"):
            continue
        if raw.startswith("+"):
            cur["new"].append(raw[1:])
        elif raw.startswith("-"):
            cur["old"].append(raw[1:])
        elif raw.startswith(" "):
            cur["old"].append(raw[1:])
            cur["new"].append(raw[1:])
        elif raw == "":
            cur["old"].append("")
            cur["new"].append("")
        # cualquier otra línea (\\ No newline…) se ignora
    if cur:
        hunks.append((cur["start"], cur["old"], cur["new"]))
    return hunks


def apply_unified_diff(source: str, patch: str) -> str:
    """Aplica un parche unificado al texto. Lanza ValueError si el contexto
    no coincide (parche corrupto o generado contra otra versión)."""
    src_lines = source.split("\n")
    # fuente puede terminar en \n → split produce '' final; trabajar sin él y restaurar
    had_trailing_nl = src_lines[-1] == ""
    if had_trailing_nl:
        src_lines = src_lines[:-1]

    hunks = parse_unified_diff(patch)
    if not hunks:
        raise ValueError("parche sin hunks")

    result = []
    pos = 0  # índice 0-based en src_lines
    for hunk in hunks:
        start, old, new = (hunk if not isinstance(hunk, dict) else
                           (hunk["start"], hunk["old"], hunk["new"]))
        idx = start - 1  # @@ es 1-based
        if idx < pos:
            raise ValueError("hunks solapados o desordenados")
        # localizar el contexto: tolerancia de desplazamiento (±20 líneas)
        found = None
        for shift in range(0, 21):
            cands = [idx + shift]
            if idx - shift >= 0:
                cands.append(idx - shift)
            for cand in cands:
                if cand < pos:
                    continue
                window = src_lines[cand:cand + len(old)]
                if window == old:
                    found = cand
                    break
            if found is not None:
                break
        if found is None:
            raise ValueError(f"contexto del hunk @@ -{start} no encontrado en el fuente")
        result.extend(src_lines[pos:found])
        result.extend(new)
        pos = found + len(old)
    result.extend(src_lines[pos:])
    out = "\n".join(result)
    if had_trailing_nl:
        out += "\n"
    return out


def selftest():
    """Round-trip con los 6 cambios de E3: difflib genera el parche, el
    applier lo aplica, y el resultado debe ser exactamente el fuente nuevo."""
    sys.path.insert(0, str(Path(__file__).parent))
    import tasks_e3 as T
    rows = []
    ok_all = True
    for cr in T.CHANGES:
        patch = difflib.unified_diff(T.BASE.splitlines(keepends=True),
                                     cr.new_source.splitlines(keepends=True), n=3)
        patch_text = "".join(patch)
        try:
            applied = apply_unified_diff(T.BASE, patch_text)
            ok = applied == cr.new_source
            err = "" if ok else "resultado ≠ fuente nuevo"
        except ValueError as e:
            ok, err = False, str(e)
        rows.append({"cid": cr.cid, "applies": ok, "err": err})
        ok_all &= ok
    # y un parche corrupto debe rechazarse
    try:
        apply_unified_diff(T.BASE, "@@ -1,3 +1,3 @@\n-linea-inexistente\n+otra\n")
        corrupt_rejected = False
    except ValueError:
        corrupt_rejected = True
    return {"rows": rows, "corrupt_rejected": corrupt_rejected,
            "verdict": "PASS" if ok_all and corrupt_rejected else "FAIL"}


if __name__ == "__main__":
    print(json.dumps(selftest(), indent=2, ensure_ascii=False))
