# INFORME FINAL — PHASE II: descubrimiento global, distribución y adopción externa

**Fecha: 2026-12-11.** Estado del repositorio: `master` en `33e764d` al
comenzar esta fase; release `v0.4.1` publicada e intacta.

**Regla de continuidad cumplida**: no se repitió la release v0.4.1, no se
recrearon tags, no cambiaron hashes publicados, no se reconstruyó la wheel, no
se cerró F8 artificialmente y no se sobrescribió documentación histórica.

---

## 1. Estado real inicial

Reconstruido leyendo el repositorio, el changelog, `docs/AION_LAUNCH.md` y el
estado de Git — no suponiendo.

| Aspecto | Estado medido |
|---|---|
| HEAD | `33e764d` = `origin/master` |
| Release | `v0.4.1` publicada; wheel `aion_interop-0.1.1`, sha256 `377663c3…`, 108.942 B |
| Paquete | `aion-interop` 0.1.1, MIT, **cero dependencias** |
| Núcleo congelado | byte-idéntico a `aion-v0.4.0-exp` (144 passed + 2 skipped) |
| Capa operativa | 176 passed + 1 skipped |
| Puerto Rust | 68 passed; corpus de paridad 571 |
| Promesas públicas | `check_claims.py --strict` 10/10 en CI |
| PyPI | **sin publicar** |
| F8 | **abierta** (0 integraciones externas) |
| Enlaces muertos | 2 en `docs/RELEASE_PROCESS.md` |
| Discussions | desactivado |

Detalle completo en `research/00_baseline_facts.md`.

## 2. Diagnóstico de visibilidad

**El problema no es la calidad del repositorio. Es que nadie lo busca porque no
está donde se busca.**

Métricas a 2026-12-11T07:07Z. La distinción exigida se respeta: todas están
**disponibles** (la API responde) y su valor es **cero**; ninguna es «no
consultada».

| Métrica | Valor | Clasificación |
|---|---:|---|
| Vistas totales | 0 | disponible, cero |
| Visitantes únicos | 0 | disponible, cero |
| Clones / clonadores únicos | 0 / 0 | disponible, cero |
| Stars / forks / watchers | 0 / 0 / 0 | disponible, cero |
| Issues / PRs | 0 / 0 | disponible, cero |
| Sitios de referencia | lista vacía | disponible, cero |
| Contenido popular | lista vacía | disponible, cero |
| Descargas de la wheel | 2 | disponible, no cero (coherente con la verificación de la release) |
| Contribuidores que GitHub muestra | 0 | disponible, cero — **causa confirmada**: el e-mail de los commits no está vinculado a la cuenta |
| Edad | ~22 h | — |

Cero estrellas **no** significa cero visitas: significa que la API de tráfico
responde y devuelve cero en todas las dimensiones. Lo que sí es cierto es que
con 22 horas de vida, sin lanzamiento y sin PyPI, cero es el resultado
esperable.

## 3. Posicionamiento recomendado

AION no pertenece a una categoría consolidada. Su lugar es la intersección de
tres: verificación de salida de modelos, análisis estructural de código y
procedencia de artefactos. Ninguna de las tres hace lo que AION hace.

Frase de posicionamiento:

> **AION es una puerta de confianza para artefactos de IA: identidad
> determinista y veredicto estructural, sin generar nada ni confiar en nada.**

Análisis completo con 12 comparables medidos en
`research/01_positioning_and_alternatives.md`.

## 4. Palabras clave

Actuales: `verification`, `python`, `rust`, `mcp`, `ai`, `llm`, `security`,
`provenance`, `sha256`, `formal-methods`, `lean4`, `zero-dependencies`,
`model-context-protocol`, `code-verification`, `deterministic`.

Propuestas: `ai-code-verification`, `llm-output-validation`,
`artifact-identity`, `trust-oracle`, `mcp-server`.

Criterio: las que la gente escribe de verdad, no las que suenan bien.

## 5. Análisis competitivo

12 proyectos comparables medidos el 2026-12-11 con `gh api` (estrellas,
licencia, última actividad, lenguaje). Tabla completa en
`research/01_positioning_and_alternatives.md`.

Lecturas honestas:

- **Ninguno hace lo que hace AION.** No hay solapamiento completo con ningún
  proyecto: oportunidad (categoría nueva) y riesgo (nadie busca esa categoría).
- **No se forzaron comparaciones irrelevantes.** Los frameworks masivos
  (vLLM 98.638★, Ollama 189.905★, LangChain 150.636★, OpenHands 95.328★,
  Cline 72.175★, llama.cpp 138.708★) son plataformas de integración, no
  alternativas.
- `microsoft/guidance` se midió pero está prácticamente inactivo
  (última actividad 2026-05-21).
- Las licencias `NOASSERTION` (mypy, in-toto) significan que GitHub no pudo
  clasificarla, no que no tengan licencia.

## 6. Mejoras implementadas

