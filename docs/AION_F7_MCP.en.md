# AION INTEROP — MCP Server (FASE 7 slice 1, ADR-016)

> [ES](AION_F7_MCP.md) · **EN** — Faithful translation with zero new claims (changelog XXIX). What it is, how to run it, what it measures, and what it does NOT include. No claims without measurement.

## What it is

A **real MCP server** (Model Context Protocol, stdio transport with line-delimited
JSON-RPC 2.0) that exposes AION's verification and interop capabilities as tools
that **any MCP client — any AI — can call**:

| Tool | What it does |
|---|---|
| `verify_artifact(text)` | Structured verdict `{class, ok, hash, metadata, error{code,message,repair}}` for AION / Python / ops-JSON (zero-ops/v1.1) / JSON / prose artifacts. Deterministic, **never repairs** the artifact. |
| `canonicalize_artifact(text)` | Deterministic canonical text (Python: `ast.unparse` · JSON/ops: compact with sorted keys · AION: canonical module of the frozen core · prose: honest `null` · fences: per block). |

Central property (ADR-016): **the AI never needs to learn AION** — it delivers
what it already generates (Python, JSON, AION, ops) and receives canonical
verification with a content hash. **Zero API cost**: all computation is local,
no network, no external calls. Zero external dependencies (stdlib + `aionzero` only).

## How to run it

```bash
# from the repo root (requires python3; installs nothing)
python3 -m aionzero.mcp_server
# → starts the stdio loop (line-delimited JSON-RPC); stops on stdin EOF
```

Typical MCP client configuration (standard `mcpServers` format):

```json
{
  "mcpServers": {
    "aion-interop": {
      "command": "python3",
      "args": ["-m", "aionzero.mcp_server"],
      "cwd": "/path/to/AION/repo"
    }
  }
}
```

## MEASURED SLA (criterion M3, changelog XXV — real measurement, not estimated)

39 `tools/call verify_artifact` invocations over the **39 real model texts from
the E5 campaign** (0 dry-runs), real MCP server in a subprocess, no network:

- **p50 = 0.324 ms · p95 = 3.026 ms · max = 4.36 ms · mean = 1.052 ms**
- 0 transport crashes · 30/39 ok verdicts (the remaining 9 are structural
  rejection of real invalid ops — the layer detects, it does not repair; matches
  the campaign measurement)
- Evidence: `experiments/interop/results/f7_latency.json` (runner:
  `experiments/interop/f7_sla.py`)

Verifying an AI artifact costs **sub-milliseconds and zero API tokens**. The
transport↔library identity is tested (M2): all 39 verdicts via MCP are identical
to `intake.verify` called directly.

## MEASURED compatibility with a REAL MCP client (criteria V1/V2, changelog XXVI)

The official MCP SDK (`mcp` 2.3.0 on PyPI — the protocol's reference stack, the
same base desktop clients use) connects to this server and:

- **Validated handshake**: negotiated `protocolVersion` `2025-11-25` (echoed by
  the server), `InitializeResult` parsed by the SDK's pydantic models without
  error — the server's zero-dep negotiation is standard-compatible.
- **Validated tools**: `verify_artifact` and `canonicalize_artifact` with
  `inputSchema` `object` accepted by the SDK.
- **SDK↔library identity**: the `verify_artifact` verdict on `ex_arith` is
  identical (dict) to `intake.verify` directly — hash `2d566bee…` (the
  cross-impl identity audited in XXIII) — and `canonicalize_artifact` identical
  to `intake.canonicalize`.
- **Structural rejection**: the Z5 `->` habit returns `ok=false`,
  `code=aion-syntax` via a real client (the layer detects, it does not repair).

Committed test: `aionzero/test_mcp_real_client.py` (honest skipif without the SDK —
sandbox pattern). To run it (external venv, outside the repo):

```bash
python3 -m venv ~/.cache/aion-mcp/venv
~/.cache/aion-mcp/venv/bin/pip install mcp pytest
cd <repo> && ~/.cache/aion-mcp/venv/bin/python -m pytest aionzero/test_mcp_real_client.py -q
# → 1 passed (measured 2026-12-09 with SDK mcp 2.3.0)
```

