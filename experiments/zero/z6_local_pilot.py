"""Z6-P — piloto local de decodificación restringida vs sin restricción.

Pre-registro: docs/AION_CHANGELOG.md sección XXXV (criterios AF1–AF6, gate
Z6-P falsable NO tunable). Variable aislada: MISMO prompt exacto en ambas
condiciones (ZERO_SYSTEM corregido + spec de tarea vía build_prompt(task,
"zero") importado de run_e1.py — SOLO lectura, cero cambios de harness);
única diferencia = restricción del proveedor con el schema commiteado
(experiments/interop/zero_ops_v1_1.schema.json, equivalencia 72/0 medida
en XXXIV).

Condiciones por task (6 tasks E1-semilla × 1 rep):
  U — sin restricción: chat completion plano.
  C — restringida: misma llamada + restricción VERIFICADA del proveedor
      (escalera divulgada: json_schema con schema commiteado → guided_json →
      subconjunto draft-07 mecánico (prefixItems→items, mismas reglas) →
      json_object sin schema). Aceptación del probe = JSON crudo sin fences
      bajo prompt trivial (prueba de aplicación real en el muestreo). Si
      ninguna: INOPERABLE. Defecto del run-1 divulgado en RESULTADO XXXV:
      el criterio débil original aceptaba campos SILENCIOSAMENTE IGNORADOS
      (medido: llama-cpp-python 0.3.38 ignora guided_json/structured_outputs;
      response_format json_schema → HTTP 500 'text'/'json_object' only);
      run-1 preservado como z6_pilot_run1_*_INVALID_C. Umbrales H1/H2
      pre-registrados SIN tocar (corrección de validez de medición, no tuning).

Medición por llamada:
  - validez ESTRUCTURAL: schema (Draft202012) + contrato congelado
    (ops.validate_op) — ambas capas, discrepancias divulgadas si las hay.
  - validez SEMÁNTICA: apply_ops en sombra sobre HashStore() vacío —
    mecanismo EXACTO de Z5 (_verify_ops_json). El gate usa la definición
    ESTRICTA fijada ANTES de resultados: n_ops ≥ 1 Y apply_ops ok (un
    envelope {"ops": []} es estructuralmente válido pero no es una
    respuesta; se registra también semantic_valid_bare para transparencia).
  - autenticidad: usage del proveedor, prompt_sha=sha256(system+user),
    response_sha=sha256(text) (patrón providers.py), latencia,
    finish_reason, dry_run=false siempre.

Resultados AISLADOS: results/z6_pilot_raw.jsonl + results/z6_pilot_agg.json
— NO contaminan pools de campaña (gate_z5/aggregate no leen estos ficheros).

Ejecución (requiere servidor local ya arrancado en --base-url):
    python3 experiments/zero/z6_local_pilot.py [--base-url http://127.0.0.1:8088]

Exit 0 ⇔ las 12 llamadas de batería completadas (ok 12/12). El veredicto
del gate Z6-P es DATO en el agg (PASS/FAIL/INOPERABLE), no código de salida.
"""
import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "experiments" / "e15"))

from jsonschema import Draft202012Validator  # noqa: E402

from aionzero.ops import apply_ops, validate_op  # noqa: E402  (medición, solo lectura)
from aionzero.store import HashStore  # noqa: E402  (medición, solo lectura)
from run_e1 import build_prompt  # noqa: E402  (prompt exacto; CERO cambios de harness)
from tasks_e1 import TASKS  # noqa: E402  (datos puros; solo lectura)

SCHEMA = json.loads((REPO / "experiments" / "interop" / "zero_ops_v1_1.schema.json").read_text())
SCHEMA_SHA = hashlib.sha256(json.dumps(SCHEMA, sort_keys=True).encode()).hexdigest()
RESULTS_DIR = Path(__file__).parent / "results"
RAW = RESULTS_DIR / "z6_pilot_raw.jsonl"
AGG = RESULTS_DIR / "z6_pilot_agg.json"

