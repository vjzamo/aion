# Fase II — Posicionamiento técnico y comparativa

**Fecha de los datos externos: 2026-12-11.** Todos los números de terceros
(proyectos, estrellas, licencias, fechas de última actividad) se obtuvieron con
`gh api repos/<owner>/<repo>` el 2026-12-11 y son reproducibles con ese comando.
Los números de AION son los del repositorio en ese estado.

## 1. La categoría en la que compite AION

AION no pertenece a ninguna categoría consolidada. Lo más cercano es una
intersección de tres, y esa intersección es su posicionamiento:

1. **Verificación de salida de modelos** (guardrails, outlines, xgrammar):
   garantizan que la salida *sea* válida durante la generación.
2. **Análisis estructural de código** (semgrep, ast-grep, tree-sitter, ruff,
   mypy): encuentran propiedades o defectos en código fuente.
3. **Procedencia y cadena de suministro** (in-toto, cosign, SLSA, C2PA): firman
   y trazan artefactos de build.

AION hace algo que ninguno de los tres hace solo: **da a cualquier artefacto
que una IA entregue una identidad determinista (SHA-256 sobre una forma
canónica) y un veredicto estructural sobre el que poner una puerta**, sin
generar, sin reformular, sin modelo y sin dependencias.

La frase de una línea que resume el posicionamiento:

> **AION es una puerta de confianza para artefactos de IA: identidad
> determinista y veredicto estructural, sin generar nada ni confiar en nada.**

## 2. Comparativa con 12 proyectos reales (medidos 2026-12-11)

| Proyecto | ★ | Licencia | Última actividad | Relación con AION | Ventaja de AION | Límite de AION frente a él |
|---|---:|---|---|---|---|---|
| `dottxt-ai/outlines` | 16.045 | Apache-2.0 | 2026-12-01 | Decodificación restringida: la salida *no puede* ser inválida | AION verifica lo que ya existe, sin acoplarse a la generación | No genera ni restringe; no evita el error, lo detecta |
| `mlc-ai/xgrammar` | 2.051 | Apache-2.0 | 2026-12-06 | Gramáticas para decoding restringido, alto rendimiento | Cero dependencias, identidad + veredicto, MCP | No tiene rendimiento de decoding; no es un motor de generación |
| `guardrails-ai/guardrails` | 7.677 | Apache-2.0 | 2026-12-08 | Validación y *reparación* de salida de LLM | AION **nunca repara**: rechaza con estructura y no da hash a lo rechazado | No valida contra esquemas de usuario ni repara |
| `semgrep/semgrep` | 18.295 | LGPL-2.1 | 2026-12-11 | Análisis estructural con reglas | AION da identidad y clasificación honesta; semgrep busca patrones | No da identidad de contenido ni veredicto de intake |
| `ast-grep/ast-grep` | 17.107 | MIT | 2026-12-10 | Búsqueda estructural en código (Rust) | Igual: identidad vs. búsqueda | No es buscador de patrones |
| `astral-sh/ruff` | 51.927 | MIT | 2026-12-11 | Linter/formateador Python | AION no compite: se usa **junto** a ruff | No lintea ni formatea |
| `python/mypy` | 20.762 | NOASSERTION | 2026-12-10 | Type checking | AION no type-checkea | Sin tipos |
| `in-toto/in-toto` | 1.064 | NOASSERTION | 2026-08-27 | Procedencia de artefactos de build | AION emite Statements in-toto **sin firmar** de artefactos de IA | No firma ni verifica cadenas de custodia |
| `sigstore/cosign` | 6.517 | Apache-2.0 | 2026-12-10 | Firmas y verificación de imágenes | AION atestigua identidad de contenido, no firma imágenes | Sin firma, sin registro, sin cosign |
| `slsa-framework/slsa-github-generator` | 609 | Apache-2.0 | 2026-12-02 | Provenance de builds en GitHub | AION cubre artefactos de IA, no builds CI | No genera provenance de pipelines |
| `modelcontextprotocol/python-sdk` | 25.123 | MIT | 2026-12-01 | SDK del protocolo MCP | AION **ya se probó contra este SDK** (test real de cliente MCP) | No es un SDK; es un servidor con 2 herramientas |
| `invariantlabs-ai/mcp-scan` | 3.332 | Apache-2.0 | 2026-12-10 | Seguridad de servidores MCP | Candidato F8: mcp-scan puede auditar el servidor de AION | No audita seguridad de servidores |

