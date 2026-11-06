"""AUDITORÍA INDEPENDIENTE — batería adversarial.
Ataques que el desarrollador original no contempló. Cada test documenta
comportamiento REAL (no el esperado por el desarrollador)."""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

from aioncore import cbor
from aioncore.interp import AionError, Evaluator, Program
from aioncore.parser import parse
from aioncore.typesys import CheckError

# ---------------------------------------------------------------- A1/A2 imports circulares

def test_A01_self_import_clean_error_not_recursion():
    """Auto-importación: debe dar error limpio, no RecursionError."""
    src = '#aion 1\n@mod ex/self\n@use ex/self (f)\n@cap {}\n\nfn f : () -> unit &{} = ()\n'
    prog = Program({"ex/self": src})
    try:
        prog.load("ex/self")
        raise AssertionError("self-import aceptado silenciosamente (BUG)")
    except RecursionError:
        raise AssertionError("RecursionError: el loader no detecta auto-importación (BUG confirmado)")
    except Exception as e:
        assert "self" in str(e).lower() or "circular" in str(e).lower() or "cycle" in str(e).lower()


def test_A02_circular_imports_clean_error():
    a = '#aion 1\n@mod ex/ca\n@use ex/cb (g)\n@cap {}\n\nfn f : () -> unit &{} = ()\n'
    b = '#aion 1\n@mod ex/cb\n@use ex/ca (f)\n@cap {}\n\nfn g : () -> unit &{} = ()\n'
    prog = Program({"ex/ca": a, "ex/cb": b})
    try:
        prog.load("ex/ca")
        raise AssertionError("ciclo de imports aceptado (BUG)")
    except RecursionError:
        raise AssertionError("RecursionError en ciclo de imports (BUG confirmado)")
    except Exception:
        pass


# ---------------------------------------------------------------- A3 versiones

def test_A03_std_version_mismatch_detected():
    """@use std/core@99: la versión declarada NO existe — ¿se detecta?"""
    src = '#aion 1\n@mod ex/v99\n@use std/core@99 (add)\n@cap {}\n\nfn f : (i64) -> i64 &{} = add($1, 1)\n'
    prog = Program({"ex/v99": src})
    try:
        prog.load("ex/v99")
        raise AssertionError("std/core@99 aceptado silenciosamente (BUG: sin chequeo de versión)")
    except CheckError as e:
        assert "version" in str(e).lower() or "99" in str(e)
    except AssertionError:
        raise


# ---------------------------------------------------------------- A4 @mod duplicado

def test_A04_duplicate_module_name_detected():
    """Dos fuentes con el mismo @mod: el loader debe rechazar, no sobreescribir."""
    s1 = '#aion 1\n@mod ex/dup\n@cap {}\n\nfn f : () -> unit &{} = ()\n'
    s2 = '#aion 1\n@mod ex/dup\n@cap {}\n\nfn g : () -> unit &{} = ()\n'
    prog = Program({"ex/dup": s1, "ex/dup2": s2})  # claves distintas, mismo @mod
    prog.load("ex/dup")
    try:
        prog.load("ex/dup2")  # mismo @mod por otra clave → rechazo perezoso
        raise AssertionError("@mod duplicado aceptado silenciosamente (BUG)")
    except CheckError as e:
        assert "duplicat" in str(e).lower() or "mod" in str(e).lower()


# ---------------------------------------------------------------- A5 recursión profunda

def test_A05_deep_recursion_clean_trap_not_crash():
    """Recursión infinita con presupuesto grande: trampa limpia, no crash del host."""
    src = '#aion 1\n@mod ex/deep\n@cap {}\n\nfn spin : (i64) -> i64 &{} = spin($1)\n'
    prog = Program({"ex/deep": src})
    store = prog.load("ex/deep")
    ev = Evaluator(prog, store, steps_limit=10_000_000)  # presupuesto >> límite de pila
    try:
        ev.run_def(store, "spin", [1])
        raise AssertionError("spin infinito terminó (imposible)")
    except AionError as e:
        assert e.code in ("stack_overflow", "budget_exceeded")
    except RecursionError:
        raise AssertionError("RecursionError sin capturar: crash del host (BUG confirmado)")


# ---------------------------------------------------------------- A6 NaN flotante

