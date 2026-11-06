"""Lexer de AION-T v0.1. Tokens según docs/AION_GRAMMAR.md (EBNF implementada)."""
from dataclasses import dataclass
import re

KEYWORDS = {"fn", "typ", "let", "in", "if", "then", "else", "match", "case", "true", "false"}

_OPS = ["->", "&&", "||", "==", "!=", "<=", ">=", "<", ">", "+", "-", "*", "/", "&", "|", "=", ",", ":", "(", ")", "[", "]", "{", "}"]

_UNESCAPE = re.compile(r"\\(.)")

_MASTER = re.compile(
    r"""(?P<WS>\s+)
      | (?P<HEADER>\#aion)
      | (?P<HASHREF>\#[0-9a-f]{8,64})
      | (?P<POSREF>\$\d+)
      | (?P<DEDUP>%\d+)
      | (?P<AT>@[a-z0-9_]+)
      | (?P<FLOAT>\d+\.\d+)
      | (?P<INT>\d+)
      | (?P<STR>"(?:[^"\\]|\\.)*")
      | (?P<NAME>[A-Za-z_][A-Za-z0-9_/]*)
      | (?P<OP>->|&&|\|\||==|!=|<=|>=|<|>|\+|-|\*|/|&|\||=|,|:|\(|\)|\[|\]|\{|\})
    """,
    re.VERBOSE,
)


@dataclass
class Tok:
    kind: str  # HEADER INT FLOAT STR NAME AT HASHREF POSREF DEDUP OP KW EOF
    val: object
    pos: int


class LexError(Exception):
    pass


def tokenize(src: str) -> list[Tok]:
    toks, i, n = [], 0, len(src)
    while i < n:
        m = _MASTER.match(src, i)
        if not m:
            raise LexError(f"carácter ilegal {src[i]!r} en offset {i}")
        kind, text = m.lastgroup, m.group()
        if kind != "WS":
            if kind == "INT":
                toks.append(Tok("INT", int(text), i))
            elif kind == "FLOAT":
                toks.append(Tok("FLOAT", float(text), i))
            elif kind == "STR":
                raw = text[1:-1]
                val = _UNESCAPE.sub(lambda m: {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}[m.group(1)], raw)
                toks.append(Tok("STR", val, i))
            elif kind == "NAME" and text in KEYWORDS:
                toks.append(Tok("KW", text, i))
            elif kind == "AT":
                toks.append(Tok("AT", text[1:], i))
            elif kind == "HEADER":
                toks.append(Tok("HEADER", "aion", i))
            else:
                toks.append(Tok(kind, text, i))
        i = m.end()
    toks.append(Tok("EOF", None, n))
    return toks
