"""E1 — tareas de generación con especificación semánticamente neutra.

Diseño anti-sesgo (§10): cada tarea define (1) una ESPECIFICACIÓN SEMÁNTICA
en lenguaje natural idéntica para todas las representaciones, (2) un punto de
entrada y (3) vectores de prueba OCULTOS que el harness ejecuta para graduar.
El prompt solo difiere en la instrucción de formato de salida (intrínseca a la
comparación). Nada en el prompt favorece a una representación.

Categorías cubiertas en la semilla v0: algoritmos (2), estructuras de datos (2),
lógica de negocio (1), validación (1). Categorías bloqueadas por el alcance del
lenguaje T v0.4 (documentadas, no silenciadas): APIs/BD/red (efecto net no
implementado), concurrencia real (solo agentes síncronos), sistemas de archivos
(efecto fs no implementado), multi-módulo grande (S3 cubre el caso pequeño).
"""

from dataclasses import dataclass, field


@dataclass
class Task:
    tid: str
    category: str
    spec: str                      # especificación semántica neutra (idéntica para todos)
    entry: str                     # nombre de la función de entrada
    hidden_tests: list             # [(args_list, expected_value)] — OCULTOS al modelo
    aion_ref: str                  # solución de referencia AION (solo para el harness)
    py_ref: str                    # solución de referencia Python (solo para el harness)
    notes: str = ""


TASKS = [
    Task(
        tid="E1-alg-gcd",
        category="algoritmos",
        spec=("Implementa la función gcd(a, b) que devuelva el máximo común divisor de "
              "dos enteros no negativos usando el algoritmo de Euclides. Si b es 0, "
              "devuelve a. Precondición: a, b >= 0."),
        entry="gcd",
        hidden_tests=[([48, 18], 6), ([17, 5], 1), ([0, 7], 7), ([270, 192], 6)],
        aion_ref='#aion 1\n@mod ex/e1gcd\n@use std/core@1 (rem, eq)\n@cap {}\n\nfn gcd : (i64, i64) -> i64 &{} = if eq($2, 0) { $1 } else { gcd($2, rem($1, $2)) }\n',
        py_ref="def gcd(a, b):\n    while b:\n        a, b = b, a % b\n    return a\n",
    ),
    Task(
        tid="E1-alg-fib",
        category="algoritmos",
        spec=("Implementa fib(n) que devuelva el n-ésimo número de Fibonacci con "
              "fib(0)=0, fib(1)=1. Precondición: n >= 0."),
        entry="fib",
        hidden_tests=[([10], 55), ([0], 0), ([1], 1), ([20], 6765)],
        aion_ref='#aion 1\n@mod ex/e1fib\n@use std/core@1 (add, sub)\n@cap {}\n\nfn fib : (i64) -> i64 &{} = if $1 < 2 { $1 } else { add(fib(sub($1, 1)), fib(sub($1, 2))) }\n',
        py_ref="def fib(n):\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n",
    ),
    Task(
        tid="E1-ds-revl",
        category="estructuras de datos",
        spec=("Implementa revl(xs) que devuelva la lista xs invertida sin mutar la "
              "original. Una lista vacía se invierte a lista vacía."),
        entry="revl",
        hidden_tests=[([[1, 2, 3]], [3, 2, 1]), ([[]], []), ([[7]], [7])],
        aion_ref='#aion 1\n@mod ex/e1revl\n@use std/core@1 (concat, fold)\n@cap {}\n\nfn revl : ([i64]) -> [i64] &{} = fold($1, [], (a, x) -> concat([x], a))\n',
        py_ref="def revl(xs):\n    acc = []\n    for x in xs:\n        acc = [x] + acc\n    return acc\n",
    ),
    Task(
        tid="E1-ds-dedupe",
        category="estructuras de datos",
        spec=("Implementa dedupe(xs) que elimina duplicados de una lista de enteros "
              "conservando solo la primera aparición de cada valor, en el orden "
              "original de primera aparición."),
        entry="dedupe",
        hidden_tests=[([[1, 2, 1, 3]], [1, 2, 3]), ([[], ], []), ([[5, 5, 5]], [5]), ([[1, 2, 3]], [1, 2, 3])],
        aion_ref=('#aion 1\n@mod ex/e1dedupe\n@use std/core@1 (concat, fold, nth, tail, eq, Ok, Err)\n@cap {}\n\n'
                  'fn member : ([i64], i64) -> bool &{} = '
                  'match nth($1, 0) { case Err(e) -> false, case Ok(y) -> if eq(y, $2) { true } else { member(tail($1), $2) } }\n\n'
                  'fn dedupe : ([i64]) -> [i64] &{} = fold($1, [], (a, x) -> if member(a, x) { a } else { concat(a, [x]) })\n'),
        py_ref="def dedupe(xs):\n    out = []\n    for x in xs:\n        if x not in out:\n            out.append(x)\n    return out\n",
    ),
    Task(
        tid="E1-logic-discount",
        category="lógica de negocio",
        spec=("Implementa price(units, unit_price) que calcula el coste de un pedido "
              "con descuentos por volumen: sin descuento hasta 9 unidades; 5% de "
              "descuento con 10-49; 10% con 50-99; 15% con 100 o más. El descuento "
              "aplica al total. price = round(units * unit_price * (1 - descuento)). "
              "El redondeo es al entero más próximo (half up). Precondición: units >= 0, "
              "unit_price >= 0 enteros."),
        entry="price",
        hidden_tests=[([5, 100], 500), ([10, 100], 950), ([50, 100], 4500), ([100, 100], 8500), ([0, 100], 0)],
        aion_ref='#aion 1\n@mod ex/e1price\n@use std/core@1 (mul, add, div, lte, gte, sub)\n@cap {}\n\nfn rate : (i64) -> i64 &{} = if gte($1, 100) { 15 } else { if gte($1, 50) { 10 } else { if gte($1, 10) { 5 } else { 0 } } }\n\nfn price : (i64, i64) -> i64 &{} = div(add(mul(mul($1, $2), sub(100, rate($1))), 50), 100)\n',
        py_ref="def price(units, unit_price):\n    r = 15 if units >= 100 else 10 if units >= 50 else 5 if units >= 10 else 0\n    return (units * unit_price * (100 - r) + 50) // 100\n",
        notes="redondeo half-up mediante (x*100+50)//100 con enteros",
    ),
    Task(
        tid="E1-val-clamp-user",
        category="validación",
        spec=("Implementa valid_user(name_len, age) que valide un registro de "
              "usuario: la longitud del nombre debe estar entre 1 y 32 (inclusive) y "
              "la edad entre 18 y 120 (inclusive). Devuelve true solo si ambas "
              "condiciones se cumplen."),
        entry="valid_user",
        hidden_tests=[([5, 30], True), ([0, 30], False), ([33, 30], False), ([5, 17], False), ([5, 121], False), ([32, 18], True)],
        aion_ref='#aion 1\n@mod ex/e1val\n@use std/core@1 (lte, gte, b_and)\n@cap {}\n\nfn valid_user : (i64, i64) -> bool &{} = b_and(b_and(gte($1, 1), lte($1, 32)), b_and(gte($2, 18), lte($2, 120)))\n',
        py_ref="def valid_user(name_len, age):\n    return 1 <= name_len <= 32 and 18 <= age <= 120\n",
    ),
]

