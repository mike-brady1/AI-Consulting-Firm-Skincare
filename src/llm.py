"""Thin multi-provider LLM wrapper with tracing.

Uses LiteLLM so one interface can call Claude, GPT, Mistral, etc.
Set MOCK=1 to run the whole pipeline offline with canned answers (plumbing test only:
mock outputs are NOT results and must never be reported as "mesuré").

SEED is only sent to providers that accept it (OpenAI and Mistral do, Anthropic does not: LiteLLM
raises UnsupportedParamsError if it is sent). Each trace records `seed_applied`; calls without a
seed are not reproducible token for token, so their logged outputs are the reference.
Likewise TEMPERATURE is only sent to models that accept it: the Claude 5.5 family has reasoning always on
and only runs at its own sampling settings (`temperature_applied` is false in their traces).
"""
import functools
import threading
import json
import os
import re
import time
import uuid
from pathlib import Path

MOCK = os.getenv("MOCK", "0") == "1"
# MOCK runs write under experiments/mock/ (ignored by git): plumbing numbers can never mix with real results.
EXP_DIR = Path(__file__).resolve().parent.parent / "experiments" / ("mock" if MOCK else "")
TRACE_DIR = EXP_DIR / "traces"
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.2"))
SEED = int(os.getenv("SEED", "42"))

_run_id = os.getenv("RUN_ID") or time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]


def run_id() -> str:
    return _run_id


_trace_lock = threading.Lock()  # calls run in parallel threads (run_eval --workers): one line at a time
RETRIES = 3  # retry a call refused for rate limits or a temporary provider error (more likely in parallel)


def trace(event: dict) -> None:
    """Append one event to experiments/traces/<run_id>.jsonl."""
    event = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "run_id": _run_id, **event}
    line = json.dumps(event, ensure_ascii=False) + "\n"
    with _trace_lock:
        TRACE_DIR.mkdir(parents=True, exist_ok=True)
        with open(TRACE_DIR / f"{_run_id}.jsonl", "a", encoding="utf-8") as f:
            f.write(line)


def parse_json(text: str):
    """Parse the first JSON object in a model answer."""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        match = re.search(r"\{.*\}", text or "", re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
    return None


@functools.lru_cache(maxsize=None)
def _litellm():
    """Import LiteLLM once, without its console noise ("Provider List", "Give Feedback / Get Help" banners and
    library warnings such as Gemini's temperature deprecation). Real errors still reach us as exceptions and are
    reported in run_eval's status column and in the traces."""
    import logging
    import litellm
    litellm.suppress_debug_info = True
    logging.getLogger("LiteLLM").setLevel(logging.ERROR)
    return litellm


def missing_keys(models: list[str]) -> dict[str, list[str]]:
    """{model: API key names to set} for every model whose key is not in the environment (no API call).
    An empty line in .env (OPENAI_API_KEY=) counts as missing, not as a key."""
    for name, value in list(os.environ.items()):
        if name.endswith("_API_KEY") and not value.strip():
            del os.environ[name]
    litellm = _litellm()
    missing = {}
    for model in dict.fromkeys(models):
        check = litellm.validate_environment(model=model)
        if not check.get("keys_in_environment"):
            missing[model] = check.get("missing_keys") or ["(unknown key name)"]
    return missing


@functools.lru_cache(maxsize=None)
def seed_supported(model: str) -> bool:
    """True if LiteLLM can pass `seed` to this model's provider."""
    litellm = _litellm()
    try:
        params = litellm.get_supported_openai_params(model=model)
    except Exception:
        return False
    return "seed" in (params or [])


@functools.lru_cache(maxsize=None)
def temperature_supported(model: str) -> bool:
    """False for models LiteLLM's model map flags as rejecting sampling params (Claude 5.5 family)."""
    litellm = _litellm()
    entry = litellm.model_cost.get(model) or litellm.model_cost.get(model.split("/", 1)[-1]) or {}
    return entry.get("supports_sampling_params") is not False


def _repo_path(path) -> str:
    """Path relative to the repository root when it is inside it (traces stay the same on every machine)."""
    p = Path(path).resolve()
    try:
        return p.relative_to(EXP_DIR.parent.parent if MOCK else EXP_DIR.parent).as_posix()
    except ValueError:
        return p.as_posix()


def _user_content(user: str, images: list[str] | None):
    """Plain text, or text + images as data URIs (OpenAI-style content parts, low detail: 85 tokens each)."""
    if not images:
        return user
    import base64
    parts = [{"type": "text", "text": user}]
    for path in images:
        data = base64.b64encode(Path(path).read_bytes()).decode()
        mime = "image/png" if str(path).lower().endswith(".png") else "image/jpeg"
        parts.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}", "detail": "low"}})
    return parts


def call(role: str, model: str, system: str, user: str, prompt_version: str,
         temperature: float | None = None, seed: int | None = None, images: list[str] | None = None) -> dict:
    """Call a model, return {"text", "json", "latency_s", "cost_usd"} and log a trace.

    temperature / seed override TEMPERATURE / SEED for this call (best-of-N sampling); the trace logs
    the values actually sent. images: image files sent with the user message (vision models only); the trace
    logs their paths.
    """
    temperature = TEMPERATURE if temperature is None else temperature
    seed = SEED if seed is None else seed
    start = time.perf_counter()
    cost = 0.0
    seed_applied = False
    temperature_applied = False
    served = None
    if MOCK:
        from mock import mock_answer
        text = mock_answer(role, user)
    else:
        litellm = _litellm()
        seed_applied = seed_supported(model)
        temperature_applied = temperature_supported(model)
        extra = {}
        if temperature_applied:
            extra["temperature"] = temperature
        if seed_applied:
            extra["seed"] = seed
        resp = litellm.completion(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": _user_content(user, images)}],
            num_retries=RETRIES,
            **extra,
        )
        text = resp.choices[0].message.content
        served = getattr(resp, "model", None)
        try:
            cost = litellm.completion_cost(completion_response=resp) or 0.0
        except Exception:
            cost = 0.0
    latency = time.perf_counter() - start
    parsed = parse_json(text)
    trace({
        "type": "llm_call", "role": role, "model": "mock" if MOCK else model, "model_served": served,
        "prompt_version": prompt_version,
        "temperature": temperature if temperature_applied else None, "temperature_applied": temperature_applied,
        "seed": seed if seed_applied else None, "seed_applied": seed_applied,
        "latency_s": round(latency, 3), "cost_usd": cost, "json_ok": parsed is not None,
        "input": user[:2000], "images": [_repo_path(i) for i in images] if images else None,
        "output": (text or "")[:4000],
    })
    return {"text": text, "json": parsed, "latency_s": latency, "cost_usd": cost}
