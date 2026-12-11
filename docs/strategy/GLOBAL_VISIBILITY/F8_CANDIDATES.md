# Fase IV — Candidatos de integración externa (F8)

**Fecha de los datos externos: 2026-12-11.** Estrellas, licencias y fechas de
última actividad obtenidas con `gh api repos/<owner>/<repo>` ese día. Todo lo
demás se marca como hipótesis o como no probado.

## Regla que rige este documento

F8 se cierra cuando existe **al menos una integración con un proyecto que no
pertenece al autor de AION**, con código de integración verificable, tests
reproducibles, documentación pública y evidencia de que el proyecto externo
puede consumir AION — y aprobación externa cuando haga falta.

**Una demostración local no equivale a adopción externa.** Nada de lo escrito
aquí cierra F8. F8 **sigue abierta**.

## Candidatos medidos (2026-12-11)

| # | Proyecto | ★ | Licencia | Última actividad | Forma de integración | Complejidad | Beneficio mutuo |
|---|---|---:|---|---|---|---|---|
| 1 | `invariantlabs-ai/mcp-scan` → **renombrado `snyk-agent-scan`** | 3.332 | Apache-2.0 | 2026-12-10 | Auditar el servidor MCP de AION (hecho, ver abajo) | baja | AION gana una evaluación de seguridad externa; ellos, un servidor real que auditar |
| 2 | `pre-commit/pre-commit` | 15.736 | MIT | 2026-11-09 | Declarar un hook `aion-verify` en AION para que cualquier repo lo use | baja | Canal de distribución; los usuarios ganan una puerta |
| 3 | `modelcontextprotocol/python-sdk` + clientes reales (Cline 72.175★, Continue 36.654★) | 25.123 | MIT | 2026-12-01 | Config de cliente MCP apuntando al servidor de AION | baja | Clientes ganan una herramienta de verificación; AION, usuarios reales |
| 4 | `dottxt-ai/outlines` | 16.045 | Apache-2.0 | 2026-12-01 | Ejemplo «genera con outlines → verifica la identidad con AION» | media | Patrón concreto de decodificación restringida + verificación |
| 5 | `Aider-AI/aider` | 50.431 | Apache-2.0 | **2026-05-22** | Verificar ficheros antes/después de cada edición del agente | media-alta | Los agentes ganan una puerta de confianza |
| 6 | `ggml-org/llama.cpp` / `vllm-project/vllm` | 138.708 / 98.638 | MIT / Apache-2.0 | 2026-12-11 | Envoltorio que verifica la salida del modelo | alta | Verificación de salida en inferencia local |

### Por qué estos y no otros

Los frameworks masivos (vLLM, Ollama, LangChain, OpenHands, Continue,
llama.cpp) **no** son alternativas: son plataformas donde AION podría
integrarse. Se listan como candidatos de integración, no como comparables.
`microsoft/guidance` (21.836★) se midió pero está prácticamente inactivo
(última actividad 2026-05-21).

## Candidato elegido: `snyk-agent-scan` (antes `mcp-scan`)

### Hallazgo verificado: el paquete fue renombrado

`pip install mcp-scan` avisa:

> WARNING: The 'mcp-scan' package has been renamed to 'snyk-agent-scan'.
> Please update your installation and use 'uvx snyk-agent-scan@latest' instead.

Y la herramienta se presenta como **Snyk Agent Scan v0.7.4**. El repositorio
`invariantlabs-ai/mcp-scan` sigue activo (3.332★, Apache-2.0, última actividad
2026-12-10), pero la instalación por PyPI redirige al nombre nuevo. **Cualquier
documento que mencione `mcp-scan` debe decir ahora `snyk-agent-scan`.**

### Evidencia obtenida (local, sin envío externo)

Entorno aislado: venv en `/tmp/aion_probe/mcpscan` con `snyk-agent-scan`
instalado, y un segundo venv con **la wheel de AION instalada desde el fichero,
no desde el repositorio** (`--no-index --no-deps`).

