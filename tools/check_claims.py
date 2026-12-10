#!/usr/bin/env python3
"""Check the public claims of AION INTEROP against the real artifacts.

Every check exercises the artifact itself — the library, the MCP server over
stdio, a wheel built from the current source and installed in a clean venv,
the Rust port, the git history — instead of restating it. A check that cannot
run is reported as SKIP with the reason, and a SKIP is never counted as a pass.

Comparisons are exact and nothing is rewritten before comparing: a check that
normalises what varies cannot tell "identical" from "almost identical". Where
the defect being checked for is random (a per-process hash seed), the seeds are
fixed and made different, so the check fails every time the defect is present
and not just some of the time.

Usage:
    python3 tools/check_claims.py            # exit 0 = no check failed
    python3 tools/check_claims.py --strict   # a SKIP fails too (CI: nothing may be skipped)

What a pass means: the claim held on this machine, for the inputs exercised
here. It is not a proof, and it says nothing about adoption.
"""
import argparse
import ast
import json
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from aionzero import intake  # noqa: E402
from aionzero.intake import canonicalize, verify  # noqa: E402
from aionzero.test_intake import PROBE_TVAR_SRC  # noqa: E402

FROZEN_TAG = "aion-v0.4.0-exp"
FROZEN_PATHS = ["prototype/aioncore", "prototype-rs/src"]
E5_RAW = REPO / "experiments" / "e15" / "results" / "e5_real_raw.jsonl"
# Semillas de hash fijas. Medido ANTES del arreglo de intake._stable_ids: el
# mismo texto daba «[t137]» con la semilla 0 y «[t138]» con la 7.
SEED_A, SEED_B = "0", "7"

RESULTS = []


class Skip(Exception):
    """La comprobación no se puede ejecutar en este entorno."""


def claim(cid, title):
    def deco(fn):
        def wrapper():
            try:
                evidence = fn()
                RESULTS.append((cid, "PASS", title, evidence or ""))
            except Skip as exc:
                RESULTS.append((cid, "SKIP", title, str(exc)))
            except Exception as exc:  # noqa: BLE001 — una comprobación fallida es un resultado
                RESULTS.append((cid, "FAIL", title, f"{type(exc).__name__}: {exc}"[:300]))
        return wrapper
    return deco


def run(args, cwd=REPO, env=None):
    proc = subprocess.run(args, cwd=str(cwd), capture_output=True, text=True, env=env)
    assert proc.returncode == 0, f"{args[0]} failed: {(proc.stdout + proc.stderr)[-400:]}"
    return proc.stdout


def with_seed(seed):
    return dict(os.environ, PYTHONHASHSEED=seed)


def lib_verdicts(texts, seed):
    """[verify(t), canonicalize(t)] para cada texto, desde un intérprete nuevo
    con la semilla de hash fijada, como JSON ordenado."""
    code = ("import json, sys; sys.path.insert(0, sys.argv[1]);"
            "from aionzero.intake import verify, canonicalize;"
            "texts = json.loads(sys.argv[2]);"
            "print(json.dumps([[verify(t), canonicalize(t)] for t in texts],"
            " sort_keys=True, ensure_ascii=True))")
    return run([sys.executable, "-c", code, str(REPO), json.dumps(texts)], cwd="/", env=with_seed(seed))


def real_texts():
    if not E5_RAW.exists():
        return ["hola mundo", '{"a": 1, "b": [1.5, null]}', "def f():\n    return 1"]
    rows = [json.loads(line) for line in E5_RAW.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r["response_text"] for r in rows if r.get("response_text")]


def corpus_texts():
    """El corpus real (si está) precedido SIEMPRE por la sonda: sin ella, un
    entorno sin el corpus E5 compararía textos que nunca ejercen el caso
    inestable y la comprobación pasaría en vacío."""
    return [PROBE_TVAR_SRC] + real_texts()


