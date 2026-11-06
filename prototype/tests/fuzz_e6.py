"""E6 — fuzzing de equivalencia T↔B sobre S aleatorios.

Genera módulos aleatorios bien formados (sintácticamente; no requiere tipar)
y verifica: S → B → S' con S == S', y S → T_canónica → parse → S'' con S == S''.
Resultados crudos → experiments/E6/results.json (regla: ningún número sin script+log).
"""
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from aioncore import ast as A
from aioncore import cbor as CB
from aioncore import serial
from aioncore.lexer import LexError
from aioncore.parser import parse, ParseError

NAMES = ["f", "g", "h", "k", "m", "n", "p", "q", "u", "v", "w", "z"]
SAFE_STRS = ["", "a", "hola mundo", "linea\\n?", "comilla\"?", "tab\\t?", "ñandú ✓", "0x00"]

# nombres legales de prueba (el parser acepta letras/dígitos/_)
RND_NAMES = ["x", "y_2", "zz9", "Q", "campo_largo_" + "a" * 30]


def rnd_name(r):
    return r.choice(RND_NAMES)


def rnd_type(r, depth=0):
    # nota: TVar suelto NO es expresable en T v0.1 (solo parámetros de 'typ'
    # e internos de inferencia) — el generador no lo produce.
    c = r.randrange(9 if depth < 2 else 5)
    if c == 0:
        return A.I64
    if c == 1:
        return A.F64
    if c == 2:
        return A.BOOL
    if c == 3:
        return A.STR
    if c == 4:
        return A.UNIT
    if c == 6:
        return A.TList(rnd_type(r, depth + 1))
    if c == 7:
        # T v0.1: tuplas de aridad ≥2 (la de 1 no es expresable; 0 = unit)
        return A.TTuple(tuple(rnd_type(r, depth + 1) for _ in range(r.randrange(2, 4))))
    if c == 8:
        return A.TAdt(r.choice(["Result", "Par", "Arbol"]), tuple(rnd_type(r, depth + 1) for _ in range(r.randrange(0, 2))))
    return A.TFun(tuple(rnd_type(r, depth + 1) for _ in range(r.randrange(0, 2))),
                  rnd_type(r, depth + 1), frozenset(r.sample(["io", "net", "x1"], r.randrange(3))))


def rnd_float(r):
    while True:  # T v0.1: literales sin exponente (\\d+\\.\\d+) — filtrar notación 'e'
        v = r.uniform(-1e9, 1e9)
        if v == v and abs(v) != float("inf") and "e" not in repr(v):
            return v


def rnd_pat(r, depth=0):
    c = r.randrange(8 if depth < 2 else 6)
    if c == 0:
        return A.PInt(r.randrange(-2**40, 2**40))
    if c == 1:
        return A.PFloat(rnd_float(r))
    if c == 2:
        return A.PStr(r.choice(SAFE_STRS))
    if c == 3:
        return A.PBool(r.random() < 0.5)
    if c == 4:
        return A.PWild()
    if c == 5:
        return A.PVar(rnd_name(r))
    if c == 6:
        return A.PConstr(r.choice(["Ok", "Err", "Nada"]),
                         tuple(rnd_pat(r, depth + 1) for _ in range(r.randrange(0, 3))))
    return A.PTuple(tuple(rnd_pat(r, depth + 1) for _ in range(2)))


def rnd_term(r, depth=0):
    c = r.randrange(17 if depth < 3 else 7)
    if c == 0:
        return A.EInt(r.randrange(-2**40, 2**40))
    if c == 1:
        return A.EFloat(rnd_float(r))
    if c == 2:
        return A.EStr(r.choice(SAFE_STRS))
    if c == 3:
        return A.EBool(r.random() < 0.5)
    if c == 4:
        return A.EUnit()
    if c == 5:
        return A.EVar(rnd_name(r))
    if c == 6:
        return A.EPos(r.randrange(1, 4))
    if c == 7:
        return A.ETuple(tuple(rnd_term(r, depth + 1) for _ in range(r.randrange(2, 4))))
    if c == 8:
        return A.EList(tuple(rnd_term(r, depth + 1) for _ in range(r.randrange(0, 4))))
    if c == 9:
        return A.ECall(A.EVar(r.choice(NAMES)),
                       tuple(rnd_term(r, depth + 1) for _ in range(r.randrange(0, 3))))
    if c == 10:
        return A.ELambda(tuple(rnd_name(r) for _ in range(r.randrange(1, 3))), rnd_term(r, depth + 1))
    if c == 11:
        return A.ELet("%" + str(r.randrange(1, 4)), rnd_term(r, depth + 1), rnd_term(r, depth + 1))
    if c == 12:
        return A.EIf(rnd_term(r, depth + 1), rnd_term(r, depth + 1), rnd_term(r, depth + 1))
    if c == 13:
        return A.EMatch(rnd_term(r, depth + 1),
                        tuple((rnd_pat(r, depth + 1), rnd_term(r, depth + 1)) for _ in range(r.randrange(1, 3))))
    if c == 14:
        return A.EBin(r.choice(["+", "-", "*", "/", "==", "!=", "<", ">", "<=", ">=", "&&", "||"]),
                      rnd_term(r, depth + 1), rnd_term(r, depth + 1))
    if c == 15:
        return A.EUn("-", rnd_term(r, depth + 1))
    return A.EHash("%08x" % r.randrange(2**32))


