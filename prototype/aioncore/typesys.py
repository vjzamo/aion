"""AION/X v0.1 — typechecker Hindley–Milner + efectos + comprobación de capacidades.

Errores estructurados (prompt §10): code, path, causa, restricción incumplida,
reparaciones sugeridas. Los nombres desconocidos fallan aquí de forma inmediata
(anti-alucinación de APIs, ADR-004).

Restricciones v0.1 documentadas: definiciones monomórficas (anotación completa
obligatoria), parámetros posicionales ($n), HOFs de la stdlib exigen callbacks
puros, sin registros (aplazados), sin tipos dependientes.
"""
from . import ast as A

I64_MIN, I64_MAX = -(2**63), 2**63 - 1


class CheckError(Exception):
    def __init__(self, code, msg, path="", constraint="", repairs=()):
        self.code, self.msg, self.path, self.constraint, self.repairs = code, msg, path, constraint, tuple(repairs)
        super().__init__(f"[{code}] {path}: {msg}" + (f" | restricción: {constraint}" if constraint else ""))

    def to_value(self) -> dict:
        return {"code": self.code, "path": self.path, "cause": self.msg,
                "constraint": self.constraint, "repairs": list(self.repairs)}


_COUNTER = 0


def _fresh() -> A.TVar:
    global _COUNTER
    _COUNTER += 1
    return A.TVar(f"t{_COUNTER}")


def prune(s: dict, t: A.Type) -> A.Type:
    if isinstance(t, A.TVar):
        n, seen = t.name, set()
        while n in s:
            if n in seen:
                raise CheckError("type_cycle", "ciclo de tipos")
            seen.add(n)
            v = s[n]
            if not isinstance(v, A.TVar):
                return prune(s, v)
            n = v.name
        return A.TVar(n)
    if isinstance(t, A.TList):
        return A.TList(prune(s, t.elem))
    if isinstance(t, A.TTuple):
        return A.TTuple(tuple(prune(s, x) for x in t.items))
    if isinstance(t, A.TAdt):
        return A.TAdt(t.name, tuple(prune(s, x) for x in t.args))
    if isinstance(t, A.TFun):
        return A.TFun(tuple(prune(s, x) for x in t.params), prune(s, t.ret), t.effs)
    return t


def show(t: A.Type) -> str:
    return A.type_(prune({}, t))


def unify(s: dict, a: A.Type, b: A.Type, path=""):
    a, b = prune(s, a), prune(s, b)
    if a == b:
        return
    if isinstance(a, A.TVar):
        s[a.name] = b
        return
    if isinstance(b, A.TVar):
        s[b.name] = a
        return
    ok = False
    if isinstance(a, A.TList) and isinstance(b, A.TList):
        unify(s, a.elem, b.elem, path)
        return
    if isinstance(a, A.TTuple) and isinstance(b, A.TTuple) and len(a.items) == len(b.items):
        for x, y in zip(a.items, b.items):
            unify(s, x, y, path)
        return
    if isinstance(a, A.TAdt) and isinstance(b, A.TAdt) and a.name == b.name and len(a.args) == len(b.args):
        for x, y in zip(a.args, b.args):
            unify(s, x, y, path)
        return
    if isinstance(a, A.TFun) and isinstance(b, A.TFun) and len(a.params) == len(b.params) and a.effs == b.effs:
        for x, y in zip(a.params, b.params):
            unify(s, x, y, path)
        unify(s, a.ret, b.ret, path)
        return
    raise CheckError("type_mismatch", "los tipos no unifican", path, f"{show(a)} ~ {show(b)}",
                     ["revisa la anotación y los argumentos"])


class Scheme:
    __slots__ = ("qvars", "type")

    def __init__(self, qvars, type_):
        self.qvars = frozenset(qvars)
        self.type = type_


def instantiate(s: dict, sch: Scheme) -> A.Type:
    if not sch.qvars:
        return sch.type
    m = {q: _fresh() for q in sch.qvars}

    def go(t):
        if isinstance(t, A.TVar) and t.name in m:
            return m[t.name]
        if isinstance(t, A.TList):
            return A.TList(go(t.elem))
        if isinstance(t, A.TTuple):
            return A.TTuple(tuple(go(x) for x in t.items))
        if isinstance(t, A.TAdt):
            return A.TAdt(t.name, tuple(go(x) for x in t.args))
        if isinstance(t, A.TFun):
            return A.TFun(tuple(go(x) for x in t.params), go(t.ret), t.effs)
        return t

    return go(sch.type)