def assert_probe_reaches_typechecker():
    err = verify(PROBE_TVAR_SRC).get("error") or {}
    assert err.get("code") == "aion-load" and "[t1]" in err.get("message", ""), \
        "la sonda ya no ejerce una variable de tipo del núcleo: el caso no es vacío"


def adversarial_inputs():
    rng = random.Random(20261210)
    fixed = [
        "", " ", "\x00", "\x1c\x1d\x1e\x1f", "\x00" * 10_000, "\ud800", 'x = "\ud800"',
        r'["\ud800"]', "[" * 100_000, '["a":' * 50_000, "]" * 100_000,
        "x = 1" + "+1" * 200_000, "x = " + "(" * 50_000 + ")" * 50_000,
        "@" * 6000 + "\ndef f(): pass", "```" * 50_000, "\\" * 100_000, '"' * 100_000,
        "{" * 50_000, "😀" * 30_000, "\u2028" * 30_000, "\u00a0\u3000",
        "a" * (intake.MAX_INPUT_CHARS + 1), "ñ" * 5_000_000,
        "#aion 1\n@mod m\nfn x : ( -> &{} = ", "fn x : ( -> &{} = ",
        "```json\n" + '{"a": 1, ' * 50_000 + "}\n```",
    ]
    alphabet = " \n\t\r\x00\x0b\x1c\"\\{}[]()`#=:@😀á\u2028\ud800éñ"
    randoms = ["".join(rng.choice(alphabet) for _ in range(rng.randint(1, 400))) for _ in range(400)]
    return fixed + randoms


# ------------------------------------------------------------------ C1 (I1)

@claim("C1", "verify() and canonicalize() never raise on artifact content (criterion I1), "
              "and never fabricate an identity for a rejected artifact")
def c1():
    inputs = adversarial_inputs()
    for text in inputs:
        for fn in (verify, canonicalize):
            verdict = fn(text)
            assert isinstance(verdict, dict) and isinstance(verdict.get("ok"), bool), "not a verdict"
            json.dumps(verdict)                                   # always serializable
            if not verdict["ok"]:
                assert "hash" not in verdict, f"rejected artifact carries a hash: {text[:40]!r}"
    return f"{len(inputs)} adversarial inputs × 2 functions"


# ------------------------------------------------------------- C2 (determinism)

@claim("C2", "The verdict is deterministic across processes: three fresh interpreters with "
              "DIFFERENT hash seeds give byte-identical JSON")
def c2():
    texts = corpus_texts()
    assert_probe_reaches_typechecker()
    outputs = {lib_verdicts(texts, seed) for seed in (SEED_A, SEED_B, "13")}
    assert len(outputs) == 1, f"{len(outputs)} different outputs"
    return f"{len(texts)} texts × verify + canonicalize × 3 seeds ({SEED_A}, {SEED_B}, 13)"


# ----------------------------------------------- C3 (no network, no dependencies)

NETWORK_MODULES = {"socket", "ssl", "http", "urllib", "ftplib", "smtplib", "imaplib",
                   "poplib", "telnetlib", "xmlrpc", "webbrowser"}
# Terceros que SOLO los tests pueden importar (dependencias de desarrollo).
TEST_ONLY = {"pytest", "mcp"}
LOCAL_TEST_MODULES = {"fuzz_aionzero"}             # experiments/robustness/, no es un tercero
# Dependencias opcionales, declaradas: se importan DENTRO de una función, así
# que el módulo se importa sin ellas y solo la función que las necesita falla.
# `aioncore.delta` (firmas ed25519) la usan los experimentos E15 y los tests
# del núcleo; ninguna ruta de `aionzero` llega a ella.
OPTIONAL = {"prototype/aioncore/delta.py": {"cryptography"}}
# La única superficie con red del paquete, declarada fichero a fichero: el shim
# es un SERVIDOR HTTP local (http.server) al que otras apps apuntan su base_url
# —no llama hacia fuera— y sus tests lo ejercen por loopback. Cualquier otro
# import de un módulo de red, en producción o en tests, hace fallar C3.
NETWORK_ALLOWED = {
    ("aionzero/shim.py", "http"),
    ("aionzero/test_shim.py", "urllib"),
    ("aionzero/test_shim.py", "http"),             # cliente crudo: cabeceras Host/Origin
    ("aionzero/test_shim_concurrency.py", "urllib"),
    ("aionzero/test_shim_snapshot.py", "urllib"),
}
OURS = ("aionzero", "aioncore")


