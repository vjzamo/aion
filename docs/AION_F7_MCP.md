# AION INTEROP — Servidor MCP (FASE 7 slice 1, ADR-016)

> Qué es, cómo ejecutarlo, qué mide y qué NO incluye. Sin claims sin medición.

## Qué es

Un servidor **MCP real** (Model Context Protocol, transporte stdio con JSON-RPC
2.0 line-delimited) que expone las capacidades de verificación e interop de AION
como herramientas que **cualquier cliente MCP — cualquier IA — puede llamar**:

| Herramienta | Qué hace |
|---|---|
| `verify_artifact(text)` | Veredicto estructurado `{class, ok, hash, metadata, error{code,message,repair}}` para artefactos AION / Python / ops-JSON (zero-ops/v1.1) / JSON / prosa. Determinista, **nunca repara** el artefacto. |
| `canonicalize_artifact(text)` | Texto canónico determinista (Python: `ast.unparse` · JSON/ops: compacto con claves ordenadas · AION: módulo canónico del núcleo congelado · prosa: `null` honesto · fences: por bloque). |

Propiedad central (ADR-016): **la IA nunca necesita aprender AION** — entrega
lo que ya genera (Python, JSON, AION, ops) y recibe verificación canónica con
hash de contenido. **Coste de API cero**: toda la computación es local, sin
red ni llamadas externas. Cero dependencias externas (solo stdlib + `aionzero`).

## Cómo ejecutarlo

```bash
# desde la raíz del repo (requiere python3; sin instalar nada)
python3 -m aionzero.mcp_server
# → arranca el bucle stdio (JSON-RPC line-delimited); se detiene con EOF de stdin
```

Configuración típica de cliente MCP (formato estándar `mcpServers`):

```json
{
  "mcpServers": {
    "aion-interop": {
      "command": "python3",
      "args": ["-m", "aionzero.mcp_server"],
      "cwd": "/ruta/al/repo/AION"
    }
  }
}
```

## SLA MEDIDO (criterio M3, changelog XXV — medición real, no estimada)

39 llamadas `tools/call verify_artifact` sobre los **39 textos reales de modelo
de la campaña E5** (0 dry-run), servidor MCP real en subprocess, sin red:

- **p50 = 0.324 ms · p95 = 3.026 ms · max = 4.36 ms · mean = 1.052 ms**
- 0 crashes de transporte · 30/39 veredictos ok (los 9 restantes son rechazo
  estructurado de ops inválidas reales — la capa detecta, no repara; coincide
  con la medición de campaña)
- Evidencia: `experiments/interop/results/f7_latency.json` (runner:
  `experiments/interop/f7_sla.py`)

La verificación de un artefacto de IA cuesta **sub-milisegundos y cero tokens
de API**. La identidad transporte↔biblioteca está testeada (M2): los 39
veredictos vía MCP son idénticos a `intake.verify` directo.

## Compatibilidad MEDIDA con cliente MCP REAL (criterios V1/V2, changelog XXVI)

El SDK MCP oficial (`mcp` 2.3.0 en PyPI — la pila de referencia del protocolo,
misma base que usan los clientes de escritorio) se conecta a este servidor y:

- **Handshake validado**: `protocolVersion` negociado `2025-11-25` (eco del
  servidor), `InitializeResult` parseado por los modelos pydantic del SDK sin
  error — la negociación cero-deps del servidor es compatible con el estándar.
- **Herramientas validadas**: `verify_artifact` y `canonicalize_artifact` con
  `inputSchema` `object` aceptado por el SDK.
- **Identidad SDK↔biblioteca**: el veredicto de `verify_artifact` sobre
  `ex_arith` es idéntico (dict) a `intake.verify` directo — hash `2d566bee…`
  (la identidad cross-impl auditada en XXIII) — e `canonicalize_artifact`
  idéntico a `intake.canonicalize`.
- **Rechazo estructurado**: el hábito Z5 `->` devuelve `ok=false`,
  `code=aion-syntax` vía cliente real (la capa detecta, no repara).

Test commiteado: `aionzero/test_mcp_real_client.py` (skipif honesto sin SDK —
patrón sandbox). Para ejecutarlo (venv externo, fuera del repo):

```bash
python3 -m venv ~/.cache/aion-mcp/venv
~/.cache/aion-mcp/venv/bin/pip install mcp pytest
cd <repo> && ~/.cache/aion-mcp/venv/bin/python -m pytest aionzero/test_mcp_real_client.py -q
# → 1 passed (medido 2026-12-09 con SDK mcp 2.3.0)
```

