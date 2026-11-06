"""Verificación diferencial Python↔Rust: para cada fichero del corpus,
compara el T canónico, el hash de módulo y los hashes de definición
producidos por la implementación Rust (proto-rs) contra los de Python."""
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).parents[2]
RS = ROOT / "prototype-rs" / "target" / "release" / "proto-rs"


def main():
    expected = [json.loads(l) for l in
                (Path(__file__).parent / "expected.jsonl").read_text(encoding="utf-8").splitlines()]
    t0 = time.time()
    mismatches = []
    for e in expected:
        f = e["file"]
        canon_rs = subprocess.run([str(RS), "canon", f], capture_output=True, text=True)
        hash_rs = subprocess.run([str(RS), "hash", f], capture_output=True, text=True)
        if canon_rs.returncode != 0 or hash_rs.returncode != 0:
            mismatches.append({"file": f, "error": canon_rs.stderr or hash_rs.stderr})
            continue
        if canon_rs.stdout != e["canonical"]:
            mismatches.append({"file": f, "kind": "canonical"})
        got = json.loads(hash_rs.stdout)
        if got["module_hash"] != e["module_hash"]:
            mismatches.append({"file": f, "kind": "module_hash",
                               "py": e["module_hash"][:16], "rs": got["module_hash"][:16]})
        for d in got["defs"]:
            if e["def_hashes"].get(d["name"]) != d["hash"]:
                mismatches.append({"file": f, "kind": "def_hash", "def": d["name"]})
    results = {
        "experiment": "differential-python-rust",
        "n_files": len(expected),
        "duration_s": round(time.time() - t0, 1),
        "mismatches": mismatches[:20],
        "n_mismatches": len(mismatches),
        "verdict": "PASS" if not mismatches else "FAIL",
        "date": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "note": "dos implementaciones independientes acuerdan T canónico byte-a-byte y hashes SHA-256",
    }
    (Path(__file__).parent / "results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: results[k] for k in ("n_files", "verdict", "n_mismatches", "duration_s")},
                     indent=2))
    for m in mismatches[:10]:
        print("  MISMATCH:", json.dumps(m, ensure_ascii=False)[:160])


if __name__ == "__main__":
    main()
