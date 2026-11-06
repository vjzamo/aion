"""AION/R v0.1 — intérprete con presupuestos (steps), gates de capacidad y
capa agentiva P mínima (agent_eval: delegación local con presupuesto).

Límites v0.1 documentados: sandbox real pendiente de WASM (aquí el aislamiento
es lógico: evaluadores hijos con presupuesto propio); memoria no medida.
"""
from . import ast as A
from . import serial
from .parser import parse
from .typesys import CheckError, check_module, check_module_resolve, I64_MIN, I64_MAX
from .builtins import (IMPLS, BUILTIN_TYPES, BUILTIN_EFFECTS, STD_MODULE, STD_VER, STD_TYPES)

DEFAULT_STEPS = 1_000_000

# El intérprete usa la pila de Python; los presupuestos de pasos pueden anidar
# más marcos que el límite por defecto. Prototipo: ampliado y documentado.
import sys as _sys
if _sys.getrecursionlimit() < 100_000:
    _sys.setrecursionlimit(100_000)


class AionError(Exception):
    def __init__(self, code, msg=""):
        self.code, self.msg = code, msg
        super().__init__(f"[{code}] {msg}")


class BudgetExceeded(Exception):
    pass


class Env:
    __slots__ = ("vars", "parent")

    def __init__(self, parent=None, vars=None):
        self.parent = parent
        self.vars = vars if vars is not None else {}

    def lookup(self, name):
        e = self
        while e is not None:
            if name in e.vars:
                return e.vars[name]
            e = e.parent
        return None


class VClosure:
    __slots__ = ("params", "body", "env", "store")

    def __init__(self, params, body, env, store):
        self.params, self.body, self.env, self.store = params, body, env, store


class VDefRef:
    __slots__ = ("store", "name")

    def __init__(self, store, name):
        self.store, self.name = store, name


class VAdt:
    __slots__ = ("tag", "fields")

    def __init__(self, tag, fields):
        self.tag, self.fields = tag, fields

    def __repr__(self):
        inner = ", ".join(_show(f) for f in self.fields)
        return f"{self.tag}({inner})" if self.fields else self.tag


def _show(v):
    if isinstance(v, VAdt):
        return repr(v)
    if isinstance(v, tuple):
        return "(" + ", ".join(_show(x) for x in v) + ")"
    if isinstance(v, list):
        return "[" + ", ".join(_show(x) for x in v) + "]"
    if v is None:
        return "()"
    if isinstance(v, str):
        return '"' + v.replace('\\', '\\\\').replace('"', '\\"') + '"'
    return repr(v)


class ModuleStore:
    __slots__ = ("name", "ver", "module", "caps", "def_types", "def_bodies",
                 "ctors", "adts", "def_hashes", "hash", "is_std")


