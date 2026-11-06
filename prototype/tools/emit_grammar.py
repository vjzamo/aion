"""Emite la gramática AION-T v0.1 en formato Lark (EBNF ejecutable) para
decodificación restringida (llguidance/Outlines/XGrammar aceptan CFG; la
conversión al formato concreto de cada motor se hace en E1).

Uso: python3 tools/emit_grammar.py [salida.lark]
"""
import sys
from pathlib import Path

GRAMMAR = r'''// AION-T v0.1 — Lark EBNF generada desde docs/AION_GRAMMAR.md (implementación: aioncore/)
// Nota: los perfiles de presentación (kw/r) son transcodificaciones token-level
// posteriores al parseo; esta gramática describe el perfil canónico.

start: header decl*

header: "#aion" INT
decl: module_decl | import_decl | cap_decl | meta_decl | type_decl | fn_decl

module_decl: "@mod" MODNAME ["@" INT]
import_decl: "@use" MODNAME ["@" INT] [HASHREF] "(" NAME ("," NAME)* ")"
cap_decl: "@cap" "{" [NAME ("," NAME)*] "}"
meta_decl: "@meta" metalit
metalit: SIGNED_NUMBER | ESCAPED_STRING | "true" | "false" | "null"
       | "[" [metalit ("," metalit)*] "]"
       | "{" [ESCAPED_STRING ":" metalit ("," ESCAPED_STRING ":" metalit)*] "}"

type_decl: "typ" NAME ["<" NAME ("," NAME)* ">"] "=" variant ("|" variant)*
variant: NAME ["(" type ("," type)* ")"]
fn_decl: "fn" NAME ":" fntype "=" expr

!type: "(" ")"                                  // unit
    | "(" type ("," type)+ ")" "->" type [effset]   // función
    | "(" type ("," type)+ ")"                  // tupla
    | "(" type ")"                              // agrupación
    | "[" type "]"                              // lista
    | NAME ["<" type ("," type)* ">"]           // primitivo o ADT
effset: "&" "{" [NAME ("," NAME)*] "}"
fntype: type   // debe resolver a función

?expr: letexpr | ifexpr | matchexpr | binexpr
letexpr: "let" (NAME | DEDUP) "=" expr "in" expr
ifexpr: "if" expr "{" expr "}" "else" "{" expr "}"
matchexpr: "match" expr "{" caze ("," caze)* "}"
caze: "case" pat "->" expr
?binexpr: unexpr | binexpr "||" binexpr | binexpr "&&" binexpr
        | binexpr ("=="|"!=") binexpr | binexpr ("<"|">"|"<="|">=") binexpr
        | binexpr ("+"|"-") binexpr | binexpr ("*"|"/") binexpr
unexpr: "-" unexpr | postfix
postfix: atom ("(" [expr ("," expr)*] ")")*
atom: INT | FLOAT | ESCAPED_STRING | "true" | "false"
    | "(" ")" | "(" expr ("," expr)+ ")" | "(" expr ")"
    | "[" [expr ("," expr)*] "]"
    | NAME | HASHREF | POSREF | DEDUP

pat: "-" (INT|FLOAT) | INT | FLOAT | ESCAPED_STRING | "true" | "false"
   | "_" | NAME "(" [pat ("," pat)*] ")" | NAME | "(" pat ("," pat)+ ")"

MODNAME: /[A-Za-z_][A-Za-z0-9_]*\/[A-Za-z_][A-Za-z0-9_/]*/
HASHREF: /#[0-9a-f]{8,64}/
POSREF: /\$\d+/
DEDUP: /%\d+/
ATVER: /@[a-z0-9_]+/
%import common.INT
%import common.FLOAT -> SIGNED_NUMBER?  // nota: AION v0.1 no usa exponente ni signo en FLOAT
%import common.ESCAPED_STRING
%import common.CNAME -> NAME
%ignore " "
%ignore "\t"
%ignore "\n"
'''


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).parent / "aion_t_v01.lark")
    Path(out).write_text(GRAMMAR, encoding="utf-8")
    print(f"gramática Lark escrita en {out} (referencia para E1; validar contra aioncore antes de usar)")


if __name__ == "__main__":
    main()