### Second REAL client: MCP Inspector 2.18.0 (criterion X, changelog XXVIII)

The official MCP debugging tool (`@modelcontextprotocol/inspector`, npm — a
TypeScript client stack **independent** of the Python SDK) also connected in
headless CLI mode:

```bash
cd <repo> && npx -y @modelcontextprotocol/inspector --cli \
  python3 -m aionzero.mcp_server --method tools/list
# → both tools with their full inputSchema (measured)

npx -y @modelcontextprotocol/inspector --cli python3 -m aionzero.mcp_server \
  --method tools/call --tool-name verify_artifact \
  --tool-arg text="$(cat prototype/examples/ex_arith.aion)"
# → {"class":"aion","ok":true,
#    "hash":"2d566bee9e0802290cb1dcbb123079cf210da2423973ea14fbdafcb09cd3f963",
#    "metadata":{"module":"ex/arith","defs":2}}  · isError:false
```

The hash is IDENTICAL to `intake.verify` called directly (cross-impl identity
XXIII/XXVI/XXVII, confirmed at 64 characters). Environment note (disclosed):
node v22.22.1 triggers the inspector's EBADENGINE warning (it requires
^22.23.4) but works correctly — measured.

## pip-installable — verified locally (criteria W1–W4, changelog XXVII)

`pyproject.toml` packages `aionzero` + the FROZEN `aioncore` core (mapped from
`prototype/`, unmodified) as a pure-Python wheel with **zero external
dependencies**. Provisional name/version (`aion-interop` 0.1.0): **publishing
to PyPI is an explicit user action** — nothing is published or reserved here.

```bash
# build (external venv; the wheel lands in dist/ — git-ignored)
python3 -m venv ~/.cache/aion-build/venv
~/.cache/aion-build/venv/bin/pip install build
cd <repo> && ~/.cache/aion-build/venv/bin/python -m build --wheel

# install and use from ANY directory
python3 -m venv ~/.cache/aion-pkg/venv
~/.cache/aion-pkg/venv/bin/pip install dist/aion_interop-0.1.0-py3-none-any.whl
# → MCP server for any client config:
#   "command": "<venv>/bin/aion-interop-mcp"   (no cwd, no repo paths)
```

Verified on 2026-12-09 (REAL output): wheel with 38 files (21 `aionzero` +
11 `aioncore` `.py`, zero `Requires-Dist`, MIT) · imports from `cwd=/` with the
identical ex_arith hash `2d566bee…` · the `aion-interop-mcp` entry point starts
and answers `initialize` · **real SDK client (mcp 2.3.0) ↔ pip-installed server
from `/tmp`**: handshake + verify/canonicalize identity + structural rejection —
the installed package is EQUIVALENT to the repo one · smoke under Python
3.12.16 (uv). The wheel is NOT committed (buildable in seconds).

## What it does NOT include (slice 1 — disclosed limits)

- **NO public hosting or external deployment** (protected operation; requires
  explicit promoter authorization).
- **NOT published to PyPI, NO Docker image** (publishing = external commitment
  → user action; LOCAL pip packaging does exist and is verified — previous
  section). Docker exists in the development environment (CLI 29.1.3) but its
  daemon denies the socket to the user (no docker group) → NO unverified
  Dockerfile is committed; the build/run recipe awaits verification on a
  machine with daemon access.
- **NOT tested against real desktop/GUI MCP clients** (Claude Desktop, the
  Inspector web UI — absent from the environment). Tested and PASS: the
  official reference SDK (mcp 2.3.0) and MCP Inspector 2.18.0 in headless CLI
  mode (previous sections, measured 2026-12-09) — two independent client
  stacks. GUI integration adds surface not covered by these tests.
- Disclosed finding (M2): the frozen core numbers its type variables with a
  process-global counter — the `[tNNN]` IDs in `check:type_mismatch` messages
  depend on the process's call history (the hashes and the rest of the verdict
  do NOT). The core is documented, not patched.