class Program:
    """Carga y comprueba módulos recursivamente; indexa hashes de definiciones."""

    def __init__(self, sources: dict):
        self.sources = dict(sources)
        self.stores = {}
        self.defhash_index = {}
        self._loading: list = []  # F1 (auditoría): pila para detectar ciclos de import
        # F4 (auditoría): detección PEREZOSA de @mod duplicado — solo si dos claves
        # distintas con el mismo @mod llegan a CARGARSE (un directorio puede contener
        # variantes que nunca co-existen, p. ej. ex_arith y ex_arith_v2)
        self._modname_to_key: dict = {}

    def load(self, name: str) -> ModuleStore:
        if name in self.stores:
            return self.stores[name]
        if name in self._loading:
            raise CheckError("circular_import",
                             f"ciclo de importación: {name} está en carga", name)
        self._loading.append(name)
        try:
            return self._load_dispatch(name)
        finally:
            self._loading.pop()

    def _load_dispatch(self, name: str) -> ModuleStore:
        if name == STD_MODULE:
            store = self._build_std()
        elif name in self.sources:
            store = self._load_user(name)
        else:
            raise CheckError("unknown_module", f"módulo desconocido: {name!r}", name, repairs=[
                "añade su fuente a las fuentes del programa o importa std/core"])
        self.stores[name] = store
        return store

    def _load_user(self, name) -> ModuleStore:
        mod = parse(self.sources[name])
        if mod.name != name:
            raise CheckError("module_name_mismatch", f"@mod {mod.name} != clave {name!r}", name)
        if mod.name in self._modname_to_key and self._modname_to_key[mod.name] != name:
            raise CheckError("duplicate_module",
                             f"@mod {mod.name} cargado por dos fuentes: "
                             f"{self._modname_to_key[mod.name]!r} y {name!r}", name)
        self._modname_to_key[mod.name] = name
        for im in mod.imports:
            # F2 (auditoría): versión de std/core verificada si se declara
            if im.mod == STD_MODULE and im.ver is not None and im.ver != STD_VER:
                raise CheckError("version_mismatch",
                                 f"std/core@{im.ver} solicitado; disponible @{STD_VER}",
                                 name, repairs=[f"usa @use std/core@{STD_VER}"])
            if im.mod in self._loading:
                raise CheckError("circular_import",
                                 f"ciclo de importación: {im.mod} está en carga",
                                 name, repairs=["elimina la dependencia circular"])
            self.load(im.mod)
        def_types, resolved = check_module_resolve(mod, self)
        store = ModuleStore()
        store.name, store.ver, store.module = mod.name, mod.ver, resolved
        store.caps = frozenset(mod.caps)
        store.def_types = def_types
        store.def_bodies = {d.name: d.body for d in resolved.defs}
        store.ctors = {}
        store.adts = {td.name: len(td.tparams) for td in resolved.types}
        for td in resolved.types:
            tp = set(td.tparams)
            from .typesys import _resolve_tp
            for cname, argts in td.variants:
                store.ctors[cname] = (frozenset(td.tparams),
                                      tuple(_resolve_tp(a, tp) for a in argts),
                                      A.TAdt(td.name, tuple(A.TVar(p) for p in td.tparams)))
        store.def_hashes = {serial.def_hash(d): d.name for d in resolved.defs}
        store.hash = serial.module_hash(resolved)
        store.is_std = False
        for h, dn in store.def_hashes.items():
            self.defhash_index[h] = (store.name, dn)
        return store

    def _build_std(self) -> ModuleStore:
        def_types = dict(BUILTIN_TYPES)  # Schemes (ADR-013)
        ctors, adts = {}, {}
        for td_name, tparams, variants in STD_TYPES:
            adts[td_name] = len(tparams)
            for cname, argts in variants:
                ctors[cname] = (frozenset(tparams), tuple(argts),
                                A.TAdt(td_name, tuple(A.TVar(p) for p in tparams)))
        # módulo sintético canónico para el hash (cuerpos host: marcador __host)
        mod = A.Module(1, STD_MODULE, STD_VER, (), frozenset(), (),
                       tuple(A.TypeDecl(t[0], tuple(t[1]), tuple((v[0], tuple(v[1])) for v in t[2]))
                             for t in STD_TYPES),
                       tuple(A.Def(n, sch.type, A.EVar("__host")) for n, sch in sorted(def_types.items())))
        store = ModuleStore()
        store.name, store.ver, store.module = STD_MODULE, STD_VER, mod
        store.caps = frozenset()
        store.def_types = def_types
        store.def_bodies = {}
        store.ctors, store.adts = ctors, adts
        store.def_hashes = {serial.host_def_hash(sch.type): n for n, sch in def_types.items()}
        store.hash = serial.module_hash(mod)
        store.is_std = True
        for h, dn in store.def_hashes.items():
            self.defhash_index[h] = (STD_MODULE, dn)
        return store