def test_A06_nan_runtime_policy():
    """fdiv(1,0)=+inf; inf-inf=NaN en runtime. Política documentada: NaN permitido
    en runtime, PROHIBIDO en B (el serializador debe rechazarlo ruidosamente)."""
    src = ('#aion 1\n@mod ex/nan\n@use std/core@1 (fdiv, fsub)\n@cap {}\n\n'
           'fn inf1 : () -> f64 &{} = fdiv(1.0, 0.0)\n'
           'fn nan1 : () -> f64 &{} = fsub(fdiv(1.0, 0.0), fdiv(1.0, 0.0))\n')
    prog = Program({"ex/nan": src})
    store = prog.load("ex/nan")
    ev = Evaluator(prog, store)
    inf = ev.run_def(store, "inf1", [])
    assert inf == float("inf")
    nan = ev.run_def(store, "nan1", [])
    assert nan != nan  # es NaN y se propaga silenciosamente (documentado)
    # el serializador B debe rechazar NaN (no puede colarse en un artefacto)
    from aioncore import cbor as C
    try:
        C.encode(float("nan"))
        raise AssertionError("CBOR aceptó NaN (BUG canónico)")
    except ValueError:
        pass


# ---------------------------------------------------------------- A7 unicode

def test_A07_unicode_identifier_rejected_cleanly():
    src = '#aion 1\n@mod ex/uni\n@cap {}\n\nfn ñ : () -> unit &{} = ()\n'
    try:
        parse(src)
        raise AssertionError("identificador unicode aceptado (sin especificar en v0.4)")
    except Exception as e:
        assert "ilegal" in str(e).lower() or "carácter" in str(e).lower()


# ---------------------------------------------------------------- A8 límite de recursos

def test_A08_range_resource_limit():
    src = '#aion 1\n@mod ex/big\n@use std/core@1 (range, fold)\n@cap {}\n\nfn f : (i64) -> i64 &{} = fold(range(0, $1), 0, (a, x) -> a)\n'
    prog = Program({"ex/big": src})
    store = prog.load("ex/big")
    ev = Evaluator(prog, store)
    with pytest.raises(AionError) as e:
        ev.run_def(store, "f", [50_000_000])
    assert e.value.code == "resource_limit"


# ---------------------------------------------------------------- A9 $n fuera de rango estático

def test_A09_pos_out_of_range_static():
    src = '#aion 1\n@mod ex/p99\n@cap {}\n\nfn f : (i64) -> i64 &{} = $99\n'
    try:
        Program({"ex/p99": src}).load("ex/p99")
        raise AssertionError("$99 aceptado con 1 parámetro (BUG)")
    except CheckError as e:
        assert "pos" in e.code or "$99" in str(e)


# ---------------------------------------------------------------- A10 %0 / dedup no ligado

def test_A10_unbound_dedup_static():
    src = '#aion 1\n@mod ex/d0\n@cap {}\n\nfn f : () -> unit &{} = %7\n'
    try:
        Program({"ex/d0": src}).load("ex/d0")
        raise AssertionError("%7 no ligado aceptado (BUG)")
    except CheckError as e:
        assert e.code == "unbound_var"


# ---------------------------------------------------------------- A11 módulo vacío

def test_A11_empty_module_loads():
    src = '#aion 1\n@mod ex/empty\n@cap {}\n'
    prog = Program({"ex/empty": src})
    prog.load("ex/empty")  # debe cargar sin error


# ---------------------------------------------------------------- A12 meta claves duplicadas

def test_A12_duplicate_meta_keys_last_wins_documented():
    src = ('#aion 1\n@mod ex/mdup\n@cap {}\n\nfn f : () -> unit &{} = ()\n'
           '@meta {"a": 1, "a": 2}\n')
    m = parse(src)
    assert m.meta[0]["a"] == 2  # comportamiento real: última gana (documentado, sin error)


# ---------------------------------------------------------------- A13 rust: auto-import y versión (paridad del puerto)

def test_A13_rust_parity_self_import_and_version():
    """El puerto Rust debe reproducir el comportamiento del check A01/A03."""
    rs = Path(__file__).parents[1] / "target" / "release" / "proto-rs"
    if not rs.exists():
        pytest.skip("proto-rs no compilado")
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        src = '#aion 1\n@mod ex/self\n@use ex/self (f)\n@cap {}\n\nfn f : () -> unit &{} = ()\n'
        Path(d, "ex_self.aion").write_text(src)
        out = subprocess.run([str(rs), "check", str(Path(d, "ex_self.aion")), d],
                             capture_output=True, text=True, timeout=10)
        # aceptable: error limpio. Inaceptable: colgar/segfault (returncode < 0)
        assert out.returncode >= 0, "crash del proceso Rust (segfault)"
        # y la versión falsa de std/core
        src2 = '#aion 1\n@mod ex/v99\n@use std/core@99 (add)\n@cap {}\n\nfn f : (i64) -> i64 &{} = add($1, 1)\n'
        Path(d, "ex_v99.aion").write_text(src2)
        out2 = subprocess.run([str(rs), "check", str(Path(d, "ex_v99.aion")), d],
                              capture_output=True, text=True, timeout=10)
        assert out2.returncode >= 0