def free_tvars(t: A.Type) -> set:
    if isinstance(t, A.TVar):
        return {t.name}
    if isinstance(t, A.TList):
        return free_tvars(t.elem)
    if isinstance(t, A.TTuple):
        out = set()
        for x in t.items:
            out |= free_tvars(x)
        return out
    if isinstance(t, A.TAdt):
        out = set()
        for x in t.args:
            out |= free_tvars(x)
        return out
    if isinstance(t, A.TFun):
        out = set()
        for x in t.params:
            out |= free_tvars(x)
        return out | free_tvars(t.ret)
    return set()


class Env:
    """Ámbitos locales encadenados + mapa de parámetros posicionales ($n)."""
    __slots__ = ("scopes", "pos")

    def __init__(self, parent=None):
        self.scopes = list(parent.scopes) if parent else [{}]
        self.pos = dict(parent.pos) if parent else {}

    def bind(self, name, sch: Scheme):
        self.scopes[-1][name] = sch

    def lookup(self, name):
        for sc in reversed(self.scopes):
            if name in sc:
                return sc[name]
        return None

    def ftv(self, s: dict) -> set:
        out = set()
        for sc in self.scopes:
            for sch in sc.values():
                out |= free_tvars(prune(s, sch.type))
        for v in self.pos.values():
            out |= free_tvars(prune(s, v))
        return out


NOEFF = frozenset()


class Ctx:
    """Información global de comprobación: constructores, defs, builtins, hashes."""

    def __init__(self):
        self.ctors = {}      # name -> (qvars, argtypes, rettype)
        self.adts = {}       # name -> nº de parámetros
        self.def_types = {}  # name -> TFun (monomórfico, anotado; incluye nombres importados)
        self.hash_defs = {}  # hex -> (store_name, defname, TFun)
        self.modname = ""

    def resolve_named(self, t: A.Type) -> A.Type:
        if isinstance(t, A.TAdt):
            if t.name in self.adts:
                if self.adts[t.name] != len(t.args):
                    raise CheckError("type_arity", f"el ADT {t.name} espera {self.adts[t.name]} parámetros",
                                     self.modname)
                return A.TAdt(t.name, tuple(self.resolve_named(x) for x in t.args))
            raise CheckError("unknown_type", f"tipo desconocido: {t.name}", self.modname, repairs=[
                "¿lo definiste con 'typ' o lo importaste con @use?"])
        if isinstance(t, A.TFun):
            return A.TFun(tuple(self.resolve_named(p) for p in t.params), self.resolve_named(t.ret), t.effs)
        if isinstance(t, A.TList):
            return A.TList(self.resolve_named(t.elem))
        if isinstance(t, A.TTuple):
            return A.TTuple(tuple(self.resolve_named(x) for x in t.items))
        return t


def _is_value(t: A.Term) -> bool:
    if isinstance(t, (A.EInt, A.EFloat, A.EStr, A.EBool, A.EUnit, A.EVar, A.ELambda, A.EPos, A.EHash)):
        return True
    if isinstance(t, (A.ETuple, A.EList)):
        return all(_is_value(x) for x in t.items)
    return False  # ECall no es valor (restricción de valor conservadora)


