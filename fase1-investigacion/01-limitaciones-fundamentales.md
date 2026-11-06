# FASE 1 · Entregable 1 — Limitaciones fundamentales de los lenguajes actuales para IA

> Pregunta central: **¿qué cambia cuando el programador es una IA y el lector también?**
> Este documento no enumera inconvenientes cosméticos: identifica las limitaciones *estructurales* que ningún lenguaje mainstream resuelve hoy, porque fueron diseñados bajo el supuesto de programador humano + compilador mecánico.

## 0. El supuesto erróneo de base

Todos los lenguajes en producción (C, Python, Rust, TypeScript, Go…) optimizan para: humano escribe, compilador traduce, humano mantiene. Cuando el autor y lector es un modelo de lenguaje, aparecen siete limitaciones estructurales:

---

## P1 — Redundancia orientada a humanos que ya no compra fiabilidad

Los lenguajes gastan un enorme presupuesto de tokens en redundancia dirigida a humanos: nombres largos, comentarios, formato, keywords verbales, azúcar sintáctica. Para un compilador esa redundancia es desechable; para un LLM era *parcialmente* útil (patrones aprendidos), pero su función real de corrección de errores puede sustituirse por **decodificación restringida** (XGrammar/Outlines/llguidance ya garantizan validez sintáctica en runtime de inferencia [E]).

**Lo que ningún lenguaje resuelve:** no existe ninguno cuyo nivel de redundancia sea un *parámetro de diseño explícito* con un modelo de fiabilidad que diga cuánta redundancia debe conservarse para maximizar éxito de tarea por token, ni cuál es redundante.

## P2 — La especificación vive en lenguaje natural → pérdida en cada relevo

Los sistemas multiagente actuales pasan intenciones como texto libre. Cada relevo (planificador → programador → revisor → mantenedor) re-interpreta prosa: ambigüedad acumulativa, re-clarificación, trabajo duplicado. No hay un objeto **tipado, verificable y compacto** que represente "lo que se quiere" con la misma canonicidad con la que un compilador representa "lo que se escribió".

**Consecuencia:** el coste dominante de desarrollo asistido por IA no es escribir código, es **renegociar intención** en cada sesión/agente.

## P3 — No hay direccionamiento de contenido: todo se retransmite

Un módulo Python/Rust se cita por nombre de fichero, pero su contenido viaja entero cada vez que un agente nuevo necesita entenderlo. No existe en la práctica de los agentes un mecanismo universal de "transmite una vez, referencia por hash para siempre" (Unison lo demuestra viable dentro de su ecosistema [E]; los agentes multi-fabricante no lo tienen).

**Consecuencia:** el coste de compartir crece linealmente con el número de agentes; el de modificar crece con el tamaño del contexto, no con el del cambio.

## P4 — Errores como texto no estructurado

Stack traces y diagnósticos de compiladores son prosa + posiciones de línea. Una IA que recibe un error debe re-transmitir contexto masivo para localizar el problema. Nadie produce errores como **valores estructurados con ruta semántica, causa, restricción incumplida y opciones de reparación**.

## P5 — El lenguaje no sabe que su programador es un agente

Delegar una subtarea, comparar dos soluciones, verificar el trabajo de otro agente, presupuestar tokens/tiempo, replanificar tras fallo: hoy se improvisa en cada framework (LangGraph, crewAI…) con YAML+Python+prosa. No hay primitivas **dentro de un lenguaje** con semántica operacional formal para: tarea, contrato, presupuesto, capacidad, supervisión, verificación entre pares.

## P6 — Dependencia de tokenizador y de priors de pre-entrenamiento

Un identificador barato para un tokenizador puede triplicar su coste en otro. Y lo más serio: **Python disfruta de un subsidio masivo de pre-entrenamiento** — cualquier lenguaje nuevo compite contra modelos que han visto billones de tokens de Python y casi cero del nuevo lenguaje. Ningún diseño actual mide ni gestiona este efecto; ninguno ofrece serialización canónica estable entre fabricantes ni negociación de representación.

## P7 — Confianza no verificable y permisos implícitos

El código generado por IA llega con cero pruebas sobre sí mismo: el revisor (humano o IA) re-lee todo. Los permisos son implícitos (todo el proceso puede todo). No hay estándar para que un programa *demuestre* propiedades sobre sí (tipos refinados, tests como contrato, pruebas portadas) ni para que un runtime limite capacidades por componente de forma granular y auditable.

---

## La tensión científica central (paradoja de la redundancia)

- Un parser clásico hace la redundancia innecesaria: la validez la impone la gramática.
- Un LLM decodificando texto libre usa la redundancia y la familiaridad como corrección de errores; **demasiada densidad = más errores de generación = más reintentos = coste mayor**, no menor.

Formulación (a validar en 06): el objetivo real no es `min tokens(programa)` sino

```
min E[coste_total_tarea] = Σ_op E[tokens_op] × E[intentos_op]  sujeto a  éxito_semántico
```

La fiabilidad entra multiplicando. Un lenguaje 2× más denso con 4× más tasa de error de primera pasada pierde. **Esta tensión no tiene hoy ni métrica estándar ni datos publicados**: es el primer experimento del plan (09). El dial de diseño: redundancia mínima que, combinada con decodificación restringida, maximiza éxito por token en la flota de modelos objetivo.

## Consecuencia de diseño (adelanto de 04)

1. La semántica debe ser canónica y direccionable (P2, P3).
2. La serialización debe ser dual (texto compacto generable con restricción / binario canónica) y única en semántica (P1, P6).
3. Los errores y contratos deben ser valores del lenguaje (P4, P7).
4. La delegación entre agentes debe ser primitiva nativa con efectos-capacidad (P5, P7).
5. Todo se mide en coste de ciclo de vida con fiabilidad incluida, no en caracteres (P1, P6).
