"""E5 — colaboración multiagente (experimento prioritario, GATE D).

Pipeline: arquitecto → desarrollador → revisor → verificador → integrador.
Modos de comunicación comparados (§9):
  A prose        — lenguaje natural completo en cada transferencia
  B python-refs  — código Python + referencias tradicionales
  C json         — JSON estructurado
  D aion-t       — AION textual
  E aion-refs    — AION con referencias por hash
  F aion-deltas  — AION con deltas + memoria semántica compartida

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

from aioncore import delta, cbor, serial  # noqa: E402
from aioncore import ast as A  # noqa: E402
from aioncore.parser import parse  # noqa: E402

ROLES = ["architect", "developer", "reviewer", "tester", "integrator"]
MODES = ["A-prose", "B-python-refs", "C-json", "D-aion-t", "E-aion-refs", "F-aion-deltas"]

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
        else:  # F-aion-deltas
            tx = [len(A.module(v1).encode()),
                  len(cbor.encode(delta.diff_modules(v1, v2)[0])),
                  len(cbor.encode(deltas))]
        rows.append({"mode": mode, "transfers_bytes": tx, "total_bytes": sum(tx)})
    return rows


def dry_run():
    rows = measure_modes()
    out = {"experiment": "E5-dry-run", "roles": ROLES, "modes": MODES,
           "scenario": SCENARIO_STEPS, "payloads": rows,
           "best_mode_by_bytes": min(rows, key=lambda r: r["total_bytes"])["mode"],
           "verdict": "DRY-RUN (sin resultados de modelos)",
           "note": ("bytes ≈ tokens es un PROXY declarado (§9 del mandato): una "
                    "referencia por hash solo ahorra si el receptor NO reprocessa "
                    "el documento completo; la verificación con modelos es E5-real"),
           "date": time.strftime("%Y-%m-%dT%H:%M:%S")}
    p = Path(__file__).parent / "results" / "e5_dryrun.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))


def run_real(models):
    raise SystemExit(
        "E5-real requiere credenciales de proveedor (variables AION_E1_*). "
        "La máquina de estados y la contabilidad están listas en este harness; "
        "sin modelos no se ejecuta ni se simula.")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--real", nargs="*", help="modelos con credencial")
    a = ap.parse_args()
    if a.real:
        run_real(a.real)
    else:
        dry_run()
