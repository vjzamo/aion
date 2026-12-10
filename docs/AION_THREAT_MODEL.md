# AION THREAT MODEL — postura de seguridad de la capa AION INTEROP

> Changelog XXXVII (AH4) · consistente con `SECURITY.md`, ADR-017 y la tabla
> "qué decir y qué NO decir" de `AION_LAUNCH.md`. Fuentes datadas de la sonda
> externa 2026-12-10 (URLs oficiales al pie). Estado honesto del proyecto:
> TRL≈4–5, F8 (adopción externa) abierto — este documento NO es una
> certificación de seguridad.
>
> **Revisión XLIII (2026-12-10)**: se añade §8 (shim HTTP, la única
> superficie que escucha en un puerto, ausente hasta ahora) y se acotan al
> alcance real las filas LLM06, LLM10 y ASI07 y el «qué NO hace» de §1.

## 1. Alcance y fronteras de confianza

**Qué es AION INTEROP**: capa determinista de identidad e integridad de
artefactos generados por IA — hash criptográfico verificado cross-impl,
veredicto determinista a coste cero de API, o rechazo estructurado exacto.
Cero dependencias runtime · 100% local · nunca repara · nunca inventa.

**Puntos de entrada** (toda entrada se trata como NO confiable):
- API Python: `aionzero.intake.verify` / `canonicalize`
- Servidor MCP stdio: JSON-RPC line-delimited (`aionzero.mcp_server`)
- Paquete pip (`aion-interop`, wheel con sha256 publicado en la release)
- Shim OpenAI-compatible (`aionzero.shim`), OPCIONAL: HTTP en loopback, sin
  autenticación — modifica el store y ejecuta `call` (§8)

**Frontera de confianza**: el artefacto es input no confiable por diseño
(ingresión de lo que una IA produjo — puede ser malicioso, corrupto, enorme o
adversarial). El operador/cliente local stdio es confiable (sin auth — por
diseño, alcance local; ver §5).

**Qué NO hace la verificación** (reduce superficie por construcción): no ejecuta
artefactos (`ast.parse` no es `exec`; AION sólo `parse`+`load` del núcleo congelado, sin
intérprete), no hace red, no escribe ficheros, no persiste estado entre llamadas MCP
(el store de ops es sombra en memoria por `verify`).

**Fuera de esa lista, por diseño**: el shim opcional (`python3 -m aionzero.shim`)
SÍ escucha HTTP, modifica su store y ejecuta `call`; con `--persist` escribe un
snapshot. Es un componente distinto, con su propia frontera (§8).

## 2. OWASP Top 10 for LLM Applications (2025) — veredicto explícito 10/10

| # | Amenaza | Veredicto | Motivo |
|---|---|---|---|
| LLM01 | Prompt Injection | **NO CUBRE** | La capa no interpreta instrucciones: verifica estructura/identidad de artefactos. La inyección ataca al modelo, no al verificador (fuera de alcance declarado). |
| LLM02 | Sensitive Information Disclosure | **PARCIAL** | Los artefactos pueden contener secretos; AION los hashea sin eco de contenido (veredictos no reproducen el artefacto) — pero NO detecta secretos: no es su función. |
| LLM03 | Supply Chain | **PARCIAL** | Cero dependencias runtime = superficie mínima; wheel con sha256 publicado; receta de build reproducible. **NO hay provenance firmada** (tamper-evident ≠ firmado, divulgado XIII); atestación in-toto = futuro gated (política de firma del promotor). |
| LLM04 | Data/Model Poisoning | **NO CUBRE** | No entrena ni persiste estado aprendido; el store cumulativo es artefacto explícito re-verificado (restaurar = re-verificar TODO). El poisoning de modelos es fuera de alcance. |
| LLM05 | Improper Output Handling | **CUBRE** | Núcleo del proyecto: verificación estructural de salida IA, rechazo estructurado exacto con guía, nunca reparación. El output no se consume sin verificar. |
| LLM06 | Excessive Agency | **NO CUBRE** | La capa no actúa: sin ejecución, sin red, sin escrituras. La agencia es del llamante. (Alcance: verificación y servidor MCP. El shim opcional SÍ actúa sobre su store y ejecuta `call`: §8.) |
| LLM07 | System Prompt Leakage | **NO CUBRE** | No gestiona prompts; fuera de alcance. |
| LLM08 | Vector/Embedding | **NO CUBRE** | Sin vectores ni embeddings. |
| LLM09 | Misinformation | **PARCIAL** | Veredictos honestos (prosa → `non_structural` honesto; nunca finge entender; fracasos propios publicados). Pero **hash válido ≠ código correcto** — ver §4. |
| LLM10 | Unbounded Consumption | **CUBRE** | AH1: `MAX_INPUT_CHARS` 8M → `input-too-large`; `MAX_FRAME_CHARS` 32M de transporte; coste determinista O(artefacto); escala medida (AH3: p50 0.051 ms in-process, 1318 ops/s). Shim: `MAX_BODY_BYTES` 32 MiB aplicado antes de leer y timeout de 60 s por conexión (revisión XLIII). |

