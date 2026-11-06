"""Parser de AION-T v0.1 → AION/S normalizado (canónico).

Nota de implementación (no normativa): descenso recursivo con retroceso
limitado para resolver lambda `(x, y) -> e` frente a paréntesis/tupla.
La gramática normativa está en docs/AION_GRAMMAR.md.
"""
from . import ast as A
from .lexer import tokenize, Tok, LexError


class ParseError(Exception):
    pass


class Parser:
    def __init__(self, src: str):
        self.toks = tokenize(src)
        self.i = 0

    # -- utilidades
    def peek(self, k=0) -> Tok:
        return self.toks[min(self.i + k, len(self.toks) - 1)]

    def next(self) -> Tok:
        t = self.toks[self.i]
        self.i += 1
        return t

    def expect(self, kind, val=None) -> Tok:
        t = self.next()
        if t.kind != kind or (val is not None and t.val != val):
            raise ParseError(f"se esperaba {kind}{' ' + repr(val) if val else ''}, llegó {t.kind} {t.val!r} @{t.pos}")
        return t

    def accept(self, kind, val=None):
        if self.peek().kind == kind and (val is None or self.peek().val == val):
            return self.next()
        return None

    def accept_op(self, val):
        return self.accept("OP", val)

    def expect_op(self, val):
        return self.expect("OP", val)

    # -- documento
    def parse(self) -> A.Module:
        self.expect("HEADER")
        lang = self.expect("INT").val
        mod, ver, imports, caps, meta, types, defs = None, None, [], set(), [], [], []
        while self.peek().kind != "EOF":
            t = self.peek()
            if t.kind == "AT" and t.val == "mod":
                self.next()
                mod = self.expect("NAME").val
                if "/" not in mod:
                    raise ParseError(f"@mod requiere nombre con '/' : {mod!r}")
                if self.peek().kind == "AT" and self.peek().val.isdigit():
                    ver = int(self.next().val)
            elif t.kind == "AT" and t.val == "use":
                self.next()
                m = self.expect("NAME").val
                v = None
                if self.peek().kind == "AT" and self.peek().val.isdigit():
                    v = int(self.next().val)
                h = self.expect("HASHREF").val[1:] if self.peek().kind == "HASHREF" else None
                self.expect_op("(")
                names = [self.expect("NAME").val]
                while self.accept_op(","):
                    names.append(self.expect("NAME").val)
                self.expect_op(")")
                imports.append(A.Import(m, v, tuple(names), h))
            elif t.kind == "AT" and t.val == "cap":
                self.next()
                self.expect_op("{")
                while not self.accept_op("}"):
                    caps.add(self.expect("NAME").val)
                    self.accept_op(",")
            elif t.kind == "AT" and t.val == "meta":
                self.next()
                meta.append(self.meta_value())
            elif t.kind == "KW" and t.val == "typ":
                types.append(self.typ_decl())
            elif t.kind == "KW" and t.val == "fn":
                defs.append(self.fn_decl())
            else:
                raise ParseError(f"declaración inesperada {t.kind} {t.val!r} @{t.pos}")
        if mod is None:
            raise ParseError("falta @mod")
        # normalización canónica
        imports.sort(key=lambda x: (x.mod, x.ver or 0))
        types.sort(key=lambda x: x.name)
        defs.sort(key=lambda x: x.name)
        names = [d.name for d in defs]
        if len(names) != len(set(names)):
            raise ParseError("nombres de definición duplicados")
        return A.Module(lang, mod, ver, tuple(imports), frozenset(caps), tuple(meta), tuple(types), tuple(defs))

    def meta_value(self):
        if self.peek().kind == "OP" and self.peek().val == "-":
            self.next()
            t = self.next()
            if t.kind == "INT":
                return -t.val
            if t.kind == "FLOAT":
                return -t.val
            raise ParseError(f"número negativo inválido en @meta: -{t.kind}")
        t = self.peek()
        if t.kind == "STR":
            return self.next().val
        if t.kind == "INT":
            return self.next().val
        if t.kind == "FLOAT":
            return self.next().val
        if t.kind == "KW" and t.val in ("true", "false"):
            return self.next().val == "true"
        if t.kind == "NAME" and t.val == "null":
            self.next()
            return None
        if t.kind == "OP" and t.val == "[":
            self.next()
            out = []
            if not self.accept_op("]"):
                out.append(self.meta_value())
                while self.accept_op(","):
                    out.append(self.meta_value())
                self.expect_op("]")
            return out
        if t.kind == "OP" and t.val == "{":
            self.next()
            out = {}
            if not self.accept_op("}"):
                k = self.expect("STR").val
                self.expect_op(":")
                out[k] = self.meta_value()
                while self.accept_op(","):
                    k = self.expect("STR").val
                    self.expect_op(":")
                    out[k] = self.meta_value()
                self.expect_op("}")
            return out
        raise ParseError(f"literal @meta inválido: {t.kind} {t.val!r}")

    # -- declaraciones
    def typ_decl(self) -> A.TypeDecl:
        self.expect("KW", "typ")
        name = self.expect("NAME").val
        tparams = []
        if self.accept_op("<"):
            tparams.append(self.expect("NAME").val)
            while self.accept_op(","):
                tparams.append(self.expect("NAME").val)
            self.expect_op(">")
        self.expect_op("=")
        variants = [self.variant()]
        while self.accept_op("|"):
            variants.append(self.variant())
        variants.sort(key=lambda x: x[0])
        if len({v[0] for v in variants}) != len(variants):
            raise ParseError("constructores duplicados")
        return A.TypeDecl(name, tuple(tparams), tuple(variants))

    def variant(self):
        c = self.expect("NAME").val
        args = []
        if self.accept_op("("):
            if not self.accept_op(")"):
                args.append(self.type_())
                while self.accept_op(","):
                    args.append(self.type_())
                self.expect_op(")")
        return (c, tuple(args))

    def fn_decl(self) -> A.Def:
        self.expect("KW", "fn")
        name = self.expect("NAME").val
        if "/" in name or "@" in name:
            raise ParseError(f"nombre de definición inválido: {name!r}")
        ttype = None
        if self.peek().kind == "OP" and self.peek().val == ":":
            self.next()
            ttype = self.fn_type()
        self.expect_op("=")
        body = self.expr()
        return A.Def(name, ttype, body)

    def fn_type(self) -> A.TFun:
        t = self.type_()
        if not isinstance(t, A.TFun):
            raise ParseError("la anotación de fn debe ser un tipo función: (params) -> ret &{effs}")
        return t

    def eff_set(self) -> frozenset:
        self.expect_op("&")
        self.expect_op("{")
        effs = set()
        while not self.accept_op("}"):
            effs.add(self.expect("NAME").val)
            self.accept_op(",")
        return frozenset(effs)

    def type_(self) -> A.Type:
        t = self.peek()
        if t.kind == "OP" and t.val == "(":
            self.next()
            if self.accept_op(")"):
                base, items = A.UNIT, []
            else:
                items = [self.type_()]
                while self.accept_op(","):
                    items.append(self.type_())
                self.expect_op(")")
                base = A.TTuple(tuple(items)) if len(items) > 1 else items[0]
            if self.accept_op("->"):
                ret = self.type_()
                effs = self.eff_set() if self.peek().kind == "OP" and self.peek().val == "&" else frozenset()
                return A.TFun(tuple(items), ret, effs)
            return base
        if t.kind == "OP" and t.val == "[":
            self.next()
            e = self.type_()
            self.expect_op("]")
            return A.TList(e)
        name = self.expect("NAME").val
        if "/" in name:
            raise ParseError(f"tipo con '/' no válido: {name!r}")
        args = []
        if self.accept_op("<"):
            args.append(self.type_())
            while self.accept_op(","):
                args.append(self.type_())
            self.expect_op(">")
        builtin = {"i64": A.I64, "f64": A.F64, "bool": A.BOOL, "str": A.STR, "unit": A.UNIT}
        if not args and name in builtin:
            return builtin[name]
        return A.TAdt(name, tuple(args))

    # -- expresiones
    def expr(self) -> A.Term:
        t = self.peek()
        if t.kind == "KW" and t.val == "let":
            self.next()
            nt = self.next()
            if nt.kind not in ("NAME", "DEDUP"):
                raise ParseError(f"ligadura inválida en let: {nt.kind}")
            self.expect_op("=")
            init = self.expr()
            self.expect("KW", "in")
            body = self.expr()
            return A.ELet(nt.val, init, body)
        if t.kind == "KW" and t.val == "if":
            self.next()
            c = self.expr()
            self.expect_op("{")
            th = self.expr()
            self.expect_op("}")
            self.expect("KW", "else")
            self.expect_op("{")
            e = self.expr()
            self.expect_op("}")
            return A.EIf(c, th, e)
        if t.kind == "KW" and t.val == "match":
            self.next()
            scrut = self.expr()
            self.expect_op("{")
            cases = [self.case()]
            while self.accept_op(","):
                cases.append(self.case())
            self.expect_op("}")
            return A.EMatch(scrut, tuple(cases))
        return self.expr_bin(1)  # expr_unary pliega literales negativos (canónico)

    def expr_unary(self) -> A.Term:
        if self.peek().kind == "OP" and self.peek().val == "-":
            self.next()
            operand = self.expr_unary()
            # plegado canónico: -<literal> es un literal negativo, no EUn
            if isinstance(operand, A.EInt):
                return A.EInt(-operand.v)
            if isinstance(operand, A.EFloat):
                return A.EFloat(-operand.v)
            return A.EUn("-", operand)
        return self.postfix()

    def expr_bin(self, minp: int) -> A.Term:
        l = self.expr_unary()
        while True:
            t = self.peek()
            op = None
            if t.kind == "OP" and t.val in A.PREC:
                op = t.val
            elif t.kind == "KW" and t.val in ("and", "or"):  # perfil "kw" (ADR-006)
                op = {"and": "&&", "or": "||"}[t.val]
            if op is None or A.PREC[op] < minp:
                return l
            self.next()
            r = self.expr_bin(A.PREC[op] + 1)
            l = A.EBin(op, l, r)

    def postfix(self) -> A.Term:
        e = self.atom()
        while self.peek().kind == "OP" and self.peek().val == "(":
            self.next()
            args = []
            if not self.accept_op(")"):
                args.append(self.expr())
                while self.accept_op(","):
                    args.append(self.expr())
                self.expect_op(")")
            e = A.ECall(e, tuple(args))
        return e

    def atom(self) -> A.Term:
        t = self.next()
        if t.kind == "INT":
            return A.EInt(t.val)
        if t.kind == "FLOAT":
            return A.EFloat(t.val)
        if t.kind == "STR":
            return A.EStr(t.val)
        if t.kind == "KW" and t.val in ("true", "false"):
            return A.EBool(t.val == "true")
        if t.kind == "NAME":
            return A.EVar(t.val)
        if t.kind == "HASHREF":
            return A.EHash(t.val[1:])
        if t.kind == "POSREF":
            return A.EPos(int(t.val[1:]))
        if t.kind == "DEDUP":
            return A.EVar(t.val)
        if t.kind == "OP" and t.val == "(":
            lam = self.try_lambda()
            if lam is not None:
                return lam
            if self.accept_op(")"):
                e = A.EUnit()
            else:
                items = [self.expr()]
                while self.accept_op(","):
                    items.append(self.expr())
                self.expect_op(")")
                e = A.ETuple(tuple(items)) if len(items) > 1 else items[0]
            return e
        if t.kind == "OP" and t.val == "[":
            items = []
            if not self.accept_op("]"):
                items.append(self.expr())
                while self.accept_op(","):
                    items.append(self.expr())
                self.expect_op("]")
            return A.EList(tuple(items))
        raise ParseError(f"expresión inesperada: {t.kind} {t.val!r} @{t.pos}")

    def try_lambda(self):
        """Justo tras '(' — intenta (NAME,...) -> e; retrocede si no casa."""
        save = self.i
        params = []
        ok = self.peek().kind == "NAME"
        if ok:
            params.append(self.next().val)
            while self.accept_op(","):
                if self.peek().kind != "NAME":
                    ok = False
                    break
                params.append(self.next().val)
            if ok and self.accept_op(")") and self.accept_op("->"):
                return A.ELambda(tuple(params), self.expr())
        self.i = save
        return None

    # -- patrones
    def case(self):
        self.expect("KW", "case")
        p = self.pat_()
        self.expect_op("->")
        return (p, self.expr())

    def pat_(self) -> A.Pat:
        if self.peek().kind == "OP" and self.peek().val == "-":
            self.next()
            t = self.next()
            if t.kind == "INT":
                return A.PInt(-t.val)
            if t.kind == "FLOAT":
                return A.PFloat(-t.val)
            raise ParseError(f"patrón negativo inválido: -{t.kind}")
        t = self.next()
        if t.kind == "INT":
            return A.PInt(t.val)
        if t.kind == "FLOAT":
            return A.PFloat(t.val)
        if t.kind == "STR":
            return A.PStr(t.val)
        if t.kind == "KW" and t.val in ("true", "false"):
            return A.PBool(t.val == "true")
        if t.kind == "NAME":
            if t.val == "_":
                return A.PWild()
            if self.peek().kind == "OP" and self.peek().val == "(":
                self.next()
                pats = []
                if not self.accept_op(")"):
                    pats.append(self.pat_())
                    while self.accept_op(","):
                        pats.append(self.pat_())
                    self.expect_op(")")
                return A.PConstr(t.val, tuple(pats))
            return A.PVar(t.val)
        if t.kind == "OP" and t.val == "(":
            pats = [self.pat_()]
            while self.accept_op(","):
                pats.append(self.pat_())
            self.expect_op(")")
            return A.PTuple(tuple(pats)) if len(pats) > 1 else pats[0]
        raise ParseError(f"patrón inesperado: {t.kind} {t.val!r}")


def parse(src: str) -> A.Module:
    return Parser(src).parse()
