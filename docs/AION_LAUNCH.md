# AION LAUNCH KIT — para el promotor (publicar = acción del usuario)

> Changelog XXX / ADR-017. Este kit contiene **SOLO claims medidos** (cada cifra
> cita su medición en el changelog). Publicar en cualquier canal es acción
> explícita del usuario; adaptar el tono es libre — **los claims no son
> tunables** (regla de oro del repo).

## One-liner

- **ES**: AION INTEROP — la capa de identidad y verificación confiable para lo que las IA generan: cada artefacto recibe un hash criptográfico verificado cross-impl, un veredicto determinista a coste cero de API (p50 = 0.324 ms medido) o un rechazo estructurado exacto. Nunca repara. Nunca inventa.
- **EN**: AION INTEROP — the trusted identity & verification layer for AI-generated artifacts: every artifact gets a verified cross-impl cryptographic hash, a deterministic zero-API-cost verdict (p50 = 0.324 ms measured), or an exact structured rejection. Never repairs. Never invents.

## Announcement (forma corta — HN / Reddit / X)

**ES**

Hoy no puedes demostrar que el código que tienes delante sea exactamente el que se revisó, ni que sea estructuralmente válido antes de ejecutarlo. (Qué IA lo generó no se sabe a partir del texto: AION no lo afirma.) AION INTEROP es una capa de identidad y verificación para artefactos generados por IA: entrega lo que tu modelo ya genera (Python, JSON, AION, ops-JSON) y recibe un hash criptográfico verificado — idéntico en cuatro rutas independientes (núcleo Python, puerto Rust, paquete pip, transporte MCP) —, un veredicto determinista con coste cero de API (p50 0.32 ms por MCP en los 39 artefactos reales; crece con el tamaño del artefacto), o un rechazo estructurado exacto con guía de reparación. Nunca repara tu código y nunca alucina: todo el cómputo es local y determinista. Servidor MCP real con cero dependencias, probado con dos clientes reales de pilas independientes (SDK oficial MCP 2.3.0 y MCP Inspector 2.18.0). El repositorio publica también sus propios fracasos medidos (Z5, GATE D): la evidencia va en ambas direcciones. MIT. Demo de 2 minutos en el README.

**EN**

Today you cannot prove that the code in front of you is exactly the version that was reviewed, or that it is structurally valid before anything runs it. (Which AI wrote it cannot be known from the text: AION does not claim it.) AION INTEROP is an identity and verification layer for AI-generated artifacts: hand it what your model already produces (Python, JSON, AION, ops-JSON) and get back a verified cryptographic hash — identical across four independent routes (Python core, Rust port, pip package, MCP transport) — a deterministic verdict at zero API cost (p50 0.32 ms over MCP on the 39 real artifacts; it scales with artifact size), or an exact structured rejection with repair guidance. It never repairs your code and never hallucinates: all computation is local and deterministic. A real MCP server with zero dependencies, tested against two real clients from independent stacks (official MCP SDK 2.3.0 and MCP Inspector 2.18.0). The repository also publishes its own measured failures (Z5, GATE D): evidence runs in both directions. MIT. 2-minute demo in the README.

## Textos por canal (listos para pegar — publicar = acción del usuario)

> Regla: cada texto usa SOLO claims de este kit (medidos) y URLs verificadas (repo / release / wheel = 3/3 HTTP 200 re-medido 2026-12-10). Adaptar el tono al canal es libre; los claims NO son tunables. La tabla "qué decir y qué NO decir" aplica a TODOS los textos. Canales objetivo en inglés; para comunidades hispanohablantes usa el one-liner ES + "Announcement (forma corta — ES)" de arriba.

### Show HN (EN)

Título: `Show HN: AION INTEROP – Verified identity and deterministic verdicts for AI-generated artifacts`