def _roots(node):
    if isinstance(node, ast.Import):
        return [alias.name.split(".")[0] for alias in node.names]
    if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
        return [node.module.split(".")[0]]
    return []


def _imports(stmts, lazy):
    for node in stmts:
        for root in _roots(node):
            yield root, lazy
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield from _imports(node.body, True)
        else:
            for field in ("body", "orelse", "finalbody", "handlers"):
                for child in getattr(node, field, None) or []:
                    if isinstance(child, ast.AST):
                        yield from _imports([child], lazy)


def imported_roots(path):
    """(raíz importada, ¿perezoso?) de un fichero. No perezoso = se ejecuta al
    importar el módulo, luego es una dependencia dura."""
    return _imports(ast.parse(path.read_text(encoding="utf-8")).body, False)


@claim("C3", "Verification makes no network access; production modules have no hard "
              "dependency outside the stdlib; network modules and optional dependencies "
              "appear solely in the declared allowlists")
def c3():
    sources = [REPO / "aionzero", REPO / "prototype" / "aioncore"]
    # Dinámico: las APIs de red elevan excepción durante una verificación real.
    def blocked(*_args, **_kwargs):
        raise AssertionError("network access attempted")

    saved = (socket.socket, socket.create_connection, socket.getaddrinfo)
    socket.socket = socket.create_connection = socket.getaddrinfo = blocked
    try:
        texts = real_texts() + adversarial_inputs()[:12]
        for text in texts:
            verify(text)
            canonicalize(text)
    finally:
        socket.socket, socket.create_connection, socket.getaddrinfo = saved
    # Estático, sobre la sintaxis: qué importa cada módulo y en qué nivel.
    files, problems, optional = set(), [], set()
    for directory in sources:
        for path in sorted(directory.rglob("*.py")):
            files.add(path)
            rel = path.relative_to(REPO).as_posix()
            is_test = path.name.startswith("test_")
            for root, lazy in imported_roots(path):
                if root in OURS:
                    continue
                if root in NETWORK_MODULES:
                    if (rel, root) not in NETWORK_ALLOWED:
                        problems.append(f"network import {rel}:{root}")
                elif root in sys.stdlib_module_names:
                    continue
                elif is_test:
                    if root not in TEST_ONLY | LOCAL_TEST_MODULES:
                        problems.append(f"undeclared test dependency {rel}:{root}")
                elif lazy and root in OPTIONAL.get(rel, set()):
                    optional.add(f"{rel}:{root}")
                else:
                    problems.append(f"{'hard' if not lazy else 'undeclared optional'} dependency {rel}:{root}")
    assert not problems, f"imports outside the declared surface: {sorted(problems)}"
    production = sorted(p for p in files if not p.name.startswith("test_"))
    return (f"{len(texts)} texts with the socket API raising · "
            f"{len(production)} production modules, stdlib-only hard imports · "
            f"optional: {sorted(optional)} · network: local HTTP shim only")


# ------------------------------------------------------------ C4 (Rust parity)

GOLDENS = [
    ("aionzero-rs/tools/gen_goldens.py", "aionzero-rs/tests/goldens.json", ()),
    ("aionzero-rs/tools/gen_intake_goldens.py", "aionzero-rs/tests/goldens_intake.json",
     ("meta",)),                                  # `meta` lleva la versión de Python
]