## 3. OWASP Top 10 for Agentic Applications (2026) — veredicto explícito 10/10

| # | Amenaza | Veredicto | Motivo |
|---|---|---|---|
| ASI01 | Goal Hijack | **NO CUBRE** | Runtime/comportamiento de agentes; AION no orquesta agentes. |
| ASI02 | Tool Misuse | **PARCIAL** | El servidor MCP expone 2 herramientas con schemas mínimos y descripciones explícitas de lo que NO hacen; autorización/rate-limiting de transporte = fuera de alcance stdio local (§5). |
| ASI03 | Identity & Privilege Abuse | **PARCIAL** | Identidad de artefacto verificable cross-impl (Python=Rust=pip=MCP); el abuso de privilegios inter-agente es fuera de alcance. |
| ASI04 | Agentic Supply Chain | **PARCIAL** | Integridad de artefactos en cadenas agénticas vía hash/veredicto; **sin atestación firmada** (in-toto/SLSA = R2 gated en política de firma). |
| ASI05 | RCE | **CUBRE** | No ejecuta código del artefacto: `ast.parse` (no `exec`), AION `parse`+`load` (sin intérprete), sandbox WASM es componente separado del núcleo congelado. |
| ASI06 | Memory & Context Poisoning | **NO CUBRE** | Sin memoria persistente entre llamadas; el poisoning del contexto del llamante es fuera de alcance. |
| ASI07 | Insecure Inter-Agent Comm | **NO CUBRE** | Sólo stdio local; sin protocolo de red. Remoto = decisión v0.5 con selector explícito del promotor. (Alcance: verificación y MCP. El shim opcional habla HTTP en loopback, sin autenticación: §8.) |
| ASI08 | Cascading Failures | **PARCIAL** | Criterio I1: veredictos estructurados que nunca crashean por contenido; la sesión MCP no muere por contenido (handle/serve con guardas AH1); el comportamiento downstream del llamante es fuera de alcance. |
| ASI09 | Human-Agent Trust Exploitation | **PARCIAL** | Veredictos honestos + fracasos publicados = material de calibración de confianza; el riesgo de confundir verdad con identidad persiste — §4. |
| ASI10 | Rogue Agents | **NO CUBRE** | No gestiona comportamiento de agentes. |

**Lectura honesta**: AION cubre una franja estrecha y concreta —integridad e
identidad de artefactos— y NO es una solución de seguridad runtime/comportamental.
Quien necesite LLM01/06/07, ASI01/06/07/10 requiere herramientas de esa capa
(gateway, runtime policy, observabilidad) — AION es complementario, no
sustitutivo.

## 4. Verdad vs identidad (riesgo LLM09 / ASI09)

Un hash criptográfico prueba **integridad/autenticidad** (este artefacto =
estos bytes, verificado cross-impl), **NO corrección ni no-alucinación**. Un
veredicto `ok: true` significa "estructura válida + identidad verificable",
nunca "el código es correcto". Evidencia propia que lo sostiene: modelos
reales producen 32.8% de ops semánticamente válidas sin reparación (Z5, gate
pre-registrado FAIL publicado) — la capa dice la verdad en ambas direcciones:
rechaza lo inválido y **no bendice lo válido como correcto**. La validación
semántica es responsabilidad del llamante (tests, revisión, gates propios).

## 5. Frontera de seguridad MCP (alcance local stdio)

El servidor MCP de AION es **stdio local**: sin red, sin sesiones usadas para
autenticación (stateless por llamada), sin token passthrough, sin secretos.

La barra de producción para servidores MCP **remotos** (security best
practices oficiales, spec 2025-06-18) exige: OAuth 2.1, consentimiento por
cliente, validación de audiencia del token, protección SSRF (HTTPS + bloqueo
IP privadas), IDs de sesión no deterministas, scopes mínimos. **Eso está FUERA
de alcance y se divulga así**: transporte remoto = decisión v0.5 con selector
explícito del promotor, no construido por conveniencia.

Mitigaciones implementadas y medidas (AH1–AH3, changelog XXXVII):
- Guardas de entrada: `input-too-large` (8M chars) · frame de transporte 32M ·
  `non-utf8-text` (surrogados crudos y escapes `\udXXXX`) — criterio I1:
  rechazo estructurado, nunca excepción (defecto real cazado por sonda
  forense y corregido con hashes de válidos invariantes).
- Fuzzer determinista (N=50k, seed 42): gate 0 excepciones no controladas
  desde `verify`/`canonicalize`/`handle` — resultados commiteados.