```
AION INTEROP is a zero-dependency verification layer for AI-generated code and artifacts (MIT, Python ≥3.12).

Hand it what a model produced (Python, JSON, AION, ops-JSON) and get one of three deterministic outcomes:
1. A verified cryptographic hash — identical across four independent routes (Python core, Rust port, pip package, MCP transport).
2. A structured rejection with an exact error code and repair guidance. It never repairs your code and never invents.
3. An honest NON_STRUCTURAL verdict for prose — it never pretends prose is an artifact.

Measured properties, all reproducible from the repo with 0 API calls:
- Verdict latency p50 = 0.324 ms (max 4.36 ms over 39 real MCP calls), zero API cost — 100% local deterministic computation.
- Frozen-core conformance: 144 passed + 2 skipped; second implementation (Rust) matches 2032/2032 syntactic + 31/31 semantic vs Python.
- Mechanized proofs in Lean 4 without sorry (soundness, delta commutativity, B-fragment round-trip — 7 theorems).
- Real MCP stdio server, tested against two real clients from independent stacks: official MCP SDK 2.3.0 and MCP Inspector 2.18.0.
- 2-minute demo: git clone https://github.com/vjzamo/aion && cd aion && python3 experiments/interop/identity_demo.py

What it does NOT claim — we publish our own failures: our original thesis (that a canonical substrate reduces token cost for LLMs) was refuted by our own pre-registered measurements: one-shot generation runs at 0.62–0.67× (a disadvantage), real-model valid-ops rate is 32.8% against an 80% pre-registered threshold, and the end-to-end advantage gate was NOT met. The evidence runs in both directions (docs/AION_DECISIONS.md, ADR-015).

Repo: https://github.com/vjzamo/aion · pip wheel: https://github.com/vjzamo/aion/releases/tag/v0.4.0
```

### Reddit — r/LocalLLaMA (EN)

Título: `I ran a 255-record real-model campaign to verify AI-generated code — and published the measurements that killed my own thesis`

```
Built a verification layer for LLM-generated artifacts (hash identity + deterministic verdicts, zero API cost — p50 0.324 ms). Before shipping the product claims, I ran a pre-registered campaign: 255 authentic records with a real model (qwen3.8-27b via API) plus local pilots (Qwen2.5-Coder-1.5B on llama.cpp, CPU, ~35 tok/s).

Results that killed my original thesis (all pre-registered, none tuned after the fact):
- Token-efficiency thesis: one-shot generation is 0.62–0.67× (DISADVANTAGE — contract overhead doesn't amortize on greenfield).
- Real-model valid-ops rate without repair: 32.8% vs an 80% pre-registered threshold → FAIL.
- End-to-end advantage over the Python baseline: gate NOT met (39 authentic calls).

What survived measurement and shipped: a zero-dependency MCP server for verifying AI artifacts (Python = Rust = pip = MCP hash identity, tested with MCP SDK 2.3.0 + Inspector 2.18.0), frozen-core conformance 144+2skip, Rust cross-impl 2032/2032, Lean 4 proofs without sorry.

Everything is reproducible from the repo in a 2-minute demo (0 API calls): https://github.com/vjzamo/aion — the failures are documented alongside the wins (ADR-015). Happy to share the campaign methodology if anyone else is pre-registering gates.
```

### Reddit — r/MachineLearning (EN)

> Divulgado: r/ML es orientado a investigación y las publicaciones de herramientas pueden ser retiradas por sus normas — publicar allí es bajo tu criterio y reglas del subreddit.

Título: `Pre-registered falsifiable gates as evidence discipline for LLM tooling: a case study with measured failures`

```
Most LLM-tooling claims are anecdotes. This project pre-registers every gate before running it — and publishes the FAILs. Case study: a verification layer for AI-generated artifacts whose original efficiency thesis was refuted by its own campaign (255 authentic records, 0 dry-runs): one-shot token advantage 0.62–0.67× (disadvantage), valid-ops 32.8% vs 80% threshold (FAIL), end-to-end gate NOT met. The repositioning that survived (identity verification, deterministic verdicts at p50 0.324 ms, MCP interop) is documented ADR-by-ADR. Repo with exact reproduction commands: https://github.com/vjzamo/aion — methodology write-up in docs/AION_CHANGELOG.md.
```

### Comunidad MCP (Discord / directories / awesome lists) (EN)

```
AION INTEROP ships a real MCP stdio server (zero dependencies, JSON-RPC) with two tools: verify_artifact (classification + cross-impl verified hash + deterministic verdict or exact structured rejection) and canonicalize_artifact. Measured: p50 0.324 ms per call over 39 real MCP calls, 0 crashes; compatible with the official MCP SDK 2.3.0 and MCP Inspector 2.18.0. Install: pip install https://github.com/vjzamo/aion/releases/download/v0.4.1/aion_interop-0.1.1-py3-none-any.whl · entry point: aion-interop-mcp · repo: https://github.com/vjzamo/aion
```

> Nota (precedente divulgado XXXIII): directorios con requisitos externos propios (p. ej. backlink obligatorio a su servicio) = NO enviar; revisar guidelines de cada directorio antes de enviar.

### X / LinkedIn (EN, hilo de 4 posts)

