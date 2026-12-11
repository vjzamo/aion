# Kit de lanzamiento — estado: NADA PUBLICADO

Siete materiales en inglés, cada uno adaptado a su canal. **Ninguno se ha
publicado ni enviado.** La publicación y el envío a terceros requieren
autorización explícita del promotor.

| Material | Canal | Fichero | Bloqueante |
|---|---|---|---|
| A | Hacker News (Show HN) | `A_show_hn.md` | autorización del promotor |
| B | Reddit (r/LocalLLaMA, r/MachineLearning, r/Python, r/rust) | `B_reddit.md` | **reglas del subreddit NO verificables desde aquí** |
| C | Dev.to (artículo técnico) | `C_devto.md` | autorización del promotor |
| D | X (post + thread) | `D_x_announcement.md` | autorización del promotor |
| E | GitHub Discussions | `E_github_discussions.md` | **Discussions desactivado en el repo** |
| F | Correo a mantenedores | `F_outreach_email.md` | destinatarios los pone el promotor |
| G | Comunidades MCP | `G_mcp_presentation.md` | autorización del promotor |

## Reglas verificadas (fuentes primarias, 2026-12-11)

**Hacker News** — <https://news.ycombinator.com/showhn.html> y
<https://news.ycombinator.com/newsguidelines.html>:

- El prefijo «Show HN» es para algo que la gente puede probar y que no es
  trivial. Una versión de parche («Foo 1.3.1 is out») se considera
  **demasiado incremental**; una revisión mayor puede aceptarse.
  → Consecuencia: el post va sobre el proyecto, no sobre la versión 0.1.1.
- Prohibido: pedir upvotes o comentarios, lenguaje de marketing, mayúsculas
  ostentosas, texto generado automáticamente, borrar y repostar.
- Permitido: «It's ok to post your own stuff part of the time», pero «please
  don't use HN primarily for promotion».
- El someter debe ser el creador y estar para discussarlo.

**No verificado**: las reglas de Reddit, Dev.to, X y de las comunidades MCP.
Se intentó consultar `old.reddit.com/r/LocalLLaMA/about/rules` y devolvió una
página genérica sin reglas. **No se afirma ningún requisito sobre esos
canales.**

## Principio común a los siete materiales

Ninguno inventa métricas, testimonios, logos ni integraciones. Todos incluyen
los límites medidos: sin PyPI, solo Linux, sin adopción externa, y las
afirmaciones retiradas (la cifra «83.3 %» y la tesis de eficiencia refutada).

Esa honestidad no es un adorno: es lo que hace creíble el resto. Un post que
divulgara solo las cifras pasaría el filtro de HN y perdería la confianza.

## Orden sugerido de publicación (cuando se autorice)

1. **E** (Discussions) — requiere activar la función antes; es la base de todo lo demás.
2. **C** (Dev.to) — artículo de fondo; los demás materiales pueden enlazar a él.
3. **A** (Show HN) — el de mayor alcance y mayor riesgo; mejor con el artículo ya publicado.
4. **B**, **D**, **G** — según reglas verificadas de cada canal.
5. **F** — outreach individual, al final y con destinatarios reales.

Cada paso espera a ver la reacción del anterior: publicar los siete a la vez
gasta la oportunidad una sola vez.