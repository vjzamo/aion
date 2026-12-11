#!/usr/bin/env python3
"""Comprobación de enlaces externos de los documentos de primer contacto.

Por qué existe: en XLV se detectaron enlaces muertos en documentación publicada
(2 en `docs/RELEASE_PROCESS.md`). Esta herramienta hace la comprobación
reproducible y **clasifica cada URL en tres estados**, porque «no se pudo
comprobar» no es lo mismo que «está roto»:

  OK         el servidor responde 2xx/3xx tras seguir redirecciones.
  MUERTO     el servidor responde 4xx/5xx (enlace roto de verdad).
  SIN VERIFICAR  error de red, timeout o TLS: no se afirma nada.

Exclusiones declaradas (no son enlaces que se descarguen):

  * URLs de ejemplo (`127.0.0.1`, `localhost`, `0.0.0.0`): documentos históricos
    que registran cómo se levantó un servidor local.
  * Endpoints que exigen autenticación: se excluyen por host y se listan.
  * Identificadores que parecen URL pero no se resuelven por HTTP: el
    `predicateType` de una Statement in-toto es un TypeURI, no una página.

Uso:
    python3 tools/check_links.py                 # documentos de primer contacto
    python3 tools/check_links.py --all-docs      # todo docs/*.md también
    python3 tools/check_links.py --verbose       # lista también los OK

El script de salida es 1 si hay algún MUERTO; 0 si todo está OK o sin verificar
(con el recuento explícito). Nunca convierte un SIN VERIFICAR en un OK.
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# Documentos de primer contacto: los que ve alguien que chega por fuera.
PRIMER_CONTACTO = [
    "README.md",
    "README.es.md",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "CHANGELOG.md",
    "docs/RELEASE_PROCESS.md",
    "docs/AION_INTEGRATION.en.md",
    "docs/AION_F7_MCP.en.md",
]

# Hosts de ejemplo: no son enlaces externos, son documentación de un servidor local.
HOSTS_EJEMPLO = ("127.0.0.1", "localhost", "0.0.0.0")

# Endpoints que exigen autenticación: su 401/403 no indica un enlace roto.
HOSTS_AUTENTICADOS = ("api.nodeclub.ai",)

# Identificadores que parecen URL pero no se resuelven por HTTP. Se detectan por
# la línea en la que aparecen: si la línea nombra `predicateType`, `_type` o
# `TypeURI`, la URL de esa línea es un TypeURI in-toto, no una página. Se listan
# para que la exclusión sea auditable.
CLAVES_IDENTIFICADOR = ("predicateType", "_type", "TypeURI")

UA = "Mozilla/5.0 (X11; Linux x86_64) aion-check-links/1.0"


def urls_de(texto: str) -> set[str]:
    """Devuelve las URLs absolutas de un texto, sin la puntuación final."""
    encontradas = set()
    for u in re.findall(r"https?://[^\s)\]\"'`<>]+", texto):
        encontradas.add(u.rstrip(".,;:"))
    return encontradas


def identificadores_de(texto: str) -> set[str]:
    """Identificadores que parecen URL pero no son páginas (TypeURI in-toto)."""
    encontradas = set()
    for linea in texto.splitlines():
        if any(clave in linea for clave in CLAVES_IDENTIFICADOR):
            for url in urls_de(linea):
                encontradas.add(url)
    return encontradas


def clasificar(url: str, timeout: float) -> tuple[str, str]:
    """Pide la URL y devuelve (estado, detalle). Nunca inventa un OK."""
    peticion = urllib.request.Request(url, headers={"User-Agent": UA}, method="GET")
    try:
        with urllib.request.urlopen(peticion, timeout=timeout) as respuesta:
            return "OK", str(getattr(respuesta, "status", "?"))
    except urllib.error.HTTPError as e:
        return "MUERTO", f"HTTP {e.code}"
    except Exception as e:  # red, DNS, timeout, TLS…
        return "SIN VERIFICAR", f"{type(e).__name__}: {e}"[:80]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--all-docs", action="store_true",
                        help="incluye también todos los docs/*.md")
    parser.add_argument("--verbose", action="store_true",
                        help="lista también las URLs OK")
    parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args()

    ficheros = list(PRIMER_CONTACTO)
    if args.all_docs:
        ficheros += sorted(str(p.relative_to(RAIZ)) for p in (RAIZ / "docs").glob("*.md"))

    urls: dict[str, list[str]] = {}
    excluidas: dict[str, str] = {}
    for rel in ficheros:
        ruta = RAIZ / rel
        if not ruta.exists():
            print(f"  AVISO: no existe {rel}")
            continue
        texto = ruta.read_text(encoding="utf-8")
        for url in urls_de(texto):
            host = re.sub(r"^https?://([^/]+).*", r"\1", url)
            if any(h in host for h in HOSTS_EJEMPLO):
                excluidas[url] = "host de ejemplo"
            elif any(h in host for h in HOSTS_AUTENTICADOS):
                excluidas[url] = "exige autenticación"
            elif url in identificadores_de(texto):
                excluidas[url] = "identificador (TypeURI), no página"
            else:
                urls.setdefault(url, []).append(rel)

    muertos: list[tuple[str, str, str]] = []
    sin_verificar: list[tuple[str, str]] = []
    oks: list[str] = []

    for url in sorted(urls):
        estado, detalle = clasificar(url, args.timeout)
        if estado == "MUERTO":
            muertos.append((detalle, url, ", ".join(sorted(set(urls[url])))))
        elif estado == "SIN VERIFICAR":
            sin_verificar.append((url, detalle))
        else:
            oks.append(url)
            if args.verbose:
                print(f"  OK      {url}")

    print(f"Ficheros comprobados: {len(ficheros)}")
    print(f"URLs externas: {len(urls)} · excluidas y declaradas: {len(excluidas)}")
    for url, motivo in sorted(excluidas.items()):
        print(f"  EXCLUIDA ({motivo}): {url}")
    print(f"OK: {len(oks)} · MUERTOS: {len(muertos)} · SIN VERIFICAR: {len(sin_verificar)}")
    for detalle, url, donde in muertos:
        print(f"  MUERTO       {detalle}  {url}  ← {donde}")
    for url, detalle in sin_verificar:
        print(f"  SIN VERIFICAR  {detalle}  {url}")

    return 1 if muertos else 0


if __name__ == "__main__":
    sys.exit(main())