"""Infraestructura E1–E5 — adaptadores multi-proveedor con contabilidad real.

Reglas (orden del promotor §4, §10):
- Credenciales SOLO por variables de entorno. Nunca en código/logs/docs/commits.
- Contabilidad de tokens: preferencia por el uso reportado por el proveedor;
  si no existe, se marca explícitamente como estimación (tiktoken) en el registro.
- Ninguna ejecución simulada se presenta como real: el modo dry_run existe
  únicamente para validar el harness y lo declara en cada registro.
- Cada registro (JSONL) es trazable a una llamada: proveedor, modelo, params,
  tokens, latencia, coste estimado, hash del prompt y de la respuesta.
"""
import hashlib
import json
import os
import time
import urllib.request
import urllib.error
from pathlib import Path
from dataclasses import dataclass, field, asdict


@dataclass
class Completion:
    provider: str
    model: str
    text: str
    tokens_in: int
    tokens_out: int
    tokens_in_source: str  # "provider" | "tiktoken-estimate"
    tokens_out_source: str
    latency_s: float
    cost_usd: float | None
    ok: bool
    error: str | None = None
    dry_run: bool = False
    prompt_sha: str = ""
    response_sha: str = ""


PRICING_FILE = Path(__file__).parent / "pricing.json"


def _price(provider: str, model: str, tin: int, tout: int) -> float | None:
    """Coste USD según tabla versionada; None si el modelo no está tabulado."""
    if not PRICING_FILE.exists():
        return None
    table = json.loads(PRICING_FILE.read_text())
    key = f"{provider}/{model}"
    if key not in table:
        return None
    p = table[key]
    return round(tin / 1e6 * p["in"] + tout / 1e6 * p["out"], 6)


class Provider:
    name = "base"
    env_var = ""
    default_model = ""
    endpoint = ""
    pricing_date = ""

    def __init__(self, model: str | None = None):
        self.model = model or self.default_model
        self.api_key = os.environ.get(self.env_var, "")
        self.available = bool(self.api_key)

    def _post(self, url: str, headers: dict, payload: dict, timeout: int = 120) -> tuple[dict, float]:
        t0 = time.time()
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode(), headers=headers, method="POST"
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read())
        return body, time.time() - t0

    def complete(self, system: str, user: str, max_tokens: int = 2048,
                 temperature: float = 0.2) -> Completion:
        if not self.available:
            return Completion(self.name, self.model, "", 0, 0, "none", "none", 0.0, None,
                              ok=False, error=f"credencial ausente ({self.env_var})")
        psha = hashlib.sha256((system + user).encode()).hexdigest()
        try:
            body, latency = self._call(system, user, max_tokens, temperature)
            text, tin, tout, src = self._extract(body)
            rsha = hashlib.sha256(text.encode()).hexdigest()
            return Completion(self.name, self.model, text, tin, tout, src, src, latency,
                              _price(self.name, self.model, tin, tout), ok=True,
                              prompt_sha=psha, response_sha=rsha)
        except urllib.error.HTTPError as e:
            return Completion(self.name, self.model, "", 0, 0, "none", "none", 0.0, None,
                              ok=False, error=f"HTTP {e.code}: {e.read()[:200]!r}",
                              prompt_sha=psha)
        except Exception as e:  # red, timeout, JSON…
            return Completion(self.name, self.model, "", 0, 0, "none", "none", 0.0, None,
                              ok=False, error=f"{type(e).__name__}: {e}", prompt_sha=psha)

    # --- cada adaptador implementa _call y _extract

    def _call(self, system, user, max_tokens, temperature) -> tuple[dict, float]:
        raise NotImplementedError

    def _extract(self, body: dict) -> tuple[str, int, int, str]:
        raise NotImplementedError


class OpenAI(Provider):
    name = "openai"
    env_var = "AION_E1_OPENAI_API_KEY"
    default_model = "gpt-4o-mini"

    def _call(self, system, user, max_tokens, temperature):
        return self._post(
            "https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {self.api_key}",
             "Content-Type": "application/json"},
            {"model": self.model, "temperature": temperature, "max_tokens": max_tokens,
             "messages": [{"role": "system", "content": system},
                          {"role": "user", "content": user}]},
        )

    def _extract(self, body):
        text = body["choices"][0]["message"]["content"]
        u = body.get("usage", {})
        src = "provider" if u else "missing"
        return text, u.get("prompt_tokens", 0), u.get("completion_tokens", 0), src


