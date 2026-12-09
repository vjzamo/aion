"""GATE Z5 (pre-registrado en ADR-014 / AION_ZERO_ARCHITECTURE §5):

    "Un modelo real emite ops válidas ≥80% sin reparación."

Umbral PRE-REGISTERADO antes de cualquier corrida (0,80; sin reparación —
el harness registra intento único: run_e1 rep="zero" y run_e3 arm∈{zero,delta}
guardan rec["ops_valid"] = el lote aplicó sin errores estructurados).

Este script es el INSTRUMENTO DE VEREDICTO: agrega ops_valid de
  - experiments/e15/results/e1_raw.jsonl   (rep == "zero")
  - experiments/e15/results/e3_model_raw.jsonl  (arm == "zero" | "delta")

Sin corridas de modelos → INCONCLUSO ("sin corridas"), JAMÁS fabrica datos
(mismo patrón de honestidad que aggregate.py para E1). Las líneas malformadas
se cuentan y reportan, no se descartan en silencio.

Ejecutar:
  python3 experiments/zero/gate_z5.py            # veredicto real → results/gate_z5.json
  python3 experiments/zero/gate_z5.py --selftest # prueba del INSTRUMENTO con
                                                 # datos sintéticos (stdout, sin fichero)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
E1_RAW = REPO / "experiments" / "e15" / "results" / "e1_raw.jsonl"
E3_RAW = REPO / "experiments" / "e15" / "results" / "e3_model_raw.jsonl"
OUT = HERE / "results" / "gate_z5.json"

THRESHOLD = 0.80  # pre-registrado: ≥80% ops válidas sin reparación


def _read_jsonl(path):
    """(registros_válidos, líneas_malformadas). Nunca lanza."""
    recs, malformed = [], 0
    if not path.exists():
        return recs, malformed
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            recs.append(json.loads(line))
        except json.JSONDecodeError:
            malformed += 1
    return recs, malformed


def collect():
    """Extrae (fuente, modelo, ops_valid) de las corridas de campaña reales."""
    rows, malformed = [], 0
    e1, m1 = _read_jsonl(E1_RAW)
    e3, m3 = _read_jsonl(E3_RAW)
    malformed += m1 + m3
    for r in e1:
        if r.get("rep") == "zero" and "ops_valid" in r:
            rows.append({"source": "E1", "model": r.get("model", "?"),
                         "valid": bool(r["ops_valid"])})
    for r in e3:
        if r.get("arm") in ("zero", "delta") and "ops_valid" in r:
            rows.append({"source": "E3", "model": r.get("model", "?"),
                         "valid": bool(r["ops_valid"])})
    return rows, malformed


def verdict(rows):
    """(veredicto, detalle) — umbral THRESHOLD sobre el total pooled."""
    n = len(rows)
    valid = sum(1 for r in rows if r["valid"])
    detail = {"n_records": n, "n_valid": valid,
              "rate": round(valid / n, 4) if n else None}
    for key in ("model", "source"):
        groups = {}
        for r in rows:
            g = groups.setdefault(r.get(key, "?"), {"n": 0, "valid": 0})
            g["n"] += 1
            g["valid"] += int(r["valid"])
        for g in groups.values():
            g["rate"] = round(g["valid"] / g["n"], 4)
        detail[f"by_{key}"] = groups
    if n == 0:
        return "INCONCLUSO", detail
    return ("PASS" if valid / n >= THRESHOLD else "FAIL"), detail


def selftest():
    """Prueba del INSTRUMENTO con datos sintéticos. NO escribe resultados:
    verifica la lógica del medidor (umbrales, bordes, sin-datos), nunca
    produce conclusiones experimentales."""
    cases = [
        ("sin_datos", [], "INCONCLUSO"),
        ("borde_exacto_80", [{"valid": i < 8} for i in range(10)], "PASS"),
        ("bajo_umbral_70", [{"valid": i < 7} for i in range(10)], "FAIL"),
        ("todo_valido", [{"valid": True} for _ in range(3)], "PASS"),
        ("todo_invalido", [{"valid": False} for _ in range(3)], "FAIL"),
    ]
    ok = True
    print("SELFTEST del instrumento Z5 (datos sintéticos — NO son resultados):")
    for name, rows, expect in cases:
        v, d = verdict(rows)
        good = v == expect
        ok &= good
        print(f"  {name:18s} → {v:10s} (esperado {expect}) {'OK' if good else 'FALLO'}"
              f"  n={d['n_records']} rate={d['rate']}")
    # tolerancia a líneas malformadas en la lectura
    recs, malformed = _read_jsonl(Path("/nonexistent.jsonl"))
    ok &= recs == [] and malformed == 0
    print(f"  lectura_fichero_ausente  → OK (sin lanzar)")
    # CONTRATO writer→reader: as_rec REAL de E1 + forma exacta del rec de E3
    # (run_e3.py:188-196). Detecta deriva si alguien cambia el shape de los
    # registros de campaña (defecto bloqueante post-campaña, verificado en
    # sesión 17 con sonda offline antes de pinearlo aquí).
    import types
    sys.path.insert(0, str(HERE.parent / "e15"))
    from run_e1 import as_rec
    prov = types.SimpleNamespace(name="p", model="m-test")
    tsk = types.SimpleNamespace(tid="C1", category="cat")
    comp = types.SimpleNamespace(tokens_in=1, tokens_out=1,
                                 tokens_in_source="provider", latency_s=0.0,
                                 cost_usd=0.0, dry_run=False,
                                 prompt_sha="a", response_sha="b")

    def _e1(rep, ov):
        r = as_rec(prov, tsk, rep, 0, comp, True, "")
        if ov is not None:
            r["ops_valid"] = ov
        return r

    def _e3(arm, ov):
        r = {"provider": "p", "model": "m-test", "cid": "C1", "arm": arm,
             "rep": 0, "ok": True, "error": "", "tokens_in": 1, "tokens_out": 1,
             "latency_s": 0.0, "cost_usd": 0.0, "ts": "t"}
        if ov is not None:
            r["ops_valid"] = ov
        return r

    files = {"e1": [_e1("zero", True), _e1("python", None), _e1("zero", False)],
             "e3": [_e3("zero", True), _e3("delta", False), _e3("regen", None)]}
    orig_read = globals()["_read_jsonl"]

    def _fake_read(path):
        name = Path(path).name
        for k, v in files.items():
            if name == {"e1": "e1_raw.jsonl", "e3": "e3_model_raw.jsonl"}[k]:
                return v, 0
        return [], 0

    globals()["_read_jsonl"] = _fake_read
    try:
        rows, _ = collect()
        got = {(r["source"], r["model"], r["valid"]) for r in rows}
        want = {("E1", "m-test", True), ("E1", "m-test", False),
                ("E3", "m-test", True), ("E3", "m-test", False)}
        v, _d = verdict(rows)
        good = rows is not None and len(rows) == 4 and got == want and v == "FAIL"
    finally:
        globals()["_read_jsonl"] = orig_read
    ok &= good
    print(f"  contrato_writer_reader → {'OK' if good else 'FALLO'} "
          f"(4 filas exactas, python/regen/diff excluidos, 2/4→FAIL)")
    print("SELFTEST:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    if "--selftest" in sys.argv:
        return selftest()
    rows, malformed = collect()
    v, detail = verdict(rows)
    out = {"gate": "Z5", "verdict": v, "threshold": THRESHOLD,
           "malformed_lines": malformed, **detail,
           "note": ("instrumento de veredicto pre-registrado; ops_valid lo "
                    "registran las corridas de campaña (E1 rep=zero, E3 "
                    "arm=zero/delta, intento único sin reparación). Sin "
                    "corridas de modelos el veredicto es INCONCLUSO — no se "
                    "fabrican resultados.")}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())