def assert_goldens_fresh():
    """Los goldens comprometidos deben ser EXACTAMENTE lo que el Python actual
    genera. Un golden desfasado haría pasar al puerto Rust contra un contrato
    que ya no es el de la fuente."""
    for script, path, volatile_parents in GOLDENS:
        fresh = json.loads(run([sys.executable, script]))
        committed = json.loads((REPO / path).read_text(encoding="utf-8"))
        if fresh == committed:
            continue
        differing = [k for k in set(fresh) | set(committed) if fresh.get(k) != committed.get(k)]
        # Solo se tolera la clave que sella la versión del intérprete.
        if differing == list(volatile_parents):
            meta_f, meta_c = fresh["meta"], committed["meta"]
            if [k for k in set(meta_f) | set(meta_c) if meta_f.get(k) != meta_c.get(k)] == ["python"]:
                continue
        raise AssertionError(f"{path} is stale (keys: {differing}) — regenerate: python3 {script} > {path}")


@claim("C4", "The Rust port reproduces the Python verdicts on the parity corpus, and that "
              "corpus is what the current Python generates")
def c4():
    if not shutil.which("cargo"):
        raise Skip("cargo is not installed")
    run(["cargo", "test", "--test", "differential_intake"], cwd=REPO / "aionzero-rs")
    assert_goldens_fresh()
    g = json.loads((REPO / "aionzero-rs" / "tests" / "goldens_intake.json").read_text(encoding="utf-8"))
    m = g["meta"]
    return (f"goldens regenerated and equal · {m['cases']} cases: {m['full']} full parity, "
            f"{m['class']} class-only, {m['gap_bigint']} declared gaps · {len(g['floats'])} floats · "
            f"{len(g['json_canon'])} JSON documents")


# ----------------------------------------------------------- C5 (MCP transport)

class McpStdio:
    """Cliente mínimo: una línea JSON-RPC por petición sobre stdio."""

    def __init__(self, seed):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "aionzero.mcp_server"], cwd=str(REPO), env=env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding="utf-8")
        self.counter = 0

    def call(self, method=None, params=None, raw=None):
        self.counter += 1
        msg = raw if raw is not None else {"jsonrpc": "2.0", "id": self.counter, "method": method}
        if params is not None:
            msg["params"] = params
        self.proc.stdin.write((msg if isinstance(msg, str) else json.dumps(msg)) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        assert line, "the server closed the stream"
        return json.loads(line)

    def served(self, text):
        reply = self.call("tools/call", {"name": "verify_artifact", "arguments": {"text": text}})
        return json.loads(reply["result"]["content"][0]["text"])

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=5)
        except Exception:  # noqa: BLE001
            self.proc.kill()


@claim("C5", "The MCP server over stdio returns the library's exact verdict on two hash seeds, "
              "and survives bad requests")
def c5():
    texts = corpus_texts()
    assert_probe_reaches_typechecker()
    server = McpStdio(seed=SEED_B)
    try:
        init = server.call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                          "clientInfo": {"name": "check_claims", "version": "0"}})
        assert init["result"]["serverInfo"]["name"] == "aion-interop"
        # El servidor (semilla B) contra un intérprete nuevo (semilla A): con el
        # defecto de los IDs «[tN]» presente, difieren SIEMPRE.
        expected = json.loads(lib_verdicts(texts, SEED_A))
        served = [server.served(text) for text in texts]
        assert served == [v for v, _ in expected], "transport ≠ library"
        assert served == [verify(text) for text in texts], "transport ≠ this process"
        malformed = [
            ("tools/call", {"name": "no_such_tool", "arguments": {"text": "x"}}, -32602),
            ("tools/call", {"name": "verify_artifact", "arguments": {}}, -32602),
            ("no_such_method", None, -32601),
        ]
        for method, params, code in malformed:
            assert server.call(method, params)["error"]["code"] == code
        assert server.call(raw="this is not json {{{")["error"]["code"] == -32700
        assert server.call("ping")["result"] == {}
    finally:
        server.close()
    return f"{len(texts)} texts, server seed {SEED_B} vs library seed {SEED_A}, exact · 4 malformed requests"