```
1/ We open-sourced a verification layer for AI-generated code — and published the experiments that refuted our own core thesis. Evidence in both directions. 🧵

2/ What it does: every AI artifact gets a verified cryptographic hash — identical across Python, Rust, pip and MCP — a deterministic verdict at zero API cost (p50 0.324 ms), or an exact structured rejection with repair guidance. It never repairs your code. It never hallucinates.

3/ The honest numbers: our token-efficiency thesis measured 0.62–0.67× (a disadvantage). Real-model valid-ops: 32.8% vs an 80% pre-registered threshold → FAIL. End-to-end advantage gate: NOT met. All pre-registered, none tuned after the fact.

4/ Try it in 2 minutes (0 API calls): github.com/vjzamo/aion · pip wheel in the v0.4.0 release · MCP server with zero deps · MIT. The failures are documented as carefully as the wins — that's the point.
```

### dev.to (EN — esquema; artículo completo = paquete futuro con selección explícita)

Título propuesto: `We built a verification layer for AI artifacts — then our own benchmarks killed the original pitch`

Esquema: (1) el problema: no puedes demostrar que el artefacto que tienes es el que se revisó, ni que es estructuralmente válido (qué IA lo generó no se sabe desde el texto) · (2) qué hace AION INTEROP: los tres veredictos deterministas (hash cross-impl / rechazo estructurado / NON_STRUCTURAL honesto) · (3) disciplina de evidencia: gates pre-registrados, ADRs, campaña de 255 registros reales · (4) los fracasos medidos y qué aprendimos (Z5 32.8%, GATE D, tesis de tokens refutada — ADR-015) · (5) estado honesto: TRL≈4–5, F8 (adopción externa real) abierto y falsable · (6) pruébalo: demo de 2 minutos + URLs del kit.

## Qué decir y qué NO decir (tabla)

| SÍ (medido, citable) | NO (prohibido — ADR-015 / ADR-017) |
|---|---|
| Hash idéntico cross-impl (Python = Rust = pip = MCP; `2d566bee…`) | "Reduce los tokens garantizado" (tesis CERRADA — ADR-015) |
| Verificación p50 = 0.324 ms por MCP (39 artefactos reales; depende del tamaño) · coste API cero | "Ventaja end-to-end demostrada" (GATE D NO CUMPLE) |
| Dos clientes MCP reales PASS (SDK 2.3.0 + Inspector 2.18.0) | "Compatible con cualquier cliente de escritorio" (GUI no probada) |
| Rechazo estructurado con guía; nunca repara | "Los modelos generan AION/ops válidos" (Z5 FAIL 32.8%) |
| Identidad de contenido: el mismo texto → el mismo hash | "AION dice qué IA generó el código" (identidad de contenido ≠ origen) |
| Sin comparación de precisión contra otras herramientas (no se ha hecho) | "Precisión 83.3%" (retirada: 12 casos escritos a mano) |
| Ventaja modesta en modificación quirúrgica (1.33–1.41×) | Ocultar/maquillar cualquier FAIL publicado |
| Wheel pip cero dependencias, MIT, paridad 3.12/3.14 | "Listo para producción" (TRL≈4–5, sin certificación operativa) |

## Cómo probarlo en 2 minutos (comandos exactos, verificados)

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 experiments/interop/identity_demo.py     # demo 4/4 — 0 llamadas API, exit 0
python3 -m aionzero.mcp_server             # servidor MCP stdio (cero deps; Ctrl-C/EOF para parar)
python3 -m pytest aionzero/ -q             # conteos esperados: docs/METRICS.md (generados)
cd prototype && python3 -m pytest tests/ -q && cd ..   # congelada: 144 passed, 2 skipped
```

Instalación sin clonar (wheel de la [Release v0.4.1](https://github.com/vjzamo/aion/releases/tag/v0.4.1), sha256 en las notas y en el `SHA256SUMS` adjunto):

```bash
pip install https://github.com/vjzamo/aion/releases/download/v0.4.1/aion_interop-0.1.1-py3-none-any.whl
aion-interop-mcp
```

## Estado honesto al publicar

- **TRL≈4–5**: ingeniería verificada + medición honesta bidireccional; la adopción real es el gate **F8** (falsable: ≥1 integración externa documentada, o FAIL honesto divulgado).
- Secuencia de lanzamiento: push ✓ (2026-12-10) · CI pública ✓ (5 jobs verdes) · Release `v0.4.0` con wheel ✓ · **release corregida `v0.4.1` ✓ (2026-12-11, wheel `0.1.1`)** → **announcement (usuario, este kit)** → F8 medido.
- Pendientes del promotor: rotar clave nodeclub (expuesta en chat) · identidad pública `raul@larula` en los commits (mantener o noreply de GitHub) · announcement (este kit) · PyPI (nombre/versión `aion-interop 0.1.1` provisionales) si se desea distribución adicional.