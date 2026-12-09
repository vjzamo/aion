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

## Qué NO incluye (slice 1 — límites divulgados)

- **NO hay hosting público ni despliegue externo** (operación protegida;
  requiere autorización explícita del promotor).
- **NO hay empaquetado pip/Docker** (nombre en PyPI/versión = compromiso
  externo; slice 2 a decisión explícita).
- **NO se probó contra clientes MCP de escritorio reales** (el entorno no los
  tiene): los tests E2E hablan el protocolo estándar contra un cliente propio
  (`aionzero/test_mcp.py`). La compatibilidad con terceros queda declarada no
  probada aquí.
- Hallazgo divulgado (M2): el núcleo congelado numera sus variables de tipo
  con contador global por proceso — los IDs `[tNNN]` en mensajes
  `check:type_mismatch` dependen del historial de llamadas del proceso (los
  hashes y el resto del veredicto NO). El núcleo se documenta, no se parchea.