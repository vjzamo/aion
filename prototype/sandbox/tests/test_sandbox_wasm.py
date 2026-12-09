"""Tests del sandbox WASM — criterios de aceptación A1–A6 (changelog X).

Runner (venv externo del sandbox; el runner del sistema para la suite
congelada NO recoge este directorio → 144+2skip intacto, criterio A5):

    /home/raul/.cache/aion-sandbox/venv/bin/python -m pytest \
        /home/raul/AION/prototype/sandbox/tests -q

Skips honestos: sin wasmtime o sin wat2wasm → skip (el slice no puede
ejecutarse; la suite del núcleo no depende de esto).
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

_SANDBOX = Path(__file__).resolve().parents[1]
_PROTO = _SANDBOX.parent

pytest.importorskip("wasmtime", reason="wasmtime no instalado (venv externo)")
pytestmark = pytest.mark.skipif(
    shutil.which("wat2wasm") is None, reason="wat2wasm (WABT) no disponible")

sys.path.insert(0, str(_SANDBOX))
sys.path.insert(0, str(_PROTO))

import host  # noqa: E402
from aioncore.builtins import _rand  # noqa: E402
from aioncore.interp import AionError  # noqa: E402

# Semillas deterministas (criterio A2): extremos i64 + 1000 valores.
_EDGE = [0, 1, -1, -(2**63), 2**63 - 1, 2**62, 2**63 - 2, 6364136223846793005]
_SEEDS = _EDGE + [((i * 2654435761 + 1000003) % (2**64)) - 2**63
                  for i in range(1000)]


def _compiled(name: str) -> Path:
    """Compila <name>.wat y devuelve la ruta del .wasm (temporal)."""
    return host.compile_wat(_SANDBOX / f"{name}.wat")


class TestA1Compilacion:
    def test_wat_compila_y_valida(self):
        for name in ("rand", "now"):
            wat = _SANDBOX / f"{name}.wat"
            wasm = _compiled(name)
            try:
                assert wasm.exists() and wasm.stat().st_size > 0
                val = subprocess.run(["wasm-validate", str(wasm)],
                                     capture_output=True, text=True)
                assert val.returncode == 0, val.stderr
            finally:
                wasm.unlink(missing_ok=True)


class TestA2EquivalenciaRand:
    def test_rand_sandbox_equals_core(self):
        sb = host.Sandbox(caps=())
        mismatches = []
        for s in _SEEDS:
            got = sb.sandboxed_rand(s)
            if got != _rand(s):
                mismatches.append((s, got, _rand(s)))
        assert not mismatches, f"{len(mismatches)} discrepancias: {mismatches[:3]}"

    def test_rand_determinismo_entre_instancias(self):
        a = host.Sandbox().sandboxed_rand(12345)
        b = host.Sandbox().sandboxed_rand(12345)
        assert a == b == _rand(12345)


class TestA3SuperficiesDeImports:
    def test_rand_imports_vacios(self):
        import wasmtime
        engine = wasmtime.Engine()
        wasm = _compiled("rand")
        try:
            mod = wasmtime.Module.from_file(engine, str(wasm))
            assert list(mod.imports) == []
        finally:
            wasm.unlink(missing_ok=True)

    def test_now_abi_exacta(self):
        import wasmtime
        engine = wasmtime.Engine()
        wasm = _compiled("now")
        try:
            mod = wasmtime.Module.from_file(engine, str(wasm))
            abi = [(i.module, i.name) for i in mod.imports]
            assert abi == [("aion.host", "now")]
        finally:
            wasm.unlink(missing_ok=True)


class TestA4GateTime:
    def test_time_no_declarado_denegado(self):
        sb = host.Sandbox(caps=())
        with pytest.raises(AionError) as ei:
            sb.sandboxed_now()
        assert ei.value.code == "capability_denied"

    def test_time_declarado_funcional(self):
        sb = host.Sandbox(caps=frozenset({"time"}))
        t = sb.sandboxed_now()
        assert isinstance(t, int)
        assert t > 1_700_000_000_000  # timestamp ms plausible post-2023

    def test_capacidad_irrelevante_no_habilita_time(self):
        # rand/agent no son `time`: la ABI gateada no se abre.
        sb = host.Sandbox(caps=frozenset({"rand", "agent"}))
        with pytest.raises(AionError) as ei:
            sb.sandboxed_now()
        assert ei.value.code == "capability_denied"


class TestA6SinDepsEnRepo:
    def test_host_no_importa_wasmtime_a_nivel_modulo(self):
        # host.py debe cargar wasmtime de forma perezosa (skips honestos):
        # importar host sin wasmtime no puede romper la recolección.
        src = (_SANDBOX / "host.py").read_text(encoding="utf-8")
        assert "import wasmtime" not in src.split("def _load_wasmtime")[0]