| # | Cambio | Criterio | Verificación |
|---|---|---|---|
| 1 | Cabeceras de `README.md` y `README.es.md` reordenadas para la prueba de los 15 segundos | AN1 | `check_discoverability.py` PASS; mutación verifica que falla si una ancla sale de las 30 líneas |
| 2 | `tools/check_discoverability.py` + job `discoverability` en CI | AN1, AN3 | YAML válido; mutaciones 1–3 detectadas |
| 3 | `CITATION.cff` (CFF 1.2.0, esquema verificado contra el oficial) + enlace desde ambos README | AN3 | parsea; campos obligatorios presentes |
| 4 | 2 enlaces muertos corregidos en `docs/RELEASE_PROCESS.md` | AN2 | sustitutos verificados 200 antes de escribir |
| 5 | `tools/check_links.py` reproducible con exclusiones declaradas | AN2 | 0 muertos en los 8 documentos de primer contacto; mutación confirma que la exclusión es estrecha |
| 6 | Matriz Python 3.12 / 3.13 / 3.14 en el job `python` de CI (3.12 bloqueante) | AN4 | **Medido 2026-12-11 (run 48745199154)**: 144+2skip (núcleo) y 178+1skip (aionzero) en las tres versiones; pasos de suite en `success` verificado a nivel de paso |
| 7 | `examples/05_external_consumer/consume.py` + paso en el job `wheel` | AN5 | PASS en local; mutación con identidad falsa → exit 1 |
| 8 | `research/00_baseline_facts.md` corregido (contribuidores: causa confirmada) | — | — |
| 9 | `MAX_NESTING_DEPTH` + `_nesting_depth()` en `aionzero/intake.py`: el veredicto de anidación patológica deja de depender de qué error lanza el intérprete (CI 3.14.10 lo destapó; run 48743080796) | AN4 | Suite 178+1skip; test que simula el parser de 3.14.10; mutación del umbral revierte a `prose/ok=True` |
| 10 | Rama `fenced` de `verify()`: un documento rechazado omite la clave `hash` (regresión C1 propia sobre una violación latente) + puerto Rust alineado + golden `fence_rejected_block` regenerado | C1 | `check_claims --strict` 10/10; corpus 571 intacto (276 full / 291 class / 4 gaps); Rust 68 |

Ficheros nuevos bajo `docs/strategy/GLOBAL_VISIBILITY/`: hechos de base,
posicionamiento, candidatos F8, procedimiento PyPI, plan de seguridad, plan
30/60/90, kit de lanzamiento (8 ficheros) y este informe.

## 7. Integración F8 propuesta

Candidato elegido: **`snyk-agent-scan`** (antes `mcp-scan`), 3.332★,
Apache-2.0, actividad 2026-12-10.

**Hallazgo verificado**: el paquete fue renombrado. `pip install mcp-scan`
avisa y redirige a `snyk-agent-scan`; la herramienta se presenta como
**Snyk Agent Scan v0.7.4**.

**Evidencia obtenida (local, sin envío externo)**: el escáner arrancó el
servidor MCP de AION instalado **desde la wheel** y descubrió sus dos
herramientas:

```
[aion] AION INTEROP MCP server (stdio, cero deps, coste API cero; aion-intake/v1)
└── aion
    ├── tool        verify_artifact
    └── tool        canonicalize_artifact
```

**No se ejecutó `scan`**: contacta un servidor de verificación externo
(`--analysis-url`) y sería un envío a terceros sin autorización.

Además, `examples/05_external_consumer/consume.py` demuestra de forma
reproducible que un tercero puede instalar la wheel y consumirla sin el
repositorio. Trampa descubierta y documentada: **el `cwd` del repo sombrea al
venv**.

**F8 sigue ABIERTA.** Nada de esto es adopción externa: todo lo escrito lo
escribió el autor. Detalle en `F8_CANDIDATES.md`.

## 8. Estado de PyPI

**No publicado.** Procedimiento y comprobaciones en `PYPI_PROCEDURE.md`.

Medido el 2026-12-11: `aion-interop`, `aion`, `aionzero` e `aion-interop-core`
devuelven **HTTP 404** → los cuatro nombres están libres.

Plantilla de workflow lista en `templates/pypi-publish.yml`
(**fuera** de `.github/workflows/`, para que ningún publish sea accidental).
Requiere que el promotor configure el *trusted publisher* en PyPI.

Pendiente y no verificado: que la metadata pase `twine check` (requiere
construir la wheel e instalar `twine`).

## 9. Seguridad pendiente

Plan completo en `SECURITY_VALIDATION_PLAN.md`. Lo relevante:

- **Ya verificado**: 403 por `Origin`, 403 por `Host` ajeno, 413 por tamaño,
  200 para cliente normal; fail-closed en Rust; determinismo entre procesos;
  build reproducible; 0 patrones de credencial; **Python 3.12/3.13/3.14 con la
  suite verde en las tres versiones (medido 2026-12-11, run 48745199154)**.
- **Pendiente**: pen-test del shim y navegadores reales (Chrome DevTools MCP
  disponible); patrones de secreto no-provider (paso manual de UI — la API los
  acepta pero no tiene efecto).
- **No se activó ninguna función de seguridad automáticamente.**

## 10. Materiales de lanzamiento