def infer(t: A.Term, s: dict, env: Env, ctx: Ctx) -> tuple[A.Type, frozenset]:
    if isinstance(t, A.EInt):
        return A.I64, NOEFF
    if isinstance(t, A.EFloat):
        return A.F64, NOEFF
    if isinstance(t, A.EStr):
        return A.STR, NOEFF
    if isinstance(t, A.EBool):
        return A.BOOL, NOEFF
    if isinstance(t, A.EUnit):
        return A.UNIT, NOEFF
    if isinstance(t, A.EPos):
        if t.n not in env.pos:
            raise CheckError("pos_out_of_range", f"${t.n} fuera de rango", ctx.modname,
                             repairs=["usa $1..$k según los parámetros de la función o lambda"])
        return env.pos[t.n], NOEFF
    if isinstance(t, A.EVar):
        return infer_var(t.name, s, env, ctx)
    if isinstance(t, A.EHash):
        if t.h not in ctx.hash_defs:
            raise CheckError("hash_unknown", f"#{t.h} no corresponde a ninguna definición importada",
                             ctx.modname, repairs=["verifica el hash contra el registro publicado"])
        _, _, sch = ctx.hash_defs[t.h]
        ft = instantiate(s, sch)  # ADR-013
        return ft, ft.effs
    if isinstance(t, A.ETuple):
        ts, efs = [], set()
        for x in t.items:
            tx, ex = infer(x, s, env, ctx)
            ts.append(tx)
            efs |= ex
        return A.TTuple(tuple(ts)), frozenset(efs)
    if isinstance(t, A.EList):
        elem = _fresh()
        efs = set()
        for x in t.items:
            tx, ex = infer(x, s, env, ctx)
            unify(s, elem, tx)
            efs |= ex
        return A.TList(elem), frozenset(efs)
    if isinstance(t, A.ECall):
        return infer_call(t, s, env, ctx)
    if isinstance(t, A.ELambda):
        env = Env(env)
        env.pos = {}
        for i, p in enumerate(t.params):
            tv = _fresh()
            env.bind(p, Scheme((), tv))
            env.pos[i + 1] = tv
        bt, be = infer(t.body, s, env, ctx)
        params = tuple(prune(s, env.pos[i + 1]) for i in range(len(t.params)))
        return A.TFun(params, prune(s, bt), frozenset(be)), NOEFF
    if isinstance(t, A.ELet):
        it, ie = infer(t.init, s, env, ctx)
        it = prune(s, it)
        env2 = Env(env)
        if _is_value(t.init):
            qvars = free_tvars(it) - env2.ftv(s)
            env2.bind(t.name, Scheme(qvars, it))
        else:
            env2.bind(t.name, Scheme((), it))
        bt, be = infer(t.body, s, env2, ctx)
        return prune(s, bt), frozenset(ie | be)
    if isinstance(t, A.EIf):
        ct, ce = infer(t.c, s, env, ctx)
        unify(s, A.BOOL, ct)
        tt, te = infer(t.t, s, env, ctx)
        et, ee = infer(t.e, s, env, ctx)
        unify(s, tt, et)
        return prune(s, tt), frozenset(ce | te | ee)
    if isinstance(t, A.EMatch):
        st, se = infer(t.scrut, s, env, ctx)
        res = _fresh()
        efs = set(se)
        for p, body in t.cases:
            env2 = Env(env)
            infer_pat(p, s, st, env2, ctx)
            bt, be = infer(body, s, env2, ctx)
            unify(s, res, bt)
            efs |= be
        return prune(s, res), frozenset(efs)
    if isinstance(t, A.EBin):
        return infer_bin(t, s, env, ctx)
    if isinstance(t, A.EUn):
        et, ee = infer(t.e, s, env, ctx)
        unify(s, A.I64, et)
        return A.I64, ee
    raise CheckError("term_unknown", f"término no soportado: {type(t).__name__}", ctx.modname)


def infer_var(name, s, env, ctx):
    sch = env.lookup(name)
    if sch is not None:
        return instantiate(s, sch), NOEFF
    if name in ctx.ctors:
        qv, argts, ret = ctx.ctors[name]
        if len(argts) > 0:
            raise CheckError("ctor_requires_call", f"el constructor {name} requiere argumentos", ctx.modname,
                             repairs=[f"usa {name}(...)"])
        return instantiate(s, Scheme(qv, ret)), NOEFF
    if name in ctx.def_types:
        raise CheckError("fn_requires_call", f"la función {name} no es un valor en v0.1", ctx.modname,
                         repairs=[f"envuélvela: (x) -> {name}(x)"])
    raise CheckError("unbound_var", f"identificador desconocido: {name}", ctx.modname, repairs=[
        "¿lo definiste con 'fn', lo construyes con un constructor o lo importaste con @use?"])