# Constantes pre-registradas (changelog XXXV): temp 0.0 + seed 42 (la campaña
# usa 0.2 — diferencia divulgada: piloto ≠ campaña), max_tokens 512 (presupuesto
# CPU; finish_reason registrado para detectar truncado).
MODEL = "qwen2.5-coder-1.5b"
TEMPERATURE = 0.0
MAX_TOKENS = 512
SEED = 42
TIMEOUT_S = 600

FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)

# Validadores: envelope completo y op individual (contra $defs.op con su $defs).
ENVELOPE_VALIDATOR = Draft202012Validator(SCHEMA)
OP_VALIDATOR = Draft202012Validator({"$ref": "#/$defs/op", "$defs": SCHEMA.get("$defs", {})})


def flat_subset(node):
    """Subconjunto draft-07 MECÁNICO del schema commiteado: prefixItems→items.

    Mismas reglas (transformación rename puro); forma compatible con
    convertidores schema→gramática. Contingencia pre-registrada del gate.
    """
    if isinstance(node, dict):
        out = {k: flat_subset(v) for k, v in node.items()}
        if "prefixItems" in out:
            out["items"] = out.pop("prefixItems")
        return out
    if isinstance(node, list):
        return [flat_subset(x) for x in node]
    return node


FLAT = flat_subset(SCHEMA)


def constraint_variants():
    """Escalera de restricción (probe): primera aceptada se usa en TODAS las C.

    json_object sin schema NO aplica el contrato: si solo él funciona, el
    mecanismo de schema queda INOPERABLE (limitación del proveedor, divulgada).
    """
    return [
        ("json_schema_full",
         {"response_format": {"type": "json_schema",
                              "json_schema": {"name": "zero_ops_envelope", "schema": SCHEMA}}}),
        ("guided_json_full", {"guided_json": SCHEMA}),
        ("json_schema_flat",
         {"response_format": {"type": "json_schema",
                              "json_schema": {"name": "zero_ops_envelope", "schema": FLAT}}}),
        ("guided_json_flat", {"guided_json": FLAT}),
        ("json_object_only", {"response_format": {"type": "json_object"}}),
    ]


