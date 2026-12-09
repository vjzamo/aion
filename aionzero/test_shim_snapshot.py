"""Tests de snapshots + telemetría del shim (changelog XIV, T1–T4).

Servidor local efímero (puerto 0) + cliente urllib: sin red externa ni
credenciales (T7). Runner estándar: python3 -m pytest aionzero/ -q
"""
import json

import pytest

from aionzero.snapshot import load_snapshot, save_snapshot
from aionzero.shim import MODEL_ID, make_server
from aionzero.store import HashStore

BASE_SRC = """#aion 1
@mod t/shim
@use std/core@1 (add, mul)

fn double : (i64) -> i64 &{} = mul($1, 2)

fn addone : (i64) -> i64 &{} = add($1, 1)
"""

_SRC_G = ("@use std/core@1 (add)\n"
          "fn g : (i64, i64) -> i64 &{} = add($1, $2)\n")


def post(url, content):
    c = content if isinstance(content, str) else json.dumps(content)
    body = json.dumps({"model": MODEL_ID,
                       "messages": [{"role": "user", "content": c}]}).encode()
    import urllib.request
    req = urllib.request.Request(url + "/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return r.status, json.loads(r.read())


def content_of(resp):
    return json.loads(resp["choices"][0]["message"]["content"])


def _serve(**kw):
    srv, _t, state = make_server(port=0, **kw)
    return srv, f"http://127.0.0.1:{srv.server_address[1]}", state


# --------------------------------------------------------------------- T1
def test_t1_arranque_desde_snapshot():
    st = HashStore()
    st.load_as_units(BASE_SRC)
    snap = save_snapshot(st)
    srv, url, state = _serve(snapshot_data=snap)
    try:
        _s, resp = post(url, {"list": True})
        assert content_of(resp)["schemas"] == st.available()
        h = state.store.def_loc["double"]
        _s, resp = post(url, {"call": {"hash": "#" + h, "args": [21]}})
        out = content_of(resp)
        assert out["ok"] and out["value"] == 42
    finally:
        srv.shutdown()


# --------------------------------------------------------------------- T2
def test_t2_persistencia_en_mutacion(tmp_path):
    p = tmp_path / "snap.json"
    srv, url, state = _serve(base_src=BASE_SRC, persist_path=str(p))
    try:
        _s, resp = post(url, {"ops": [{"op": "add", "src": _SRC_G}]})
        assert content_of(resp)["ok"]
        assert p.exists()
        # el fichero en disco round-trip con el store vivo
        restored = load_snapshot(p.read_text(encoding="utf-8"))
        assert restored.available() == state.store.available()
        assert restored.available_hashes() == state.store.available_hashes()
    finally:
        srv.shutdown()
    # reinicio desde el fichero persistido: el store mutado se sirve
    srv2, url2, _st2 = _serve(snapshot_data=p.read_text(encoding="utf-8"))
    try:
        _s, resp = post(url2, {"call": {"name": "g", "args": [2, 3]}})
        out = content_of(resp)
        assert out["ok"] and out["value"] == 5
    finally:
        srv2.shutdown()


def test_t2b_persistencia_fallo_io_declarado(tmp_path):
    # best-effort declarado: IO imposible → el lote NO se revoca, la respuesta
    # ok lleva "persist_error" (no se oculta el fallo).
    bad = str(tmp_path / "no" / "dir" / "snap.json")
    srv, url, state = _serve(base_src=BASE_SRC, persist_path=bad)
    try:
        _s, resp = post(url, {"ops": [{"op": "add", "src": _SRC_G}]})
        out = content_of(resp)
        assert out["ok"]  # el lote se aplicó (no hay rollback — declarado)
        assert "persist_error" in out
        assert state.store.def_loc.get("g")  # def presente en el store vivo
    finally:
        srv.shutdown()


# --------------------------------------------------------------------- T3
def test_t3_telemetria_exacta():
    srv, url, _state = _serve()
    try:
        post(url, "hola")                                   # 1 non_structural
        post(url, {"ops": [{"op": "add", "src": _SRC_G}]})  # 2 ops_valid
        post(url, {"ops": [{"op": "call", "name": "nope",
                            "args": []}]})                  # 3 ops_invalid
        post(url, {"call": {"name": "g", "args": [2, 3]}})  # 4 calls valid
        post(url, {"call": {"name": "fantasma", "args": []}})  # 5 calls
        post(url, {"query": {"name": "g"}})                 # 6 queries valid
        post(url, {"list": True})                           # 7 lists
        _s, resp = post(url, {"telemetry": True})           # 8 requests
        tel = content_of(resp)["telemetry"]
        assert tel == {"requests": 8, "ops_valid": 1, "ops_invalid": 1,
                       "calls": 2, "calls_valid": 1, "queries": 1,
                       "queries_valid": 1, "lists": 1,
                       "non_structural": 1, "unknown_request": 0}
    finally:
        srv.shutdown()


# --------------------------------------------------------------------- T4
def test_t4_telemetria_honesta():
    srv, url, state = _serve(base_src=BASE_SRC)
    try:
        antes = state.store.available()
        _s, resp = post(url, {"telemetry": True})
        # forma OpenAI + usage 0 (coste API cero, honesto)
        assert resp["object"] == "chat.completion"
        assert resp["usage"] == {"prompt_tokens": 0, "completion_tokens": 0,
                                 "total_tokens": 0}
        out = content_of(resp)
        assert out["ok"] and isinstance(out["telemetry"], dict)
        # la lectura NO muta el store
        assert state.store.available() == antes
    finally:
        srv.shutdown()