# Fase IX — Plan 30 / 60 / 90 días

**Línea base medida el 2026-12-11T07:07Z** (API de tráfico y metadatos de
GitHub). Todas las métricas de descubrimiento están **disponibles y valen
cero**; no son «métricas no consultadas».

| Métrica | Valor 2026-12-11 |
|---|---:|
| Vistas totales / visitantes únicos | 0 / 0 |
| Clones / clonadores únicos | 0 / 0 |
| Stars / forks / watchers | 0 / 0 / 0 |
| Issues / PRs | 0 / 0 |
| Sitios de referencia / contenido popular | listas vacías |
| Descargas de la wheel v0.4.1 | 2 |
| Contribuidores que GitHub muestra | 0 (causa: e-mail de commit no vinculado) |
| Age del repositorio | ~22 h |

## Principio que gobierna este plan

**La actividad propia no es adopción.** Commits, docs, tests y materiales
preparados son trabajo del autor. Adopción es: alguien ajeno mira, clona,
evalúa, abre un issue, usa el paquete o integra AION. Las métricas de este plan
se se separan en dos columnas y **nunca se mezclan**.

## 30 días — cerrar las puertas que dependen de decisiones

| # | Tarea | Responsable | Depende de | Métrica que mueve |
|---|---|---|---|---|
| 1 | Decidir publicación en PyPI (procedimiento ya preparado) | promotor | nada | installs vía PyPI (hoy 0) |
| 2 | Activar *secret scanning* de patrones no-provider (paso manual de UI) | promotor | nada | cobertura de detección |
| 3 | Activar GitHub Discussions y publicar el material E | promotor | decisión 3 | visitantes únicos |
| 4 | ~~Medir Python 3.13/3.14 en CI~~ **hecho 2026-12-11** (run 48745199154: verde en las tres versiones) | automático | — | compatibilidad declarada |
| 5 | Publicar el material C (Dev.to) | promotor | autorización | visitantes únicos, refs |
| 6 | Publicar el material A (Show HN) | promotor | autorización | vistas, clones |
| 7 | Outreach F a `snyk-agent-scan`, `outlines`, `pre-commit` | promotor | destinatarios reales | respuestas |

**Objetivo 30 días (hipótesis, no compromiso)**: ≥ 1 visitante único y ≥ 1
clonador único. Es un objetivo deliberadamente modesto: la línea base es cero
y el proyecto tiene 22 horas.

## 60 días — convertir mirada en evaluación

| # | Tarea | Responsable | Depende de | Métrica |
|---|---|---|---|---|
| 8 | Navegadores reales contra el shim (plan §2.1) | autor | ventana de tiempo | brecha de seguridad cerrada |
| 9 | Pen-test del shim (plan §2.2) | autor | ventana de tiempo | ídem |
| 10 | Integración mínima con un externo y evidencia pública | autor + promotor | outreach | evidencia F8 |
| 11 | Resolver la atribución de contribuidores (decisión del promotor: reescribir identidad de commit es irreversible) | promotor | decisión | contribuidores mostrados |
| 12 | Respuestas a issues/PRs externos en < 48 h | promotor | que lleguen | tiempo de respuesta |

**Objetivo 60 días**: ≥ 1 issue o PR externo, o ≥ 1 integración documentada.
Si a los 60 días no hay ninguna de las dos, el problema no es el lanzamiento:
es la propuesta de valor o el canal.

## 90 días — decidir con datos

| Métrica | Umbral para seguir | Umbral para replantear |
|---|---|---|
| Visitantes únicos | ≥ 50 | < 10 |
| Clonadores únicos | ≥ 10 | < 3 |
| Stars | ≥ 5 | 0 |
| Issues/PRs externos | ≥ 1 | 0 |
| Integraciones externas (F8) | ≥ 1 con evidencia | 0 |

**Regla de decisión pre-registrada**: si a los 90 días las métricas de la
columna «replantear» se cumplen, el diagnóstico correcto no es «publicar más»,
sino que la categoría propuesta no existe para el público objetivo. En ese caso
hay que revisar el posicionamiento (fase II) antes de invertir más en canales.

## Qué NO cuenta como adopción

- Clones propios o de CI.
- Vistas generadas por los propios enlaces.
- Stars de cuentas creadas para el proyecto.
- Materiales publicados pero nunca vistos.
- Integraciones escritas por el autor (por eso F8 sigue abierta).

## Dependencias críticas

1. **Todo depende de decisiones del promotor**: PyPI, Discussions, anuncio,
   outreach, identidad de commits. Ninguna es automatizable ni reversible.
2. **El nombre `aion-interop` en PyPI es de llegada**: mientras no se publique,
   cualquiera puede registrarlo.
3. **Show HN gasta la oportunidad una sola vez**: mejor con el artículo de
   fondo ya publicado y con la evidencia de la fase VII disponible.