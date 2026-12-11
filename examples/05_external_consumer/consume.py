#!/usr/bin/env python3
"""Consumidor externo: instala la wheel de AION y la consume SIN usar el repositorio.

Por qué existe (criterio F8 / AN5 de XLV): la puerta F8 pide «evidencia de que
un proyecto externo puede consumir AION». Esto no es adopción externa —lo
escrito por el autor no cuenta—, pero sí es la pieza reproducible que demuestra
el mecanismo: un tercero obtiene la wheel publicada, la instala en un entorno
aislado y obtiene los mismos veredictos que el repositorio, sin red y sin el
código del repositorio en el `sys.path`.

Qué comprueba, en este orden:

  1. La wheel se instala en un venv desechable con `--no-index --no-deps`
     (offline; el paquete no tiene dependencias, así que esto es posible).
  2. El módulo importado vive en el `site-packages` del venv, NO en el
     repositorio: eso es lo que «consumidor externo» significa de verdad.
  3. Los veredictos coinciden con los publicados: la identidad de
     `def square(i): return i * i` es `82773781d2ea…`, la que figuran en el
     README y en la release.
  4. Un artefacto rechazado no recibe hash (la regla fail-closed).

Uso:
    python3 examples/05_external_consumer/consume.py --wheel dist/aion_interop-0.1.1-py3-none-any.whl

Si no se pasa `--wheel`, el script lo busca en `dist/` y, si no está, indica
cómo construirla. Sale 0 si todo pasa; 1 en cualquier fallo.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
import textwrap
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent

# Identidad publicada: si esto cambia, el README y la release cambian contigo.
IDENTIDAD_ESPERADA = "82773781d2ea7fe4bb79861f7a99ecfd63c81135359243e13554a8df297efcce"
ARTIFACTO_PY = "def square(i):\n    return i * i\n"
ARTIFACTO_ROTO = "def broken(:\n    pass\n"

# Programa que se ejecuta DENTRO del venv, desde un directorio temporal. No
# importa nada del repositorio: solo `aionzero`, tal como lo haría un tercero.
PROGRAMA_CONSUMIDOR = textwrap.dedent('''
    import json, sys
    from aionzero import intake

    resultado = {}
    resultado["modulo"] = intake.__file__
    resultado["version"] = getattr(intake, "__version__", "?")

    v = intake.verify(%r)
    resultado["python"] = v
    assert v["class"] == "python", v
    assert v["ok"] is True, v
    assert v["hash"] == %r, f"identidad distinta: {v['hash']}"

    r = intake.verify(%r)
    resultado["rechazado"] = r
    assert r["ok"] is False, r
    assert "hash" not in r, f"un artefacto rechazado no debe recibir hash: {r}"

    print(json.dumps(resultado))
''')


def localizar_wheel(args_wheel: str | None) -> Path:
    """Devuelve la wheel a usar; si no se pasó, la busca en dist/."""
    if args_wheel:
        ruta = Path(args_wheel)
        if not ruta.exists():
            sys.exit(f"FALLO: no existe la wheel {ruta}")
        return ruta
    candidatas = sorted((RAIZ / "dist").glob("aion_interop-*-py3-none-any.whl"))
    if not candidatas:
        sys.exit(
            "FALLO: no hay wheel en dist/. Constrúyela con:\n"
            "  SOURCE_DATE_EPOCH=$(git log -1 --format=%ct) "
            "python -m build --wheel --outdir dist\n"
            "o pasa --wheel <ruta>."
        )
    return candidatas[-1]


def comprobar_metadata(wheel: Path) -> list[str]:
    """La wheel debe declarar la versión y no tener dependencias."""
    fallos = []
    with zipfile.ZipFile(wheel) as z:
        meta = next(n for n in z.namelist() if n.endswith(".dist-info/METADATA"))
        texto = z.read(meta).decode()
    deps = [l for l in texto.splitlines() if l.startswith("Requires-Dist")]
    if deps:
        fallos.append(f"la wheel declara dependencias: {deps}")
    if "Version: 0.1.1" not in texto:
        fallos.append("la wheel no declara Version: 0.1.1")
    return fallos


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--wheel", help="ruta a la wheel a instalar")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    wheel = localizar_wheel(args.wheel)
    fallos = comprobar_metadata(wheel)
    if fallos:
        for f in fallos:
            print(f"  ✗ {f}")
        return 1
    print(f"wheel: {wheel.name} ({wheel.stat().st_size} B) · Version 0.1.1 · 0 Requires-Dist")

    with tempfile.TemporaryDirectory(prefix="aion-consumidor-") as tmp:
        tmp = Path(tmp)
        venv = tmp / "venv"
        # 1. Instalación offline en un entorno desechable.
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True,
                       capture_output=True)
        pip = venv / "bin" / "pip"
        inst = subprocess.run([str(pip), "install", "--quiet", "--no-index", "--no-deps", str(wheel)],
                              capture_output=True, text=True)
        if inst.returncode != 0:
            print(f"  ✗ la instalación offline falló:\n{inst.stdout}\n{inst.stderr}")
            return 1
        print("instalación offline (--no-index --no-deps): ok")

        # 2. El consumidor corre desde un directorio temporal, fuera del repo.
        programa = tmp / "consumidor.py"
        programa.write_text(
            PROGRAMA_CONSUMIDOR % (ARTIFACTO_PY, IDENTIDAD_ESPERADA, ARTIFACTO_ROTO),
            encoding="utf-8",
        )
        entorno = dict(os.environ)
        entorno.pop("PYTHONPATH", None)  # nada del repositorio en el sys.path
        ejec = subprocess.run(
            [str(venv / "bin" / "python"), str(programa)],
            capture_output=True, text=True, cwd=str(tmp), env=entorno,
        )
        if ejec.returncode != 0:
            print(f"  ✗ el consumidor falló:\n{ejec.stdout}\n{ejec.stderr}")
            return 1

        import json
        datos = json.loads(ejec.stdout.strip().splitlines()[-1])

    # 3. El módulo importado debe vivir en el venv, no en el repositorio.
    modulo = datos["modulo"]
    if str(RAIZ) in modulo:
        print(f"  ✗ el módulo se importó del repositorio, no de la wheel: {modulo}")
        return 1
    if "site-packages" not in modulo:
        print(f"  ✗ el módulo no está en un site-packages: {modulo}")
        return 1
    print(f"origen del módulo: {modulo}")

    # 4. Veredictos.
    v = datos["python"]
    print(f"verdict python : class={v['class']} ok={v['ok']} hash={v['hash'][:16]}…")
    r = datos["rechazado"]
    print(f"verdict roto   : ok={r['ok']} code={r.get('error', {}).get('code')} "
          f"hash={'hash' in r}")
    print("\nConsumidor externo PASS — la wheel instalada devuelve la identidad publicada "
          "y rechaza sin dar hash")
    return 0


if __name__ == "__main__":
    sys.exit(main())