# ------------------------------------------------------- C6 (wheel = the library)

def repo_sources():
    """Rutas `.py` del árbol tal como deben aparecer dentro de la wheel."""
    out = ["aionzero/" + p.relative_to(REPO / "aionzero").as_posix()
           for p in (REPO / "aionzero").rglob("*.py")]
    out += ["aioncore/" + p.relative_to(REPO / "prototype" / "aioncore").as_posix()
            for p in (REPO / "prototype" / "aioncore").rglob("*.py")]
    return sorted(out)


@claim("C6", "A wheel built from the current source installs offline with zero dependencies, "
              "carries the repository's code byte for byte, and gives the same verdicts")
def c6():
    try:
        import pip  # noqa: F401
    except ImportError:
        raise Skip("pip is not available to build the wheel")
    texts = corpus_texts() + ['{"b": 1, "a": 2.5, "c": [1.0]}']
    expected = [verify(text) for text in texts]
    with tempfile.TemporaryDirectory() as tmp:
        wheels = Path(tmp) / "wheels"
        run([sys.executable, "-m", "pip", "wheel", "--no-deps", "--no-build-isolation",
             "--wheel-dir", str(wheels), str(REPO)])
        wheel = next(wheels.glob("aion_interop-*.whl"))
        with zipfile.ZipFile(wheel) as archive:
            names = archive.namelist()
            metadata = archive.read(next(n for n in names if n.endswith(".dist-info/METADATA"))).decode("utf-8")
            requires = [line for line in metadata.splitlines() if line.startswith("Requires-Dist:")]
            assert not requires, f"wheel declares dependencies: {requires}"
            # La wheel ES el código del repositorio: mismo conjunto de módulos y
            # mismos bytes (no solo mismos hashes sobre una muestra).
            packed = sorted(n for n in names if n.endswith(".py")
                            and n.split("/")[0] in ("aionzero", "aioncore"))
            assert packed == repo_sources(), "the wheel does not carry exactly the repository's modules"
            for name in packed:
                source = REPO / ("prototype/" if name.startswith("aioncore/") else "") / name
                assert archive.read(name) == source.read_bytes(), f"{name} differs from the repository"
        venv = Path(tmp) / "venv"
        run([sys.executable, "-m", "venv", venv])
        python = str(venv / "bin" / "python")
        run([python, "-m", "pip", "install", "--no-index", "--no-deps", "-q", str(wheel)])
        # Se ejecuta FUERA del repo: el paquete importado es el de la wheel.
        code = ("import json, sys; from aionzero.intake import verify;"
                "print(json.dumps([verify(t) for t in json.loads(sys.argv[1])], sort_keys=True))")
        got = run([python, "-c", code, json.dumps(texts)], cwd=tmp, env=with_seed(SEED_A))
        assert json.loads(got) == expected, "wheel verdicts ≠ repository verdicts"
    return f"{wheel.name}: 0 Requires-Dist · {len(packed)} modules byte-identical · {len(texts)} verdicts equal"


# ---------------------------------------------------------------- C7 (example 04)

@claim("C7", "examples/04 runs end-to-end and every one of its expectations holds")
def c7():
    out = run([sys.executable, "examples/04_ai_code_verification/verify_loop.py"])
    match = re.search(r"(\d+)/(\d+) expectations hold", out)
    assert match, out[-300:]
    held, total = int(match.group(1)), int(match.group(2))
    assert held == total and total >= 6, f"{held}/{total}"
    return f"{held}/{total} expectations, exit 0 (counted from the output)"


# ------------------------------------------------------------------ C8 (metrics)

