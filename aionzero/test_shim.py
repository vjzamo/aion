"""Tests del shim OpenAI-compatible (aionzero/shim.py).

Servidor local efímero (puerto 0) + cliente urllib: sin red externa ni
credenciales. Verifica la FORMA OpenAI, el protocolo estructural ZERO,
los errores estructurados y la honestidad (usage 0 = coste API cero;
contenido no-estructural rechazado explícitamente — el shim no finge LLM).
"""
import json
import urllib.error
import urllib.request

import pytest

from aionzero.shim import MODEL_ID, make_server
from aionzero.units import module_to_units

BASE_SRC = """#aion 1
@mod t/shim
@use std/core@1 (add, mul)

fn double : (i64) -> i64 &{} = mul($1, 2)

fn addone : (i64) -> i64 &{} = add($1, 1)
"""


@pytest.fixture(scope="module")
def url():
    srv, _t, _state = make_server(port=0, base_src=BASE_SRC)
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def post(url, content, raw_body=None):
    """Envía un chat.completion; content = str cruda o dict (→ JSON)."""
    if raw_body is not None:
        body = raw_body
    else:
        c = content if isinstance(content, str) else json.dumps(content)
        body = json.dumps({"model": MODEL_ID,
                           "messages": [{"role": "user", "content": c}]}).encode()
    req = urllib.request.Request(url + "/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return r.status, json.loads(r.read())


def content_of(resp):
    """Content del assistant como dict JSON (la forma OpenAI anida el payload)."""
    return json.loads(resp["choices"][0]["message"]["content"])


def test_models_endpoint(url):
    with urllib.request.urlopen(url + "/v1/models") as r:
        data = json.loads(r.read())
    assert data["object"] == "list"
    assert MODEL_ID in [m["id"] for m in data["data"]]


def test_openai_response_shape(url):
    st, resp = post(url, {"list": True})
    assert st == 200
    assert resp["object"] == "chat.completion"
    assert resp["model"] == MODEL_ID
    assert resp["id"].startswith("chatcmpl-zero-")
    ch = resp["choices"][0]
    assert ch["message"]["role"] == "assistant"
    assert ch["finish_reason"] == "stop"
    # honestidad: el shim es computación local → 0 tokens de API
    assert resp["usage"] == {"prompt_tokens": 0, "completion_tokens": 0,
                             "total_tokens": 0}


def test_list_shows_base_defs(url):
    st, resp = post(url, {"list": True})
    out = content_of(resp)
    names = {s["name"] for s in out["schemas"]}
    assert {"double", "addone"} <= names
    # esquema = nombre + tipo + hash; NUNCA el cuerpo
    blob = json.dumps(out)
    assert "mul($1, 2)" not in blob


def test_call_executes_locally(url):
    st, resp = post(url, {"call": {"name": "double", "args": [21]}})
    out = content_of(resp)
    assert out == {"ok": True, "value": 42}


def test_query_returns_schema_not_body(url):
    st, resp = post(url, {"query": {"name": "double"}})
    out = content_of(resp)
    assert out["ok"] is True
    assert out["schema"]["name"] == "double"
    assert "mul($1, 2)" not in json.dumps(out["schema"])


def test_add_ops_then_call(url):
    # contenido DISTINTO del base (addone = add($1,1)): la colisión de
    # contenido se verifica en test_zero_adversarial (def_hash excluye nombre)
    units = module_to_units(
        "#aion 1\n@mod t/shim2\n@use std/core@1 (add)\n\n"
        "fn inc : (i64) -> i64 &{} = add($1, 100)\n")
    ops = [{"op": "add", "src": u} for u in units]
    st, resp = post(url, {"ops": ops})
    out = content_of(resp)
    assert out["ok"] is True
    assert any(s["name"] == "inc" for s in out["schemas"])
    st, resp = post(url, {"call": {"name": "inc", "args": [41]}})
    assert content_of(resp)["value"] == 141


def test_invalid_ops_structured_error(url):
    st, resp = post(url, {"ops": [{"op": "add", "src": "fn broken : ( -> &{} = "}]})
    out = content_of(resp)
    assert out["ok"] is False
    err = out["error"]
    assert isinstance(err, dict) and err.get("code") and err.get("message")
    assert "repair" in err


def test_unknown_call_error(url):
    st, resp = post(url, {"call": {"name": "no_existe", "args": []}})
    out = content_of(resp)
    assert out["ok"] is False and out["error"]["code"]


def test_non_structural_content_is_honest(url):
    """El shim NO finge ser un LLM: contenido libre → error explícito."""
    st, resp = post(url, "hola, ¿qué tal?")
    out = content_of(resp)
    assert out["ok"] is False
    assert out["error"]["code"] == "non_structural"
    assert out["error"]["repair"]


def test_bad_body_is_http_400(url):
    req = urllib.request.Request(
        url + "/v1/chat/completions", data=b"{no-es-json",
        headers={"Content-Type": "application/json"})
    with pytest.raises(urllib.error.HTTPError) as ei:
        urllib.request.urlopen(req)
    assert ei.value.code == 400
    assert json.loads(ei.value.read())["error"]["code"] == "bad_body"


def test_ids_increment_deterministically(url):
    _, r1 = post(url, {"list": True})
    _, r2 = post(url, {"list": True})
    assert r2["id"] != r1["id"]
    assert r2["id"] > r1["id"]  # contador determinista por servidor


def test_404_ruta_inexistente(url):
    with pytest.raises(urllib.error.HTTPError) as ei:
        urllib.request.urlopen(url + "/v1/nothing")
    assert ei.value.code == 404