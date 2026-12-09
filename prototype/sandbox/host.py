"""AION sandbox WASM — host de la superficie de efectos (ADR-003 slice).

Alcance honesto (pre-registrado en AION_CHANGELOG.md sección X, 2026-12-09):
este módulo NO sandboxes el intérprete AION — el intérprete sigue
corriendo in-process (Python). Aísla la superficie de efectos tras una
frontera WASM con ABI declarada y gateada por capacidades:

- `rand`  — guest de cómputo puro (`rand.wat`), superficie de imports ∅:
  por construcción no puede alcanzar ninguna función del host.
- `now`   — efecto `time` (`now.wat`) tras el import `aion.host.now`.
  Si la capacidad `time` no está declarada en `caps`, el host NO define
  el import → la instantación se rechaza (denegación estructural, no
  comprobación en runtime) → `AionError("capability_denied")`, el mismo
  código de error que el gate del intérprete (aioncore/interp.py).

Dependencias externas (NO declaradas en el repo, criterio A6):
`wasmtime` (venv externo ~/.cache/aion-sandbox/venv) y WABT del sistema
(`wat2wasm`). Tests: sandbox/tests/test_sandbox_wasm.py (skips honestos).
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SANDBOX_DIR = Path(__file__).resolve().parent
_PROTO_DIR = SANDBOX_DIR.parent
if str(_PROTO_DIR) not in sys.path:
    sys.path.insert(0, str(_PROTO_DIR))

from aioncore.interp import AionError  # noqa: E402  (código de error: fuente única)

_I64_MIN = -(2**63)
_I64_MAX = 2**63 - 1


class SandboxError(Exception):
    """Error de infraestructura del sandbox (herramienta/dependencia ausente).

    No es un error de evaluación AION: distingue 'el entorno no puede
    ejecutar el sandbox' de 'el sandbox denegó una capacidad'.
    """


def _load_wasmtime():
    """Carga perezosa de wasmtime para que el skip en tests sea honesto."""
    try:
        import wasmtime
    except ImportError as ex:  # pragma: no cover — depende del entorno
        raise SandboxError(
            "wasmtime no disponible: instalar en venv externo "
            "(python3 -m venv ~/.cache/aion-sandbox/venv && "
            "~/.cache/aion-sandbox/venv/bin/pip install wasmtime)"
        ) from ex
    return wasmtime


def compile_wat(wat_path: Path) -> Path:
    """Compila .wat → .wasm temporal con wat2wasm (WABT del sistema).

    Devuelve la ruta del .wasm temporal (el consumidor la elimina).
    Lanza SandboxError si falta wat2wasm o la compilación falla.
    """
    if shutil.which("wat2wasm") is None:
        raise SandboxError("wat2wasm no encontrado (instalar WABT)")
    if not wat_path.exists():
        raise SandboxError(f"falta WAT: {wat_path}")
    fd, out = tempfile.mkstemp(suffix=".wasm", prefix="aion_sandbox_")
    import os
    os.close(fd)
    proc = subprocess.run(
        ["wat2wasm", "-o", out, str(wat_path)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        Path(out).unlink(missing_ok=True)
        raise SandboxError(f"wat2wasm falló: {proc.stderr.strip()}")
    return Path(out)


class Sandbox:
    """Host WASM de la superficie de efectos con ABI gateada por capacidades.

    `caps` = capacidades declaradas (equivalente al @cap del módulo).
    Dominio honesto de `sandboxed_rand`: semillas en rango i64 (el `_rand`
    del núcleo admite enteros Python arbitrarios; la equivalencia es exacta
    en el rango i64 — criterio A2, ≥1000 semillas verificadas).
    """

    def __init__(self, caps=()):
        self.caps = frozenset(caps)
        self._wt = _load_wasmtime()
        self._engine = self._wt.Engine()
        self._mods: dict[str, object] = {}

    # -- infraestructura ----------------------------------------------

    def _module(self, name: str):
        """Compila (una vez, cacheado) y carga el guest `<name>.wat`."""
        if name not in self._mods:
            wasm_path = compile_wat(SANDBOX_DIR / f"{name}.wat")
            try:
                self._mods[name] = self._wt.Module.from_file(
                    self._engine, str(wasm_path))
            finally:
                wasm_path.unlink(missing_ok=True)
        return self._mods[name]

    # -- efecto: rand (cómputo puro; imports ∅) ------------------------

    def sandboxed_rand(self, seed: int) -> int:
        """Ejecuta el PRNG determinista del núcleo dentro del guest WASM.

        El guest `rand.wat` no tiene imports (criterio A3): no existe por
        construcción ningún camino hacia funciones del host.
        """
        if not (_I64_MIN <= seed <= _I64_MAX):
            raise SandboxError(f"semilla fuera de rango i64: {seed}")
        wt = self._wt
        mod = self._module("rand")
        if list(mod.imports):  # invariante defensivo (criterio A3)
            raise SandboxError("guest rand con imports inesperados")
        store = wt.Store(self._engine)
        inst = wt.Instance(store, mod, [])
        return inst.exports(store)["rand"](store, seed)

    # -- efecto: time (ABI declarado, gateado por capacidades) ---------

    def sandboxed_now(self) -> int:
        """Milisecos de reloj vía guest WASM (efecto `time`).

        Denegación estructural: si `time` ∉ caps, el import
        `aion.host.now` NO se define en el linker → la instantación falla
        (WasmtimeError "unknown import") → AionError("capability_denied").
        """
        wt = self._wt
        mod = self._module("now")
        abi = [(i.module, i.name) for i in mod.imports]
        if abi != [("aion.host", "now")]:  # criterio A3 (ABI exacta)
            raise SandboxError(f"ABI inesperada en guest now: {abi}")
        store = wt.Store(self._engine)
        linker = wt.Linker(self._engine)
        if "time" in self.caps:
            ty = wt.FuncType(params=[], results=[wt.ValType.i64()])
            linker.define_func(
                "aion.host", "now", ty,
                lambda: time.time_ns() // 1_000_000)
        try:
            inst = linker.instantiate(store, mod)
        except wt.WasmtimeError as ex:
            # Denegación estructural: el import no existe en la ABI.
            raise AionError(
                "capability_denied",
                f"efecto time sin capacidad en sandbox WASM: {ex}") from ex
        return inst.exports(store)["now"](store)