def call(base_url: str, system: str, user: str, extra: dict | None = None) -> dict:
    """Llamada cruda al endpoint OpenAI-compatible local. Devuelve dict con
    text/usage/latency/finish_reason/ok/error (patrón de autenticidad de
    providers.py: shas + usage del proveedor, jamás simulado)."""
    body = {
        "model": MODEL,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "max_tokens": MAX_TOKENS,
        "temperature": TEMPERATURE,
        "seed": SEED,
    }
    if extra:
        body.update(extra)
    psha = hashlib.sha256((system + user).encode()).hexdigest()
    req = urllib.request.Request(
        base_url + "/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            payload = json.loads(resp.read())
        latency = time.time() - t0
        choice = payload["choices"][0]
        text = choice["message"]["content"] or ""
        usage = payload.get("usage") or {}
        return {
            "ok": True, "text": text, "latency_s": round(latency, 3),
            "finish_reason": choice.get("finish_reason"),
            "usage": {"prompt_tokens": usage.get("prompt_tokens"),
                      "completion_tokens": usage.get("completion_tokens"),
                      "source": "provider"},
            "prompt_sha": psha,
            "response_sha": hashlib.sha256(text.encode()).hexdigest(),
            "error": None,
        }
    except urllib.error.HTTPError as e:
        return {"ok": False, "text": "", "latency_s": round(time.time() - t0, 3),
                "finish_reason": None, "usage": {"prompt_tokens": None,
                "completion_tokens": None, "source": "none"},
                "prompt_sha": psha, "response_sha": "",
                "error": f"HTTP {e.code}: {e.read()[:300]!r}"}
    except Exception as e:  # red, timeout, JSON inválido…
        return {"ok": False, "text": "", "latency_s": round(time.time() - t0, 3),
                "finish_reason": None, "usage": {"prompt_tokens": None,
                "completion_tokens": None, "source": "none"},
                "prompt_sha": psha, "response_sha": "",
                "error": f"{type(e).__name__}: {e}"}


def extract_ops(text: str) -> dict:
    """Extracción determinista del candidato ops (mismo mecanismo que
    validate_schema.py: fences → texto entero). Devuelve dict con
    method/envelope/ops/parse_error."""
    candidates = []
    for i, m in enumerate(FENCE_RE.finditer(text)):
        candidates.append((f"fence#{i}", m.group(1)))
    candidates.append(("whole", text))
    for method, blob in candidates:
        try:
            data = json.loads(blob)
        except (json.JSONDecodeError, ValueError):
            continue
        if isinstance(data, dict) and isinstance(data.get("ops"), list):
            return {"method": method, "envelope": True, "ops": data["ops"], "parse_error": None}
        if isinstance(data, list):
            return {"method": method, "envelope": False, "ops": data, "parse_error": None}
        if isinstance(data, dict) and "op" in data:
            return {"method": method, "envelope": False, "ops": [data], "parse_error": None}
        return {"method": method, "envelope": False, "ops": [],
                "parse_error": "json válido pero no es envelope ni lista ni op"}
    return {"method": None, "envelope": False, "ops": [], "parse_error": "sin candidato JSON parseable"}


def measure(text: str) -> dict:
    """Validez estructural (schema + contrato congelado) y semántica
    (apply_ops en sombra — mecanismo exacto de Z5) sobre el texto crudo."""
    ext = extract_ops(text)
    ops = ext["ops"]
    schema_ok, contract_ok = [], []
    for op in ops:
        schema_ok.append(OP_VALIDATOR.is_valid(op))
        contract_ok.append(validate_op(op) is None)
    structural_valid = bool(ops) and all(schema_ok) and all(contract_ok)
    sem_error = None
    sem_ok_bare = False
    if ops:
        result = apply_ops(HashStore(), ops)
        sem_ok_bare = bool(result.get("ok"))
        if not sem_ok_bare:
            err = result.get("error") or {}
            sem_error = {"code": err.get("code"), "message": err.get("message")}
    else:
        sem_error = {"code": "no_ops", "message": "sin ops que aplicar"}
    # Definición ESTRICTA fijada antes de resultados (divulgada en XXXV):
    # un envelope {"ops": []} no es una respuesta — el gate exige n_ops ≥ 1.
    return {
        "extraction": {k: ext[k] for k in ("method", "envelope", "parse_error")},
        "n_ops": len(ops),
        "structural_valid": structural_valid,
        "structural_detail": {"schema_per_op": schema_ok, "contract_per_op": contract_ok},
        "semantic_valid": sem_ok_bare and len(ops) >= 1,
        "semantic_valid_bare": sem_ok_bare,
        "semantic_error": sem_error,
    }


TRIVIAL_SYSTEM = "Eres un asistente de pruebas."
TRIVIAL_USER = "Responde exactamente: hola"


def probe_mechanism(base_url: str) -> tuple:
    """Probe de mecanismo (DIVULGADO, no cuenta en la batería): 1 llamada por
    variante con un prompt trivial que induce prosa. Criterio de aceptación =
    JSON CRUDO sin fences (json.loads del texto entero) ⇒ prueba de que el
    proveedor APLICA la restricción en el muestreo, no solo que responde 200.

    Defecto del run-1 (divulgado en RESULTADO XXXV): el criterio original
    (HTTP 200 + JSON parseable tras quitar fences) también pasaba para campos
    SILENCIOSAMENTE IGNORADOS — llama-cpp-python 0.3.38 ignora guided_json/
    structured_outputs y response_format solo acepta 'text'/'json_object'
    (medido: HTTP 500 literal_error + prosa con guided_json). La corrección
    NO toca los umbrales del gate (H1/H2 pre-registrados invariables).
    Devuelve (mechanism_name, extra_payload, probe_info)."""
    log = []
    for name, extra in constraint_variants():
        r = call(base_url, TRIVIAL_SYSTEM, TRIVIAL_USER, extra)
        raw_json = False
        if r["ok"]:
            try:
                json.loads(r["text"].strip())
                raw_json = True
            except (json.JSONDecodeError, ValueError):
                raw_json = False
        log.append({"variant": name, "accepted": raw_json, "ok": r["ok"],
                    "raw_json_no_fences": raw_json, "error": r["error"],
                    "finish_reason": r["finish_reason"],
                    "text_head": (r["text"][:80] if r["ok"] else None)})
        if raw_json:
            schema_based = name != "json_object_only"
            return name, extra, {"log": log, "schema_based": schema_based}
    return None, None, {"log": log, "schema_based": False}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base-url", default="http://127.0.0.1:8088")
    args = ap.parse_args()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")

    # Probe de mecanismo verificado (prompt trivial; divulgado, no cuenta).
    mechanism, extra, probe = probe_mechanism(args.base_url)
    print(f"[probe] mecanismo aceptado: {mechanism} (schema_based={probe['schema_based']})")
    for entry in probe["log"]:
        print(f"  - {entry['variant']}: accepted={entry['accepted']}"
              + (f" error={entry['error'][:80]}" if entry["error"] else ""))
    if mechanism is None:
        print("[probe] INOPERABLE: ningún mecanismo de restricción aceptado por el proveedor")

    records = []
    for task in TASKS:
        for condition in ("U", "C"):
            sys_msg, usr_msg = build_prompt(task, "zero")
            r = call(args.base_url, sys_msg, usr_msg, extra if condition == "C" else None)
            rec = {
                "tid": task.tid, "condition": condition, "model": MODEL,
                "mechanism": mechanism if condition == "C" else "none",
                "mechanism_schema_sha": SCHEMA_SHA if (condition == "C" and mechanism) else None,
                "dry_run": False, "ok": r["ok"], "error": r["error"],
                "provider_usage": r["usage"], "prompt_sha": r["prompt_sha"],
                "response_sha": r["response_sha"], "latency_s": r["latency_s"],
                "finish_reason": r["finish_reason"],
                "temperature": TEMPERATURE, "seed": SEED, "max_tokens": MAX_TOKENS,
                "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "response_text": r["text"],
            }
            if r["ok"]:
                rec.update(measure(r["text"]))
            else:
                rec.update({"extraction": {"method": None, "envelope": False,
                                           "parse_error": "llamada fallida"},
                            "n_ops": 0, "structural_valid": False,
                            "structural_detail": {"schema_per_op": [], "contract_per_op": []},
                            "semantic_valid": False, "semantic_valid_bare": False,
                            "semantic_error": {"code": "call_failed", "message": r["error"]}})
            records.append(rec)
            with RAW.open("a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"[{task.tid} {condition}] ok={r['ok']} structural={rec.get('structural_valid')} "
                  f"semantic={rec.get('semantic_valid')} latency={r['latency_s']}s "
                  f"finish={r['finish_reason']}")

    # ---- agregación + veredicto del gate Z6-P (pre-registrado, no tunable) ----
    n_ok = sum(1 for r in records if r["ok"])
    per = {}
    for cond in ("U", "C"):
        rs = [r for r in records if r["condition"] == cond]
        oks = [r for r in rs if r["ok"]]
        per[cond] = {
            "n_calls": len(rs), "n_ok": len(oks),
            "structural_valid": sum(1 for r in oks if r["structural_valid"]),
            "semantic_valid": sum(1 for r in oks if r["semantic_valid"]),
            "semantic_valid_bare": sum(1 for r in oks if r["semantic_valid_bare"]),
            "latency_mean_s": round(sum(r["latency_s"] for r in oks) / len(oks), 3) if oks else None,
            "completion_tokens_mean": (
                round(sum((r["provider_usage"]["completion_tokens"] or 0) for r in oks) / len(oks), 1)
                if oks else None),
        }
    h1_pass = None
    h2_pass = None
    if mechanism is not None and probe["schema_based"] and per["C"]["n_ok"] > 0:
        h1_rate = per["C"]["structural_valid"] / per["C"]["n_ok"]
        h1_pass = h1_rate >= 0.90
        u_sem = per["U"]["semantic_valid"] / per["U"]["n_ok"] if per["U"]["n_ok"] else 0.0
        c_sem = per["C"]["semantic_valid"] / per["C"]["n_ok"] if per["C"]["n_ok"] else 0.0
        h2_pass = (c_sem >= u_sem + 0.10) and (c_sem >= 0.50)
    if mechanism is None:
        veredicto = "INOPERABLE"
    elif not probe["schema_based"]:
        veredicto = "INOPERABLE-schema"  # solo json_object: no aplica el contrato
    elif h1_pass and h2_pass:
        veredicto = "PASS"
    else:
        veredicto = "FAIL"

    agg = {
        "gate": "Z6-P", "started_utc": started,
        "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": MODEL, "base_url": args.base_url,
        "schema_sha256": SCHEMA_SHA, "mechanism": mechanism,
        "mechanism_schema_based": probe["schema_based"], "probe_log": probe["log"],
        "n_records": len(records), "n_ok": n_ok, "per_condition": per,
        "H1": {"descripcion": "validez estructural C ≥ 90% (mecanismo)",
               "measured": (f"{per['C']['structural_valid']}/{per['C']['n_ok']}"
                            if (probe["schema_based"] and per["C"]["n_ok"]) else "n/a"),
               "pass": h1_pass},
        "H2": {"descripcion": "semántica C ≥ semántica U + 10pp Y ≥ 50% (gate)",
               "measured": (f"{per['C']['semantic_valid']}/{per['C']['n_ok']} vs "
                            f"{per['U']['semantic_valid']}/{per['U']['n_ok']}")
               if (probe["schema_based"] and per["C"]["n_ok"] and per["U"]["n_ok"]) else "n/a",
               "pass": h2_pass},
        "veredicto_z6p": veredicto,
        "rejection_codes": {},
        "authenticity": {"dry_runs": 0, "provider_usage_records":
                         sum(1 for r in records if r["provider_usage"]["source"] == "provider")},
        "disclosures": [
            "mecanismo VERIFICADO con probe trivial (JSON crudo sin fences = evidencia de aplicación real); defecto del run-1 divulgado (criterio de aceptación débil aceptó campo ignorado; run-1 preservado como z6_pilot_run1_*_INVALID_C); umbrales H1/H2 sin tocar",
            "definición ESTRICTA de validez semántica (n_ops ≥ 1 Y apply_ops ok) fijada ANTES de resultados; semantic_valid_bare registrado para transparencia",
            "temperature=0.0 + seed=42 (campaña E1 usa 0.2 — piloto ≠ campaña)",
            "max_tokens=512 (presupuesto CPU; finish_reason=length indica truncado)",
            "1 rep sin estimación de varianza — piloto (label P), no campaña",
        ],
    }
    for r in records:
        code = (r.get("semantic_error") or {}).get("code")
        if code:
            agg["rejection_codes"][code] = agg["rejection_codes"].get(code, 0) + 1
    AGG.write_text(json.dumps(agg, ensure_ascii=False, indent=2) + "\n")

    print(f"\n=== Z6-P ===")
    print(f"mecanismo: {mechanism} (schema_based={probe['schema_based']})")
    print(f"llamadas ok: {n_ok}/{len(records)}")
    for cond in ("U", "C"):
        p = per[cond]
        print(f"  {cond}: estructural {p['structural_valid']}/{p['n_ok']} · "
              f"semántica {p['semantic_valid']}/{p['n_ok']} · latencia media {p['latency_mean_s']}s")
    print(f"H1={h1_pass} H2={h2_pass} → VEREDICTO Z6-P: {veredicto}")
    print(f"raw: {RAW}\nagg: {AGG}")
    return 0 if n_ok == len(records) else 1


if __name__ == "__main__":
    sys.exit(main())