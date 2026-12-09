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
from typing import NamedTuple

SANDBOX_DIR = Path(__file__).resolve().parent
_PROTO_DIR = SANDBOX_DIR.parent
if str(_PROTO_DIR) not in sys.path:
    sys.path.insert(0, str(_PROTO_DIR))

from aioncore.interp import AionError  # noqa: E402  (código de error: fuente única)

_I64_MIN = -(2**63)
_I64_MAX = 2**63 - 1

# Layout de memoria del guest `agent` (changelog XI, límites declarados):
# nombre UTF-8 en offset 0; args i64 little-endian en offset 512.
_AGENT_NAME_OFF = 0
_AGENT_NAME_MAX = 256
_AGENT_ARGS_OFF = 512
_AGENT_ARGS_MAX = 32


class SandboxError(Exception):
    """Error de infraestructura del sandbox (herramienta/dependencia ausente).

    No es un error de evaluación AION: distingue 'el entorno no puede
    ejecutar el sandbox' de 'el sandbox denegó una capacidad'.
    """


class SandboxedDelegate(NamedTuple):
    """Resultado de una delegación sandboxeada (changelog XI).

    vadt    — VAdt completo del núcleo (Ok/Err con string): fidelidad
              completa de Res(I64,STR), preservada del lado host.
    status  — status del canal WASM: 0=Ok, 1=budget_exceeded,
              2=trap:<code>, 3=error duro (re-lanzado del lado host).
    payload — valor i64 si Ok; 0 si no.
    """

    vadt: object
    status: int
    payload: int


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

    # -- efecto: agent_eval (ABI declarado, gateado por capacidades) ----

    def sandboxed_agent_eval(self, ev, store, name: str, argvals,
                             budget: int) -> SandboxedDelegate:
        """Delegación con presupuesto vía guest WASM (efecto `agent`).

        Gate estructural: si `agent` ∉ caps el import `aion.host.eval` NO
        se define → la instantación falla → AionError("capability_denied").
        El callback del host invoca `ev.bi_agent_eval` — la MISMA función
        del núcleo que usa el gate del intérprete (semántica fiel, sin
        reimplementación): lo sandboxeado es el CANAL, no el evaluador
        (OUT declarado, changelog XI). El nombre y los args cruzan la
        frontera vía memoria lineal del guest (layout documentado).
        """
        name_b = name.encode("utf-8")
        if len(name_b) > _AGENT_NAME_MAX:
            raise SandboxError(
                f"nombre excede {_AGENT_NAME_MAX} B: {name!r}")
        argvals = list(argvals)
        if len(argvals) > _AGENT_ARGS_MAX:
            raise SandboxError(f"exceden {_AGENT_ARGS_MAX} args")

        wt = self._wt
        mod = self._module("agent")
        abi = [(i.module, i.name) for i in mod.imports]
        if abi != [("aion.host", "eval")]:  # criterio B7 (ABI exacta)
            raise SandboxError(f"ABI inesperada en guest agent: {abi}")

        store_w = wt.Store(self._engine)
        linker = wt.Linker(self._engine)
        ctx: dict = {}
        if "agent" in self.caps:
            ty = wt.FuncType(
                params=[wt.ValType.i32(), wt.ValType.i32(), wt.ValType.i32(),
                        wt.ValType.i32(), wt.ValType.i64()],
                results=[wt.ValType.i32(), wt.ValType.i64()])
            linker.define_func(
                "aion.host", "eval", ty,
                self._host_eval(ctx, ev, store))
        try:
            inst = linker.instantiate(store_w, mod)
        except wt.WasmtimeError as ex:
            # Denegación estructural: el import no existe en la ABI.
            raise AionError(
                "capability_denied",
                f"efecto agent sin capacidad en sandbox WASM: {ex}") from ex

        mem = inst.exports(store_w)["memory"]
        ctx["mem"] = mem
        ctx["store"] = store_w
        mem.write(store_w, name_b, _AGENT_NAME_OFF)
        if argvals:
            packed = b"".join(
                int(a).to_bytes(8, "little", signed=True) for a in argvals)
            mem.write(store_w, packed, _AGENT_ARGS_OFF)

        status, payload = inst.exports(store_w)["delegate"](
            store_w, _AGENT_NAME_OFF, len(name_b),
            _AGENT_ARGS_OFF, len(argvals), int(budget))

        holder = ctx.get("holder", {})
        if "raised" in holder:
            # Error duro del núcleo (unknown_child/child_not_pure): en la
            # llamada directa propaga; aquí se re-lanza preservando código.
            raise holder["raised"]
        return SandboxedDelegate(holder.get("vadt"), int(status), int(payload))

    def _host_eval(self, ctx: dict, ev, store):
        """Callback del import `aion.host.eval` (changelog XI).

        Decodifica nombre/args desde la memoria del guest (los datos
        cruzan de verdad la frontera WASM) y ejecuta la delegación con
        `ev.bi_agent_eval`. Reduce a (status, payload) para el canal;
        el vadt completo y los errores duros se capturan en `ctx`.
        """
        def host_eval(name_ptr: int, name_len: int, args_ptr: int,
                      nargs: int, budget: int):
            mem = ctx["mem"]
            st = ctx["store"]
            raw_name = bytes(mem.read(st, int(name_ptr),
                                      int(name_ptr) + int(name_len)))
            name = raw_name.decode("utf-8")
            raw = bytes(mem.read(st, int(args_ptr),
                                 int(args_ptr) + 8 * int(nargs)))
            argvals = [int.from_bytes(raw[i:i + 8], "little", signed=True)
                       for i in range(0, len(raw), 8)]
            holder: dict = {}
            ctx["holder"] = holder
            try:
                vadt = ev.bi_agent_eval(store, [name, argvals, int(budget)])
            except AionError as ex:
                if ex.code in ("unknown_child", "child_not_pure"):
                    holder["raised"] = ex
                    return (3, 0)
                raise
            holder["vadt"] = vadt
            if vadt.tag == "Ok":
                return (0, int(vadt.fields[0]))
            if vadt.fields[0] == "budget_exceeded":
                return (1, 0)
            return (2, 0)  # trap:<code> — el string queda en el vadt
        return host_eval