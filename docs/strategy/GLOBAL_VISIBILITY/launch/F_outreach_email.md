# F — Correo de outreach técnico

> **PRE-PUBLICATION CHECKLIST — not sent, and not sendable.**
> No se ha enviado ningún mensaje a terceros. No se inventan destinatarios: los
> nombres y direcciones deben proporcionarlos el promotor o obtenerse de la
> página del proyecto en el momento de escribir.
>
> Reglas que sí aplican: no enviar mensajes masivos, no ocultar la relación con
> el proyecto, no pedir nada a cambio de nada, aceptar un «no» sin insistir.

---

## Plantilla base (rellenar los corchetes)

**Asunto**: `[Proyecto] — verificación de identidad de artefactos para [su caso]`

```
Hola [nombre],

Trabajo en AION (https://github.com/vjzamo/aion), una biblioteca de cero
dependencias que da a cualquier artefacto generado por IA una identidad
determinista (SHA-256 sobre su forma canónica) y un veredicto estructural sobre
el que poner una puerta. Nunca repara lo que rechaza, y un artefacto rechazado
no recibe hash.

Escibí esto porque [razón concreta y verificable sobre SU proyecto, no
genérica]. Concretamente:

  - [Qué haría AION en su proyecto]
  - [Qué gana su proyecto con ello]
  - [Qué coste tiene para ellos: una función, una dependencia opcional, un
    ejemplo de documentación…]

No pido que integréis nada. Me interesa sobre todo saber si el enfoque tiene
sentido o si estoy equivocado en [decisión concreta].

Si os resulta útil, puedo dejar un ejemplo reproducible en un repositorio
propio y enviaros el enlace. Si no, lo agradezco igual.

Gracias por vuestro tiempo,
[nombre]
```

---

## Variante 1 — mantenedores de `snyk-agent-scan` (antes `mcp-scan`)

**Por qué este y no otro**: ya hay evidencia local. El 2026-12-11,
`snyk-agent-scan v0.7.4` arrancó el servidor MCP de AION y descubrió sus dos
herramientas (`verify_artifact`, `canonicalize_artifact`) mediante `inspect`.

```
Hola,

AION (https://github.com/vjzamo/aion) expone un servidor MCP por stdio con dos
herramientas: verify_artifact y canonicalize_artifact. Cero dependencias.

El 2026-12-11 ejecuté `snyk-agent-scan inspect` contra ese servidor y descubrió
correctamente las dos herramientas y la descripción del servidor.

Me gustaría dos cosas, en este orden:

  1. Si ejecutáis `scan` (no `inspect`) contra un servidor MCP de terceros,
     ¿aceptaríais los resultados de AION como caso de estudio? No ejecuté
     `scan` porque contacta un servidor de verificación externo y no quiero
     enviar datos sin permiso.

  2. ¿Os interesa que AION aparezca como ejemplo de servidor MCP mínimo y
     auditable en vuestra documentación?

Lo que NO ofrezco: nada a cambio de nada, ni visibilidad, ni estrellas.

Gracias,
[nombre]
```

## Variante 2 — mantenedores de `outlines`

```
Hola,

AION verifica la identidad y la estructura de artefactos ya generados (cero
dependencias, SHA-256 sobre forma canónica). Outlines garantiza que la salida
SEA válida durante la generación. Son complementarios, no sustitutos.

Idea concreta: un ejemplo donde se genera con outlines y se verifica la
identidad del resultado con AION, de modo que quien combine ambas cosas vea que
la identidad describe lo que se recibió, no lo que se pretendía generar.

¿Lo veis útil como ejemplo de documentación, o os parece ruido?

Gracias,
[nombre]
```

## Variante 3 — mantenedores de `pre-commit`

```
Hola,

Queremos ofrecer AION como hook de pre-commit (un hook `aion-verify` que
verifica artefactos de IA en el repositorio).

Bloqueo técnico que os expongo por transparencia: hoy el paquete no está en
PyPI, así que el hook tendría que instalarse desde el repositorio. Eso implica
añadir un console script y publicar una versión nueva.

¿Preferís que lo preparemos así, o hay un patrón habitual en proyectos sin
PyPI para hooks de este tipo?

Gracias,
[nombre]
```

---

## Lo que NO se debe hacer

- Enviar el mismo correo a muchas personas a la vez.
- Pedir estrellas, retuits o menciones.
- Afirmar integraciones que no existen.
- Insistir tras un «no».
- Usar la dirección de un mantenedor para algo distinto de este asunto.