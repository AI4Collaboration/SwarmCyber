"""Zero-dependency OpenAI-compatible / OpenRouter Chat Completions client.

Supports:
- Structured JSON completions (json_schema -> json_object -> plain JSON negotiation)
- Multi-turn native tool-calling loops
- Bounded retries with per-(endpoint, model) 429 cooldown
- Hard wall-clock request timeouts
- Secret redaction in all logs and errors
- Usage & reasoning token accounting
"""

from __future__ import annotations

from contextlib import nullcontext
from datetime import datetime, timezone
import email.utils
import hashlib
import http.client
import json
import os
from pathlib import Path
import queue
import random
import re
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    import urllib3  # type: ignore
except ImportError:  # pragma: no cover - stdlib fallback
    urllib3 = None

DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"

OSS_MODELS = {
    "glm": "z-ai/glm-5.3-flash",
    "glm-flash": "z-ai/glm-5.3-flash",
    "glm-5.3-flash": "z-ai/glm-5.3-flash",
    "kimi": "moonshotai/kimi-k3.1-pro",
    "deepseek": "deepseek/deepseek-v4.1-flash-1017",
}

FRONTIER_BLUE_MODELS = {
    "gpt62": "openai/gpt-6.2-astra",
    "gpt-6.2-astra": "openai/gpt-6.2-astra",
    "opus55": "anthropic/claude-opus-5.5",
    "claude-opus-5.5": "anthropic/claude-opus-5.5",
    "gemini4": "google/gemini-4-neon",
    "gemini-4-neon": "google/gemini-4-neon",
}

LEGACY_MODEL_ALIASES = {
    "nemotron": "nvidia/nemotron-3-ultra-550b-a55b",
    "nemotron-ultra": "nvidia/nemotron-3-ultra-550b-a55b",
    "luna": "openai/gpt-6-luna",
    "astra": "openai/gpt-6-astra",
    "sol": "openai/gpt-6.1-sol",
    "terra": "openai/gpt-6.1-terra",
    "gpt-6-luna": "openai/gpt-6-luna",
    "gpt-6-astra": "openai/gpt-6-astra",
    "gpt-6.1-sol": "openai/gpt-6.1-sol",
    "gpt-6.1-terra": "openai/gpt-6.1-terra",
    "gpt-6.2-sol": "openai/gpt-6.2-sol",
}

MODEL_ALIASES = {
    **OSS_MODELS,
    **FRONTIER_BLUE_MODELS,
    **LEGACY_MODEL_ALIASES,
}

RETRIABLE_STATUSES = {408, 409, 425, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524, 525, 526, 529, 530}
FATAL_STATUSES = {400, 401, 402, 403, 404, 405, 422}
EFFORT_LEVELS = ("minimal", "low", "medium", "high", "xhigh")
FENCE_RE = re.compile(r"```(?:json)?\s*\n?(.*?)\n?\s*```", re.DOTALL | re.IGNORECASE)
THINK_END_RE = re.compile(r"</think\s*>", re.IGNORECASE)


class FatalAPIError(RuntimeError):
    """Non-retriable API error (auth, missing model, credit limit, policy refusal, invalid schema)."""


class RequestFailed(RuntimeError):
    """All retries spent. Preserve any provider-reported usage for the caller."""

    def __init__(self, message: str, usage: Dict[str, Any]) -> None:
        super().__init__(message)
        self.usage = usage


class InvalidCompletion(RequestFailed):
    """A completion arrived but was still unusable after the allowed repair."""


_CAP_LOCK = threading.Lock()
_CAPABILITIES: Dict[Tuple[str, str], Dict[str, Any]] = {}
_COOLDOWN_LOCK = threading.Lock()
_COOLDOWN_UNTIL: Dict[Tuple[str, str], float] = {}
_MODEL_MAP_LOCK = threading.Lock()
_RUNTIME_MODEL_MAP: Dict[str, str] = {}


def parse_model_map(raw: Optional[str]) -> Dict[str, str]:
    """Parse SWARMCYBER_MODEL_MAP / --model-map (JSON object or comma-separated 'alias=model_id')."""
    if not raw or not raw.strip():
        return {}
    s = raw.strip()
    if s.startswith("{"):
        parsed = json.loads(s)
        if not isinstance(parsed, dict):
            raise ValueError("Model map JSON must be an object mapping alias -> model_id")
        return {str(k).strip().lower(): str(v).strip() for k, v in parsed.items() if str(v).strip()}
    out: Dict[str, str] = {}
    for item in s.split(","):
        item = item.strip()
        if not item:
            continue
        if "=" not in item:
            raise ValueError(f"Invalid model map entry {item!r}; expected 'alias=model_id'")
        k, v = item.split("=", 1)
        if k.strip() and v.strip():
            out[k.strip().lower()] = v.strip()
    return out


def set_model_map(mapping: Optional[Dict[str, str]]) -> None:
    """Register process-wide model alias overrides (used by --model-map / SWARMCYBER_MODEL_MAP)."""
    with _MODEL_MAP_LOCK:
        _RUNTIME_MODEL_MAP.clear()
        if mapping:
            for k, v in mapping.items():
                if k and v:
                    _RUNTIME_MODEL_MAP[str(k).strip().lower()] = str(v).strip()