@claim("C8", "The committed metrics match a fresh run (no stale published numbers)")
def c8():
    if not shutil.which("cargo"):
        raise Skip("cargo is not installed (generate_metrics --check all runs the Rust suite)")
    proc = subprocess.run([sys.executable, "tools/generate_metrics.py", "--check", "all"],
                          cwd=str(REPO), capture_output=True, text=True)
    drift = [line for line in proc.stdout.splitlines() if line.startswith("DRIFT")]
    assert proc.returncode == 0, "; ".join(drift) or (proc.stdout + proc.stderr)[-300:]
    return (f"{len([l for l in proc.stdout.splitlines() if l.startswith('OK')])} fields equal to a fresh run "
            f"(python suite, Rust suite, parity corpus)")


# -------------------------------------------------------------- C9 (frozen core)

@claim("C9", "The frozen core is unchanged since its tag")
def c9():
    if subprocess.run(["git", "rev-parse", "-q", "--verify", FROZEN_TAG], cwd=REPO,
                      capture_output=True).returncode != 0:
        raise Skip(f"git tag {FROZEN_TAG} not found locally")
    diff = subprocess.run(["git", "diff", "--stat", FROZEN_TAG, "--", *FROZEN_PATHS],
                          cwd=REPO, capture_output=True, text=True)
    assert diff.returncode == 0 and not diff.stdout.strip(), diff.stdout
    # `git diff` no ve ficheros nuevos sin seguimiento.
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "--", *FROZEN_PATHS],
                               cwd=REPO, capture_output=True, text=True)
    assert untracked.returncode == 0 and not untracked.stdout.strip(), \
        f"untracked files inside the frozen paths: {untracked.stdout.strip()}"
    return f"{', '.join(FROZEN_PATHS)} identical to {FROZEN_TAG}, no untracked files"


# ------------------------------------------------------------- C10 (no secrets)

SECRET_PATTERNS = (
    ("OpenAI-style key", r"sk-[A-Za-z0-9]{20,}"),
    ("GitHub token", r"ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"),
    ("AWS access key", r"AKIA[0-9A-Z]{16}"),
    ("Slack token", r"xox[baprs]-[A-Za-z0-9-]{10,}"),
    ("private key block", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)


@claim("C10", "No credential patterns in tracked files")
def c10():
    scanned = run(["git", "ls-files", "-z"]).split("\0")
    hits = []
    for label, pattern in SECRET_PATTERNS:
        # `-l` lista solo nombres de fichero: nunca se imprime el secreto.
        proc = subprocess.run(["git", "grep", "-I", "-l", "-E", "-e", pattern, "--", "."],
                              cwd=REPO, capture_output=True, text=True)
        assert proc.returncode in (0, 1), proc.stderr[-200:]
        hits += [f"{name} ({label})" for name in proc.stdout.split()]
    assert not hits, f"possible credentials committed: {hits}"
    return f"{len([f for f in scanned if f])} tracked files · {len(SECRET_PATTERNS)} pattern families (name-based, not exhaustive)"


def main():
    ap = argparse.ArgumentParser(description="Check the public claims of AION INTEROP.")
    ap.add_argument("--strict", action="store_true",
                    help="a SKIP fails the run (CI: every check must have run)")
    args = ap.parse_args()
    for fn in (c1, c2, c3, c4, c5, c6, c7, c8, c9, c10):
        fn()
    width = max(len(r[2]) for r in RESULTS)
    for cid, status, title, evidence in RESULTS:
        print(f"{status}  {cid}  {title:<{width}}  — {evidence}")
    passed = sum(r[1] == "PASS" for r in RESULTS)
    failed = sum(r[1] == "FAIL" for r in RESULTS)
    skipped = sum(r[1] == "SKIP" for r in RESULTS)
    print(f"\n{passed} passed · {failed} failed · {skipped} skipped (skips are not passes)")
    return 1 if failed or (args.strict and skipped) else 0


if __name__ == "__main__":
    sys.exit(main())
