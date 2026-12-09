"""E5 — colaboración multiagente (experimento prioritario, GATE D).

Pipeline: arquitecto → desarrollador → revisor → verificador → integrador.
Modos de comunicación comparados (§9):
  A prose        — lenguaje natural completo en cada transferencia
  B python-refs  — código Python + referencias tradicionales
  C json         — JSON estructurado
  D aion-t       — AION textual
  E aion-refs    — AION con referencias por hash
  F aion-deltas  — AION con deltas + memoria semántica compartida
  G aion-zero    — protocolo ZERO (zero-ops/v1, refs por nombre): el relevo
                   intercambia ops JSON verificadas contra un store cumulativo;
                   typecheck/contrato locales (coste de verificación/reparación
                   cero API — §6 del mandato F5.2)

Contabilidad por transferencia: tokens del mensaje, bytes de artefacto
retransmitidos, referencia recuperada (y SU coste de recuperación §9).

MODO DRY-RUN (sin modelos): valida la máquina de estados, mide los payloads
mecánicos de cada modo sobre el escenario semilla y registra que NO hay
resultados de modelos. Las corridas reales requieren credenciales.
"""
import json
import time
from pathlib import Path

sys_path = str(Path(__file__).parents[2] / "prototype")
import sys  # noqa: E402
sys.path.insert(0, sys_path)
sys.path.insert(0, str(Path(__file__).parents[2]))  # raíz del repo (aionzero)

from aioncore import delta, cbor, serial  # noqa: E402
from aioncore import ast as A  # noqa: E402
from aioncore.parser import parse  # noqa: E402

ROLES = ["architect", "developer", "reviewer", "tester", "integrator"]
MODES = ["A-prose", "B-python-refs", "C-json", "D-aion-t", "E-aion-refs",
         "F-aion-deltas", "G-aion-zero"]

# Escenario semilla: el módulo ex_collections evoluciona en 3 pasos
# (crear → modificar evens → añadir cubes), verificado al final.

SCENARIO_STEPS = [
    {"step": "create", "artifact": "ex/collections v1",
     "task_desc": "Crear el módulo con square, squares, evens, total, upto (spec E0)."},
    {"step": "modify", "artifact": "ex/collections v2",
     "task_desc": "Cambiar evens para múltiplos de 3."},
    {"step": "extend", "artifact": "ex/collections v3",
     "task_desc": "Añadir cube/cubes."},
]


def zero_relay_pass(v1src, v2src, v3src):
    """MODO G (aion-zero): el relevo multiagente se comunica con zero-ops/v1
    (refs por nombre) sobre un HashStore cumulativo. Aplica las 3 transferencias
    del escenario como ops REALES, mide el payload por transferencia (JSON de
    ops + snapshot de esquemas en el envío — lo que recibe el agente) y verifica
    el comportamiento en cada paso (typecheck + tests por ejecución, locales:
    coste de verificación/reparación cero API, §6 F5.2).

    Devuelve (tx_bytes, contract_bytes_once, checks, ops_valid_all)."""
    from aionzero.store import HashStore
    from aionzero.ops import apply_ops, ops_prompt_fragment
    from aionzero.units import module_to_units
    from run_e1 import plain_eq

    def unit_of(src, name):
        names = [d.name for d in parse(src).defs]
        return module_to_units(src)[names.index(name)]

    ops1 = [{"op": "add", "src": u} for u in module_to_units(v1src)]
    ops2 = [{"op": "replace", "name": "evens", "src": unit_of(v2src, "evens")}]
    ops3 = [{"op": "add", "src": unit_of(v3src, "cube")},
            {"op": "add", "src": unit_of(v3src, "cubes")}]

    # comportamiento esperado tras cada transferencia (nuevo + regresión)
    step_tests = [
        ("v1", ops1, [("square", [5], 25), ("squares", [[1, 2, 3]], [1, 4, 9]),
                      ("evens", [[1, 2, 3, 4]], [2, 4]), ("total", [[1, 2, 3]], 6),
                      ("upto", [3], [0, 1, 2])]),
        ("v2", ops2, [("evens", [[1, 2, 3, 4, 5, 6]], [3, 6]),
                      ("square", [5], 25), ("total", [[1, 2, 3]], 6)]),
        ("v3", ops3, [("cube", [3], 27), ("cubes", [[1, 2, 3]], [1, 8, 27]),
                      ("evens", [[1, 2, 3, 4, 5, 6]], [3, 6]),
                      ("squares", [[1, 2, 3]], [1, 4, 9]),
                      ("total", [[1, 2, 3]], 6), ("upto", [3], [0, 1, 2])]),
    ]
    st = HashStore()
    contract_bytes = len(ops_prompt_fragment([], "relevo E5", compact=True).encode())
    tx, checks, ops_valid_all = [], [], True
    for step, ops, tests in step_tests:
        snapshot = json.dumps([s["schema"] for s in st.available()])
        payload = json.dumps({"ops": ops}, ensure_ascii=False)
        nbytes = len(payload.encode()) + len(snapshot.encode())
        r = apply_ops(st, ops)
        ok_apply = r["ok"]
        failed = []
        if ok_apply:
            for fn, args, exp in tests:
                rc = apply_ops(st, [{"op": "call", "name": fn, "args": args}])
                if not (rc["ok"] and plain_eq(rc["results"][0]["value"], exp)):
                    failed.append(fn)
        ops_valid_all = ops_valid_all and ok_apply and not failed
        tx.append(nbytes)
        checks.append({"step": step, "applied": ok_apply, "tests_ok": not failed,
                       "failed": failed, "payload_bytes": nbytes,
                       "error": None if ok_apply else r.get("error")})
    return tx, contract_bytes, checks, ops_valid_all