def infer_call(t: A.ECall, s, env, ctx):
    if not isinstance(t.fn, (A.EVar, A.EHash)):
        raise CheckError("call_target", "el objetivo de la llamada debe ser un nombre en v0.1", ctx.modname)
    argts, efs = [], set()
    for a in t.args:
        at, ae = infer(a, s, env, ctx)
        argts.append(at)
        efs |= ae
    if isinstance(t.fn, A.EHash):
        ft, ce = infer(t.fn, s, env, ctx)
    else:
        name = t.fn.name
        sch = env.lookup(name)
        if sch is not None:
            ft, ce = instantiate(s, sch), NOEFF
        elif name in ctx.ctors:
            qv, argts_c, ret = ctx.ctors[name]
            if len(argts_c) != len(argts):
                raise CheckError("arity_mismatch", f"{name} espera {len(argts_c)} argumentos, recibió {len(argts)}",
                                 ctx.modname, repairs=[f"pasa exactamente {len(argts_c)} argumentos"])
            ft = instantiate(s, Scheme(qv, A.TFun(tuple(argts_c), ret, NOEFF)))
            ce = NOEFF
        elif name in ctx.def_types:
            sch = ctx.def_types[name]  # ADR-013: instanciación de esquemas de defs
            ft = instantiate(s, sch)
            ce = ft.effs
        else:
            raise CheckError("unbound_var", f"función desconocida en llamada: {name}", ctx.modname, repairs=[
                "¿la definiste con 'fn', la importaste con @use o es un constructor?"])
    tf = prune(s, ft)
    if not isinstance(tf, A.TFun):
        raise CheckError("not_callable", "el objetivo no es una función", ctx.modname)
    if len(tf.params) != len(argts):
        raise CheckError("arity_mismatch", f"espera {len(tf.params)} argumentos, recibió {len(argts)}",
                         ctx.modname, repairs=[f"pasa exactamente {len(tf.params)} argumentos"])
    for pt, at in zip(tf.params, argts):
        unify(s, pt, at)
    return prune(s, tf.ret), frozenset(efs | ce)


def infer_bin(t: A.EBin, s, env, ctx):
    lt, le = infer(t.l, s, env, ctx)
    rt, re_ = infer(t.r, s, env, ctx)
    efs = frozenset(le | re_)
    if t.op in ("+", "-", "*", "/"):
        unify(s, A.I64, lt)
        unify(s, A.I64, rt)
        return A.I64, efs
    if t.op in ("<", ">", "<=", ">="):
        unify(s, A.I64, lt)
        unify(s, A.I64, rt)
        return A.BOOL, efs
    if t.op in ("==", "!="):
        unify(s, lt, rt)
        return A.BOOL, efs
    if t.op in ("&&", "||"):
        unify(s, A.BOOL, lt)
        unify(s, A.BOOL, rt)
        return A.BOOL, efs
    raise CheckError("op_unknown", f"operador desconocido {t.op}", ctx.modname)


def infer_pat(p: A.Pat, s, scrut: A.Type, env: Env, ctx):
    if isinstance(p, A.PInt):
        unify(s, A.I64, scrut)
        return
    if isinstance(p, A.PFloat):
        unify(s, A.F64, scrut)
        return
    if isinstance(p, A.PStr):
        unify(s, A.STR, scrut)
        return
    if isinstance(p, A.PBool):
        unify(s, A.BOOL, scrut)
        return
    if isinstance(p, A.PWild):
        return
    if isinstance(p, A.PVar):
        env.bind(p.name, Scheme((), prune(s, scrut)))
        return
    if isinstance(p, A.PTuple):
        elems = [_fresh() for _ in p.pats]
        unify(s, scrut, A.TTuple(tuple(elems)))
        for sub, e in zip(p.pats, elems):
            infer_pat(sub, s, e, env, ctx)
        return
    if isinstance(p, A.PConstr):
        if p.name not in ctx.ctors:
            raise CheckError("unbound_var", f"constructor desconocido en patrón: {p.name}", ctx.modname,
                             repairs=["¿es de un tipo definido con 'typ' o importado?"])
        qv, argts, ret = ctx.ctors[p.name]
        if len(argts) != len(p.pats):
            raise CheckError("arity_mismatch", f"el patrón {p.name} espera {len(argts)} componentes", ctx.modname)
        ft = prune(s, instantiate(s, Scheme(qv, A.TFun(tuple(argts), ret, NOEFF))))
        unify(s, ft.ret, scrut)
        for sub, at in zip(p.pats, ft.params):
            infer_pat(sub, s, at, env, ctx)
        return
    raise CheckError("pat_unknown", "patrón no soportado", ctx.modname)


def _resolve_tp(t: A.Type, tp_set: set) -> A.Type:
    if isinstance(t, A.TAdt) and not t.args and t.name in tp_set:
        return A.TVar(t.name)
    if isinstance(t, A.TAdt):
        return A.TAdt(t.name, tuple(_resolve_tp(x, tp_set) for x in t.args))
    if isinstance(t, A.TList):
        return A.TList(_resolve_tp(t.elem, tp_set))
    if isinstance(t, A.TTuple):
        return A.TTuple(tuple(_resolve_tp(x, tp_set) for x in t.items))
    return t


