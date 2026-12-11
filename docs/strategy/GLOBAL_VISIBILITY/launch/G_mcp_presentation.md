# G — Mensaje de presentación para comunidades MCP

> **PRE-PUBLICATION CHECKLIST — not published.** Canales previstos: Discussions
> del repositorio `modelcontextprotocol` (spec), el Discord de MCP y listados de
> servidores MCP. No se verificaron sus reglas desde este entorno (2026-12-11).
> Publicar solo con autorización del promotor.

---

## Mensaje corto (Discord / canal de servidores)

```
AION MCP server — zero-dependency verification for AI artifacts.

Exposes two tools over stdio:
  • verify_artifact      → class + SHA-256 identity + structured verdict
  • canonicalize_artifact → canonical form of an artifact

It never repairs what it rejects, and a rejected artifact gets no hash.
Tested against the official MCP SDK and MCP Inspector; other clients untested.

Install:
  pip install https://github.com/vjzamo/aion/releases/download/v0.4.1/aion_interop-0.1.1-py3-none-any.whl
  aion-interop-mcp

Repo: https://github.com/vjzamo/aion  (MIT, docs EN/ES, threat model)
```

## Configuración para clientes (copiar y adaptar)

```json
{
  "mcpServers": {
    "aion": {
      "command": "aion-interop-mcp"
    }
  }
}
```

O sin instalar el consola:

```json
{
  "mcpServers": {
    "aion": {
      "command": "python3",
      "args": ["-m", "aionzero.mcp_server"]
    }
  }
}
```

**Aviso**: el `cwd` del proceso debe ser un directorio donde `aionzero` no esté
a la mano, si se quiere garantizar que se usa el paquete instalado y no un
clon del repositorio. (Medido: ejecutado desde el clon, `import aionzero`
resuelve al clon aunque el paquete esté instalado.)

## Mensaje largo (Discussions de la spec)

**Título**: `AION: a minimal verification server (verify_artifact, canonicalize_artifact)`

```
AION is a zero-dependency MCP server that answers one question for clients:
"is this artifact what it claims to be, and is it the version I reviewed?"

Tools
  verify_artifact(text, claimed_class?) →
      {class, ok, hash, canonical_bytes, metadata?} | {class, ok: false, error}
  canonicalize_artifact(text, cls)     → canonical form of the artifact

Design notes that may be useful to other server authors:

  • Fail-closed. The server never returns a hash for an artifact it could not
    verify. An unverifiable answer is `Unsupported`, not a guess.
  • No repair. Rejected artifacts get a code, a message and a suggested repair,
    and no hash. Repairing would change the identity of the thing being verified.
  • Honest classification. A malformed JSON is classified as `prose`, not as
    broken JSON. Clients must gate on `class` and `hash`, never on `ok` alone —
    this is documented prominently because it is the trap.
  • Deterministic across processes. The verdict does not depend on
    PYTHONHASHSEED; this was a real bug found and fixed during review.

Evidence
  • Tested against the official MCP SDK and MCP Inspector.
  • On 2026-12-11, `snyk-agent-scan inspect` (v0.7.4) started the server and
    discovered both tools and the server description.
  • The server's own stderr banner is read by tooling:
    "AION INTEROP MCP server (stdio, cero deps, coste API cero; aion-intake/v1)"

Limits, stated plainly
  • Not on PyPI; install from the release wheel.
  • Tested on Linux x86-64 only.
  • No pen-test and no real-browser testing of the local HTTP shim.
  • No external adoption yet.

Repo: https://github.com/vjzamo/aion
```

## Notas

- El mensaje largo es el que sirve: explica el diseño y los límites, no solo
  las herramientas.
- No afirmar compatibilidad con clientes no probados. La frase «other clients
  untested» es parte del mensaje, no un defecto.
- Si se pregunta por seguridad: el threat model está en
  `docs/AION_THREAT_MODEL.md` y el shim HTTP rechaza `Origin` de navegador y
  `Host` ajeno con 403, con tope de 32 MiB.