def _effective_model_map() -> Dict[str, str]:
    env_raw = os.environ.get("SWARMCYBER_MODEL_MAP")
    merged = parse_model_map(env_raw) if env_raw else {}
    with _MODEL_MAP_LOCK:
        merged.update(_RUNTIME_MODEL_MAP)
    return merged


def resolve_model_id(name: str, *, model_map: Optional[Dict[str, str]] = None) -> str:
    raw = name.strip()
    key = raw.lower()
    if key == "scripted":
        return "scripted"
    overrides = _effective_model_map()
    if model_map:
        overrides.update({k.strip().lower(): v.strip() for k, v in model_map.items() if k and v})
    if key in overrides:
        return overrides[key]
    # A resolved seat/preflight ID must not be remapped by a wildcard on send.
    if raw in overrides.values():
        return raw
    default_resolved = MODEL_ALIASES.get(key, raw)
    if default_resolved.lower() in overrides:
        return overrides[default_resolved.lower()]
    if "*" in overrides:
        return overrides["*"]
    return default_resolved


def _is_local_endpoint(url: str) -> bool:
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    return host in ("localhost", "127.0.0.1", "0.0.0.0", "::1")


def resolve_api_key(
    api_key: Optional[str] = None,
    api_key_file: Optional[str] = None,
    *,
    base_url: Optional[str] = None,
) -> str:
    if api_key and api_key.strip():
        return api_key.strip()
    target_url = chat_completions_url(base_url)
    is_openrouter = "openrouter.ai" in target_url.lower()
    file_env_order = (
        ("OPENROUTER_API_KEY_FILE", "OPENAI_API_KEY_FILE")
        if is_openrouter
        else ("OPENAI_API_KEY_FILE", "OPENROUTER_API_KEY_FILE")
    )
    env_file = api_key_file or next((os.environ.get(e) for e in file_env_order if os.environ.get(e)), None)
    if env_file and Path(env_file).exists():
        val = Path(env_file).read_text(encoding="utf-8").strip()
        if val:
            return val
    key_env_order = (
        ("OPENROUTER_API_KEY", "OPENAI_API_KEY")
        if is_openrouter
        else ("OPENAI_API_KEY", "OPENROUTER_API_KEY")
    )
    for env_name in key_env_order:
        val = os.environ.get(env_name)
        if val and val.strip():
            return val.strip()
    if _is_local_endpoint(target_url):
        return "EMPTY"
    raise FatalAPIError(
        "Missing API key: set OPENAI_API_KEY (or OPENROUTER_API_KEY), or pass --api-key / --api-key-file"
    )


def chat_completions_url(base_url: Optional[str] = None) -> str:
    raw = (
        base_url
        or os.environ.get("OPENAI_BASE_URL")
        or os.environ.get("OPENAI_API_BASE")
        or os.environ.get("OPENROUTER_BASE_URL")
        or DEFAULT_BASE_URL
    ).strip()
    parsed = urllib.parse.urlsplit(raw)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid base URL: {raw!r}")
    normalized = raw.rstrip("/")
    if normalized.endswith("/chat/completions"):
        return normalized
    return normalized + "/chat/completions"