def build_ctx(mod: A.Module, program) -> Ctx:
    ctx = Ctx()
    ctx.modname = mod.name
    # 1) importaciones (primero: aportan ADTs, defs y constructores)
    for im in mod.imports:
        store = program.stores.get(im.mod)
        if store is None:
            raise CheckError("unknown_module", f"módulo desconocido: {im.mod}", mod.name)
        if im.hash is not None and store.hash != im.hash:
            raise CheckError("hash_mismatch", f"el hash de {im.mod} no coincide con el fijado", mod.name,
                             f"esperado #{im.hash}, real #{store.hash}",
                             ["actualiza el pin con el hash del registro publicado"])
        for n in im.names:
            if n in store.def_types:
                ctx.def_types[n] = store.def_types[n]
            elif n in store.ctors:
                qv, argts, ret = store.ctors[n]
                ctx.ctors[n] = (qv, argts, ret)
            elif n in store.adts:
                ctx.adts[n] = store.adts[n]  # nombre de TIPO ADT importado
            else:
                avail = sorted(set(store.def_types) | set(store.ctors) | set(store.adts))
                raise CheckError("unknown_import_name", f"{im.mod} no exporta {n!r}", mod.name, repairs=[
                    f"nombres disponibles: {avail[:12]}"])
        for adt, ar in store.adts.items():
            ctx.adts.setdefault(adt, ar)
        for h, dn in store.def_hashes.items():
            ctx.hash_defs[h] = (store.name, dn, store.def_types.get(dn))
    # 2) tipos locales (los builtins solo entran vía @use del módulo std/core)
    for td in mod.types:
        if td.name in ctx.adts:
            raise CheckError("duplicate_type", f"tipo duplicado: {td.name}", mod.name)
        ctx.adts[td.name] = len(td.tparams)
    # 3) constructores locales
    for td in mod.types:
        tp_set = set(td.tparams)
        for cname, argts in td.variants:
            if cname in ctx.ctors or cname in ctx.def_types:
                raise CheckError("duplicate_ctor", f"constructor duplicado: {cname}", mod.name)
            rargs = tuple(_resolve_tp(a, tp_set) for a in argts)
            ret = A.TAdt(td.name, tuple(A.TVar(p) for p in td.tparams))
            ctx.ctors[cname] = (frozenset(td.tparams), rargs, ret)
    return ctx


def _module_callees(mod: A.Module) -> dict:
    """Mapa nombre → conjunto de nombres de defs del módulo que llama."""
    from . import ast as AA

    names = {d.name for d in mod.defs}
    out = {}
    for d in mod.defs:
        cs = set()
        for c in AA._calls(d.body):
            if c in names:
                cs.add(c)
        out[d.name] = cs
    return out


