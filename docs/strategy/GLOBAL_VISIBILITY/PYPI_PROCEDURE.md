# Fase VI — Publicación en PyPI: procedimiento y comprobaciones

**No se ha publicado nada.** La publicación en PyPI es una operación externa e
irreversible (un nombre publicado no se puede reutilizar ni borrar sin soporte
de PyPI). Este documento deja el procedimiento preparado y verificado en todo
lo que es verificable sin publicar.

## 1. Disponibilidad del nombre (medido 2026-12-11)

Comprobación: `GET https://pypi.org/pypi/<nombre>/json`. Un **404** significa
que el nombre **no está registrado**.

| Nombre | HTTP | Conclusión |
|---|---:|---|
| `aion-interop` | 404 | **libre** |
| `aion` | 404 | libre |
| `aionzero` | 404 | libre |
| `aion-interop-core` | 404 | libre |

Comando reproducible:

```bash
for n in aion-interop aion aionzero aion-interop-core; do
  printf '%-20s ' "$n"
  curl -s -o /dev/null -w '%{http_code}\n' "https://pypi.org/pypi/$n/json"
done
```

**Riesgo real de esperar**: los nombres de PyPI son de llegada. Mientras AION no
se publique, cualquiera puede registrar `aion-interop`. No es una razón para
publicar sin autorización, pero sí para decidir pronto.

## 2. Qué está verificado hoy (sin publicar)

| Comprobación | Estado | Evidencia |
|---|---|---|
| La wheel se construye y es reproducible | ✅ | job `wheel` de CI: dos builds con `SOURCE_DATE_EPOCH` → mismo sha256 |
| `Requires-Dist` = 0 | ✅ | el job `wheel` lo exige |
| `Version: 0.1.1` en METADATA | ✅ | verificado en AM1 de XLIV |
| Instalación offline y veredictos idénticos | ✅ | `examples/05_external_consumer/consume.py` |
| Identidad publicada reproducible | ✅ | `82773781d2ea…` |
| Nombre libre en PyPI | ✅ | 404 medido arriba |
| Metadata válida para PyPI (`twine check`) | ⬜ | **pendiente**: requiere `twine` y la wheel; se ejecuta en el paso 4 |
| Trusted Publishing configurado | ⬜ | **pendiente, es del promotor** (paso 3) |

## 3. Pasos que son del promotor (no automatizables)

1. **Cuenta en PyPI** con 2FA activado (PyPI lo exige para publicar).
2. **Configurar un «trusted publisher»** en PyPI → Account settings → Publishing:
   - PyPI Project Name: `aion-interop`
   - Owner: `vjzamo` · Repository: `aion`
   - Workflow name: `pypi.yml` · Environment: `pypi`
3. **Copiar la plantilla** `templates/pypi-publish.yml` a `.github/workflows/pypi.yml`.
4. **Crear la release y el tag** correspondientes.

Sin el paso 2, el workflow de la plantilla falla al autenticar: no publica con
contraseña ni token de larga vida, y eso es intencionado.

## 4. Procedimiento completo (cuando se autorice)

```bash
# 0. Comprobaciones previas (todas offline salvo el paso de red)
python3 tools/check_claims.py --strict          # 10/10
python3 tools/check_discoverability.py          # AN1 + AN3
python3 tools/check_links.py                    # AN2 (red)
python3 examples/05_external_consumer/consume.py --wheel dist/*.whl

# 1. Wheel reproducible (igual que el job `wheel` de CI)
export SOURCE_DATE_EPOCH=$(git log -1 --format=%ct)
python -m build --wheel --outdir dist/a
python -m build --wheel --outdir dist/b
sha256sum dist/a/*.whl dist/b/*.whl             # deben coincidir

# 2. Metadata válida
python -m pip install --upgrade twine
python -m twine check dist/a/*.whl              # debe pasar `PASSED`

# 3. Publicar (solo con el trusted publisher configurado)
#    El workflow de GitHub Actions lo hace; manualmente:
python -m twine upload dist/a/*.whl

# 4. Verificación posterior
python -m pip install aion-interop==0.1.1
python -c "import aionzero.intake as i; print(i.verify('def square(i):\n    return i * i\n'))"
```

## 5. Comprobaciones de supply chain recomendadas

- **Attestations (PEP 740)**: PyPI soporta attestations de GitHub Actions
  (`id-token: write` + `attestations: true` en la acción de publicación). La
  plantilla ya las activa. Documentación verificada 2026-12-11:
  <https://docs.pypi.org/attestations/> (HTTP 200).
- **Trusted Publishing**: <https://docs.pypi.org/trusted-publishers/> (HTTP 200).
- **Guía de referencia de PyPA**:
  <https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/> (HTTP 200).

## 6. Riesgos y límites honestos

- **No se ha verificado** que la metadata pase `twine check`: no se ejecutó
  porque exige instalar `twine` y construir la wheel; se hace en el paso 4.
- **No se sabe** si la cuenta del promotor tiene restricciones de PyPI (p. ej.
  un periodo de enfriamiento para cuentas nuevas). No se afirma nada al respecto.
- **La wheel actual (0.1.1) ya está publicada en GitHub** con sha256
  `377663c3…`. Publicarla en PyPI no la cambia, pero crea una segunda fuente de
  distribución que habría que mantener sincronizada.
- **El nombre del paquete y el módulo difieren**: el paquete se llama
  `aion-interop`, el módulo se importa como `aionzero`. Es legítimo, pero hay
  que documentarlo en la descripción de PyPI para evitar confusión.
- **`aionzero-rs` no se publica**: el crate Rust conserva versión propia 0.1.0
  y no está en crates.io. Decisión aparte.

## 7. Decisión pendiente del promotor

¿Se publica `aion-interop 0.1.1` en PyPI? Si la respuesta es sí, los pasos 3 y
4 de la sección 3 son los que requieren su intervención.