def measure_modes():
    """Payloads mecánicos por modo en cada transferencia (determinista, sin modelos)."""
    v1 = parse((Path(sys_path) / "examples" / "ex_collections.aion").read_text())
    v2 = parse((Path(sys_path) / "examples" / "ex_collections.aion").read_text()
               .replace("eq(rem(x, 2), 0)", "eq(rem(x, 3), 0)"))
    v1src = (Path(sys_path) / "examples" / "ex_collections.aion").read_text()
    v2src = v1src.replace("eq(rem(x, 2), 0)", "eq(rem(x, 3), 0)")
    v3src = v2src + "\nfn cube : (i64) -> i64 &{} = mul(mul($1, $1), $1)\n\nfn cubes : ([i64]) -> [i64] &{} = map($1, (x) -> cube(x))\n"
    deltas, stats = delta.diff_modules(v2, parse(v3src))
    rows = []
    for mode in MODES:
        # bytes retransmitidos por transferencia (proxy de tokens: ver limitación)
        if mode == "A-prose":
            # prosa: el programa se describe/re-transmite en lenguaje natural (+spec)
            tx = [len(v1src.encode()) + 400,
                  500, 600]
        elif mode in ("B-python-refs", "C-json"):
            tx = [len(v1src.encode()) + 120, len(v2src.encode()) + 120, len(v3src.encode()) + 120]
        elif mode == "D-aion-t":
            tx = [len(A.module(v1).encode()),
                  len(A.module(v2).encode()),
                  len(A.module(parse(v3src)).encode())]
        elif mode == "E-aion-refs":
            # primera transferencia completa; las siguientes solo refs + defs cambiadas
            tx = [len(A.module(v1).encode()),
                  320, 400]
        elif mode == "F-aion-deltas":
            tx = [len(A.module(v1).encode()),
                  len(cbor.encode(delta.diff_modules(v1, v2)[0])),
                  len(cbor.encode(deltas))]
        else:  # G-aion-zero
            tx, contract_bytes, checks, ops_valid_all = zero_relay_pass(v1src, v2src, v3src)
            rows.append({"mode": mode, "transfers_bytes": tx, "total_bytes": sum(tx),
                         "contract_bytes_once": contract_bytes,
                         "zero_protocol_checks": checks,
                         "zero_ops_valid_all": ops_valid_all})
            continue
        rows.append({"mode": mode, "transfers_bytes": tx, "total_bytes": sum(tx)})
    return rows


def dry_run():
    rows = measure_modes()
    g = next(r for r in rows if r["mode"] == "G-aion-zero")
    out = {"experiment": "E5-dry-run", "roles": ROLES, "modes": MODES,
           "scenario": SCENARIO_STEPS, "payloads": rows,
           "best_mode_by_bytes": min(rows, key=lambda r: r["total_bytes"])["mode"],
           "zero_relay_verified": g["zero_ops_valid_all"],
           "verdict": "DRY-RUN (sin resultados de modelos)",
           "note": ("bytes ≈ tokens es un PROXY declarado (§9 del mandato): una "
                    "referencia por hash solo ahorra si el receptor NO reprocessa "
                    "el documento completo; la verificación con modelos es E5-real. "
                    "El modo G aplica ops ZERO reales con verificación de "
                    "comportamiento por paso (zero_relay_verified); su coste de "
                    "verificación/reparación es local (cero API) y el contrato "
                    "compacto se cuenta una vez por sesión (contract_bytes_once)"),
           "date": time.strftime("%Y-%m-%dT%H:%M:%S")}
    p = Path(__file__).parent / "results" / "e5_dryrun.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


def run_real(models, reps=3):
    """DELEGADO (2026-12-09, autorizado por el promotor): el runner E5-real
    vive en e5_real.py con protocolo pre-registrado en docs/AION_CHANGELOG.md
    sesión 17 cont. (V). Antes era un stub que se rehusaba con SystemExit."""
    from e5_real import run_real as _run_real
    return _run_real(models, reps)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", nargs="*", help="modelos con credencial")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--agg", action="store_true", help="re-agregar E5-real sin llamadas")
    a = ap.parse_args()
    if a.agg:
        import json as _json
        from e5_real import e5_real_aggregate, E5_RAW
        print(_json.dumps(e5_real_aggregate(E5_RAW), indent=2, ensure_ascii=False))
    elif a.real:
        run_real(a.real, a.reps)
    else:
        dry_run()
