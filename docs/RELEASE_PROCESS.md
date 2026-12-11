# Proceso de Release — AION INTEROP

**Versión actual del paquete**: 0.1.1 (tag del repositorio: `v0.4.1`)  
**Última actualización**: 2026-12-10

## Resumen

Este documento describe el proceso reproducible para construir, verificar y publicar releases de AION INTEROP.

## Requisitos

- Python ≥ 3.12
- Rust (para tests)
- `make` (GNU Make)
- `sha256sum` (coreutils)

## Comandos disponibles

### Build completo

```bash
make release
```

Ejecuta:
1. Todos los tests (Python + Rust + comprobación de las promesas públicas: `tools/check_claims.py`)
2. Construcción de wheel
3. Generación de checksums SHA256
4. Verificación de checksums

### Comandos individuales

```bash
make wheel          # Solo construir wheel
make checksums      # Solo generar checksums
make verify         # Solo verificar checksums
make test           # Solo ejecutar tests
make clean          # Limpiar artefactos
make info           # Mostrar información del build
```

## Estructura de release

```
dist/
├── aion_interop-0.1.1-py3-none-any.whl    # Wheel empaquetada
└── SHA256SUMS                              # Checksums SHA256
```

## Proceso de release paso a paso

### 1. Preparación

```bash
# Actualizar versión en pyproject.toml
# Actualizar CHANGELOG.md
# Verificar que todos los tests pasan
make test
```

### 2. Build y verificación

```bash
# Build completo con verificación
make release
```

Salida esperada:
```
✅ Build completo verificado:
   - Tests: todos passing
   - Wheel: dist/aion_interop-0.1.1-py3-none-any.whl
   - Checksums: dist/SHA256SUMS
```

### 3. Verificación manual

```bash
# Verificar checksums manualmente
cd dist
sha256sum -c SHA256SUMS

# Inspeccionar wheel
unzip -l aion_interop-0.1.1-py3-none-any.whl

# Verificar metadatos
unzip -p aion_interop-0.1.1-py3-none-any.whl aion_interop-0.1.1.dist-info/METADATA
```

### 4. Publicación en GitHub Releases

```bash
# Crear tag
git tag -a v0.4.1 -m "AION v0.4.1 — release corregida"
git push origin v0.4.1

# Subir artefactos a GitHub Releases
# - dist/aion_interop-0.1.1-py3-none-any.whl
# - dist/SHA256SUMS
```

### 5. (Opcional) Publicación a PyPI

```bash
# Instalar twine
pip install twine

# Subir a PyPI (requiere credenciales)
twine upload dist/*
```

**Nota**: La publicación a PyPI requiere aprobación explícita del usuario (ver `pyproject.toml` línea 3-6).

## Verificación de reproducibilidad

**Condición necesaria: fijar `SOURCE_DATE_EPOCH`.** Sin ella, dos builds del
mismo código dan sha256 DISTINTOS: el contenido de los ficheros es idéntico,
pero cambian las marcas de tiempo dentro del zip (medido el 2026-12-10:
`dee681d3…` frente a `99e62dc7…`, con los 42 ficheros idénticos en contenido).
La versión anterior de esta sección no fijaba la variable, así que su propia
comprobación habría fallado a quien la ejecutara. `make wheel` ya la exporta
con la fecha del último commit.

```bash
export SOURCE_DATE_EPOCH=$(git log -1 --format=%ct)

# Primer build
python3 -m pip wheel --no-deps --no-build-isolation --wheel-dir /tmp/build-a .

# Segundo build (otro directorio de salida; o desde otro clon del mismo commit)
python3 -m pip wheel --no-deps --no-build-isolation --wheel-dir /tmp/build-b .

sha256sum /tmp/build-a/*.whl /tmp/build-b/*.whl     # deben coincidir
```

Medido con esa condición (2026-12-10, CPython 3.14.4), con los dos frontends:

- `pip wheel --no-deps --no-build-isolation` (setuptools 78.1.1, wheel 0.46.3):
  dos builds consecutivos dan `6e294d61…` en ambos.
- `python -m build --wheel` (build 1.6.1, aislamiento de build), el frontend que
  usan CI y `make wheel`: dos builds consecutivos dan `06774b6c…` en ambos. El
  job `wheel` de CI repite esta comprobación en cada ejecución.

**Alcance exacto de la afirmación**: mismo commit + mismas versiones de
setuptools, wheel y CPython + `SOURCE_DATE_EPOCH` → mismo sha256. NO se afirma
reproducibilidad entre versiones de herramientas, plataformas o intérpretes
distintos: no se ha medido.

## Checksums y seguridad

### Generación

Los checksums SHA256 se generan automáticamente con `make checksums`:

```bash
cd dist
sha256sum aion_interop-0.1.1-py3-none-any.whl > SHA256SUMS
```

### Verificación

Los usuarios pueden verificar la integridad del download:

```bash
# Descargar wheel y SHA256SUMS
wget https://github.com/vjzamo/aion/releases/download/v0.4.1/aion_interop-0.1.1-py3-none-any.whl
wget https://github.com/vjzamo/aion/releases/download/v0.4.1/SHA256SUMS

# Verificar
sha256sum -c SHA256SUMS
```

Salida esperada:
```
aion_interop-0.1.1-py3-none-any.whl: OK
```

## Troubleshooting

### Error: "Directory nonexistent" al generar checksums

**Causa**: El directorio `dist/` no existe.

**Solución**: El Makefile ahora crea el directorio automáticamente. Actualizar a la última versión.

### Error: "sha256sum: dist/SHA256SUMS: No such file or directory"

**Causa**: Ruta incorrecta en el Makefile.

**Solución**: Usar `make verify-checksums` que verifica desde el directorio `dist/`.

### Wheel no se construye

**Causa**: Falta `build` en el entorno virtual.

**Solución**: 
```bash
make clean
make wheel  # El Makefile crea el venv automáticamente
```

## Referencias

- [PyPA Build](https://pypa-build.readthedocs.io/en/stable/)
- [PEP 517](https://peps.python.org/pep-0517/)
- [SHA256SUMS format](https://man7.org/linux/man-pages/man1/sha256sum.1.html)