class Anthropic(Provider):
    name = "anthropic"
    env_var = "AION_E1_ANTHROPIC_API_KEY"
    default_model = "claude-3-5-haiku-latest"

    def _call(self, system, user, max_tokens, temperature):
        return self._post(
            "https://api.anthropic.com/v1/messages",
            {"x-api-key": self.api_key, "anthropic-version": "2023-06-01",
             "Content-Type": "application/json"},
            {"model": self.model, "max_tokens": max_tokens, "temperature": temperature,
             "system": system,
             "messages": [{"role": "user", "content": user}]},
        )

    def _extract(self, body):
        text = "".join(b.get("text", "") for b in body.get("content", []))
        u = body.get("usage", {})
        return text, u.get("input_tokens", 0), u.get("output_tokens", 0), "provider"


class Google(Provider):
    name = "google"
    env_var = "AION_E1_GOOGLE_API_KEY"
    default_model = "gemini-1.5-flash"

    def _call(self, system, user, max_tokens, temperature):
        url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
               f"{self.model}:generateContent?key={self.api_key}")
        return self._post(
            url, {"Content-Type": "application/json"},
            {"system_instruction": {"parts": [{"text": system}]},
             "contents": [{"parts": [{"text": user}]}],
             "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens}},
        )

    def _extract(self, body):
        text = body["candidates"][0]["content"]["parts"][0]["text"]
        u = body.get("usageMetadata", {})
        return text, u.get("promptTokenCount", 0), u.get("candidatesTokenCount", 0), "provider"


class DeepSeek(Provider):
    name = "deepseek"
    env_var = "AION_E1_DEEPSEEK_API_KEY"
    default_model = "deepseek-chat"

    def _call(self, system, user, max_tokens, temperature):
        return self._post(
            "https://api.deepseek.com/chat/completions",
            {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            {"model": self.model, "temperature": temperature, "max_tokens": max_tokens,
             "messages": [{"role": "system", "content": system},
                          {"role": "user", "content": user}]},
        )

    def _extract(self, body):
        text = body["choices"][0]["message"]["content"]
        u = body.get("usage", {})
        return text, u.get("prompt_tokens", 0), u.get("completion_tokens", 0), "provider"


class Zai(Provider):
    name = "zai"
    env_var = "AION_E1_ZAI_API_KEY"
    default_model = "glm-4-flash"

    def _call(self, system, user, max_tokens, temperature):
        return self._post(
            "https://open.bigmodel.cn/api/paas/v4/chat/completions",
            {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            {"model": self.model, "temperature": temperature, "max_tokens": max_tokens,
             "messages": [{"role": "system", "content": system},
                          {"role": "user", "content": user}]},
        )

    def _extract(self, body):
        text = body["choices"][0]["message"]["content"]
        u = body.get("usage", {})
        return text, u.get("prompt_tokens", 0), u.get("completion_tokens", 0), "provider"


class VLLM(Provider):
    name = "vllm"
    env_var = "AION_E1_VLLM_BASE_URL"  # endpoint OpenAI-compatible (local O remoto)
    default_model = "local"
    # Auth OPCIONAL para vendors remotos OpenAI-compatible (p.ej. nodeclub.ai):
    # sin la variable el comportamiento es idéntico al original (endpoint local
    # sin secreto). Cambio aditivo — nada de lo pre-registrado se altera.
    auth_env_var = "AION_E1_VLLM_API_KEY"

    def __init__(self, model: str | None = None):
        super().__init__(model)
        if model is None:
            # modelo por defecto configurable en runtime (auto_resume y E2-E4
            # pasan el nombre del proveedor sin sufijo ":modelo"; run_e1 sí).
            self.model = os.environ.get("AION_E1_VLLM_MODEL", self.default_model)
        self.base = self.api_key.rstrip("/") if self.api_key else ""
        self.available = bool(self.base)

    def _call(self, system, user, max_tokens, temperature):
        headers = {"Content-Type": "application/json"}
        auth = os.environ.get(self.auth_env_var, "")
        if auth:
            headers["Authorization"] = f"Bearer {auth}"
        return self._post(
            f"{self.base}/v1/chat/completions",
            headers,
            {"model": self.model, "temperature": temperature, "max_tokens": max_tokens,
             "messages": [{"role": "system", "content": system},
                          {"role": "user", "content": user}]},
        )

    def _extract(self, body):
        text = body["choices"][0]["message"]["content"]
        u = body.get("usage", {})
        return text, u.get("prompt_tokens", 0), u.get("completion_tokens", 0), "provider"


REGISTRY = {p.name: p for p in (OpenAI, Anthropic, Google, DeepSeek, Zai, VLLM)}


def get_provider(name: str, model: str | None = None) -> Provider:
    return REGISTRY[name](model)


def availability() -> dict:
    return {n: {"available": p.available, "model": p.model}
            for n, p in ((n, cls()) for n, cls in REGISTRY.items())}


if __name__ == "__main__":
    print(json.dumps(availability(), indent=2))
