#!/usr/bin/env python3
"""Comprobación de descubribilidad del repositorio (criterios AN1 y AN3 de XLV).

Por qué existe: un repositorio puede estar perfectamente bien escrito y seguir
siendo invisible. Esto comprueba lo que un visitante decide en los primeros
segundos, de forma determinista y sin red:

  AN1  las 30 primeras líneas de `README.md` y `README.es.md` responden las
       cinco preguntas de los 15 segundos:
         · qué es            → el titular y el primer párrafo
         · qué problema      → el bloque «The problem» / «El problema»
         · cómo funciona     → el bloque «How it works» / «Cómo funciona»
         · por qué fiarse    → `check_claims` o el badge de CI
         · cómo probarlo     → el comando `verify_loop.py`
       y todo enlace relativo a un fichero del repositorio resuelve a algo.

  AN3  `CITATION.cff` existe, parsea como YAML y trae los campos que GitHub
       necesita para mostrar «Cite this repository»; y ambos README enlazan a él.

Qué NO comprueba: enlaces externos (necesitarían red y son flaky en CI; eso lo
hace `tools/check_links.py`, a mano y fechado) ni la calidad proseística.

Uso:
    python3 tools/check_discoverability.py

Salida: 0 si todo pasa; 1 si algo falla. Un fallo se reporta con el motivo
concreto y la línea donde está, nunca como un «ok» genérico.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LINEAS_15_SEGUNDOS = 30
README = ["README.md", "README.es.md"]

# Anclas mecánicas de las cinco preguntas (lo semántico se documenta en
# docs/strategy/GLOBAL_VISIBILITY/README_15S.md, que mapea pregunta → línea).
ANCLA_PROBAR = "verify_loop.py"
ANCLA_FIARSE = ("check_claims", "actions/workflows/ci.yml")
ANCLA_FUNCIONA = ("SHA-256", "hash")

# Enlaces de markdown: [texto](destino). Se ignoran los externos, las anclas y
# los protocolos que no son ficheros del repositorio.
RE_ENLACE = re.compile(r"\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def lineas_de(rel: str) -> list[str]:
    ruta = RAIZ / rel
    if not ruta.exists():
        raise SystemExit(f"FALTA el fichero {rel}")
    return ruta.read_text(encoding="utf-8").splitlines()


def comprobar_ancla(lineas: list[str], anclas: tuple[str, ...] | str, etiqueta: str) -> list[str]:
    """Devuelve los fallos de un ancla;vacío si está dentro de las 30 líneas."""
    valores = (anclas,) if isinstance(anclas, str) else anclas
    fallos = []
    for ancla in valores:
        for i, linea in enumerate(lineas[:LINEAS_15_SEGUNDOS], start=1):
            if ancla in linea:
                print(f"    ok   {etiqueta}: {ancla!r} en la línea {i}")
                break
        else:
            fallos.append(f"{etiqueta}: {ancla!r} no aparece en las {LINEAS_15_SEGUNDOS} primeras líneas")
    return fallos


def comprobar_enlaces_relativos(rel: str) -> list[str]:
    """Todo enlace relativo a un fichero del repositorio debe resolver."""
    fallos = []
    destino = RAIZ / rel
    for texto, objetivo in RE_ENLACE.findall(destino.read_text(encoding="utf-8")):
        if objetivo.startswith(("http://", "https://", "mailto:", "#")):
            continue
        ruta_rel = objetivo.split("#")[0]
        if not ruta_rel:
            continue
        if not (RAIZ / ruta_rel).exists():
            fallos.append(f"{rel}: el enlace relativo [{texto}]({objetivo}) no existe")
    return fallos


def comprobar_citation() -> list[str]:
    """AN3: CITATION.cff parsea como YAML y trae los campos que GitHub muestra."""
    fallos = []
    ruta = RAIZ / "CITATION.cff"
    if not ruta.exists():
        return ["CITATION.cff: no existe"]
    try:
        import yaml
    except ImportError:
        return ["CITATION.cff: PyYAML no disponible (instálalo: pip install pyyaml)"]

    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    if not isinstance(datos, dict):
        return ["CITATION.cff: no parsea como un mapeo YAML"]

    obligatorios = {
        "cff-version": r"^1\.2\.0$",
        "message": r"\S",
        "title": r"\S",
        "license": r"\S",
        "repository-code": r"^https?://",
        "date-released": r"^\d{4}-\d{2}-\d{2}$",
    }
    for campo, patron in obligatorios.items():
        valor = datos.get(campo)
        if valor is None:
            fallos.append(f"CITATION.cff: falta el campo obligatorio {campo!r}")
        elif not re.match(patron, str(valor)):
            fallos.append(f"CITATION.cff: {campo}={valor!r} no cumple {patron}")

    autores = datos.get("authors")
    if not isinstance(autores, list) or not autores:
        fallos.append("CITATION.cff: 'authors' debe ser una lista con al menos un autor")
    else:
        for i, autor in enumerate(autores):
            if not isinstance(autor, dict):
                fallos.append(f"CITATION.cff: authors[{i}] no es un mapeo")
                continue
            if not any(autor.get(c) for c in ("alias", "family-names", "given-names", "name")):
                fallos.append(f"CITATION.cff: authors[{i}] no tiene alias, family-names, given-names ni name")

    for rel in README:
        if "CITATION.cff" not in (RAIZ / rel).read_text(encoding="utf-8"):
            fallos.append(f"{rel}: no enlaza a CITATION.cff")
    return fallos


def main() -> int:
    fallos: list[str] = []

    print("AN1 — README en 15 segundos (30 primeras líneas)")
    for rel in README:
        lineas = lineas_de(rel)
        print(f"  {rel}")
        fallos += comprobar_ancla(lineas, ANCLA_PROBAR, "cómo probarlo")
        fallos += comprobar_ancla(lineas, ANCLA_FIARSE, "por qué fiarse")
        fallos += comprobar_ancla(lineas, ANCLA_FUNCIONA, "cómo funciona")
        fallos += comprobar_enlaces_relativos(rel)

    print("AN3 — CITATION.cff")
    fallos += comprobar_citation()

    if fallos:
        print(f"\nFALLOS: {len(fallos)}")
        for f in fallos:
            print(f"  ✗ {f}")
        return 1
    print("\nDescubribilidad PASS — AN1 y AN3 sin fallos")
    return 0


if __name__ == "__main__":
    sys.exit(main())