def check_module_resolve(mod: A.Module, program) -> tuple[dict, A.Module]:
    """Comprueba el módulo y devuelve (tipos resueltos, S resuelto).

    ADR-012: las defs SIN anotación se infieren en orden topológico de
    dependencias; si una def sin anotación participa en un ciclo (recursión
    directa o mutua), se exige anotación (recursive_needs_annotation).
    """
    from . import ast as AA

    ctx = build_ctx(mod, program)
    def_types = {}   # name -> Scheme (ADR-013: las inferidas se generalizan)
    unann = []
    for d in mod.defs:
        if d.ttype is not None:
            tf = A.TFun(tuple(ctx.resolve_named(p) for p in d.ttype.params),
                        ctx.resolve_named(d.ttype.ret), d.ttype.effs)
            def_types[d.name] = Scheme((), tf)   # anotadas: monomórficas (declaradas)
        else:
            unann.append(d.name)
    # las anotadas entran en el contexto ANTES de inferir las no anotadas
    for n, sch in def_types.items():
        ctx.def_types[n] = sch
    # regla de recursión: toda def sin anotación en un ciclo → exigir anotación
    callees = _module_callees(mod)
    for name in unann:
        d = next(x for x in mod.defs if x.name == name)
        if AA.is_recursive(d, mod):
            raise CheckError("recursive_needs_annotation",
                             f"{name} es recursiva y no tiene anotación", f"{mod.name}/{name}",
                             repairs=[f"declara su esquema: fn {name} : (…) -> … &{{…}}"])
    # orden topológico entre las no anotadas (las dependencias anotadas ya están)
    order, done = [], set()
    pending = set(unann)

    def visit(n, stack):
        if n in done or n not in pending:
            return
        if n in stack:
            raise CheckError("recursive_needs_annotation", f"ciclo en {n}", mod.name)
        stack.add(n)
        for c in callees[n]:
            if c in pending:
                visit(c, stack)
        stack.discard(n)
        done.add(n)
        order.append(n)

    for n in unann:
        visit(n, set())

    bodies = {d.name: d.body for d in mod.defs}
    for name in order:
        body = bodies[name]
        s = {}
        env = Env()
        # aridad = máximo $n del cuerpo (determinista; el llamador unifica)
        maxpos = 0

        def scan(t):
            nonlocal maxpos
            if isinstance(t, A.EPos):
                maxpos = max(maxpos, t.n)
            for k in _walk(t):
                scan(k)

        def _walk(t):
            if isinstance(t, A.ECall):
                return [t.fn, *t.args]
            if isinstance(t, (A.ETuple, A.EList)):
                return list(t.items)
            if isinstance(t, A.ELambda):
                return [t.body]
            if isinstance(t, A.ELet):
                return [t.init, t.body]
            if isinstance(t, A.EIf):
                return [t.c, t.t, t.e]
            if isinstance(t, A.EMatch):
                return [t.scrut, *[e for _, e in t.cases]]
            if isinstance(t, A.EBin):
                return [t.l, t.r]
            if isinstance(t, A.EUn):
                return [t.e]
            return []

        scan(body)
        env.pos = {i + 1: _fresh() for i in range(maxpos)}
        bt, be = infer(body, s, env, ctx)
        tf = A.TFun(tuple(prune(s, env.pos[i + 1]) for i in range(maxpos)), prune(s, bt), frozenset(be))
        # ADR-013: generalización HM de defs inferidas — sin value restriction en
        # v0.3 porque no existen referencias mutables y los efectos van trazados.
        # Si llegan refs mutables, esta línea exige value restriction (documentado).
        sch = Scheme(free_tvars(tf), tf)
        def_types[name] = sch
        ctx.def_types[name] = sch  # disponible para las siguientes
    # las defs propias entran en el contexto (recursión y llamadas entre hermanas)
    for n, tf in def_types.items():
        ctx.def_types[n] = tf
    # capacidades estáticas: todo efecto debe estar en @cap (ADR-001)
    used = set()
    for sch in def_types.values():
        used |= sch.type.effs
    missing = used - set(mod.caps)
    if missing:
        raise CheckError("missing_capability", "efectos sin capacidad declarada", mod.name,
                         f"{sorted(missing)} ⊄ @cap",
                         [f"añade '{e}' a @cap {{...}}" for e in sorted(missing)])
    # comprobación de cuerpos anotados (los inferidos ya quedaron comprobados)
    for d in mod.defs:
        if d.ttype is None:
            continue
        path = f"{mod.name}/{d.name}"
        s = {}
        env = Env()
        env.pos = {i + 1: p for i, p in enumerate(def_types[d.name].type.params)}
        bt, be = infer(d.body, s, env, ctx)
        unify(s, bt, def_types[d.name].type.ret, path)
        bt = prune(s, bt)
        missing_e = be - d.ttype.effs
        unused_e = d.ttype.effs - be
        if missing_e:
            raise CheckError("effect_missing", f"el cuerpo usa efectos no declarados: {sorted(missing_e)}",
                             path, f"cuerpo {sorted(be)} vs declarado {sorted(d.ttype.effs)}",
                             [f"declara &{{{', '.join(sorted(d.ttype.effs | missing_e))}}}"])
        if unused_e:
            raise CheckError("effect_unused", f"efectos declarados sin uso: {sorted(unused_e)}",
                             path, f"cuerpo {sorted(be)} vs declarado {sorted(d.ttype.effs)}",
                             [f"declara &{{{', '.join(sorted(be))}}}"])
    # S resuelto: todas las defs con su esquema (TFun del Scheme)
    resolved = A.Module(mod.lang, mod.name, mod.ver, mod.imports, mod.caps, mod.meta, mod.types,
                        tuple(A.Def(d.name, def_types[d.name].type, d.body) for d in mod.defs))
    return def_types, resolved


def check_module(mod: A.Module, program) -> dict:
    """Compat: comprueba y devuelve los esquemas resueltos."""
    return check_module_resolve(mod, program)[0]
