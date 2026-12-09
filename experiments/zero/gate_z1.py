"""GATE Z1 (ADR-014): el protocolo de ops JSON ZERO debe expresar y verificar
END-TO-END los artefactos del corpus real de E1 (generación) y E3 (modificación).

Simulación determinista de lo que un modelo habría de emitir (las ops se
derivan de las referencias validadas — el gate valida el PROTOCOLO, no la
cualidad del modelo; eso es E1/E3-model con credencial).

Ejecutar: python3 experiments/zero/gate_z1.py
Resultado: experiments/zero/results/gate_z1.json
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "prototype"))
sys.path.insert(0, str(REPO / "experiments" / "e15"))

from aioncore.parser import parse                      # noqa: E402
from aioncore.serial import def_hash                   # noqa: E402
from aionzero.store import HashStore                   # noqa: E402
from aionzero.ops import apply_ops                     # noqa: E402
from aionzero.units import module_to_units             # noqa: E402
from run_e1 import plain_eq                            # noqa: E402  (gradador validado)
import tasks_e1 as T1                                  # noqa: E402
import tasks_e3 as T3                                  # noqa: E402


def unit_for_def(src_module: str, name: str) -> str:
    """Fragmento (unidad) de una def concreta de un módulo."""
    m = parse(src_module)
    d = next(x for x in m.defs if x.name == name)
    from aionzero import units as U
    us = U.module_to_units(src_module)
    # la unidad i corresponde a m.defs[i] (mismo orden determinista)
    idx = [x.name for x in m.defs].index(name)
    return us[idx]


def grade_e1():
    rows = []
    for t in T1.TASKS:
        try:
            units = module_to_units(t.aion_ref)
            st = HashStore()
            r = apply_ops(st, [{"op": "add", "src": u} for u in units])
            if not r["ok"]:
                rows.append({"tid": t.tid, "ok": False, "err": r["error"]})
                continue
            h_by_name = {s["name"]: s["hash"] for s in st.available()}
            entry_h = h_by_name.get(t.entry)
            n_pass = n_tot = 0
            errs = []
            for args, exp in t.hidden_tests:
                n_tot += 1
                rc = apply_ops(st, [{"op": "call", "hash": entry_h, "args": args}])
                if rc["ok"] and plain_eq(rc["results"][0]["value"], exp):
                    n_pass += 1
                else:
                    errs.append({"args": args, "got": rc.get("results"), "err": rc.get("error")})
            rows.append({"tid": t.tid, "ok": n_pass == n_tot,
                         "pass": f"{n_pass}/{n_tot}", "errs": errs[:2]})
        except Exception as e:  # noqa: BLE001
            rows.append({"tid": t.tid, "ok": False, "err": f"{type(e).__name__}: {e}"})
    return rows


def derive_change_ops(base_src: str, new_src: str) -> list:
    """Ops que un modelo emitiría para transformar base → new (a nivel de
    unidad/def, por comparación de hashes — derivación determinista)."""
    base_defs = {d.name: d for d in parse(base_src).defs}
    new_defs = {d.name: d for d in parse(new_src).defs}
    ops = []
    for name, nd in new_defs.items():
        u = unit_for_def(new_src, name)
        if name not in base_defs:
            ops.append({"op": "add", "src": u})
        elif def_hash(base_defs[name]) != def_hash(nd):
            ops.append({"op": "replace", "hash": "#" + def_hash(base_defs[name]), "src": u})
    for name, bd in base_defs.items():
        if name not in new_defs:
            ops.append({"op": "remove", "hash": "#" + def_hash(bd)})
    return ops


def grade_e3():
    rows = []
    base_units = module_to_units(T3.BASE)
    for cr in T3.CHANGES:
        try:
            st = HashStore()
            r0 = apply_ops(st, [{"op": "add", "src": u} for u in base_units])
            if not r0["ok"]:
                rows.append({"cid": cr.cid, "ok": False, "err": r0["error"]})
                continue
            ops = derive_change_ops(T3.BASE, cr.new_source)
            r = apply_ops(st, ops)
            if not r["ok"]:
                rows.append({"cid": cr.cid, "ok": False, "n_ops": len(ops), "err": r["error"]})
                continue
            h_by_name = {s["name"]: s["hash"] for s in st.available()}
            n_pass = n_tot = 0
            errs = []
            for fn, args, exp in cr.new_tests:
                n_tot += 1
                h = h_by_name.get(fn)
                if h is None:
                    errs.append({"fn": fn, "err": "no existe tras el cambio"})
                    continue
                rc = apply_ops(st, [{"op": "call", "hash": h, "args": args}])
                if rc["ok"] and plain_eq(rc["results"][0]["value"], exp):
                    n_pass += 1
                else:
                    errs.append({"fn": fn, "args": args, "err": rc.get("error") or
                                 rc["results"][0].get("value")})
            rows.append({"cid": cr.cid, "kind": cr.kind, "ok": n_pass == n_tot,
                         "n_ops": len(ops), "pass": f"{n_pass}/{n_tot}", "errs": errs[:2]})
        except Exception as e:  # noqa: BLE001
            rows.append({"cid": cr.cid, "ok": False, "err": f"{type(e).__name__}: {e}"})
    return rows


def main():
    e1 = grade_e1()
    e3 = grade_e3()
    ok_e1 = all(r["ok"] for r in e1)
    ok_e3 = all(r["ok"] for r in e3)
    verdict = "PASS" if ok_e1 and ok_e3 else "FAIL"
    out = {"gate": "Z1", "verdict": verdict, "e1_generation": e1, "e3_modification": e3,
           "note": ("ops derivadas determinísticamente de las referencias validadas; "
                    "el gate verifica el PROTOCOLO end-to-end (add/replace/remove/call "
                    "+ typecheck cumulativo + graduación por ejecución), no la calidad "
                    "del modelo (E1/E3-model pendientes de credencial)")}
    res_dir = HERE / "results"
    res_dir.mkdir(exist_ok=True)
    (res_dir / "gate_z1.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(json.dumps({"verdict": verdict,
                      "e1": [f"{r['tid']}:{r['ok']}" for r in e1],
                      "e3": [f"{r['cid']}:{r['ok']}({r.get('pass','?')})" for r in e3]},
                     indent=2, ensure_ascii=False))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
