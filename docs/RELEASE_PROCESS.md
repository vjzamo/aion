# Proceso de Release — AION INTEROP

**Versión actual**: 0.1.0  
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
1. Todos los tests (Python + Rust + exhaustivo)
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
├── aion_interop-0.1.0-py3-none-any.whl    # Wheel empaquetada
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
   - Wheel: dist/aion_interop-0.1.0-py3-none-any.whl
   - Checksums: dist/SHA256SUMS
```

### 3. Verificación manual

```bash
# Verificar checksums manualmente
cd dist
sha256sum -c SHA256SUMS

# Inspeccionar wheel
unzip -l aion_interop-0.1.0-py3-none-any.whl

# Verificar metadatos
unzip -p aion_interop-0.1.0-py3-none-any.whl aion_interop-0.1.0.dist-info/METADATA
```

### 4. Publicación en GitHub Releases

```bash
# Crear tag
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin v0.1.0

# Subir artefactos a GitHub Releases
# - dist/aion_interop-0.1.0-py3-none-any.whl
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

Para verificar que el build es reproducible:

```bash
# Build inicial
make clean
make wheel
mv dist/aion_interop-0.1.0-py3-none-any.whl /tmp/first-build.whl

# Segundo build
make clean
make wheel

# Comparar checksums
sha256sum /tmp/first-build.whl dist/aion_interop-0.1.0-py3-none-any.whl
```

Si los checksums son idénticos, el build es reproducible.

## Checksums y seguridad

### Generación

Los checksums SHA256 se generan automáticamente con `make checksums`:

```bash
cd dist
sha256sum aion_interop-0.1.0-py3-none-any.whl > SHA256SUMS
```

### Verificación

Los usuarios pueden verificar la integridad del download:

```bash
# Descargar wheel y SHA256SUMS
wget https://github.com/vjzamo/aion/releases/download/v0.1.0/aion_interop-0.1.0-py3-none-any.whl
wget https://github.com/vjzamo/aion/releases/download/v0.1.0/SHA256SUMS

# Verificar
sha256sum -c SHA256SUMS
```

Salida esperada:
```
aion_interop-0.1.0-py3-none-any.whl: OK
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

- [PyPA Build](https://pypa.github.io/build/)
- [PEP 517](https://peps.python.org/pep-0517/)
- [SHA256SUMS format](https://help.ubuntu.com/community/VerifyIsoHowto)