# Representaciones comparadas en E1 v0 (documentación de alcance):
REPRESENTATIONS = {
    "python": "Genera la solución en Python 3. La función de entrada debe llamarse exactamente como se indica y ser ejecutable de forma autónoma (sin dependencias externas).",
    # CORRECCIÓN DE SPEC (autorizada por el promotor 2026-12-09, ver changelog):
    # la versión pre-registrada listaba keywords SIN sintaxis concreta (ni cabecera
    # '#aion 1', ni plantilla fn, ni builtins nombrados) → 0 % estructural en los
    # pilotos (1.5B local y 27B nodeclub: el modelo alucinaba Haskell/OCaml).
    # Ahora enseña la sintaxis exacta — cada patrón verificado localmente contra
    # el intérprete antes de incluirlo. El coste del spec cuenta en GATE B (honesto).
    "aion-t": (
        "Genera la solución en el lenguaje AION (versión T): un módulo completo cuyo "
        "esqueleto es exactamente este (primera línea obligatoria):\n"
        "#aion 1\n"
        "@mod ex/<nombre-corto>\n"
        "@use std/core@1 (<builtins usados, separados por coma>)\n"
        "@cap {}\n\n"
        "Cada definición: fn <nombre> : (<tipos de args>) -> <tipo de retorno> &{} = <cuerpo>\n"
        "- Args posicionales: $1, $2, ... Los tipos son i64, bool, str y [t] (lista).\n"
        "- Condicional con llaves: if <cond> { <a> } else { <b> }.\n"
        "- match sobre Result: match <expr> { case Ok(y) -> <a>, case Err(e) -> <b> } "
        "(los constructores Ok y Err se declaran en el @use).\n"
        "- Lambda: (x) -> <expr>; p. ej. fold($1, 0, (a, x) -> add(a, x)).\n"
        "- Builtins std/core@1 (nombre:firma): add,sub,mul,div,rem:(i64,i64)->i64; "
        "neg:(i64)->i64; lt,lte,gt,gte:(i64,i64)->bool; eq,neq:(a,a)->bool; "
        "not:(bool)->bool; b_and,b_or:(bool,bool)->bool; len:([a])->i64; "
        "concat:([a],[a])->[a]; map:([a],(a)->b)->[b]; filter:([a],(a)->bool)->[a]; "
        "fold:([a],b,(b,a)->b)->b; range:(i64,i64)->[i64]; nth:([a],i64)->Result(a,str); "
        "tail:([a])->[a]; itos:(i64)->str; cat:(str,str)->str.\n"
        "- La anotación de tipo es obligatoria y completa; una def puede recursarse a sí misma.\n"
        "- La función de entrada debe llamarse exactamente como se indica.\n"
        "EJEMPLO de módulo completo válido:\n"
        "#aion 1\n@mod ex/demo\n@use std/core@1 (add, lt)\n@cap {}\n\n"
        "fn add1 : (i64) -> i64 &{} = add($1, 1)\n"
        "fn big : (i64) -> bool &{} = lt(10, $1)\n"
        "Sin prosa: devuelve SOLO el texto del módulo."
    ),
    "zero": "Genera la solución como operaciones JSON del protocolo ZERO (zero-ops/v1). Responde SOLO con JSON válido: {\"ops\": [...]}. Para código nuevo usa UNA op add por definición: {\"op\":\"add\",\"src\":\"<def AION completa con anotación\"}. Las defs llevan anotación de tipo completa; los builtins se declaran con @use std/core@1 (nombres) dentro del src de la op add. Sin prosa, sin bloques de código.",
    # "rust": diferido — compilar salida de modelo requiere toolchain por muestra; se documenta y se añade en iteración posterior.
    # "aion-b": requiere esquema de salida estructurada del proveedor; iteración posterior (documentado).
}

# builtins adicionales disponibles para la graduación de AION (no en el prompt):
GRADER_EXTRA_BUILTINS = {"contains": "([a], a) -> bool"}
