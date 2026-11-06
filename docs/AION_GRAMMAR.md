# AION_GRAMMAR

> **AION-T v0.4 — EBNF implementada** (prototipo `prototype/aioncore/`). Cambios v0.2: ADR-011 (canónico omite `&{}`/`@cap{}` vacíos). v0.3: ADR-012 (anotación de `fn` opcional). v0.4: ADR-013 (defs sin anotación se GENERALIZAN; renombrado canónico de TVars en hashes). Fuente de verdad del prototipo; semántica normativa: `AION_FORMAL_SEMANTICS.md`.

## 1. Objetivos de diseño (de FASE 1)

Bracket-tipado y casi-LL(1) (retroceso ≤1 para lambdas) → apto para decodificación restringida (XGrammar/llguidance) · keywords de 1–3 caracteres · sin comentarios ni formato · un texto válido → exactamente una S.

## 2. Léxico

```
HEADER   : "#aion"
HASHREF  : "#" [0-9a-f]{8,64}          -- dirección de contenido (minted por tooling, ADR-004)
POSREF   : "$" [0-9]+                  -- parámetro posicional $1..$k
DEDUP    : "%" [0-9]+                  -- ligadura local deduplicada %1..
AT       : "@" [a-z0-9_]+              -- @mod @use @cap @meta y versiones @1
INT      : [0-9]+
FLOAT    : [0-9]+ "." [0-9]+           -- v0.1: sin notación exponencial
STR      : '"' ( escape | ~'"' )* '"'  -- escapes: \" \\ \n \t
NAME     : [A-Za-z_][A-Za-z0-9_/]*     -- '/' solo en nombres de módulo
KW       : fn typ let in if then else match case true false
OPS      : -> && || == != <= >= < > + - * / & | = , : ( ) [ ] { }
```

## 3. Gramática (EBNF, como implementada)

```
Document   = "#aion" INT { Decl } ;
Decl       = ModuleDecl | ImportDecl | CapDecl | MetaDecl | TypeDecl | FnDecl ;
ModuleDecl = "@mod" MODNAME [ "@" INT ] ;                    (* MODNAME contiene '/' *)
ImportDecl = "@use" MODNAME [ "@" INT ] [ HASHREF ]
             "(" NAME { "," NAME } ")" ;                     (* pin = hash completo del módulo *)
CapDecl    = "@cap" "{" [ NAME { "," NAME } ] "}" ;
MetaDecl   = "@meta" MetaLit ;
MetaLit    = [ "-" ] ( INT | FLOAT ) | STR | "true" | "false" | "null"
           | "[" [ MetaLit { "," MetaLit } ] "]"
           | "{" [ STR ":" MetaLit { "," STR ":" MetaLit } ] "}" ;
TypeDecl   = "typ" NAME [ "<" NAME { "," NAME } ">" ] "=" Variant { "|" Variant } ;
Variant    = NAME [ "(" Type { "," Type } ")" ] ;
FnDecl     = "fn" NAME [ ":" FnType ] "=" Expr ;              (* v0.3: anotación opcional (ADR-012) *)
FnType     = FnSig ;                                          (* ver Type, rama de función *)

Type       = "(" ")"                                          (* unit *)
           | "(" Type { "," Type } ")" "->" Type [ EffSet ]   (* función: params = ítems *)
           | "(" Type { "," Type } ")"                        (* tupla aridad ≥2 / agrupación *)
           | "[" Type "]"
           | NAME [ "<" Type { "," Type } ">" ] ;             (* i64 f64 bool str unit | ADT *)
EffSet     = "&" "{" [ NAME { "," NAME } ] "}" ;

Expr       = Let | If | Match | ExprBin ;
Let        = "let" ( NAME | DEDUP ) "=" Expr "in" Expr ;
If         = "if" Expr "{" Expr "}" "else" "{" Expr "}" ;
Match      = "match" Expr "{" Case { "," Case } "}" ;
Case       = "case" Pat "->" Expr ;
ExprBin    = por precedencia ascendente: || ; && ; == != ; < > <= >= ; + - ; * / ;
ExprUn     = "-" ExprUn | Postfix ;                           (* -<literal> se pliega a literal negativo *)
Postfix    = Atom { "(" [ Expr { "," Expr } ] ")" } ;         (* llamada SIEMPRE con paréntesis *)
Atom       = INT | FLOAT | STR | "true" | "false"
           | "(" ")"                                          (* unit *)
           | "(" Expr { "," Expr } ")"                        (* tupla aridad ≥2 *)
           | "(" Expr ")"                                     (* agrupación *)
           | "[" [ Expr { "," Expr } ] "]"
           | NAME | HASHREF | POSREF | DEDUP ;

Pat        = "-" ( INT | FLOAT ) | INT | FLOAT | STR | "true" | "false"
           | "_" | NAME "(" [ Pat { "," Pat } ] ")"           (* constructor SIEMPRE con () *)
           | NAME                                             (* ligadura de variable *)
           | "(" Pat { "," Pat } ")" ;                        (* tupla aridad ≥2 *)
```