class Evaluator:
    def __init__(self, program: Program, store: ModuleStore, steps_limit: int = DEFAULT_STEPS):
        self.program = program
        self.store = store
        self.steps = 0
        self.limit = steps_limit
        self.caps = frozenset(store.caps)
        self.output = []

    # -- control
    def tick(self):
        self.steps += 1
        if self.steps > self.limit:
            raise BudgetExceeded()

    @staticmethod
    def _chk(v: int) -> int:
        if not (I64_MIN <= v <= I64_MAX):
            raise AionError("int_overflow")
        return v

    def values_eq(self, a, b) -> bool:
        if isinstance(a, bool) or isinstance(b, bool):
            return isinstance(a, bool) and isinstance(b, bool) and a == b
        if isinstance(a, (int, float, str)) or isinstance(b, (int, float, str)):
            return type(a) is type(b) and a == b
        if a is None or b is None:
            return a is None and b is None
        if isinstance(a, tuple) and isinstance(b, tuple):
            return len(a) == len(b) and all(self.values_eq(x, y) for x, y in zip(a, b))
        if isinstance(a, list) and isinstance(b, list):
            return len(a) == len(b) and all(self.values_eq(x, y) for x, y in zip(a, b))
        if isinstance(a, VAdt) and isinstance(b, VAdt):
            return a.tag == b.tag and len(a.fields) == len(b.fields) \
                and all(self.values_eq(x, y) for x, y in zip(a.fields, b.fields))
        return False

    # -- aplicación
    def call_value(self, f, args):
        self.tick()
        if isinstance(f, VClosure):
            env = Env(f.env, dict(zip(f.params, args)))
            return self.eval(f.body, env, {i + 1: v for i, v in enumerate(args)}, f.store)
        if isinstance(f, VDefRef):
            return self.run_def(f.store, f.name, list(args))
        raise AionError("not_callable", "valor no aplicable")

    def run_def(self, store: ModuleStore, name: str, args: list):
        body = store.def_bodies.get(name)
        if body is None:
            raise AionError("unknown_def", name)
        try:
            return self.eval(body, Env(), {i + 1: v for i, v in enumerate(args)}, store)
        except RecursionError:
            # F3 (auditoría): la pila del host se agota antes que el presupuesto
            # → trampa limpia etiquetada (limitación documentada del prototipo)
            raise AionError("stack_overflow") from None

    # -- evaluación
    def eval(self, t: A.Term, env: Env, pos: dict, store: ModuleStore):
        self.tick()
        tk = type(t)
        if tk is A.EInt:
            return t.v
        if tk is A.EFloat:
            return t.v
        if tk is A.EStr:
            return t.v
        if tk is A.EBool:
            return t.v
        if tk is A.EUnit:
            return None
        if tk is A.EPos:
            if t.n not in pos:
                raise AionError("pos_out_of_range", f"${t.n}")
            return pos[t.n]
        if tk is A.EVar:
            v = env.lookup(t.name)
            if v is not None:
                return v
            if t.name in store.ctors:
                return VAdt(t.name, ())
            return self._ctor_via_imports(t.name, store)
        if tk is A.EHash:
            entry = self.program.defhash_index.get(t.h)
            if entry is None:
                raise AionError("hash_unknown", f"#{t.h}")
            return VDefRef(self.program.stores[entry[0]], entry[1])
        if tk is A.ETuple:
            return tuple(self.eval(x, env, pos, store) for x in t.items)
        if tk is A.EList:
            return [self.eval(x, env, pos, store) for x in t.items]
        if tk is A.ECall:
            return self.eval_call(t, env, pos, store)
        if tk is A.ELambda:
            return VClosure(t.params, t.body, env, store)
        if tk is A.ELet:
            v = self.eval(t.init, env, pos, store)
            return self.eval(t.body, Env(env, {t.name: v}), pos, store)
        if tk is A.EIf:
            c = self.eval(t.c, env, pos, store)
            return self.eval(t.t if c else t.e, env, pos, store)
        if tk is A.EMatch:
            v = self.eval(t.scrut, env, pos, store)
            for p, body in t.cases:
                b = {}
                if self.match_pat(p, v, b):
                    return self.eval(body, Env(env, b), pos, store)
            raise AionError("match_failure", _show(v))
        if tk is A.EBin:
            return self.eval_bin(t, env, pos, store)
        if tk is A.EUn:
            v = self.eval(t.e, env, pos, store)
            return self._chk(-v)
        raise AionError("term_unknown", type(t).__name__)

    def _ctor_via_imports(self, name, store):
        tgt = self._resolve_import(store, name)
        if tgt is not None and tgt[1] == "ctor":
            return VAdt(name, ())
        raise AionError("unbound_var", name)

    def _resolve_import(self, store, name):
        for im in store.module.imports:
            if name not in im.names:
                continue
            s2 = self.program.stores.get(im.mod)
            if s2 is None:
                continue
            if name in s2.def_bodies:
                return (s2, "def")
            if name in s2.ctors:
                return (s2, "ctor")
        return None

    def _is_imported_builtin(self, store, name):
        for im in store.module.imports:
            if name in im.names and im.mod == STD_MODULE:
                return True
        return False

    def eval_call(self, t: A.ECall, env, pos, store):
        args = [self.eval(a, env, pos, store) for a in t.args]
        fn = t.fn
        if isinstance(fn, A.EVar):
            name = fn.name
            v = env.lookup(name)
            if v is not None:
                return self.call_value(v, args)
            if name in store.ctors:
                return VAdt(name, tuple(args))
            if name in store.def_bodies:
                return self.run_def(store, name, args)
            tgt = self._resolve_import(store, name)
            if tgt is not None:
                s2, kind = tgt
                if kind == "def":
                    return self.run_def(s2, name, args)
                return VAdt(name, tuple(args))
            if self._is_imported_builtin(store, name):
                return self.builtin(name, args, store)
            raise AionError("unbound_var", name)
        if isinstance(fn, A.EHash):
            entry = self.program.defhash_index.get(fn.h)
            if entry is None:
                raise AionError("hash_unknown", f"#{fn.h}")
            return self.run_def(self.program.stores[entry[0]], entry[1], args)
        v = self.eval(fn, env, pos, store)
        return self.call_value(v, args)

    def builtin(self, name, args, store):
        eff = BUILTIN_EFFECTS.get(name, frozenset())
        missing = eff - self.caps
        if missing:
            raise AionError("capability_denied", f"efecto {sorted(missing)[0]} sin capacidad en {store.name}")
        if name == "agent_eval":
            return self.bi_agent_eval(store, args)
        impl = IMPLS.get(name)
        if impl is None:
            raise AionError("unknown_builtin", name)
        try:
            return impl(self, store, args)
        except AionError:
            raise
        except ValueError as ex:
            raise AionError(str(ex))

    def bi_agent_eval(self, store, args):
        name, argvals, budget = args[0], list(args[1]), args[2]
        if name not in store.def_bodies:
            raise AionError("unknown_child", name)
        if store.def_types[name].type.effs:
            raise AionError("child_not_pure", name)
        child = Evaluator(self.program, store, steps_limit=int(budget))
        try:
            v = child.run_def(store, name, argvals)
            return VAdt("Ok", (v,))
        except BudgetExceeded:
            return VAdt("Err", ("budget_exceeded",))
        except AionError as ex:
            return VAdt("Err", (f"trap:{ex.code}",))

    def eval_bin(self, t: A.EBin, env, pos, store):
        l = self.eval(t.l, env, pos, store)
        r = self.eval(t.r, env, pos, store)
        op = t.op
        if op == "+":
            return self._chk(l + r)
        if op == "-":
            return self._chk(l - r)
        if op == "*":
            return self._chk(l * r)
        if op == "/":
            if r == 0:
                raise AionError("div_by_zero")
            q = abs(l) // abs(r)
            return self._chk(-q if (l < 0) != (r < 0) else q)
        if op == "==":
            return self.values_eq(l, r)
        if op == "!=":
            return not self.values_eq(l, r)
        if op == "<":
            return l < r
        if op == ">":
            return l > r
        if op == "<=":
            return l <= r
        if op == ">=":
            return l >= r
        if op == "&&":
            return l and r
        if op == "||":
            return l or r
        raise AionError("op_unknown", op)

    # -- patrones
    def match_pat(self, p: A.Pat, v, b: dict) -> bool:
        tk = type(p)
        if tk is A.PInt:
            return isinstance(v, int) and not isinstance(v, bool) and v == p.v
        if tk is A.PFloat:
            return isinstance(v, float) and v == p.v
        if tk is A.PStr:
            return isinstance(v, str) and v == p.v
        if tk is A.PBool:
            return isinstance(v, bool) and v == p.v
        if tk is A.PWild:
            return True
        if tk is A.PVar:
            b[p.name] = v
            return True
        if tk is A.PTuple:
            if not isinstance(v, tuple) or len(v) != len(p.pats):
                return False
            return all(self.match_pat(sp, sv, b) for sp, sv in zip(p.pats, v))
        if tk is A.PConstr:
            if not isinstance(v, VAdt) or v.tag != p.name or len(v.fields) != len(p.pats):
                return False
            return all(self.match_pat(sp, sv, b) for sp, sv in zip(p.pats, v.fields))
        raise AionError("pat_unknown", type(p).__name__)


# ---------------------------------------------------------------- fachada

def compile_and_run(source: str, sources: dict, fn: str, args: list, steps: int = DEFAULT_STEPS):
    """Compila el módulo de `source` (con sus fuentes) y ejecuta fn(args)."""
    mod = parse(source)
    prog = Program(sources)
    store = prog.load(mod.name)
    ev = Evaluator(prog, store, steps)
    v = ev.run_def(store, fn, args)
    return ev, v
