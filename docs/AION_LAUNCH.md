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

Hoy no puedes demostrar qué IA generó qué código, si es canónico, ni si coincide con lo que se revisó. AION INTEROP es una capa de identidad y verificación para artefactos generados por IA: entrega lo que tu modelo ya genera (Python, JSON, AION, ops-JSON) y recibe un hash criptográfico verificado — idéntico en cuatro rutas independientes (núcleo Python, puerto Rust, paquete pip, transporte MCP) —, un veredicto determinista en sub-milisegundos con coste cero de API, o un rechazo estructurado exacto con guía de reparación. Nunca repara tu código y nunca alucina: todo el cómputo es local y determinista. Servidor MCP real con cero dependencias, probado con dos clientes reales de pilas independientes (SDK oficial MCP 2.3.0 y MCP Inspector 2.18.0). El repositorio publica también sus propios fracasos medidos (Z5, GATE D): la evidencia va en ambas direcciones. MIT. Demo de 2 minutos en el README.

**EN**

Today you cannot prove which AI generated which code, whether it is canonical, or whether it matches what was reviewed. AION INTEROP is an identity and verification layer for AI-generated artifacts: hand it what your model already produces (Python, JSON, AION, ops-JSON) and get back a verified cryptographic hash — identical across four independent routes (Python core, Rust port, pip package, MCP transport) — a deterministic sub-millisecond verdict at zero API cost, or an exact structured rejection with repair guidance. It never repairs your code and never hallucinates: all computation is local and deterministic. A real MCP server with zero dependencies, tested against two real clients from independent stacks (official MCP SDK 2.3.0 and MCP Inspector 2.18.0). The repository also publishes its own measured failures (Z5, GATE D): evidence runs in both directions. MIT. 2-minute demo in the README.

## Qué decir y qué NO decir (tabla)

| SÍ (medido, citable) | NO (prohibido — ADR-015 / ADR-017) |
|---|---|
| Hash idéntico cross-impl (Python = Rust = pip = MCP; `2d566bee…`) | "Reduce los tokens garantizado" (tesis CERRADA — ADR-015) |
| Verificación p50 = 0.324 ms · coste API cero | "Ventaja end-to-end demostrada" (GATE D NO CUMPLE) |
| Dos clientes MCP reales PASS (SDK 2.3.0 + Inspector 2.18.0) | "Compatible con cualquier cliente de escritorio" (GUI no probada) |
| Rechazo estructurado con guía; nunca repara | "Los modelos generan AION/ops válidos" (Z5 FAIL 32.8%) |
| Ventaja modesta en modificación quirúrgica (1.33–1.41×) | Ocultar/maquillar cualquier FAIL publicado |
| Wheel pip cero dependencias, MIT, paridad 3.12/3.14 | "Listo para producción" (TRL≈4–5, sin certificación operativa) |

## Cómo probarlo en 2 minutos (comandos exactos, verificados)

```bash
git clone https://github.com/vjzamo/aion && cd aion
python3 experiments/interop/f8_demo.py     # demo 4/4 — 0 llamadas API, exit 0
python3 -m aionzero.mcp_server             # servidor MCP stdio (cero deps; Ctrl-C/EOF para parar)
python3 -m pytest aionzero/ -q             # 115 passed, 1 skipped
cd prototype && python3 -m pytest tests/ -q && cd ..   # congelada: 144 passed, 2 skipped
```

Instalación sin clonar (wheel de la [Release v0.4.0](https://github.com/vjzamo/aion/releases/tag/v0.4.0), sha256 en las notas):

```bash
pip install https://github.com/vjzamo/aion/releases/download/v0.4.0/aion_interop-0.1.0-py3-none-any.whl
aion-interop-mcp
```

## Estado honesto al publicar

- **TRL≈4–5**: ingeniería verificada + medición honesta bidireccional; la adopción real es el gate **F8** (falsable: ≥1 integración externa documentada, o FAIL honesto divulgado).
- Secuencia de lanzamiento: push ✓ (2026-12-10) · CI pública ✓ (3 jobs verdes) · Release `v0.4.0` con wheel ✓ → **announcement (usuario, este kit)** → F8 medido.
- Pendientes del promotor: rotar clave nodeclub (expuesta en chat) · identidad pública `raul@larula` en los commits (mantener o noreply de GitHub) · announcement (este kit) · PyPI (nombre/versión `aion-interop 0.1.0` provisionales) si se desea distribución adicional.