Siete materiales en inglés en `launch/`, cada uno con su checklist
pre-publicación. **Ninguno publicado ni enviado.**

| Material | Canal | Bloqueante |
|---|---|---|
| A | Show HN | autorización |
| B | Reddit | reglas del subreddit no verificables desde aquí |
| C | Dev.to | autorización |
| D | X | autorización |
| E | GitHub Discussions | **Discussions desactivado** |
| F | Correo a mantenedores | destinatarios los pone el promotor |
| G | Comunidades MCP | autorización |

Reglas de HN verificadas en fuente primaria (2026-12-11): una versión de
parche es «demasiado incremental» para Show HN → el post va sobre el proyecto,
no sobre la 0.1.1. Prohibido pedir upvotes, lenguaje de marketing y texto
generado.

## 11. Canales recomendados y decisión sobre sitio web

Orden sugerido: **E → C → A → B/D/G → F**. Cada paso espera la reacción del
anterior; publicar los siete a la vez gasta la oportunidad una sola vez.

**Sitio web independiente: NO recomendado ahora.** Razones:

1. El README ya funciona como landing y está verificado.
2. Implicaría comprar dominio o contratar servicio — ambas fuera de alcance.
3. No hay tráfico que justifique el coste de mantenimiento.

Criterios que cambiarían la decisión: ≥ 1.000 visitantes únicos/mes, o
necesidad de una URL canónica para el artículo de fondo, o que el proyecto sea
listado en un directorio que exija dominio propio.

## 12. Métricas disponibles

Reproducibles con:

```bash
gh api repos/vjzamo/aion/traffic/views
gh api repos/vjzamo/aion/traffic/clones
gh api repos/vjzamo/aion/traffic/popular/referrers
gh api repos/vjzamo/aion/traffic/popular/paths
gh api repos/vjzamo/aion --jq '{stars,forks,watchers,open_issues,has_discussions}'
```

Última toma: 2026-12-11T07:07Z. Todas disponibles; todas a cero salvo las
descargas de la wheel (2).

## 13. Roadmap 30/60/90

En `ROADMAP_30_60_90.md`, con responsables, dependencias y métricas separadas
en actividad propia / adopción independiente. Regla de decisión
pre-registrada: si a los 90 días las métricas caen por debajo de los umbrales
de replanteo, el diagnóstico no es «publicar más» sino revisar el
posicionamiento.

## 14. Decisiones que requieren autorización

| # | Decisión | Por qué es del promotor |
|---|---|---|
| 1 | Publicar `aion-interop 0.1.1` en PyPI | irreversible; el nombre no se reutiliza |
| 2 | Activar Discussions y publicar el material E | cambia la superficie pública |
| 3 | Publicar A–G | envío externo |
| 4 | Outreach F | mensajes a terceros |
| 5 | Ejecutar `snyk-agent-scan scan` | envía datos a un servicio externo |
| 6 | Activar patrones de secreto no-provider | paso manual de UI |
| 7 | Vincular el e-mail de commits (reescribe identidad) | irreversible |
| 8 | Rotación de la clave `nodeclub` | credencial expuesta |

## 15. Evidencia y comandos de validación

```bash
# Descubribilidad (AN1 + AN3)
python3 tools/check_discoverability.py

# Enlaces externos de primer contacto (AN2, requiere red)
python3 tools/check_links.py

# Promesas públicas
python3 tools/check_claims.py --strict

# Consumidor externo (AN5/F8)
SOURCE_DATE_EPOCH=$(git log -1 --format=%ct) python -m build --wheel --outdir /tmp/w
python3 examples/05_external_consumer/consume.py --wheel /tmp/w/aion_interop-0.1.1-py3-none-any.whl

# Nombres libres en PyPI (AN6)
for n in aion-interop aion aionzero; do
  printf '%-16s ' "$n"; curl -s -o /dev/null -w '%{http_code}\n' "https://pypi.org/pypi/$n/json"
done

# Métricas de tráfico (fase I)
gh api repos/vjzamo/aion/traffic/views --jq '{count:.count, uniques:.uniques}'
```

---

## Criterios de éxito de PHASE II

| Criterio | Estado |
|---|---|
| Repositorio descubrible | **Parcial**: README en 15 s verificado, CITATION.cff, topics; falta publicación |
| Propuesta de valor sin ambigüedad | **Sí** (sección 3) |
| Instalación simple | **Parcial**: URL verificada de la release; falta PyPI |
| Demo reproducible | **Sí** (`verify_loop.py`, consumidor externo) |
| Documentación comprensible | **Sí** (README EN/ES, docs, threat model) |
| Campaña de lanzamiento preparada | **Sí** (7 materiales, nada publicado) |
| Al menos una oportunidad concreta de integración externa | **Sí** (`snyk-agent-scan`, con evidencia local) |
| Camino verificable hacia la adopción independiente | **Parcial**: plan 30/60/90 con umbrales; la adopción en sí no existe |

**PHASE II no termina aquí**: lo que queda son decisiones del promotor y
mediciones que dependen de ventanas de tiempo (pen-test, navegadores reales).
La medición de Python 3.13/3.14 ya está hecha (run 48745199154, 2026-12-11).