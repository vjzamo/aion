"""Prueba de concurrencia del shim: ThreadingHTTPServer + HashStore compartido.

El shim declara estado con lock (ZeroState.lock serializa dispatch/next_id).
Esta prueba verifica LA REIVINDICACIÓN bajo carga real: N workers paralelos
que añaden defs y las ejecutan de vuelta no deben corromper el store,
perder escrituras ni dead-lockear; el estado final debe ser consistente.
Sin red externa (servidor local efímero).
"""
import json
import threading
import urllib.request

import pytest

from aionzero.shim import make_server

N_WORKERS = 16


def _post(url, content):
    body = json.dumps({"model": "zero/store",
                       "messages": [{"role": "user",
                                     "content": json.dumps(content)}]}).encode()
    req = urllib.request.Request(url + "/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(json.loads(r.read())["choices"][0]["message"]["content"])


def test_concurrent_writers_keep_state_consistent():
    srv, _t, state = make_server(port=0)
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    failures, barrier = [], threading.Barrier(N_WORKERS)

    def worker(k):
        try:
            barrier.wait(timeout=30)  # máxima simultaneidad real
            unit = ("@use std/core@1 (add)\n\n"
                    f"fn add{k} : (i64) -> i64 &{{}} = add($1, {k})")
            r = _post(url, {"ops": [{"op": "add", "src": unit}]})
            assert r["ok"], f"add{k} falló: {r.get('error')}"
            c = _post(url, {"call": {"name": f"add{k}", "args": [5]}})
            assert c.get("value") == 5 + k, f"add{k}(5) != {5 + k}: {c}"
        except Exception as e:  # noqa: BLE001
            failures.append(f"w{k}: {type(e).__name__}: {e}")

    threads = [threading.Thread(target=worker, args=(k,)) for k in range(N_WORKERS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=60)

    assert not any(t.is_alive() for t in threads), "dead-lock: hilos vivos tras join"
    assert not failures, f"fallos bajo concurrencia: {failures[:4]}"
    # estado final consistente: todas las defs presentes y ejecutables
    out = _post(url, {"list": True})
    names = {s["name"] for s in out["schemas"]}
    assert names == {f"add{k}" for k in range(N_WORKERS)}
    srv.shutdown()