def rnd_meta(r, depth=0):
    c = r.randrange(6)
    if c == 0:
        return r.randrange(-2**40, 2**40)
    if c == 1:
        return rnd_float(r)
    if c == 2:
        return r.choice(SAFE_STRS)
    if c == 3:
        return r.random() < 0.5
    if c == 4 and depth < 2:
        return [rnd_meta(r, depth + 1) for _ in range(r.randrange(0, 4))]
    if depth < 2:
        return {f"k{i}": rnd_meta(r, depth + 1) for i in range(r.randrange(0, 4))}
    return None


def norm(t):
    """S canónico: pliega EUn('-', literal) → literal negativo (el parser lo hace
    al reparsear; el generador debe producir la misma forma canónica)."""
    if isinstance(t, A.EUn) and t.op == "-":
        e = norm(t.e)
        if isinstance(e, A.EInt):
            return A.EInt(-e.v)
        if isinstance(e, A.EFloat):
            return A.EFloat(-e.v)
        return A.EUn("-", e)
    if isinstance(t, A.ETuple):
        return A.ETuple(tuple(norm(x) for x in t.items))
    if isinstance(t, A.EList):
        return A.EList(tuple(norm(x) for x in t.items))
    if isinstance(t, A.ECall):
        return A.ECall(norm(t.fn), tuple(norm(a) for a in t.args))
    if isinstance(t, A.ELambda):
        return A.ELambda(t.params, norm(t.body))
    if isinstance(t, A.ELet):
        return A.ELet(t.name, norm(t.init), norm(t.body))
    if isinstance(t, A.EIf):
        return A.EIf(norm(t.c), norm(t.t), norm(t.e))
    if isinstance(t, A.EMatch):
        return A.EMatch(norm(t.scrut),
                        tuple((p, norm(e)) for p, e in t.cases))
    if isinstance(t, A.EBin):
        return A.EBin(t.op, norm(t.l), norm(t.r))
    return t


def rnd_module(r, seed) -> A.Module:
    types = []
    for i in range(r.randrange(0, 3)):
        variants = tuple(sorted(((f"C{j}", tuple(rnd_type(r) for _ in range(r.randrange(0, 3))))
                                 for j in range(r.randrange(1, 3))), key=lambda v: v[0]))
        types.append(A.TypeDecl(f"T{i}", (), variants))
    types.sort(key=lambda t: t.name)
    defs = []
    for i in range(r.randrange(1, 4)):
        params = tuple(rnd_type(r) for _ in range(r.randrange(0, 3)))
        defs.append(A.Def(f"d{i}", A.TFun(params, rnd_type(r), frozenset(r.sample(["io", "x1"], r.randrange(3)))),
                          norm(rnd_term(r))))
    defs.sort(key=lambda d: d.name)
    imports = (A.Import("std/core", 1, ("add",), None) if r.random() < 0.5
               else A.Import("std/core", 1, ("add",), "%032x" % r.randrange(2**128)),)
    return A.Module(1, "ex/fuzz", None, imports,
                    frozenset(r.sample(["io", "net", "x1"], r.randrange(4))),
                    tuple(rnd_meta(r) for _ in range(r.randrange(0, 3))),
                    tuple(types), tuple(defs))


def main(n=100_000, seed=20261106):
    r = random.Random(seed)
    t0 = time.time()
    fails = []
    for i in range(n):
        m = rnd_module(r, i)
        # E6a: S → B → S'
        b = CB.encode(serial.module_to_b(m))
        m2 = serial.b_to_module(CB.decode(b))
        if m2 != m:
            fails.append({"i": i, "kind": "B", "seed": seed})
            if len(fails) > 10:
                break
        # E6b: S → T → S''
        try:
            t = A.module(m)
            m3 = parse(t)
        except (ParseError, LexError) as ex:
            fails.append({"i": i, "kind": "T-print", "err": str(ex)[:200]})
            if len(fails) > 10:
                break
            continue
        if m3 != m:
            fails.append({"i": i, "kind": "T", "seed": seed})
            if len(fails) > 10:
                break
    dt = time.time() - t0
    results = {
        "experiment": "E6",
        "n_iterations": n,
        "seed": seed,
        "duration_s": round(dt, 2),
        "failures": fails,
        "verdict": "PASS" if not fails else "FAIL",
        "date": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "note": "round-trip B y T sobre módulos aleatorios; fallo = pérdida de equivalencia",
    }
    out = Path(__file__).parents[2] / "experiments" / "E6"
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0 if not fails else 1


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    sys.exit(main(n))