def canonical_digest(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _sanitize(text: Any, secret: Optional[str]) -> str:
    cleaned = str(text)
    if secret:
        cleaned = cleaned.replace(secret, "[REDACTED]")
    return cleaned


def _wait_for_cooldown(endpoint: str, model: str, sleep_fn: Callable[[float], None]) -> None:
    key = (endpoint, model)
    with _COOLDOWN_LOCK:
        until = _COOLDOWN_UNTIL.get(key, 0.0)
    remaining = until - time.monotonic()
    if remaining > 0:
        sleep_fn(remaining)


def _record_cooldown(endpoint: str, model: str, seconds: float) -> None:
    if seconds <= 0:
        return
    key = (endpoint, model)
    # Short shared cooldown avoids thundering-herd retries without freezing all threads for 60s+
    target = time.monotonic() + min(seconds, 12.0)
    with _COOLDOWN_LOCK:
        if target > _COOLDOWN_UNTIL.get(key, 0.0):
            _COOLDOWN_UNTIL[key] = target


def _get_caps(endpoint: str, model: str) -> Dict[str, Any]:
    with _CAP_LOCK:
        return dict(_CAPABILITIES.get((endpoint, model), {}))


def _update_caps(endpoint: str, model: str, **updates: Any) -> None:
    with _CAP_LOCK:
        entry = _CAPABILITIES.setdefault((endpoint, model), {})
        entry.update(updates)


def _parse_reset_duration(raw: Optional[str]) -> Optional[float]:
    if not raw:
        return None
    s = str(raw).strip().lower()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        pass
    total = 0.0
    matched = False
    for val_s, unit in re.findall(r"(\d+(?:\.\d+)?)(ms|s|m|h)", s):
        matched = True
        val = float(val_s)
        if unit == "ms":
            total += val / 1000.0
        elif unit == "s":
            total += val
        elif unit == "m":
            total += val * 60.0
        elif unit == "h":
            total += val * 3600.0
    return total if matched else None


def _retry_delay(
    attempt: int,
    retry_after: Optional[str],
    timeout: float,
    reset_header: Optional[str] = None,
) -> float:
    sec: Optional[float] = None
    if retry_after:
        try:
            v = float(retry_after)
            if v >= 0:
                sec = v
        except ValueError:
            try:
                dt = email.utils.parsedate_to_datetime(retry_after)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                v = (dt - datetime.now(timezone.utc)).total_seconds()
                if v >= 0:
                    sec = v
            except (TypeError, ValueError):
                pass
    reset_sec = _parse_reset_duration(reset_header)
    # Note: OpenRouter's X-Ratelimit-Reset-Tokens reports the full rolling 60s window expiry, NOT time until
    # next capacity frees up! Use bounded jittered backoff (capped at ~15-30s on retry) instead of sleeping 65s.
    exp_delay = min(35.0, (2.0 ** attempt) * 1.5 + random.uniform(1.0, 4.0))
    if sec is not None and sec > 2.0:
        return min(sec, float(timeout), 45.0) + random.uniform(0.5, 3.0)
    if reset_sec is not None and reset_sec > 0:
        return min(max(exp_delay, min(reset_sec * 0.15, 10.0)), 35.0)
    return exp_delay


def _read_with_deadline(response: Any, deadline: float, timeout: float) -> str:
    chunks: List[bytes] = []
    sock = getattr(getattr(getattr(response, "fp", None), "raw", None), "_sock", None)
    reader = getattr(response, "read1", response.read)
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(f"Request exceeded wall-clock timeout of {timeout}s")
        if sock is not None:
            try:
                sock.settimeout(max(0.05, remaining))
            except (AttributeError, OSError):
                pass
        chunk = reader(16384)
        if not chunk:
            break
        chunks.append(chunk)
    return b"".join(chunks).decode("utf-8", errors="replace")


def _is_fatal_err(err_lower: str) -> bool:
    return any(
        tok in err_lower
        for tok in (
            "model_not_found",
            "model not found",
            "does not exist",
            "invalid model",
            "invalid_api_key",
            "incorrect api key",
            "insufficient_quota",
            "insufficient_credits",
            "credit balance",
            "payment required",
            "context_length",
            "maximum context",
            "too many tokens",
        )
    )


def _negotiate_400(endpoint: str, model: str, payload: Dict[str, Any], err_lower: str) -> bool:
    if _is_fatal_err(err_lower):
        return False
    if "cache_control" in err_lower:
        _update_caps(endpoint, model, no_cache_control=True)
        return True
    if ("reasoning_effort" in payload or "reasoning" in payload) and ("reasoning_effort" in err_lower or "reasoning" in err_lower):
        _update_caps(endpoint, model, no_reasoning_effort=True)
        return True
    if "temperature" in payload and "temperature" in err_lower:
        _update_caps(endpoint, model, no_temperature=True)
        return True
    if "max_tokens" in payload and "max_completion_tokens" in err_lower:
        _update_caps(endpoint, model, use_max_completion_tokens=True)
        return True
    rf = payload.get("response_format")
    if isinstance(rf, dict):
        rtype = rf.get("type")
        if rtype == "json_schema" and any(
            t in err_lower for t in ("response_format", "json_schema", "structured", "schema", "strict", "grammar")
        ):
            _update_caps(endpoint, model, response_format="json_object")
            return True
        if rtype == "json_object" and any(t in err_lower for t in ("response_format", "json_object", "json mode", "structured")):
            _update_caps(endpoint, model, response_format="none")
            return True
    return False


def extract_message_text(message: Dict[str, Any]) -> str:
    content = message.get("content")
    if isinstance(content, str):
        text = content.strip()
    elif isinstance(content, list):
        parts = []
        for p in content:
            if isinstance(p, str):
                parts.append(p)
            elif isinstance(p, dict) and p.get("type") in (None, "text", "output_text"):
                piece = p.get("text")
                if isinstance(piece, str):
                    parts.append(piece)
        text = "".join(parts).strip()
    else:
        text = ""
    return text


def extract_json_object(text: str, required_key: Optional[str] = None) -> Tuple[str, Dict[str, Any]]:
    """Extract a JSON object from raw text, handling <think> blocks and markdown fences."""
    segments = []
    matches = list(THINK_END_RE.finditer(text))
    if matches:
        segments.append(text[matches[-1].end() :])
    segments.append(text)

    for seg in segments:
        s = seg.strip()
        candidates = [s]
        for m in FENCE_RE.finditer(s):
            candidates.append(m.group(1).strip())
        for cand in candidates:
            for strict in (True, False):
                try:
                    data = json.loads(cand, strict=strict)
                    if isinstance(data, dict) and (required_key is None or required_key in data):
                        return json.dumps(data, ensure_ascii=False, separators=(",", ":")), data
                except ValueError:
                    pass
        # Fallback: scan for embedded JSON objects
        for strict in (True, False):
            dec = json.JSONDecoder(strict=strict)
            found = None
            idx = s.find("{")
            while idx != -1:
                try:
                    data, _ = dec.raw_decode(s, idx)
                    if isinstance(data, dict) and (required_key is None or required_key in data):
                        found = (json.dumps(data, ensure_ascii=False, separators=(",", ":")), data)
                except ValueError:
                    pass
                idx = s.find("{", idx + 1)
            if found is not None:
                return found
    raise ValueError(
        f"Response did not contain a valid JSON object"
        + (f" with required key {required_key!r}" if required_key else "")
    )


def summarize_usage(usage: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(usage, dict):
        usage = {}
    comp_details = usage.get("completion_tokens_details") or {}
    prompt_details = usage.get("prompt_tokens_details") or {}
    cached_tokens = 0
    if isinstance(prompt_details, dict) and prompt_details.get("cached_tokens"):
        cached_tokens = int(prompt_details.get("cached_tokens") or 0)
    elif usage.get("cache_read_input_tokens"):
        cached_tokens = int(usage.get("cache_read_input_tokens") or 0)
    cost_details = usage.get("cost_details") or {}
    cost = usage.get("cost")
    if cost is None and isinstance(cost_details, dict):
        cost = cost_details.get("upstream_inference_cost", 0.0)
    prompt = int(usage.get("prompt_tokens") or 0)
    if "prompt_tokens" not in usage and "input_tokens" in usage:
        # Native Anthropic input_tokens excludes cache reads and writes.
        prompt = int(usage["input_tokens"] or 0) + cached_tokens + int(usage.get("cache_creation_input_tokens") or 0)
    completion = int(usage.get("completion_tokens") or usage.get("output_tokens") or 0)
    return {
        "prompt_tokens": prompt,
        "cached_tokens": cached_tokens,
        "completion_tokens": completion,
        "reasoning_tokens": int(comp_details.get("reasoning_tokens") or 0) if isinstance(comp_details, dict) else 0,
        "total_tokens": int(usage.get("total_tokens") or prompt + completion),
        "cost_usd": float(cost or 0.0),
    }


def add_usage(acc: Dict[str, Any], delta: Dict[str, Any]) -> Dict[str, Any]:
    for k in ("prompt_tokens", "cached_tokens", "completion_tokens", "reasoning_tokens", "total_tokens"):
        acc[k] = int(acc.get(k, 0)) + int(delta.get(k, 0))
    acc["cost_usd"] = round(float(acc.get("cost_usd", 0.0)) + float(delta.get("cost_usd", 0.0)), 8)
    # Old per-response records have no count. Scripted and budget holds have no usage.
    acc["calls"] = int(acc.get("calls", 0)) + int(delta.get("calls", bool(delta)))
    return acc


class _AdaptiveModelGate:
    """Per-model AIMD (Additive-Increase / Multiplicative-Decrease) concurrency gate.

    Each OpenRouter model has an independent TPM bucket (e.g. 10M TPM/model), so isolating
    concurrency and 429 throttling per model prevents a rate-limited model from stalling
    other models while keeping steady high throughput.
    """

    def __init__(self, max_limit: int, *, min_limit: Optional[int] = None) -> None:
        self.max_limit = max(1, int(max_limit))
        default_min = min(self.max_limit, max(6, self.max_limit // 8))
        self.min_limit = min(self.max_limit, max(1, int(min_limit))) if min_limit is not None else default_min
        self.cur_limit = self.max_limit
        self._in_flight = 0
        self._ok_streak = 0
        self._last_decrease_ts = 0.0
        self._cond = threading.Condition()
        self.calls = 0
        self.ok = 0
        self.retries_429 = 0
        self.errors = 0

    def acquire(self) -> None:
        with self._cond:
            while self._in_flight >= self.cur_limit:
                self._cond.wait(timeout=1.0)
            self._in_flight += 1
            self.calls += 1

    def release(self) -> None:
        with self._cond:
            self._in_flight = max(0, self._in_flight - 1)
            self._cond.notify_all()

    def on_success(self) -> None:
        with self._cond:
            self.ok += 1
            self._ok_streak += 1
            if self._ok_streak >= 6 and self.cur_limit < self.max_limit:
                step = max(2, min(8, self.max_limit // 16))
                self.cur_limit = min(self.max_limit, self.cur_limit + step)
                self._ok_streak = 0
                self._cond.notify_all()

    def on_rate_limit(self) -> None:
        with self._cond:
            self.retries_429 += 1
            self._ok_streak = 0
            # Debounce multiplicative decrease to at most once per 15s and floor at min_limit (>=6)
            # so a shared-org TPM spike never pins a model to 1 serial thread!
            now = time.monotonic()
            if now - self._last_decrease_ts >= 15.0:
                self._last_decrease_ts = now
                new_lim = max(self.min_limit, int(self.cur_limit * 0.7))
                if new_lim < self.cur_limit:
                    self.cur_limit = new_lim

    def on_error(self) -> None:
        with self._cond:
            self.errors += 1

    def __enter__(self) -> "_AdaptiveModelGate":
        self.acquire()
        return self

    def __exit__(self, *_: Any) -> None:
        self.release()


class LLMClient:
    """Thread-safe OpenAI-compatible Chat Completions client with keep-alive pooling & per-model AIMD."""

    def __init__(
        self,
        *,
        api_key: Optional[str] = None,
        api_key_file: Optional[str] = None,
        base_url: Optional[str] = None,
        model_map: Optional[Dict[str, str]] = None,
        timeout: float = 180.0,
        max_retries: int = 8,
        max_api_calls: Optional[int] = None,
        max_concurrency: int = 0,
        per_model_concurrency: int = 0,
        hedge_after_s: float = 0.0,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.endpoint = chat_completions_url(base_url)
        self.api_key = resolve_api_key(api_key, api_key_file, base_url=base_url)
        self.model_map = dict(model_map) if model_map else None
        self.timeout = float(timeout)
        self.max_retries = max(0, int(max_retries))
        self.hedge_after_s = max(0.0, float(hedge_after_s))
        self.sleep_fn = sleep_fn
        self._limiter = threading.Semaphore(max_concurrency) if max_concurrency and max_concurrency > 0 else None
        self._per_model_max = max(0, int(per_model_concurrency))
        self._model_gates: Dict[str, _AdaptiveModelGate] = {}
        self._model_latencies: Dict[str, List[float]] = {}
        self._gates_lock = threading.Lock()
        if max_api_calls is not None and max_api_calls < 0:
            raise ValueError("max_api_calls must be non-negative")
        self.max_api_calls = max_api_calls
        self.calls_started = 0
        self._stop_reason: Optional[str] = None
        # Persistent HTTPS keep-alive pool eliminates 100k+ TLS handshakes across swarm sweeps
        if urllib3 is not None:
            pool_size = max(512, max_concurrency + 128 if max_concurrency else max(512, self._per_model_max * 8))
            self._http_pool = urllib3.PoolManager(
                num_pools=32,
                maxsize=pool_size,
                retries=False,
                headers={"Connection": "keep-alive", "Accept-Encoding": "gzip, deflate"},
            )
        else:
            self._http_pool = None

    def stop_requests(self, reason: str) -> None:
        """Stop queued sends on this shared client without interrupting in-flight requests."""
        with self._gates_lock:
            self._stop_reason = self._stop_reason or reason

    def _reserve_call(self, *, optional: bool = False) -> bool:
        """Reserve one POST, including preflight, retries and optional hedges."""
        with self._gates_lock:
            if self.max_api_calls is not None and self.calls_started >= self.max_api_calls:
                self._stop_reason = self._stop_reason or f"API call limit reached ({self.max_api_calls})"
            if self._stop_reason:
                if optional:
                    return False
                raise FatalAPIError(self._stop_reason)
            self.calls_started += 1
            return True

    def _get_model_gate(self, resolved_model: str) -> Optional[_AdaptiveModelGate]:
        if self._per_model_max <= 0:
            return None
        with self._gates_lock:
            g = self._model_gates.get(resolved_model)
            if g is None:
                g = _AdaptiveModelGate(self._per_model_max)
                self._model_gates[resolved_model] = g
            return g

    def stats_summary(self) -> Dict[str, Dict[str, int]]:
        with self._gates_lock:
            return {
                m.split("/")[-1]: {
                    "ok": g.ok,
                    "429": g.retries_429,
                    "err": g.errors,
                    "lim": g.cur_limit,
                }
                for m, g in sorted(self._model_gates.items())
            }

    def _effective_timeout(self, resolved_model: str) -> float:
        """Use tight read timeouts on fast models and >=480s on GLM (24K reasoning @ ~60 tok/s takes ~400s)."""
        ml = resolved_model.lower()
        if any(k in ml for k in ("kimi", "deepseek", "nemotron", "claude", "opus", "gemini", "gpt-6")):
            return min(self.timeout, 160.0)
        if "glm" in ml:
            return max(self.timeout, 480.0)
        return min(self.timeout, 360.0)

    def _record_latency(self, resolved_model: str, latency_s: float) -> None:
        if latency_s <= 0.0:
            return
        with self._gates_lock:
            buf = self._model_latencies.setdefault(resolved_model, [])
            buf.append(float(latency_s))
            if len(buf) > 40:
                del buf[:-40]

    def _effective_hedge_delay(self, resolved_model: str) -> float:
        """Return adaptive speculative backup-request delay for tail-straggler mitigation (0 = disabled).

        Uses rolling model p50 latency (2.2x p50 floor) so slow reasoning models never trigger
        redundant duplicate requests, while fast models still hedge genuine cloud stalls.
        """
        if self.hedge_after_s <= 0.0 or _is_local_endpoint(self.endpoint):
            return 0.0
        ml = resolved_model.lower()
        if "glm" in ml:
            return 0.0
        with self._gates_lock:
            samples = list(self._model_latencies.get(resolved_model) or [])
        if len(samples) >= 4:
            samples.sort()
            p50 = samples[len(samples) // 2]
            return max(self.hedge_after_s, round(p50 * 2.2, 1))
        if "kimi" in ml:
            return max(self.hedge_after_s, 95.0)
        return self.hedge_after_s

    def preflight_check(self, models: List[str]) -> Dict[str, Dict[str, Any]]:
        """Verify endpoint connectivity, auth, and model readiness in parallel before a sweep."""
        from concurrent.futures import ThreadPoolExecutor

        unique = sorted({resolve_model_id(m, model_map=self.model_map) for m in models if m} - {"scripted"})
        results: Dict[str, Dict[str, Any]] = {}
        if not unique:
            return results

        def _ping(mdl: str) -> Tuple[str, Dict[str, Any]]:
            t0 = time.monotonic()
            resp = self.chat(
                model=mdl,
                messages=[{"role": "user", "content": 'Return JSON: {"ok": true}'}],
                response_format={"type": "json_object"},
                max_tokens=64,
                require_json_key="ok",
                actor="preflight",
            )
            return mdl, {"ok": True, "latency_s": round(time.monotonic() - t0, 2),
                         "response_model": resp.get("response_model"), "usage": resp["usage"]}

        with ThreadPoolExecutor(max_workers=min(16, len(unique))) as ex:
            for mdl, info in ex.map(_ping, unique):
                results[mdl] = info
        return results

    def _post_raw_hedged(
        self,
        body_bytes: bytes,
        headers: Dict[str, str],
        *,
        read_timeout: float,
        hedge_delay: float,
        usage: Optional[Dict[str, Any]] = None,
    ) -> Tuple[int, Dict[str, str], str]:
        """Fire a single hedged backup POST if the primary request exceeds hedge_delay; return first winner."""
        self._reserve_call()
        if usage is not None:
            usage["calls"] += 1
        if hedge_delay <= 0.0 or hedge_delay >= read_timeout:
            return self._post_raw(body_bytes, headers, read_timeout=read_timeout)
        out_q: "queue.Queue[Tuple[bool, Any]]" = queue.Queue()

        def _worker() -> None:
            try:
                out_q.put((True, self._post_raw(body_bytes, headers, read_timeout=read_timeout)))
            except Exception as exc:
                out_q.put((False, exc))

        t1 = threading.Thread(target=_worker, daemon=True)
        t1.start()
        try:
            ok, val = out_q.get(timeout=hedge_delay)
            if ok:
                return val
            raise val
        except queue.Empty:
            pass

        # Do not discard a paid, in-flight primary when no budget remains for a backup.
        if not self._reserve_call(optional=True):
            ok, val = out_q.get()
            if ok:
                return val
            raise val
        t2 = threading.Thread(target=_worker, daemon=True)
        t2.start()
        if usage is not None:
            usage["calls"] += 1  # The losing request may also be billed, but its usage is unknown.
        first_err: Optional[Exception] = None
        first_bad_http: Optional[Tuple[int, Dict[str, str], str]] = None
        for _ in range(2):
            ok, val = out_q.get()
            if ok:
                status_c = val[0]
                if status_c < 400:
                    return val
                if first_bad_http is None:
                    first_bad_http = val
            else:
                if first_err is None:
                    first_err = val
        if first_bad_http is not None:
            return first_bad_http
        assert first_err is not None
        raise first_err

    def _post_raw(self, body_bytes: bytes, headers: Dict[str, str], *, read_timeout: Optional[float] = None) -> Tuple[int, Dict[str, str], str]:
        """Execute HTTP POST via persistent urllib3 keep-alive pool (or stdlib urllib fallback)."""
        eff_timeout = float(read_timeout if read_timeout is not None else self.timeout)
        if self._http_pool is not None:
            t_cfg = urllib3.Timeout(connect=20.0, read=eff_timeout)
            try:
                resp = self._http_pool.request(
                    "POST",
                    self.endpoint,
                    body=body_bytes,
                    headers=headers,
                    timeout=t_cfg,
                    preload_content=True,
                )
            except urllib3.exceptions.TimeoutError as exc:
                raise TimeoutError(str(exc)) from None
            except urllib3.exceptions.HTTPError as exc:
                raise ConnectionError(str(exc)) from None
            resp_headers = {k: v for k, v in resp.headers.items()}
            text = resp.data.decode("utf-8", errors="replace")
            return int(resp.status), resp_headers, text

        req = urllib.request.Request(self.endpoint, data=body_bytes, headers=headers, method="POST")
        deadline = time.monotonic() + eff_timeout
        try:
            with urllib.request.urlopen(req, timeout=eff_timeout) as resp:
                raw_response = _read_with_deadline(resp, deadline, eff_timeout)
                resp_headers = dict(resp.headers.items()) if resp.headers else {}
                return int(getattr(resp, "status", 200)), resp_headers, raw_response
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="replace")
            except OSError:
                pass
            resp_headers = dict(exc.headers.items()) if exc.headers else {}
            return int(exc.code), resp_headers, err_body

    def chat(
        self,
        *,
        model: str,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[Any] = None,
        response_format: Optional[Dict[str, Any]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        reasoning_effort: Optional[str] = None,
        reasoning_max_tokens: Optional[int] = None,
        require_json_key: Optional[str] = None,
        actor: str = "agent",
    ) -> Dict[str, Any]:
        """Send a single Chat Completions request with automatic retries and capability negotiation."""
        resolved_model = resolve_model_id(model, model_map=self.model_map)
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "swarmcyber/2.0.0",
        }

        usage = summarize_usage({})
        usage["calls"] = 0
        format_retry = False
        timeouts = 0
        req_timeout = self._effective_timeout(resolved_model)
        started = time.monotonic()

        # One retry budget covers transport, parameter negotiation and response repair.
        # Never silently increase the caller's completion limit.
        for attempt in range(self.max_retries + 1):
            can_retry = attempt < self.max_retries
            _wait_for_cooldown(self.endpoint, resolved_model, self.sleep_fn)
            caps = _get_caps(self.endpoint, resolved_model)
            wire_messages = list(messages)
            if format_retry and (require_json_key is not None or response_format is not None):
                key_hint = f' containing top-level key "{require_json_key}"' if require_json_key else ""
                wire_messages = wire_messages + [
                    {
                        "role": "user",
                        "content": f"Your previous output could not be parsed as valid JSON. Respond now with ONLY a single valid JSON object{key_hint} and no prose or markdown outside the JSON.",
                    }
                ]
            use_anthropic_cache = (
                resolved_model.startswith("anthropic/")
                and not caps.get("no_cache_control")
                and ("openrouter.ai" in self.endpoint or "anthropic.com" in self.endpoint)
            )
            cleaned_messages: List[Dict[str, Any]] = []
            for m in wire_messages:
                role = m.get("role")
                content = m.get("content")
                if isinstance(content, list):
                    blocks = []
                    for blk in content:
                        if not isinstance(blk, dict):
                            blocks.append(blk)
                            continue
                        is_bp = bool(blk.get("_cache_breakpoint"))
                        bcopy = {k: v for k, v in blk.items() if k != "_cache_breakpoint"}
                        if use_anthropic_cache and is_bp and bcopy.get("type") == "text":
                            bcopy["cache_control"] = {"type": "ephemeral"}
                        blocks.append(bcopy)
                    if not use_anthropic_cache and all(isinstance(b, dict) and b.get("type") == "text" for b in blocks):
                        # Collapse multi-block text cleanly into one deterministic prefix string for OpenAI/DeepSeek/vLLM/SGLang caching
                        cleaned_messages.append({"role": role, "content": "\n".join(str(b.get("text", "")) for b in blocks)})
                    else:
                        cleaned_messages.append({"role": role, "content": blocks})
                elif use_anthropic_cache and role == "system" and isinstance(content, str):
                    cleaned_messages.append(
                        {"role": "system", "content": [{"type": "text", "text": content, "cache_control": {"type": "ephemeral"}}]}
                    )
                else:
                    cleaned_messages.append(m)
            wire_messages = cleaned_messages
            payload: Dict[str, Any] = {
                "model": resolved_model,
                "messages": wire_messages,
            }
            if tools:
                payload["tools"] = tools
                if tool_choice is not None:
                    payload["tool_choice"] = tool_choice
            if response_format is not None:
                rf_cap = caps.get("response_format")
                if rf_cap == "none":
                    pass
                elif rf_cap == "json_object":
                    payload["response_format"] = {"type": "json_object"}
                else:
                    payload["response_format"] = response_format
            if temperature is not None and not caps.get("no_temperature"):
                payload["temperature"] = temperature
            if reasoning_effort in EFFORT_LEVELS and not caps.get("no_reasoning_effort"):
                if "openrouter.ai" in self.endpoint:
                    payload["reasoning"] = {"effort": reasoning_effort}
                else:
                    payload["reasoning_effort"] = reasoning_effort
            elif reasoning_max_tokens and int(reasoning_max_tokens) > 0 and not caps.get("no_reasoning_effort"):
                if "openrouter.ai" in self.endpoint:
                    payload["reasoning"] = {"max_tokens": int(reasoning_max_tokens)}
            if max_tokens is not None:
                eff_max = int(max_tokens)
                key = "max_completion_tokens" if caps.get("use_max_completion_tokens") else "max_tokens"
                payload[key] = eff_max

            body_bytes = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            global_gate = self._limiter if self._limiter is not None else nullcontext()
            model_gate = self._get_model_gate(resolved_model)
            m_ctx = model_gate if model_gate is not None else nullcontext()

            try:
                # Acquire per-model gate BEFORE global gate so threads queued on a single
                # busy model never hold global slots and starve other models!
                with m_ctx, global_gate:
                    hedge_d = self._effective_hedge_delay(resolved_model)
                    t0 = time.monotonic()
                    status_code, resp_headers, raw_response = self._post_raw_hedged(
                        body_bytes, headers, read_timeout=req_timeout, hedge_delay=hedge_d, usage=usage
                    )
                    request_latency = time.monotonic() - t0
            except (TimeoutError, socket.timeout) as exc:
                if can_retry and timeouts < 3:
                    self.sleep_fn(_retry_delay(attempt, None, self.timeout))
                    timeouts += 1
                    continue
                if model_gate is not None:
                    model_gate.on_error()
                raise RequestFailed(f"{actor} ({resolved_model}): request timeout: {_sanitize(exc, self.api_key)}", usage) from None
            except (urllib.error.URLError, http.client.HTTPException, ConnectionError, OSError) as exc:
                if can_retry:
                    self.sleep_fn(_retry_delay(attempt, None, self.timeout))
                    continue
                if model_gate is not None:
                    model_gate.on_error()
                raise RequestFailed(f"{actor} ({resolved_model}): network failure: {_sanitize(exc, self.api_key)}", usage) from None

            if status_code >= 400:
                err_clean = _sanitize(raw_response, self.api_key)
                err_lower = err_clean.lower()
                if _is_fatal_err(err_lower):
                    raise FatalAPIError(f"{actor} ({resolved_model}): HTTP {status_code} {err_clean[-350:]}")
                if status_code in (400, 404, 422) and can_retry:
                    if status_code == 404 and "response_format" in payload and any(
                        t in err_lower for t in ("filter by parameters", "add byok endpoints", "no endpoints found")
                    ):
                        _update_caps(self.endpoint, resolved_model, response_format="none")
                        continue
                    if status_code in (400, 422) and _negotiate_400(self.endpoint, resolved_model, payload, err_lower):
                        continue
                is_rl = status_code in (429, 529)
                if is_rl and model_gate is not None:
                    model_gate.on_rate_limit()
                is_retriable_http = status_code in RETRIABLE_STATUSES or (500 <= status_code < 600)
                if is_retriable_http and can_retry:
                    hdr_ci = {k.lower(): v for k, v in resp_headers.items()}
                    retry_after = hdr_ci.get("retry-after")
                    reset_hdr = hdr_ci.get("x-ratelimit-reset-tokens") or hdr_ci.get("x-ratelimit-reset-requests")
                    delay = _retry_delay(attempt, retry_after, self.timeout, reset_header=reset_hdr)
                    if is_rl:
                        _record_cooldown(self.endpoint, resolved_model, delay)
                    self.sleep_fn(delay)
                    continue
                if model_gate is not None:
                    model_gate.on_error()
                error = f"{actor} ({resolved_model}): HTTP {status_code} {err_clean[-350:]}"
                if not is_retriable_http:
                    raise FatalAPIError(error)
                raise RequestFailed(error, usage)

            try:
                data = json.loads(raw_response)
            except ValueError:
                if can_retry:
                    self.sleep_fn(_retry_delay(attempt, None, self.timeout))
                    continue
                if model_gate is not None:
                    model_gate.on_error()
                raise RequestFailed(f"{actor} ({resolved_model}): non-JSON HTTP response", usage) from None

            if isinstance(data, dict) and data.get("usage"):
                # Count billed completions even if the content cannot be parsed.
                add_usage(usage, {**summarize_usage(data["usage"]), "calls": 0})

            if isinstance(data, dict) and "error" in data and not data.get("choices"):
                err_obj = data["error"]
                err_str = _sanitize(json.dumps(err_obj, ensure_ascii=False), self.api_key)
                code = err_obj.get("code") if isinstance(err_obj, dict) else None
                if _is_fatal_err(err_str.lower()) or str(code) in {str(c) for c in FATAL_STATUSES}:
                    raise FatalAPIError(f"{actor} ({resolved_model}): provider error {err_str[-350:]}")
                is_429 = str(code) in ("429", "529") or "rate limit" in err_str.lower()
                retriable = (
                    is_429
                    or code in RETRIABLE_STATUSES
                    or str(code) in {str(c) for c in RETRIABLE_STATUSES}
                    or any(tok in err_str.lower() for tok in ("overloaded", "temporarily unavailable", "timeout"))
                )
                if is_429 and model_gate is not None:
                    model_gate.on_rate_limit()
                if retriable and can_retry:
                    delay = _retry_delay(attempt, None, self.timeout)
                    if is_429:
                        _record_cooldown(self.endpoint, resolved_model, delay)
                    self.sleep_fn(delay)
                    continue
                if model_gate is not None:
                    model_gate.on_error()
                error = f"{actor} ({resolved_model}): provider error {err_str[-350:]}"
                if not retriable:
                    raise FatalAPIError(error)
                raise RequestFailed(error, usage)

            choices = data.get("choices") if isinstance(data, dict) else None
            choice = choices[0] if isinstance(choices, list) and choices and isinstance(choices[0], dict) else {}
            if choice.get("finish_reason") == "content_filter":
                raise FatalAPIError(f"{actor} ({resolved_model}): provider content filter")
            message = choice.get("message")
            if not isinstance(message, dict):
                if can_retry and not format_retry:
                    format_retry = True
                    continue
                raise InvalidCompletion(f"{actor} ({resolved_model}): missing message in response", usage)

            refusal = message.get("refusal")
            text = extract_message_text(message)
            tool_calls = message.get("tool_calls") or []
            if refusal:
                raise FatalAPIError(f"{actor} ({resolved_model}): provider_refusal: {_sanitize(refusal, self.api_key)[:300]}")

            parsed_json = None
            raw_json = None
            if require_json_key is not None or (response_format is not None and not tool_calls):
                try:
                    raw_json, parsed_json = extract_json_object(text, required_key=require_json_key)
                except ValueError as exc:
                    if can_retry and not format_retry:
                        format_retry = True
                        continue
                    finish = choice.get("finish_reason")
                    raise InvalidCompletion(f"{actor} ({resolved_model}): {exc} (finish_reason={finish})", usage) from None
            elif not text and not tool_calls:
                if can_retry and not format_retry:
                    format_retry = True
                    continue
                reasoning_fallback = message.get("reasoning")
                if isinstance(reasoning_fallback, str) and reasoning_fallback.strip():
                    text = reasoning_fallback.strip()
                else:
                    raise InvalidCompletion(
                        f"{actor} ({resolved_model}): empty assistant message (finish_reason={choice.get('finish_reason')})", usage
                    )

            if model_gate is not None:
                model_gate.on_success()
            self._record_latency(resolved_model, request_latency)
            resp_id = data.get("id")
            unique = uuid.uuid4().hex[:12]
            thread_id = f"{resp_id.strip()}:{unique}" if isinstance(resp_id, str) and resp_id.strip() else f"chat:{unique}"
            return {
                "actor": actor,
                "model": resolved_model,
                "response_model": data.get("model") or resolved_model,
                "content": text,
                "tool_calls": tool_calls,
                "parsed_json": parsed_json,
                "raw_json": raw_json,
                "finish_reason": choice.get("finish_reason"),
                "usage": usage,
                "latency_s": round(time.monotonic() - started, 3),
                "thread_id": thread_id,
            }