```
$ snyk-agent-scan inspect mcp-config.json --dangerously-run-mcp-servers
Snyk Agent Scan v0.7.4
[aion] AION INTEROP MCP server (stdio, cero deps, coste API cero; aion-intake/v1)
● Scanning mcp-config.json found 1 mcp server
│
└── aion
    ├── tool        verify_artifact
    └── tool        canonicalize_artifact
```

Una herramienta de un proyecto externo arrancó el servidor MCP de AION, leyó su
descripción y descubrió sus dos herramientas. Esto es **evidencia de que el
mecanismo funciona**, no aprobación externa.

### Lo que NO se hizo (y por qué)

- **No se ejecutó `scan`.** Ese subcomando tiene `--analysis-url` («URL endpoint
  for the verification server»): contacta un servicio externo con los resultados.
  Eso es un envío a terceros y requiere autorización explícita del promotor.
- **No se pidió nada a los mantenedores.** No se abrió issue, PR ni mensaje.
- El escáner pide consentimiento para arrancar el servidor; se concedió para
  arrancar **nuestro** subprocess local. No es una elusión de seguridad: es
  nuestra propia herramienta.

## Integración mínima reproducible (AN5)

`examples/05_external_consumer/consume.py` — un consumidor externo que:

1. instala la wheel en un venv desechable con `--no-index --no-deps` (offline);
2. ejecuta un programa **desde un directorio temporal**, fuera del repositorio;
3. comprueba que el módulo importado vive en el `site-packages` del venv y no en
   el repo;
4. comprueba que la identidad publicada (`82773781d2ea…`) se reproduce y que un
   artefacto rechazado **no** recibe hash.

Salida real el 2026-12-11:

```
wheel: aion_interop-0.1.1-py3-none-any.whl (109080 B) · Version 0.1.1 · 0 Requires-Dist
instalación offline (--no-index --no-deps): ok
origen del módulo: /tmp/aion-consumidor-…/venv/lib/python3.14/site-packages/aionzero/intake.py
verdict python : class=python ok=True hash=82773781d2ea7fe4…
verdict roto   : ok=False code=python-syntax hash=False
Consumidor externo PASS
```

Verificado por **mutación**: con la identidad esperada alterada, el script sale
con código 1 y lanza `AssertionError`. Y está en CI (job `wheel`).

### Trampa descubierta y documentada

El `cwd` del repositorio **sombrea** al venv: ejecutado desde `/home/raul/AION`,
`import aionzero` resuelve al árbol del repo aunque el venv tenga la wheel. Por
eso el consumidor ejecuta con `cwd` temporal y sin `PYTHONPATH`. Cualquiera que
pruebe «instalar la wheel» desde el repo obtendrá el repo, no la wheel.

## Candidato 2 — hook de pre-commit: por qué NO se implementa ahora

Declarar `.pre-commit-hooks.yaml` exigiría un *console script* (`aion-verify`)
en `pyproject.toml`, lo que cambia la wheel y obligaría a una release nueva.
Eso toca artefactos publicados: decisión del promotor, no de esta fase. Queda
documentado como siguiente paso cuando se decida publicar.

## Estado de F8

| Criterio de cierre | Estado |
|---|---|
| Integración con proyecto no propiedad del autor | **No** (todo lo hecho es del autor) |
| Código de integración verificable | Parcial: el consumidor externo es verificable y está en CI |
| Tests reproducibles | Sí para el consumidor (`examples/05_external_consumer/`) |
| Documentación pública | Sí (este documento + README) |
| Evidencia de que el externo puede consumir AION | **Sí, parcial**: `snyk-agent-scan` descubrió el servidor y sus 2 herramientas |
| Aprobación externa cuando haga falta | **No** |

**F8 sigue ABIERTA.** Lo conseguido es el primer eslabón verificable: una
herramienta externa puede arrancar y describir el servidor de AION.