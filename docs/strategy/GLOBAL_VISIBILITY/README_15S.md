# README en 15 segundos — mapeo pregunta → línea (AN1)

Este fichero es la mitad semántica del criterio AN1. La otra mitad es mecánica:
`tools/check_discoverability.py` comprueba, en las 30 primeras líneas de cada
README, la presencia literal de las anclas y que todo enlace relativo resuelva.
Ambos README deben poder leerse en 15 segundos y responder las cinco preguntas.

Fechas y estado: cabeceras reordenadas el 2026-12-11 (XLV). Las líneas citadas
son las del commit en que se escribió este mapeo; si el README cambia, el
comprobador avisa de que una ancla salió de las 30 líneas, y este mapeo debe
regenerarse.

## Cómo se mide

```bash
python3 tools/check_discoverability.py
```

El script imprime la línea exacta donde encuentra cada ancla. Salida esperada
el 2026-12-11: `verify_loop.py` en la línea 30, `check_claims` en la 23, el
badge de CI en la 5, `SHA-256` en la 21 y `hash` en la 8 — en **ambos** README.

## Las cinco preguntas

| # | Pregunta | Dónde se responde (EN) | Dónde se responde (ES) | Ancla mecánica |
|---|---|---|---|---|
| 1 | **¿Qué es AION?** | Línea 1 (titular) + párrafo 7–10: identidad determinista y veredicto sobre el que poner una puerta | Línea 1 + 7–10 | titular H1 |
| 2 | **¿Qué problema resuelve?** | Bloque «The problem.» líneas 12–19: tres preguntas que un nombre de fichero y una marca de tiempo no responden | Bloque «El problema.» 12–19 | — |
| 3 | **¿Cómo funciona?** | Bloque «How it works.» líneas 20–21: clasifica, canoniza, SHA-256 sobre la forma canónica + veredicto estructurado | «Cómo funciona.» 20–21 | `SHA-256` (l. 21) |
| 4 | **¿Por qué fiarse?** | Bloque «Why trust it.» líneas 23–24 + badge de CI línea 5: `check_claims.py` ejercita cada afirmación pública en CI; un SKIP nunca cuenta como aprobada | «Por qué fiarse.» 23–24 + badge l. 5 | `check_claims` (l. 23), badge CI (l. 5) |
| 5 | **¿Cómo probarlo?** | Bloque de código líneas 27–32: `git clone` + `verify_loop.py` (6/6, exit 0) + `identity_demo.py` (4/4, exit 0) | 27–32 | `verify_loop.py` (l. 30) |

## Qué NO responde el README en 15 segundos (y por qué está bien)

- **No** responde «¿es mejor que X?»: no hay comparación de precisión contra
  ninguna herramienta porque no se ha hecho ninguna (ver «Measured» y la
  retractación de la cifra 83.3 % retirada en XLIII).
- **No** responde «¿qué modelo escribió esto?»: AION declara explícitamente que
  eso es imposible a partir del texto.
- **No** responde «¿está en PyPI?»: no lo está (decisión del promotor). El
  README da la URL verificada de la release y dice que la de v0.4.0 es anterior
  a los arreglos de seguridad.

Esas ausencias son intencionadas: un README que prometiera algo de eso sería
una afirmación sin medición, y la regla del proyecto lo prohíbe.

## Regla de mantenimiento

Si se añade contenido arriba del README, las anclas pueden salir de las 30
líneas. El comprobador lo detecta y falla; la corrección es recortar el bloque
superior, **no** subir el límite de 30 líneas (eso sería tunear el criterio
después de verlo, y los criterios de XLV se pre-registraron antes de tocar el
README).