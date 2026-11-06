"""Verificación diferencial SEMÁNTICA Python↔Rust: para los 29 módulos
tipados, compara (1) hash del esquema inferido/declarado de cada definición,
(2) resultados de los tests meta renderizados canónicamente.
El typechecker Rust v0.4-checker cubre el subconjunto anotado (los 29)."""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "prototype"))
RS = ROOT / "prototype-rs" / "target" / "release" / "proto-rs"

from aioncore import cbor, serial  # noqa: E402
from aioncore.interp import Program, Evaluator, VAdt  # noqa: E402
from aioncore.parser import parse  # noqa: E402


def j2v(j):
    if isinstance(j, dict):
        if "$c" in j:
            return VAdt(j["$c"][0], tuple(j2v(x) for x in j["$c"][1]))
        raise ValueError(j)
    if isinstance(j, list):
        return [j2v(x) for x in j]
    return j


def render(v, ev):
    """Render nativo-JSON: coincide con render_value del puerto Rust."""
    if isinstance(v, bool):
        return v
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return v
    if isinstance(v, str):
        return v
    if v is None:
        return "()"
    if isinstance(v, (tuple, list)):
        return [render(x, ev) for x in v]
    if isinstance(v, VAdt):
        return {"$c": [v.tag, [render(x, ev) for x in v.fields]]}
    raise ValueError(type(v))


def schema_hash(ttype):
    return hashlib.sha256(cbor.encode([serial.type_to_b(ttype, {})])).hexdigest()


def main():
    files = [f for f in sorted((ROOT / "prototype" / "examples").rglob("*.aion"))
             if f.name != "ex_arith_v2.aion"]  # v1/v2 comparten @mod: barrido sobre v1
    all_sources = {parse(f.read_text(encoding="utf-8")).name: f.read_text(encoding="utf-8")
                   for f in sorted((ROOT / "prototype" / "examples").rglob("*.aion"))}
    results, mismatches = [], []
    t0 = time.time()
    for f in files:
        src = f.read_text(encoding="utf-8")
        m = parse(src)
        all_sources[m.name] = src  # el fichero actual gana la colisión
        prog = Program(all_sources)
        store = prog.load(m.name)
        ev = Evaluator(prog, store)
        exp_schemas = {d.name: schema_hash(d.ttype) for d in m.defs}
        exp_tests = []
        for meta in m.meta:
            for tc in meta.get("tests", []):
                v = ev.run_def(store, tc["call"], [j2v(a) for a in tc["args"]])
                exp_tests.append({"call": tc["call"],
                                  "pass": ev.values_eq(v, j2v(tc["expect"])),
                                  "result": render(v, ev)})
        rs = subprocess.run([str(RS), "check", str(f), str(f.parent)],
                            capture_output=True, text=True)
        got = json.loads(rs.stdout)
        row = {"file": str(f.relative_to(ROOT / "prototype" / "examples"))}
        ok = True
        if got["module_hash"] != store.hash:
            ok = False
            row["module_hash"] = [store.hash[:16], got["module_hash"][:16]]
        for name, h in got["schemas"].items():
            if exp_schemas.get(name) != h:
                ok = False
                row.setdefault("schemas", []).append(name)
        if len(got["tests"]) != len(exp_tests):
            ok = False
            row["n_tests"] = [len(exp_tests), len(got["tests"])]
        else:
            for e, g in zip(exp_tests, got["tests"]):
                if e["call"] != g["call"] or e["pass"] != g["pass"] or e["result"] != g["result"]:
                    ok = False
                    row.setdefault("tests", []).append([e, g])
        row["ok"] = ok
        if not ok:
            mismatches.append(row)
        results.append(row)
    out = {
        "experiment": "differential-semantic-python-rust",
        "n_modules": len(files),
        "duration_s": round(time.time() - t0, 1),
        "n_mismatches": len(mismatches),
        "verdict": "PASS" if not mismatches else "FAIL",
        "mismatches": mismatches[:20],
        "date": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "note": "conformance semántica: esquemas por hash + resultados de tests meta, "
                "dos implementaciones independientes (subconjunto anotado en el checker Rust v0.4)",
    }
    (Path(__file__).parent / "semantic_results.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("n_modules", "verdict", "n_mismatches", "duration_s")},
                     indent=2))
    for m in mismatches[:6]:
        print("  MISMATCH:", json.dumps(m, ensure_ascii=False)[:180])


if __name__ == "__main__":
    main()