**Lecturas honestas de la tabla:**

- Ninguno de los 12 hace lo que hace AION. No hay solapamiento completo con
  ningún proyecto: eso es a la vez la oportunidad (categoría nueva) y el
  riesgo (nadie busca esa categoría).
- **No se fuerza ninguna comparación irrelevante.** Frameworks masivos
  (vLLM 98.638★, Ollama 189.905★, LangChain 150.636★, OpenHands 95.328★,
  Cline 72.175★, Continue 36.654★, llama.cpp 138.708★) **no** se listan como
  comparables: son plataformas donde AION podría integrarse (candidatos F8),
  no alternativas que resuelvan el mismo problema.
- `microsoft/guidance` (21.836★, MIT) se midió pero su última actividad es
  2026-05-21 y está effectively dormant; se menciona, no se compara.
- Las licencias `NOASSERTION` (mypy, in-toto) significan que GitHub no pudo
  clasificarla; **no** significa que no tengan licencia.

## 3. Búsquedas por las que llega cada persona (6 personas)

| Persona | Qué busca | Dónde | ¿AION aparece? |
|---|---|---|---|
| Ingeniero que integra un agente | «verify LLM output before applying», «mcp server verify artifact» | GitHub search, HN | Hoy no: 0 visitas |
| Ingeniero de plataforma | «ai code provenance», «sha256 ai generated code» | GitHub, blog | Hoy no |
| Seguridad / AppSec | «mcp server security», «dns rebinding localhost llm» | GitHub, HN, OWASP | Parcial: el threat model existe |
| DevRel / arquitecto | «zero dependency python verification library» | PyPI, HN | Hoy no: no está en PyPI |
| Investigador | «formal verification ai output», «lean 4 proofs parser» | arXiv, GitHub | Parcial: los proofs existen |
| Usuario final de un asistente de código | «is this code safe to run» | — | No es su herramienta |

Conclusión: **el problema de descubrimiento no es la calidad del repositorio,
es que nadie lo busca porque no está donde se busca.** De ahí que la fase V
(materiales de lanzamiento) y la fase VI (PyPI) sean de mayor impacto que
cualquier mejora adicional del README.

## 4. Palabras clave recomendadas (topics de GitHub)

Actuales: `verification`, `python`, `rust`, `mcp`, `ai`, `llm`, `security`,
`provenance`, `sha256`, `formal-methods`, `lean4`, `zero-dependencies`,
`model-context-protocol`, `code-verification`, `deterministic`.

Propuestos (medidos contra lo que la gente escribe, no contra lo que suena bien):

- `ai-code-verification` — la búsqueda literal de un ingeniero que integra.
- `llm-output-validation` — la categoría donde la gente ya busca.
- `artifact-identity` — el término propio de AION; hay que sembrarlo.
- `trust-oracle` — término usado en la guía de integración.
- `mcp-server` — ya existe como topic; es donde está el ecosistema MCP.

## 5. Oportunidades de colaboración reales (no inventadas)

1. **mcp-scan** (Invariant Labs): auditar el servidor MCP de AION y publicar el
   resultado. Beneficio mutuo: AION gana una auditoría externa; mcp-scan gana
   un servidor real que auditar.
2. **outlines / xgrammar**: un ejemplo de «decodificación restringida +
   verificación de identidad» — generates con outlines, verifica con AION.
3. **El ecosistema MCP en general**: el servidor de AION ya funciona contra el
   SDK oficial; falta que clientes reales lo Configuration.
4. **Publicar en PyPI** (decisión del promotor): es la puerta por la que la
   gente instala cosas sin clonar.

## 6. Lo que NO se puede afirmar (y no se afirmará)

- Que AION sea «mejor que» ninguna de las 12: no hay benchmark común.
- Que tenga adopción: 0 stars, 0 forks, 0 visitantes únicos el 2026-12-11.
- Que esté en PyPI: no lo está.
- Que tenga integraciones externas: F8 abierta.