- Escala medida: p50/p95/p99 + throughput in-process y MCP stdio real —
  resultados commiteados (`experiments/robustness/results/`).

## 6. Defensas ya verificadas (más allá de este threat model)

- Criterios I1–I3 (changelog XXIV): veredictos estructurados · canonicalización
  determinista · separación de dominio de hashes.
- Núcleo CONGELADO v0.4: conformidad 144+2skip · pruebas Lean 4 sin `sorry`
  (soundness, conmutatividad de deltas, round-trip B-fragmento) · segunda
  implementación Rust 2032/2032 + 31/31 (identidad cross-impl).
- Servidor MCP probado contra dos clientes reales de pilas independientes
  (SDK oficial MCP 2.3.0 + MCP Inspector 2.18.0).
- Divulgación bidireccional de fracasos (ADR-015/017): la evidencia va en
  ambas direcciones — es en sí misma una defensa contra la sobreventa.

## 7. Qué NO defiende AION (resumen honesto)

Amenazas runtime/comportamiento (LLM01/06/07/08, ASI01/06/07/10) · provenance
firmada (R2 gated) · detección de secretos · auth/remoto MCP · poisoning de
modelos. Si tu modelo de amenaza incluye esos ítems, AION INTEROP es una capa
complementaria de integridad de artefactos, **no** una solución completa.

## 8. Frontera de seguridad del shim (HTTP local)

`aionzero/shim.py` es un SERVIDOR HTTP compatible con el protocolo OpenAI que
sirve el resolvedor ZERO. Es la única superficie del paquete que escucha en un
puerto, y no existía en el §1–7 de la versión XXXVII de este documento: se
añade en la revisión XLIII, junto con los controles que faltaban.

**Qué expone**: `{"ops": […]}` modifica el store (add/replace/remove), `call`
ejecuta una definición AION del store, `query`/`list` leen esquemas. **Sin
autenticación**: cualquier proceso que alcance el puerto puede hacerlo todo.

**Modelo de amenaza y controles** (verificados con tests y extremo a extremo):

| Vector | Antes de XLIII | Ahora |
|---|---|---|
| Página web → shim del usuario (petición cross-origin) | aceptada: se enviaba `Origin` y el shim lo ignoraba | **403 `forbidden_origin`** si hay cabecera `Origin` (solo los navegadores la envían; las respuestas no llevan CORS, así que un navegador no podía leerlas de todos modos) |
| DNS rebinding (el `Host` sigue siendo el dominio del atacante) | aceptado: **200 y la op se aplicaba** (medido) | **403 `forbidden_host`** si, con bind de loopback, `Host` no es un literal IP ni `localhost` |
| `Content-Length` enorme o negativo | sin tope: un hilo esperaba el cuerpo declarado | **413** / **400** antes de leer; tope 32 MiB; timeout de 60 s por conexión |
| Bind que no es de loopback | sin aviso | aviso explícito por stderr; `Host` no se valida (los contenedores hablan por nombre de servicio) — exposición decidida por el operador |

**Lo que NO cubre** (honesto):
- **Sin autenticación ni cifrado.** En loopback, cualquier proceso del mismo
  usuario (o del mismo contenedor) controla el store. No usar `--host
  0.0.0.0` salvo en una red de confianza.
- **El bloqueo de `Origin`/`Host` protege contra el navegador**, no contra un
  proceso local malicioso ni contra un cliente HTTP que falsifique cabeceras.
- **`call` ejecuta código AION** bajo las comprobaciones de capacidades del
  núcleo congelado; este documento no audita el núcleo.
- **`--persist` escribe en disco** (best-effort, tras cada lote exitoso): es
  escritura de estado, la única del paquete.
- **Sin rate limit ni límite de hilos**: un cliente local puede saturar el
  shim (denegación de servicio local, sin impacto fuera de la máquina).
- Comprobado contra tests propios y `curl`; **no** contra un pen-test ni
  contra navegadores reales.

## Fuentes (sonda externa datada 2026-12-10 — URLs oficiales)

- https://genai.owasp.org/llm-top-10/ — OWASP Top 10 for LLM Applications 2025 (LLM01–LLM10)
- https://genai.owasp.org/top-10-for-agentic-applications-2026/ — OWASP Top 10 for Agentic Applications 2026 (ASI01–ASI10)
- https://modelcontextprotocol.io/specification/2025-06-18/basic/security_best_practices — MCP security best practices (spec 2025-06-18)
- https://slsa.dev/ · https://in-toto.io/ · https://github.com/in-toto/attestation — estándares de procedencia/atestación (contexto R2, no usado aún)

> **Nota de verificación**: los resúmenes de estas fuentes provienen de una
> sonda web mediada por modelo (agente, 2026-12-10). Antes de cualquier uso
> PÚBLICO de este documento, re-verificar las citas contra la fuente primaria.