## 4. Reglas canónicas (normativas en v0.2)

1. **Normalización S**: tras parsear, imports/types/defs/variantes se ordenan por nombre → igualdad estructural de S ⟺ igualdad semántica.
2. **Hashes**: `def_hash = SHA-256(CBOR([type_b, term_b]))` (excluye nombre y meta); `module_hash = SHA-256(CBOR(module_b))` con B ordenado canónicamente (el orden del fuente no afecta hashes).
3. **ADR-011 (v0.2)**: el canónico **omite** el conjunto de efectos vacío (`&{}`) y la línea `@cap` vacía; la ausencia significa "puro" / "sin capacidades" (defaults seguros, coherentes con ADR-007). El parseo acepta ambas formas.
4. **Pines de importación**: hash COMPLETO (64 hex); los refs cortos quedan reservados a tablas locales de documento.
5. **Patrones constructor** siempre con paréntesis — `Err()` no `Err` (desambiguación con ligaduras).
6. **Literales negativos** solo por plegado de `-literal` (no existe token negativo).
7. **Sin tuplas de 1 elemento** (el paréntesis agrupa); sin `TVar` suelto en anotaciones (solo parámetros de `typ`).
8. **Tipos función anidados** se imprimen agrupados: `((i64) -> i64) -> i64 &{}`.
9. **Fns no son valores** en v0.1 (uso como valor → error estructurado `fn_requires_call`); referencia por hash `#hash(...)` produce ref aplicable.
10. **ADR-012 (v0.3) + ADR-013 (v0.4)**: anotación de `fn` opcional; sin ella el esquema se infiere (topológico) — recursión sin anotación → `recursive_needs_annotation`; las variables libres se GENERALIZAN (polimorfismo HM de defs; las anotadas siguen monomórficas); aridad = máximo `$n` usado. El canónico imprime SIEMPRE las anotaciones de las defs resueltas; el **perfil de generación sin esquema** las elimina salvo en recursivas; verificación por hash del S resuelto (TVars renombradas canónicamente por primera aparición).
11. Los efectos del cuerpo deben coincidir EXACTAMENTE con los declarados (`effect_missing`/`effect_unused`) y ⊆ `@cap` del módulo (`missing_capability`).
10. Los efectos del cuerpo deben coincidir EXACTAMENTE con los declarados (`effect_missing`/`effect_unused`) y ⊆ `@cap` del módulo (`missing_capability`).

## 5. Ejemplo canónico

```
#aion 1
@mod ex/arith
@use std/core@1 (add, mul, fold, range)
@cap {}

fn square : (i64) -> i64 &{} = mul($1, $1)

fn sumsq : (i64) -> i64 &{} =
  fold(range(1, add($1, 1)), 0, (acc, i) -> add(acc, square(i)))
```

## 6. Perfiles, alias y herramientas

- **Alias del perfil `kw`** (ADR-006): `and` ≡ `&&`, `or` ≡ `||` (solo en expresiones; el canónico imprime sigilos).
- **Perfiles de presentación**: `ast.transcode(text, profile)` — `c` (canónico), `kw` (operadores verbales), `r` (espaciado). Todos parsean a la misma S (testeado).
- **Gramática para decodificación restringida**: `tools/emit_grammar.py` → Lark EBNF (`aion_t_v01.lark`) como referencia para E1 (llguidance/Outlines/XGrammar).

## 7. Test-vectors y conformance

Suite: `prototype/tests/` — **95 tests, verde 2026-11-06** (round-trips, perfiles, ejemplos+S1+S3 multi-módulo, capacidades, pins, deltas v0.2 con edits+firmas, conmutabilidad). Fuzzing E6: `tests/fuzz_e6.py` → `experiments/E6/results.json` (500k PASS).