### Segundo cliente REAL: MCP Inspector 2.18.0 (criterio X, changelog XXVIII)

La herramienta oficial de depuración de MCP (`@modelcontextprotocol/inspector`,
npm — pila de cliente TypeScript **independiente** del SDK Python) también se
conectó en modo CLI headless:

```bash
cd <repo> && npx -y @modelcontextprotocol/inspector --cli \
  python3 -m aionzero.mcp_server --method tools/list
# → las 2 herramientas con su inputSchema completo (medido)

npx -y @modelcontextprotocol/inspector --cli python3 -m aionzero.mcp_server \
  --method tools/call --tool-name verify_artifact \
  --tool-arg text="$(cat prototype/examples/ex_arith.aion)"
# → {"class":"aion","ok":true,
#    "hash":"2d566bee9e0802290cb1dcbb123079cf210da2423973ea14fbdafcb09cd3f963",
#    "metadata":{"module":"ex/arith","defs":2}}  · isError:false
```

El hash es IDÉNTICO al de `intake.verify` directo (identidad cross-impl
XXIII/XXVI/XXVII, confirmada a 64 caracteres). Nota de entorno (divulgada):
node v22.22.1 dispara el aviso EBADENGINE del inspector (requiere ^22.23.4)
pero funciona correctamente — medido.

## Instalable vía pip — verificado localmente (criterios W1–W4, changelog XXVII)

`pyproject.toml` empaqueta `aionzero` + el núcleo CONGELADO `aioncore`
(mapeado desde `prototype/`, sin modificarlo) como wheel Python puro con
**cero dependencias externas**. Nombre/versión provisionales
(`aion-interop` 0.1.0): **la publicación en PyPI es acción explícita del
usuario** — aquí no se publica ni se reserva nada.

```bash
# build (venv externo; la wheel queda en dist/ — ignorada por git)
python3 -m venv ~/.cache/aion-build/venv
~/.cache/aion-build/venv/bin/pip install build
cd <repo> && ~/.cache/aion-build/venv/bin/python -m build --wheel

# instalación y uso desde CUALQUIER directorio
python3 -m venv ~/.cache/aion-pkg/venv
~/.cache/aion-pkg/venv/bin/pip install dist/aion_interop-0.1.0-py3-none-any.whl
# → servidor MCP para la config de cualquier cliente:
#   "command": "<venv>/bin/aion-interop-mcp"   (sin cwd ni paths del repo)
```

Verificado el 2026-12-09 (salida REAL): wheel 38 ficheros (21 `aionzero` +
11 `aioncore` `.py`, cero `Requires-Dist`, MIT) · imports desde `cwd=/` con
hash ex_arith `2d566bee…` idéntico · entry-point `aion-interop-mcp` arranca y
responde `initialize` · **cliente SDK real (mcp 2.3.0) ↔ servidor instalado
desde `/tmp`**: handshake + identidad verify/canonicalize + rechazo
estructurado — el paquete instalado es EQUIVALENTE al del repo · smoke bajo
Python 3.12.16 (uv). La wheel NO se commitea (construible en segundos).

## Qué NO incluye (slice 1 — límites divulgados)

- **NO hay hosting público ni despliegue externo** (operación protegida;
  requiere autorización explícita del promotor).
- **NO se ha publicado en PyPI ni hay imagen Docker** (publicar = compromiso
  externo → acción del usuario; el empaquetado pip LOCAL sí existe y está
  verificado — sección anterior). Docker existe en el entorno de desarrollo
  (CLI 29.1.3) pero su daemon deniega el socket al usuario (sin grupo docker)
  → NO se commitea un Dockerfile sin verificar; la receta de build/run queda
  pendiente de verificación en una máquina con daemon.
- **NO se probó contra clientes MCP de escritorio/interfaz gráfica reales**
  (Claude Desktop, la web UI del Inspector — ausentes del entorno). SÍ
  probados y PASS: el SDK oficial de referencia (mcp 2.3.0) y el MCP
  Inspector 2.18.0 en modo CLI headless (secciones anteriores, medido
  2026-12-09) — dos pilas de cliente independientes. La integración de GUI
  añade superficie no cubierta por estos tests.
- Hallazgo divulgado (M2): el núcleo congelado numera sus variables de tipo
  con contador global por proceso — los IDs `[tNNN]` en mensajes
  `check:type_mismatch` dependen del historial de llamadas del proceso (los
  hashes y el resto del veredicto NO). El núcleo se documenta, no se parchea.