"""OpenAI-compatible chat client with an optional connection pool and stdlib fallback."""

from __future__ import annotations

import hashlib
import json
import os
import queue
import random
import re
import threading
import time
import urllib.parse
from collections.abc import Callable
from contextlib import ExitStack, nullcontext, suppress
from pathlib import Path
from typing import Any

from swarmcyber import __version__

# Retain the original public catalog imports for callers of this module.
from swarmcyber.model_catalog import (
    CANONICAL_FRONTIER_BLUE_MODELS as CANONICAL_FRONTIER_BLUE_MODELS,
    CANONICAL_OSS_MODELS as CANONICAL_OSS_MODELS,
    FRONTIER_BLUE_MODELS as FRONTIER_BLUE_MODELS,
    LOCAL_POLICY_MODELS,
    MODEL_ALIASES,
    OSS_MODELS as OSS_MODELS,
    is_retired_model,
)
from swarmcyber.serialization import canonical_digest as canonical_digest, compact_json
from swarmcyber.usage import (
    add_usage,
    fallback_reasoning_tokens,
    provider_reasoning,
    summarize_usage,
)

DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"

RETRIABLE_STATUSES = {408, 409, 425, 429, 499, 500, 502, 503, 504, 520, 521, 522, 523, 524, 525, 526, 529, 530}
FATAL_STATUSES = {400, 401, 402, 403, 404, 405, 422}
DEFAULT_REASONING_EFFORT = "high"
EFFORT_LEVELS = ("none", "minimal", "low", "medium", "high", "xhigh")
# Live evaluations are hermetic: never enable provider web search / grounding.
WEB_ACCESS_POLICY = "off"
_WEB_PAYLOAD_KEYS = ("plugins", "web_search_options", "web_search")
FENCE_RE = re.compile(r"```(?:json)?\s*\n?(.*?)\n?\s*```", re.DOTALL | re.IGNORECASE)
THINK_END_RE = re.compile(r"</think\s*>", re.IGNORECASE)


class FatalAPIError(RuntimeError):
    """Non-retriable API error (auth, missing model, credit limit, policy refusal, invalid schema)."""


class RequestFailed(RuntimeError):
    """All retries spent. Preserve any provider-reported usage for the caller."""

    def __init__(self, message: str, usage: dict[str, Any]) -> None:
        super().__init__(message)
        self.usage = usage


class InvalidCompletion(RequestFailed):
    """A completion arrived but was still unusable after the allowed repair."""

    def __init__(self, message: str, usage: dict[str, Any], *, raw_content: str = "") -> None:
        super().__init__(message, usage)
        self.raw_content = raw_content


_CAP_LOCK = threading.Lock()
_CAPABILITIES: dict[tuple[str, str], dict[str, Any]] = {}
_MODELS_CACHE_LOCK = threading.Lock()
_MODELS_DISCOVERY_LOCK = threading.Lock()
_GATEWAY_MODELS_CACHE: dict[tuple[str, str], tuple[str, ...]] = {}
_COOLDOWN_LOCK = threading.Lock()
_COOLDOWN_UNTIL: dict[tuple[str, str], float] = {}
_MODEL_MAP_LOCK = threading.Lock()
_RUNTIME_MODEL_MAP: dict[str, str] = {}
_ENV_MODEL_MAP_CACHE: tuple[str, dict[str, str]] = ("", {})

_CANONICAL_SLUGS_BY_MODEL: dict[str, tuple[str, ...]] = {}
for _alias, _full in MODEL_ALIASES.items():
    _slugs = _CANONICAL_SLUGS_BY_MODEL.setdefault(_full.lower(), ())
    if "-" in _alias and _alias not in _slugs:
        _CANONICAL_SLUGS_BY_MODEL[_full.lower()] = _slugs + (_alias,)


def parse_model_map(raw: str | None) -> dict[str, str]:
    """Parse SWARMCYBER_MODEL_MAP / --model-map (JSON object or comma-separated 'alias=model_id')."""
    if not raw or not raw.strip():
        return {}
    s = raw.strip()
    if s.startswith("{"):
        parsed = json.loads(s)
        if not isinstance(parsed, dict):
            raise ValueError("Model map JSON must be an object mapping alias -> model_id")
        return {str(k).strip().lower(): str(v).strip() for k, v in parsed.items() if str(v).strip()}
    out: dict[str, str] = {}
    for raw_item in s.split(","):
        item = raw_item.strip()
        if not item:
            continue
        if "=" not in item:
            raise ValueError(f"Invalid model map entry {item!r}; expected 'alias=model_id'")
        k, v = item.split("=", 1)
        if k.strip() and v.strip():
            out[k.strip().lower()] = v.strip()
    return out


def set_model_map(mapping: dict[str, str] | None) -> None:
    """Register process-wide model aliases for programmatic callers."""
    normalized = {str(k).strip().lower(): str(v).strip() for k, v in (mapping or {}).items() if k and v}
    with _MODEL_MAP_LOCK:
        _RUNTIME_MODEL_MAP.clear()
        _RUNTIME_MODEL_MAP.update(normalized)


def _effective_model_map() -> dict[str, str]:
    global _ENV_MODEL_MAP_CACHE
    env_raw = os.environ.get("SWARMCYBER_MODEL_MAP") or ""
    with _MODEL_MAP_LOCK:
        if not env_raw and not _RUNTIME_MODEL_MAP:
            return {}
        if env_raw != _ENV_MODEL_MAP_CACHE[0]:
            _ENV_MODEL_MAP_CACHE = (env_raw, parse_model_map(env_raw) if env_raw else {})
        if not _RUNTIME_MODEL_MAP:
            return dict(_ENV_MODEL_MAP_CACHE[1])
        return {**_ENV_MODEL_MAP_CACHE[1], **_RUNTIME_MODEL_MAP}


def _check_model(raw: str) -> None:
    if raw.lower().endswith(":online"):
        raise ValueError(f"Web-search ':online' model suffix is disabled for hermetic SwarmCyber evaluations: {raw!r}")
    if is_retired_model(raw):
        raise ValueError(f"Retired model {raw!r} is excluded from SwarmCyber evaluations")


def resolve_model_id(name: str, *, model_map: dict[str, str] | None = None) -> str:
    raw = name.strip()
    _check_model(raw)
    key = raw.lower()
    if key in LOCAL_POLICY_MODELS:
        return key
    if not model_map and not _RUNTIME_MODEL_MAP and not os.environ.get("SWARMCYBER_MODEL_MAP"):
        return MODEL_ALIASES.get(key, raw)
    overrides = _effective_model_map()
    if model_map:
        overrides.update({k.strip().lower(): v.strip() for k, v in model_map.items() if k and v})
    if key in overrides:
        target = overrides[key]
    elif raw in overrides.values():
        # A resolved seat/preflight ID must not be remapped by a wildcard on send.
        return raw
    else:
        default = MODEL_ALIASES.get(key, raw)
        target = overrides.get(default.lower(), overrides.get("*", default))
    _check_model(target)
    if target.lower() in LOCAL_POLICY_MODELS:
        return target.lower()
    if overrides.get(target.lower(), target) != target:
        raise ValueError(f"Ambiguous model map: {target!r} is both a target and an alias for another model")
    return target


def _is_local_endpoint(url: str) -> bool:
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    return host in ("localhost", "127.0.0.1", "0.0.0.0", "::1")


def _is_bedrock_endpoint(url: str) -> bool:
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    return host.startswith("bedrock-runtime.") and host.endswith(".amazonaws.com")


def resolve_api_key(
    api_key: str | None = None,
    api_key_file: str | None = None,
    *,
    base_url: str | None = None,
) -> str:
    if api_key and api_key.strip():
        return api_key.strip()
    target_url = chat_completions_url(base_url)
    if _is_bedrock_endpoint(target_url):
        file_env_order = ("AWS_BEARER_TOKEN_BEDROCK_FILE",)
        key_env_order = ("AWS_BEARER_TOKEN_BEDROCK",)
    elif "openrouter.ai" in target_url.lower():
        file_env_order = ("OPENROUTER_API_KEY_FILE", "OPENAI_API_KEY_FILE")
        key_env_order = ("OPENROUTER_API_KEY", "OPENAI_API_KEY")
    else:
        file_env_order = ("OPENAI_API_KEY_FILE", "OPENROUTER_API_KEY_FILE")
        key_env_order = ("OPENAI_API_KEY", "OPENROUTER_API_KEY")
    env_file = api_key_file or next((os.environ.get(e) for e in file_env_order if os.environ.get(e)), None)
    if env_file and Path(env_file).exists():
        val = Path(env_file).read_text(encoding="utf-8").strip()
        if val:
            return val
    for env_name in key_env_order:
        val = os.environ.get(env_name)
        if val and val.strip():
            return val.strip()
    if _is_local_endpoint(target_url):
        return "EMPTY"
    if _is_bedrock_endpoint(target_url):
        raise FatalAPIError(
            "Missing Bedrock API key: set AWS_BEARER_TOKEN_BEDROCK, or pass --api-key / --api-key-file"
        )
    raise FatalAPIError(
        "Missing API key: set OPENAI_API_KEY (or OPENROUTER_API_KEY), or pass --api-key / --api-key-file"
    )


def chat_completions_url(base_url: str | None = None) -> str:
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
    if _is_bedrock_endpoint(normalized):
        return normalized
    if normalized.endswith("/chat/completions"):
        return normalized
    return normalized + "/chat/completions"


def _apply_closed_world_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Drop provider web-search fields so every live call stays hermetic (`web_access = off`)."""
    for key in _WEB_PAYLOAD_KEYS:
        payload.pop(key, None)
    extra = payload.get("additionalModelRequestFields")
    if isinstance(extra, dict):
        for key in _WEB_PAYLOAD_KEYS:
            extra.pop(key, None)
    _check_model(str(payload.get("model") or ""))
    return payload


def _sanitize(text: Any, secret: str | None) -> str:
    cleaned = str(text)
    if secret and len(secret) >= 4 and secret != "EMPTY":
        cleaned = cleaned.replace(secret, "[REDACTED]")
    return cleaned


def _wait_for_cooldown(endpoint: str, model: str, sleep_fn: Callable[[float], None]) -> None:
    key = (endpoint, model)
    with _COOLDOWN_LOCK:
        until = _COOLDOWN_UNTIL.get(key, 0.0)
    remaining = until - time.monotonic()
    if remaining > 0:
        jitter = random.uniform(0.05, 1.8) if sleep_fn is time.sleep else 0.0
        sleep_fn(remaining + jitter)


def _record_cooldown(endpoint: str, model: str, seconds: float) -> None:
    if seconds <= 0:
        return
    key = (endpoint, model)
    # Short shared cooldown avoids thundering-herd retries without freezing all threads for 60s+
    target = time.monotonic() + min(seconds, 12.0)
    with _COOLDOWN_LOCK:
        if target > _COOLDOWN_UNTIL.get(key, 0.0):
            _COOLDOWN_UNTIL[key] = target


def _get_caps(endpoint: str, model: str) -> dict[str, Any]:
    with _CAP_LOCK:
        return dict(_CAPABILITIES.get((endpoint, model), {}))


def _update_caps(endpoint: str, model: str, **updates: Any) -> None:
    with _CAP_LOCK:
        entry = _CAPABILITIES.setdefault((endpoint, model), {})
        entry.update(updates)


def _parse_reset_duration(raw: str | None) -> float | None:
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
    retry_after: str | None,
    timeout: float,
    reset_header: str | None = None,
) -> float:
    sec: float | None = None
    if retry_after:
        try:
            v = float(retry_after)
            if v >= 0:
                sec = v
        except ValueError:
            from datetime import datetime, timezone
            from email.utils import parsedate_to_datetime

            try:
                dt = parsedate_to_datetime(retry_after)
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
    exp_delay = min(30.0, (1.8 ** attempt) * 1.1 + random.uniform(0.4, 1.8))
    if sec is not None and sec > 2.0:
        return max(exp_delay, min(sec, float(timeout), 45.0)) + random.uniform(0.5, 2.5)
    if reset_sec is not None and reset_sec > 0:
        return min(max(exp_delay, min(reset_sec * 0.15, 8.0)), 30.0)
    return exp_delay


def _read_with_deadline(response: Any, deadline: float, timeout: float) -> str:
    chunks: list[bytes] = []
    sock = getattr(getattr(getattr(response, "fp", None), "raw", None), "_sock", None)
    reader = getattr(response, "read1", response.read)
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(f"Request exceeded wall-clock timeout of {timeout}s")
        if sock is not None:
            with suppress(AttributeError, OSError):
                sock.settimeout(max(0.05, remaining))
        chunk = reader(16384)
        if not chunk:
            break
        chunks.append(chunk)
    return b"".join(chunks).decode("utf-8", errors="replace")


def _models_list_url(chat_endpoint: str) -> str:
    if chat_endpoint.endswith("/chat/completions"):
        return chat_endpoint[: -len("/chat/completions")] + "/models"
    return chat_endpoint.rstrip("/") + "/models"


def _candidate_wire_models(resolved_model: str, gateway_models: tuple[str, ...] | None = None) -> list[str]:
    """Return ordered fallback wire model IDs for OpenAI-compatible gateways."""
    candidates: list[str] = []
    bare = resolved_model.split("/", 1)[1] if "/" in resolved_model else resolved_model
    alias_slugs = list(_CANONICAL_SLUGS_BY_MODEL.get(resolved_model.lower(), ()))
    undated = re.sub(r"-\d{4}(?:\d{4})?$", "", bare)
    base_slugs = [bare] + [s for s in alias_slugs if s != bare] + ([undated] if undated != bare else [])
    target_slugs: list[str] = []
    for slug in base_slugs:
        if slug not in target_slugs:
            target_slugs.append(slug)
        # Support gateways that hyphenate Claude minor versions (e.g., claude-opus-5.6 <-> claude-opus-5-6).
        hyphenated = re.sub(r"(\d)\.(\d)", r"\1-\2", slug)
        if hyphenated != slug and hyphenated not in target_slugs:
            target_slugs.append(hyphenated)
        dotted = re.sub(r"(claude-[a-z]+-\d+)-(\d)", r"\1.\2", slug)
        if dotted != slug and dotted not in target_slugs:
            target_slugs.append(dotted)

    if gateway_models:
        by_lower = {m.lower(): m for m in gateway_models}
        if resolved_model.lower() in by_lower:
            candidates.append(by_lower[resolved_model.lower()])
        for slug in target_slugs:
            if slug.lower() in by_lower and by_lower[slug.lower()] not in candidates:
                candidates.append(by_lower[slug.lower()])
        for slug in target_slugs:
            suffix = "/" + slug.lower()
            matches = [m for m in gateway_models if m.lower().endswith(suffix)]
            if len(matches) == 1 and matches[0] not in candidates:
                candidates.append(matches[0])

    if "/" in resolved_model:
        for slug in target_slugs:
            if slug != resolved_model and slug not in candidates:
                candidates.append(slug)
    return [c for c in candidates if c != resolved_model]


def _is_model_not_found_err(err_lower: str) -> bool:
    return any(
        tok in err_lower
        for tok in (
            "model_not_found",
            "model not found",
            "does not exist",
            "invalid model",
            "unknown model",
            "no such model",
            "not a valid model id",
            "available models",
            "unsupported model",
            "model_not_supported",
            "no deployment",
        )
    )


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


def _model_vendor(model: str) -> str:
    """Classify a catalog or wire model ID so reasoning fields are vendor-correct."""
    slug = resolve_model_id(model).lower().replace("_", "-")
    if slug.startswith("anthropic/") or "claude" in slug:
        return "anthropic"
    if slug.startswith("openai/") or "gpt-" in slug or "astra" in slug:
        return "openai"
    if slug.startswith("nvidia/") or "nemotron" in slug:
        return "nvidia"
    if slug.startswith("deepseek/") or "deepseek" in slug:
        return "deepseek"
    if slug.startswith("z-ai/") or "glm" in slug:
        return "zai"
    return "openai_compat"


def _uses_anthropic_adaptive_thinking(model: str) -> bool:
    """Claude on Anthropic proxies needs thinking+output_config, not reasoning_effort."""
    return _model_vendor(model) == "anthropic"


def chat_reasoning_fields(
    *,
    model: str,
    endpoint: str,
    reasoning_effort: str | None,
    reasoning_max_tokens: int | None = None,
    caps: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Map effort onto the Chat Completions fields this model/gateway actually honors.

    OpenRouter: unified ``reasoning.effort``.
    Anthropic proxies: ``thinking=adaptive`` plus ``output_config.effort`` —
    OpenAI-style ``reasoning_effort`` is accepted with HTTP 200 and silently dropped.
    OpenAI, Gemini, and OSS on generic gateways: ``reasoning_effort``.
    """
    caps = caps or {}
    if caps.get("no_reasoning_effort"):
        return {}
    ep = (endpoint or "").lower()
    if "openrouter.ai" in ep:
        if reasoning_effort in EFFORT_LEVELS:
            return {"reasoning": {"effort": reasoning_effort}}
        if reasoning_max_tokens and int(reasoning_max_tokens) > 0:
            return {"reasoning": {"max_tokens": int(reasoning_max_tokens)}}
        return {}
    if (
        _uses_anthropic_adaptive_thinking(model)
        and reasoning_effort in EFFORT_LEVELS
        and reasoning_effort != "none"
        and not caps.get("no_anthropic_thinking")
    ):
        return {"thinking": {"type": "adaptive"}, "output_config": {"effort": reasoning_effort}}
    if reasoning_effort in EFFORT_LEVELS:
        return {"reasoning_effort": reasoning_effort}
    return {}


def _fill_missing_reasoning_tokens(
    usage: dict[str, Any],
    resp_usage: dict[str, Any] | None,
    message: dict[str, Any],
) -> None:
    if resp_usage and int(resp_usage.get("reasoning_tokens") or 0):
        return
    guessed = fallback_reasoning_tokens(message)
    if guessed:
        usage["reasoning_tokens"] = int(usage.get("reasoning_tokens") or 0) + guessed


def _has_cache_control(payload: dict[str, Any]) -> bool:
    for m in payload.get("messages") or ():
        if not isinstance(m, dict):
            continue
        content = m.get("content")
        if isinstance(content, list) and any(isinstance(b, dict) and "cache_control" in b for b in content):
            return True
    return False


_STEP_DOWN_EFFORT = {"xhigh": "high", "high": "medium", "medium": "low", "low": "low"}


def _negotiate_400(
    endpoint: str,
    model: str,
    payload: dict[str, Any],
    err_lower: str,
    *,
    verified_caps: dict[str, Any] | None = None,
    local_overrides: dict[str, Any] | None = None,
) -> bool:
    if _is_fatal_err(err_lower):
        return False
    vc = verified_caps or {}

    def _set_cap(key: str, val: Any, verified_flag: str = "") -> None:
        # Once a feature has succeeded on this endpoint+model, tolerate up to 2 transient
        # 400s from a single flaky proxy node locally; on >=3 strikes, disable endpoint-wide
        # so heterogeneous proxy pools do not pay a recurring HTTP-400 retry tax.
        if verified_flag and vc.get(verified_flag) and local_overrides is not None:
            strike_key = f"_strikes_{key}"
            with _CAP_LOCK:
                entry = _CAPABILITIES.setdefault((endpoint, model), {})
                strikes = int(entry.get(strike_key, 0)) + 1
                entry[strike_key] = strikes
                if strikes >= 3 and key != "no_reasoning_effort":
                    entry[key] = val
                    entry[verified_flag] = False
            local_overrides[key] = val
        else:
            _update_caps(endpoint, model, **{key: val})
            if local_overrides is not None:
                local_overrides[key] = val

    changed = False
    if "user" in payload and any(
        t in err_lower for t in ('"user"', "'user'", "user:", "field user", "parameter user")
    ) and any(t in err_lower for t in ("extra_forbidden", "extra inputs", "not permitted", "unknown", "unrecognized", "unsupported")):
        _set_cap("no_user_field", True, "user_field_verified")
        changed = True
    if "prompt_cache_key" in payload and (
        "prompt_cache_key" in err_lower
        or any(t in err_lower for t in ("extra_forbidden", "extra inputs", "unknown field", "unrecognized field", "additional properties"))
    ):
        _set_cap("no_prompt_cache_key", True, "prompt_cache_key_verified")
        changed = True
    if "cache_control" in err_lower or (
        _has_cache_control(payload)
        and any(t in err_lower for t in ("ephemeral", "content must be a string", "expected string"))
    ):
        _set_cap("no_cache_control", True, "cache_control_verified")
        changed = True
    extra_fields = payload.get("additionalModelRequestFields")
    has_anthropic_thinking = "thinking" in payload or "output_config" in payload
    has_reasoning = (
        "reasoning_effort" in payload
        or "reasoning" in payload
        or has_anthropic_thinking
        or (isinstance(extra_fields, dict) and "reasoning_effort" in extra_fields)
    )
    inf_cfg = payload.get("inferenceConfig")
    has_temp = "temperature" in payload or (isinstance(inf_cfg, dict) and "temperature" in inf_cfg)
    if has_temp and "temperature" in err_lower:
        _set_cap("no_temperature", True)
        changed = True
    # Temperature+thinking errors mean drop temperature, not thinking.
    if has_reasoning and "xhigh" in err_lower:
        _set_cap("cap_xhigh_to_high", True)
        changed = True
    elif has_anthropic_thinking and "temperature" not in err_lower and any(
        t in err_lower for t in ("thinking", "output_config", "effort")
    ):
        _set_cap("no_anthropic_thinking", True, "thinking_verified")
        changed = True
    elif (
        has_reasoning
        and not has_anthropic_thinking
        and any(t in err_lower for t in ("reasoning_effort", "reasoning", "thinking", "effort"))
    ):
        _set_cap("no_reasoning_effort", True, "reasoning_verified")
        changed = True
    if ("max_tokens" in payload or "max_completion_tokens" in payload) and any(
        t in err_lower for t in ("8192", "exceeds maximum", "maximum allowed", "must be less than or equal to")
    ) and any(t in err_lower for t in ("max_tokens", "max_completion_tokens", "output")):
        cur_max = int(payload.get("max_tokens") or payload.get("max_completion_tokens") or 0)
        if cur_max > 8192:
            _set_cap("max_output_cap", 8192)
            changed = True
    elif "max_tokens" in payload and (
        "max_completion_tokens" in err_lower
        or ("max_tokens" in err_lower and any(t in err_lower for t in ("unsupported", "not supported", "unrecognized", "unknown")))
    ):
        _set_cap("use_max_completion_tokens", True)
        changed = True
    rf = payload.get("response_format")
    if isinstance(rf, dict):
        rtype = rf.get("type")
        if rtype == "json_schema" and any(
            t in err_lower
            for t in ("response_format", "json_schema", "structured", "schema", "strict", "grammar", "response_mime_type")
        ):
            _set_cap("response_format", "json_object", "rf_verified")
            changed = True
        elif rtype == "json_object" and any(
            t in err_lower
            for t in ("response_format", "json_object", "json mode", "json_mode", "structured", "response_mime_type", "not support json")
        ):
            _set_cap("response_format", "none", "rf_verified")
            changed = True
    return changed


def _message_text_blocks(content: Any) -> list[dict[str, str]]:
    if isinstance(content, str):
        return [{"text": content}] if content else []
    if isinstance(content, list):
        blocks = []
        for item in content:
            if isinstance(item, str) and item:
                blocks.append({"text": item})
            elif isinstance(item, dict) and item.get("type") in (None, "text", "output_text"):
                piece = item.get("text")
                if isinstance(piece, str) and piece:
                    blocks.append({"text": piece})
        return blocks
    return []


def _build_bedrock_converse_payload(
    messages: list[dict[str, Any]],
    *,
    max_tokens: int | None,
    temperature: float | None,
    reasoning_effort: str | None,
    caps: dict[str, Any],
) -> dict[str, Any]:
    """Translate standard chat messages into an AWS Bedrock Converse request body."""
    system_blocks: list[dict[str, str]] = []
    converse_messages: list[dict[str, Any]] = []
    for m in messages:
        role = str(m.get("role") or "user")
        blocks = _message_text_blocks(m.get("content"))
        if not blocks:
            continue
        if role == "system":
            system_blocks.extend(blocks)
        else:
            converse_messages.append({"role": "assistant" if role == "assistant" else "user", "content": blocks})
    payload: dict[str, Any] = {"messages": converse_messages}
    if system_blocks:
        payload["system"] = system_blocks
    inf_cfg: dict[str, Any] = {}
    if max_tokens is not None:
        inf_cfg["maxTokens"] = int(max_tokens)
    if temperature is not None and not caps.get("no_temperature"):
        inf_cfg["temperature"] = temperature
    if inf_cfg:
        payload["inferenceConfig"] = inf_cfg
    if reasoning_effort in EFFORT_LEVELS and not caps.get("no_reasoning_effort"):
        payload["additionalModelRequestFields"] = {"reasoning_effort": reasoning_effort}
    return payload


def _normalize_bedrock_converse_response(data: dict[str, Any], resolved_model: str) -> dict[str, Any]:
    """Normalize an AWS Bedrock Converse response into the Chat Completions envelope."""
    msg = (data.get("output") or {}).get("message") or {}
    text_parts: list[str] = []
    reasoning_parts: list[str] = []
    for blk in msg.get("content") or []:
        if not isinstance(blk, dict):
            continue
        if isinstance(blk.get("text"), str):
            text_parts.append(blk["text"])
        rc = blk.get("reasoningContent")
        if isinstance(rc, dict):
            rt = (rc.get("reasoningText") or {}).get("text")
            if isinstance(rt, str) and rt:
                reasoning_parts.append(rt)
    stop = str(data.get("stopReason") or "end_turn")
    finish = {"max_tokens": "length", "content_filtered": "content_filter", "guardrail_intervened": "content_filter"}.get(stop, "stop")
    norm_msg: dict[str, Any] = {"role": "assistant", "content": "\n".join(text_parts)}
    if reasoning_parts:
        norm_msg["reasoning"] = "\n".join(reasoning_parts)
    return {
        "model": resolved_model,
        "choices": [{"message": norm_msg, "finish_reason": finish}],
        "usage": data.get("usage") or {},
    }


def extract_message_text(message: dict[str, Any]) -> str:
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


def extract_reasoning_text(message: dict[str, Any]) -> str:
    """Return only provider-provided reasoning, never a summary."""
    return provider_reasoning(message)[0]


def _wire_effort(payload: dict) -> str | None:
    """Read the final outgoing setting, after gateway negotiation and repair."""
    return (
        payload.get("reasoning_effort")
        or payload.get("reasoning", {}).get("effort")
        or payload.get("output_config", {}).get("effort")
        or payload.get("additionalModelRequestFields", {}).get("reasoning_effort")
    )


def check_ping(response: dict) -> None:
    if response.get("finish_reason") == "length":
        raise InvalidCompletion("Truncated preflight (finish_reason=length)", response["usage"])
    if (response.get("parsed_json") or {}).get("ok") is not True:
        raise InvalidCompletion("Preflight did not return ok=true", response["usage"])


def extract_json_object(text: str, required_key: str | None = None) -> tuple[str, dict[str, Any]]:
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
                        return compact_json(data), data
                except ValueError:
                    pass
        # Fallback: scan for embedded JSON objects
        for strict in (True, False):
            dec = json.JSONDecoder(strict=strict)
            found = None
            idx = s.find("{")
            while idx != -1:
                next_pos = idx + 1
                try:
                    data, end = dec.raw_decode(s, idx)
                    if isinstance(data, dict) and (required_key is None or required_key in data):
                        found = (compact_json(data), data)
                        next_pos = max(idx + 1, end)
                except ValueError:
                    pass
                idx = s.find("{", next_pos)
            if found is not None:
                return found
    raise ValueError(
        "Response did not contain a valid JSON object"
        + (f" with required key {required_key!r}" if required_key else "")
    )


class _AdaptiveModelGate:
    """Per-model AIMD (Additive-Increase / Multiplicative-Decrease) concurrency gate.

    Each OpenRouter model has an independent TPM bucket (e.g. 10M TPM/model), so isolating
    concurrency and 429 throttling per model prevents a rate-limited model from stalling
    other models while keeping steady high throughput.
    """

    def __init__(self, max_limit: int, *, min_limit: int | None = None) -> None:
        self.max_limit = max(1, int(max_limit))
        default_min = min(self.max_limit, max(8, self.max_limit // 6))
        self.min_limit = min(self.max_limit, max(1, int(min_limit))) if min_limit is not None else default_min
        self.cur_limit = self.max_limit
        self._in_flight = 0
        self._ok_streak = 0
        self._last_decrease_ts = 0.0
        self._last_429_ts = 0.0
        self._cond = threading.Condition()
        self.calls = 0
        self.ok = 0
        self.retries_429 = 0
        self.errors = 0

    def acquire(self, blocking: bool = True) -> bool:
        with self._cond:
            while self._in_flight >= self.cur_limit:
                if not blocking:
                    return False
                self._cond.wait(timeout=1.0)
            self._in_flight += 1
            self.calls += 1
            return True

    def release(self) -> None:
        with self._cond:
            self._in_flight = max(0, self._in_flight - 1)
            self._cond.notify_all()

    def on_success(self) -> None:
        with self._cond:
            self.ok += 1
            if self.retries_429 >= 4 and time.monotonic() - self._last_429_ts < 30.0:
                return
            self._ok_streak += 1
            if self._ok_streak >= max(4, self.cur_limit // 3) and self.cur_limit < self.max_limit:
                step = max(2, min(6, self.max_limit // 12))
                self.cur_limit = min(self.max_limit, self.cur_limit + step)
                self._ok_streak = 0
                self._cond.notify_all()

    def on_rate_limit(self) -> None:
        with self._cond:
            self.retries_429 += 1
            self._ok_streak = 0
            now = time.monotonic()
            self._last_429_ts = now
            # Debounce multiplicative decrease and floor at min_limit (>=8)
            # so a shared-org TPM spike never pins a model to 1 serial thread!
            if now - self._last_decrease_ts >= 10.0:
                self._last_decrease_ts = now
                new_lim = max(self.min_limit, int(self.cur_limit * 0.75))
                if new_lim < self.cur_limit:
                    self.cur_limit = new_lim

    def on_error(self) -> None:
        with self._cond:
            self.errors += 1

    def __enter__(self) -> _AdaptiveModelGate:
        self.acquire()
        return self

    def __exit__(self, *_: Any) -> None:
        self.release()


class CallBudget:
    """Thread-safe POST counter and stop latch, optionally shared across dual-endpoint clients."""

    def __init__(self, max_api_calls: int | None = None) -> None:
        if max_api_calls is not None and max_api_calls < 0:
            raise ValueError("max_api_calls must be non-negative")
        self._max_api_calls = max_api_calls
        self.calls_started = 0
        self.stop_reason: str | None = None
        self._lock = threading.Lock()

    @property
    def max_api_calls(self) -> int | None:
        return self._max_api_calls

    @max_api_calls.setter
    def max_api_calls(self, value: int | None) -> None:
        if value is not None and value < 0:
            raise ValueError("max_api_calls must be non-negative")
        with self._lock:
            self._max_api_calls = value

    def stop(self, reason: str) -> None:
        with self._lock:
            self.stop_reason = self.stop_reason or reason

    def reserve(self, *, optional: bool = False) -> bool:
        with self._lock:
            if self._max_api_calls is not None and self.calls_started >= self._max_api_calls:
                self.stop_reason = self.stop_reason or f"API call limit reached ({self._max_api_calls})"
            if self.stop_reason:
                if optional:
                    return False
                raise FatalAPIError(self.stop_reason)
            self.calls_started += 1
            return True


class LLMClient:
    """Thread-safe OpenAI-compatible Chat Completions client with keep-alive pooling & per-model AIMD."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        api_key_file: str | None = None,
        base_url: str | None = None,
        model_map: dict[str, str] | None = None,
        timeout: float = 180.0,
        max_retries: int = 8,
        max_api_calls: int | None = None,
        call_budget: CallBudget | None = None,
        max_concurrency: int = 0,
        per_model_concurrency: int = 0,
        hedge_after_s: float = 0.0,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.endpoint = chat_completions_url(base_url)
        self._is_bedrock = _is_bedrock_endpoint(self.endpoint)
        self._is_local = _is_local_endpoint(self.endpoint)
        self.api_key = resolve_api_key(api_key, api_key_file, base_url=base_url)
        self.model_map = dict(model_map) if model_map else None
        self.timeout = float(timeout)
        self.max_retries = max(0, int(max_retries))
        self.hedge_after_s = max(0.0, float(hedge_after_s))
        self.sleep_fn = sleep_fn
        self._limiter = threading.Semaphore(max_concurrency) if max_concurrency and max_concurrency > 0 else None
        self._per_model_max = max(0, int(per_model_concurrency))
        self._model_gates: dict[str, _AdaptiveModelGate] = {}
        self._model_latencies: dict[str, list[float]] = {}
        self._gates_lock = threading.Lock()
        if call_budget is not None and max_api_calls is not None and call_budget.max_api_calls != max_api_calls:
            raise ValueError("Conflicting max_api_calls and shared call_budget")
        self._call_budget = call_budget if call_budget is not None else CallBudget(max_api_calls)
        self.calls_started = 0
        # Help, offline reports and cost previews don't need an HTTP transport.
        try:
            import urllib3
        except ImportError:
            self._http_pool = None
        else:
            pool_size = max(512, max_concurrency + 128 if max_concurrency else self._per_model_max * 8)
            self._http_pool = urllib3.PoolManager(
                num_pools=32,
                maxsize=pool_size,
                retries=False,
                headers={"Connection": "keep-alive", "Accept-Encoding": "gzip, deflate"},
            )

    @property
    def max_api_calls(self) -> int | None:
        return self._call_budget.max_api_calls

    @max_api_calls.setter
    def max_api_calls(self, value: int | None) -> None:
        self._call_budget.max_api_calls = value

    def close(self) -> None:
        """Close pooled keep-alive HTTP connections when present."""
        if self._http_pool is not None:
            self._http_pool.clear()

    def __enter__(self) -> LLMClient:
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def stop_requests(self, reason: str) -> None:
        """Stop queued sends on this shared client without interrupting in-flight requests."""
        self._call_budget.stop(reason)

    def _reserve_call(self, *, optional: bool = False) -> bool:
        """Reserve one POST, including preflight, retries and optional hedges."""
        if not self._call_budget.reserve(optional=optional):
            return False
        with self._gates_lock:
            self.calls_started += 1
        return True

    def _get_model_gate(self, resolved_model: str) -> _AdaptiveModelGate | None:
        if self._per_model_max <= 0:
            return None
        with self._gates_lock:
            g = self._model_gates.get(resolved_model)
            if g is None:
                g = _AdaptiveModelGate(self._per_model_max)
                self._model_gates[resolved_model] = g
            return g

    def stats_summary(self) -> dict[str, dict[str, int]]:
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

    def _effective_timeout(self, _resolved_model: str) -> float:
        """Honor the caller's configured timeout uniformly across all models."""
        return self.timeout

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
        if self.hedge_after_s <= 0.0 or self._is_local:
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
        return self.hedge_after_s

    def _discover_gateway_models(self) -> tuple[str, ...]:
        """Lazily fetch standard OpenAI GET /models once per (endpoint, api_key) for automatic ID matching."""
        host = (urllib.parse.urlsplit(self.endpoint).hostname or "").lower()
        if self._is_bedrock or "openrouter.ai" in host or host.endswith(".invalid"):
            return ()
        cache_key = (self.endpoint, self.api_key)
        with _MODELS_CACHE_LOCK:
            if cache_key in _GATEWAY_MODELS_CACHE:
                return _GATEWAY_MODELS_CACHE[cache_key]
        with _MODELS_DISCOVERY_LOCK:
            with _MODELS_CACHE_LOCK:
                if cache_key in _GATEWAY_MODELS_CACHE:
                    return _GATEWAY_MODELS_CACHE[cache_key]
            models_url = _models_list_url(self.endpoint)
            headers = {
                "Accept": "application/json",
                "Authorization": f"Bearer {self.api_key}",
                "User-Agent": f"swarmcyber/{__version__}",
            }
            found: list[str] = []
            fetched_ok = False
            try:
                if self._http_pool is not None:
                    import urllib3

                    resp = self._http_pool.request(
                        "GET",
                        models_url,
                        headers=headers,
                        timeout=urllib3.Timeout(connect=5.0, read=8.0),
                        preload_content=True,
                    )
                    status = int(resp.status)
                    raw = resp.data.decode("utf-8", errors="replace")
                else:
                    import urllib.request as _urlreq

                    req = _urlreq.Request(models_url, headers=headers, method="GET")
                    with _urlreq.urlopen(req, timeout=8.0) as resp:
                        status = int(getattr(resp, "status", 200))
                        raw = resp.read().decode("utf-8", errors="replace")
                if 200 <= status < 300:
                    fetched_ok = True
                    parsed = json.loads(raw)
                    items = parsed.get("data") if isinstance(parsed, dict) else parsed
                    if isinstance(items, list):
                        for item in items:
                            if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"].strip():
                                found.append(item["id"].strip())
                            elif isinstance(item, str) and item.strip():
                                found.append(item.strip())
            except Exception:
                found = []
            result = tuple(dict.fromkeys(found))
            if fetched_ok:
                with _MODELS_CACHE_LOCK:
                    _GATEWAY_MODELS_CACHE[cache_key] = result
            return result

    def preflight_check(self, models: list[str]) -> dict[str, dict[str, Any]]:
        """Verify endpoint connectivity, auth, and model readiness in parallel before a sweep."""
        from concurrent.futures import ThreadPoolExecutor

        unique = sorted({resolve_model_id(m, model_map=self.model_map) for m in models if m} - set(LOCAL_POLICY_MODELS))
        results: dict[str, dict[str, Any]] = {}
        if not unique:
            return results

        def _ping(mdl: str) -> tuple[str, dict[str, Any]]:
            t0 = time.monotonic()
            resp = self.chat(
                model=mdl,
                messages=[{"role": "user", "content": 'Return JSON: {"ok": true}'}],
                response_format={"type": "json_object"},
                max_tokens=2048,
                reasoning_effort="low",
                require_json_key="ok",
                actor="preflight",
            )
            check_ping(resp)
            return mdl, {"ok": True, "latency_s": round(time.monotonic() - t0, 2),
                         "response_model": resp.get("response_model"), "usage": resp["usage"]}

        with ThreadPoolExecutor(max_workers=min(16, len(unique))) as ex:
            for mdl, info in ex.map(_ping, unique):
                results[mdl] = info
        return results

    def _post_raw_hedged(
        self,
        body_bytes: bytes,
        headers: dict[str, str],
        *,
        read_timeout: float,
        hedge_delay: float,
        usage: dict[str, Any] | None = None,
        model_gate: _AdaptiveModelGate | None = None,
        url: str | None = None,
    ) -> tuple[int, dict[str, str], str]:
        """Cap actual in-flight POSTs, including a losing request that is still running."""
        def _send() -> tuple[int, dict[str, str], str]:
            if url is None:
                return self._post_raw(body_bytes, headers, read_timeout=read_timeout)
            return self._post_raw(body_bytes, headers, read_timeout=read_timeout, url=url)

        if hedge_delay <= 0.0 or hedge_delay >= read_timeout:
            with model_gate or nullcontext(), self._limiter or nullcontext():
                self._reserve_call()
                if usage is not None:
                    usage["calls"] += 1
                return _send()
        out_q: queue.Queue[tuple[bool, Any]] = queue.Queue()

        def _worker(slots: ExitStack) -> None:
            try:
                with slots:
                    response = _send()
                out_q.put((True, response))
            except BaseException as exc:
                out_q.put((False, exc))

        def _start(*, optional: bool) -> bool:
            # Always take the per-model slot first. Never queue an optional
            # duplicate, or charge the request budget if either limit is full.
            with ExitStack() as acquired:
                for gate in (model_gate, self._limiter):
                    if gate is not None:
                        if not gate.acquire(blocking=not optional):
                            return False
                        acquired.callback(gate.release)
                if not self._reserve_call(optional=optional):
                    return False
                slots = acquired.pop_all()
            try:
                threading.Thread(target=_worker, args=(slots,), daemon=True).start()
            except BaseException:
                slots.close()
                raise
            if usage is not None:
                usage["calls"] += 1
            return True

        _start(optional=False)
        try:
            ok, val = out_q.get(timeout=hedge_delay)
        except queue.Empty:
            pass
        else:
            if ok:
                return val
            raise val

        if not _start(optional=True):
            ok, val = out_q.get()
            if ok:
                return val
            raise val
        first_err: BaseException | None = None
        first_bad_http: tuple[int, dict[str, str], str] | None = None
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

    def _post_raw(
        self,
        body_bytes: bytes,
        headers: dict[str, str],
        *,
        read_timeout: float | None = None,
        url: str | None = None,
    ) -> tuple[int, dict[str, str], str]:
        """Execute HTTP POST via persistent urllib3 keep-alive pool (or stdlib urllib fallback)."""
        target_url = url or self.endpoint
        eff_timeout = float(read_timeout if read_timeout is not None else self.timeout)
        if self._http_pool is not None:
            import urllib3

            t_cfg = urllib3.Timeout(connect=20.0, read=eff_timeout)
            try:
                resp = self._http_pool.request(
                    "POST",
                    target_url,
                    body=body_bytes,
                    headers=headers,
                    timeout=t_cfg,
                    preload_content=True,
                )
            except urllib3.exceptions.TimeoutError as exc:
                raise TimeoutError(str(exc)) from None
            except urllib3.exceptions.HTTPError as exc:
                raise ConnectionError(str(exc)) from None
            resp_headers = dict(resp.headers.items())
            text = resp.data.decode("utf-8", errors="replace")
            return int(resp.status), resp_headers, text

        import urllib.error
        import urllib.request

        req = urllib.request.Request(target_url, data=body_bytes, headers=headers, method="POST")
        deadline = time.monotonic() + eff_timeout
        try:
            with urllib.request.urlopen(req, timeout=eff_timeout) as resp:
                raw_response = _read_with_deadline(resp, deadline, eff_timeout)
                resp_headers = dict(resp.headers.items()) if resp.headers else {}
                return int(getattr(resp, "status", 200)), resp_headers, raw_response
        except urllib.error.HTTPError as exc:
            err_body = ""
            with suppress(OSError):
                err_body = exc.read().decode("utf-8", errors="replace")
            resp_headers = dict(exc.headers.items()) if exc.headers else {}
            return int(exc.code), resp_headers, err_body

    def chat(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        tool_choice: Any | None = None,
        response_format: dict[str, Any] | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        reasoning_effort: str | None = None,
        require_effort: bool = False,
        reasoning_max_tokens: int | None = None,
        require_json_key: str | None = None,
        actor: str = "agent",
    ) -> dict[str, Any]:
        """Send a single Chat Completions request with automatic retries and capability negotiation."""
        import uuid
        from http.client import HTTPException

        resolved_model = resolve_model_id(model, model_map=self.model_map)
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": f"swarmcyber/{__version__}",
        }

        usage = summarize_usage({}, model=resolved_model)
        usage["calls"] = 0
        format_retries = 0
        max_format_retries = 3
        length_retries = 0
        length_repaired = False
        last_retry_kind = ""
        cur_effort = reasoning_effort
        tried_wire_models: set[str] = set()
        local_overrides: dict[str, Any] = {}
        req_timeout = self._effective_timeout(resolved_model)
        started = time.monotonic()

        def _schedule_format_retry(
            can_retry_now: bool,
            *,
            is_length: bool,
            current_effort: str | None = None,
            empty_text: bool = False,
        ) -> bool:
            nonlocal format_retries, length_retries, length_repaired, last_retry_kind, cur_effort
            if not can_retry_now or format_retries >= max_format_retries:
                return False
            format_retries += 1
            if is_length:
                length_retries += 1
                length_repaired = True
                last_retry_kind = "length"
                base_eff = current_effort if current_effort is not None else cur_effort
                if base_eff:
                    cur_effort = _STEP_DOWN_EFFORT.get(base_eff, base_eff)
            else:
                last_retry_kind = "empty" if empty_text else "malformed"
            return True

        # One retry budget covers transport, parameter negotiation and response repair.
        # Never silently increase the caller's completion limit.
        for attempt in range(self.max_retries + 1):
            can_retry = attempt < self.max_retries
            _wait_for_cooldown(self.endpoint, resolved_model, self.sleep_fn)
            base_caps = _get_caps(self.endpoint, resolved_model)
            caps = {**base_caps, **local_overrides} if local_overrides else base_caps
            eff_effort = cur_effort
            if eff_effort == "xhigh" and caps.get("cap_xhigh_to_high"):
                eff_effort = "high"
            wire_model = str(caps.get("wire_model") or resolved_model)
            if "wire_model" not in caps and not self._is_bedrock:
                with _MODELS_CACHE_LOCK:
                    cached_gw = _GATEWAY_MODELS_CACHE.get((self.endpoint, self.api_key))
                if cached_gw and resolved_model.lower() not in {m.lower() for m in cached_gw}:
                    cands = _candidate_wire_models(resolved_model, cached_gw)
                    if cands:
                        wire_model = cands[0]
                        _update_caps(self.endpoint, resolved_model, wire_model=wire_model)
            tried_wire_models.add(wire_model)
            wire_messages = list(messages)
            if format_retries > 0 and (require_json_key is not None or response_format is not None):
                key_hint = (
                    ' with top-level "actions" as a JSON array of action objects'
                    if require_json_key == "actions"
                    else (f' containing top-level key "{require_json_key}"' if require_json_key else "")
                )
                if last_retry_kind == "length" and length_retries >= 2:
                    retry_msg = (
                        f"Your previous responses repeatedly hit the output length limit before completing valid JSON. "
                        f"Keep reasoning brief (a few sentences at most), keep reasoning_summary concise, and respond "
                        f"now with ONLY a single valid JSON object{key_hint} and no prose or markdown outside the JSON."
                    )
                elif last_retry_kind == "length":
                    retry_msg = (
                        f"Your previous response hit the output length limit before completing valid JSON. "
                        f"Keep reasoning brief and respond now with ONLY a single valid JSON object{key_hint} "
                        f"and no prose or markdown outside the JSON."
                    )
                elif last_retry_kind == "empty":
                    retry_msg = (
                        f"Your previous response returned an empty message without JSON. "
                        f"Respond now with ONLY a single valid JSON object{key_hint} "
                        f"and no prose or markdown outside the JSON."
                    )
                else:
                    retry_msg = (
                        f"Your previous output could not be parsed as valid JSON. "
                        f"Respond now with ONLY a single valid JSON object{key_hint} "
                        f"and no prose or markdown outside the JSON."
                    )
                if wire_messages and wire_messages[-1].get("role") == "user":
                    last_m = wire_messages[-1]
                    last_c = last_m.get("content")
                    if isinstance(last_c, list):
                        merged_c: Any = [*last_c, {"type": "text", "text": retry_msg}]
                    else:
                        merged_c = f"{last_c or ''}\n\n{retry_msg}"
                    wire_messages = [*wire_messages[:-1], {**last_m, "content": merged_c}]
                else:
                    wire_messages = [*wire_messages, {"role": "user", "content": retry_msg}]
            if self._is_bedrock:
                payload = _build_bedrock_converse_payload(
                    wire_messages,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    reasoning_effort=eff_effort,
                    caps=caps,
                )
                post_url: str | None = f"{self.endpoint}/model/{urllib.parse.quote(wire_model, safe='')}/converse"
            else:
                vendor = _model_vendor(resolved_model)
                use_anthropic_cache = not caps.get("no_cache_control") and vendor == "anthropic"
                sys_cache_seed = ""
                cleaned_messages: list[dict[str, Any]] = []
                for m in wire_messages:
                    role = m.get("role")
                    content = m.get("content")
                    if role == "system" and isinstance(content, str) and not sys_cache_seed:
                        sys_cache_seed = content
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
                payload = {
                    "model": wire_model,
                    "messages": wire_messages,
                }
                if sys_cache_seed:
                    ep_low = self.endpoint.lower()
                    cache_tag = f"sc_{hashlib.sha256(sys_cache_seed.encode('utf-8')).hexdigest()[:24]}"
                    if ("openrouter.ai" in ep_low or vendor != "anthropic") and not caps.get("no_user_field"):
                        payload["user"] = cache_tag
                    if vendor == "openai" and "openrouter.ai" not in ep_low and not caps.get("no_prompt_cache_key"):
                        payload["prompt_cache_key"] = cache_tag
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
                reason_fields = chat_reasoning_fields(
                    model=resolved_model,
                    endpoint=self.endpoint,
                    reasoning_effort=eff_effort,
                    reasoning_max_tokens=reasoning_max_tokens,
                    caps=caps,
                )
                if reason_fields:
                    payload.update(reason_fields)
                    if "thinking" in reason_fields:
                        payload.pop("temperature", None)
                if max_tokens is not None:
                    eff_max = int(max_tokens)
                    if caps.get("max_output_cap"):
                        eff_max = min(eff_max, int(caps["max_output_cap"]))
                    key = "max_completion_tokens" if caps.get("use_max_completion_tokens") else "max_tokens"
                    payload[key] = eff_max
                post_url = None

            _apply_closed_world_payload(payload)
            sent_effort = _wire_effort(payload)
            if require_effort and eff_effort in EFFORT_LEVELS and sent_effort != eff_effort:
                raise FatalAPIError(f"{actor} ({resolved_model}): gateway cannot send reasoning effort {eff_effort!r}")
            body_bytes = compact_json(payload).encode("utf-8")
            model_gate = self._get_model_gate(resolved_model)

            def _try_fallback_wire_model(err_text_lower: str, *, status: int = 0) -> bool:
                if self._is_bedrock or not (
                    _is_model_not_found_err(err_text_lower)
                    or (status == 404 and "model" in err_text_lower)
                ):
                    return False
                gw_models = self._discover_gateway_models()
                for cand in _candidate_wire_models(resolved_model, gw_models):
                    if cand not in tried_wire_models:
                        _update_caps(self.endpoint, resolved_model, wire_model=cand)
                        return True
                return False

            try:
                hedge_d = self._effective_hedge_delay(resolved_model)
                t0 = time.monotonic()
                status_code, resp_headers, raw_response = self._post_raw_hedged(
                    body_bytes, headers, read_timeout=req_timeout, hedge_delay=hedge_d, usage=usage,
                    model_gate=model_gate, url=post_url,
                )
                request_latency = time.monotonic() - t0
            except TimeoutError as exc:
                if can_retry:
                    self.sleep_fn(_retry_delay(attempt, None, self.timeout))
                    continue
                if model_gate is not None:
                    model_gate.on_error()
                raise RequestFailed(f"{actor} ({resolved_model}): request timeout: {_sanitize(exc, self.api_key)}", usage) from None
            except (HTTPException, OSError) as exc:
                if can_retry:
                    self.sleep_fn(_retry_delay(attempt, None, self.timeout))
                    continue
                if model_gate is not None:
                    model_gate.on_error()
                raise RequestFailed(f"{actor} ({resolved_model}): network failure: {_sanitize(exc, self.api_key)}", usage) from None

            if status_code >= 400:
                err_clean = _sanitize(raw_response, self.api_key)
                err_lower = err_clean.lower()
                if status_code in (400, 404, 422) and can_retry and _try_fallback_wire_model(err_lower, status=status_code):
                    continue
                if _is_fatal_err(err_lower):
                    raise FatalAPIError(f"{actor} ({resolved_model}): HTTP {status_code} {err_clean[-350:]}")
                if status_code in (400, 404, 422) and can_retry:
                    if status_code == 404 and "response_format" in payload and any(
                        t in err_lower for t in ("filter by parameters", "add byok endpoints", "no endpoints found")
                    ):
                        _update_caps(self.endpoint, resolved_model, response_format="none")
                        continue
                    if status_code in (400, 422) and _negotiate_400(
                        self.endpoint, resolved_model, payload, err_lower,
                        verified_caps=base_caps, local_overrides=local_overrides,
                    ):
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

            if self._is_bedrock and isinstance(data, dict) and "output" in data and "choices" not in data:
                data = _normalize_bedrock_converse_response(data, resolved_model)

            resp_usage = (
                summarize_usage(data["usage"], model=resolved_model)
                if isinstance(data, dict) and data.get("usage")
                else None
            )
            if resp_usage is not None:
                # Count billed completions even if the content cannot be parsed.
                add_usage(usage, {**resp_usage, "calls": 0})

            if isinstance(data, dict) and "error" in data and not data.get("choices"):
                err_obj = data["error"]
                err_str = _sanitize(json.dumps(err_obj, ensure_ascii=False), self.api_key)
                err_lower = err_str.lower()
                code = err_obj.get("code") if isinstance(err_obj, dict) else None
                if can_retry and _try_fallback_wire_model(err_lower):
                    continue
                if can_retry and str(code) in ("400", "422") and _negotiate_400(
                    self.endpoint, resolved_model, payload, err_lower,
                    verified_caps=base_caps, local_overrides=local_overrides,
                ):
                    continue
                if _is_fatal_err(err_lower) or str(code) in {str(c) for c in FATAL_STATUSES}:
                    raise FatalAPIError(f"{actor} ({resolved_model}): provider error {err_str[-350:]}")
                is_429 = str(code) in ("429", "529") or "rate limit" in err_lower
                if is_429 and model_gate is not None:
                    model_gate.on_rate_limit()
                if can_retry:
                    delay = _retry_delay(attempt, None, self.timeout)
                    if is_429:
                        _record_cooldown(self.endpoint, resolved_model, delay)
                    self.sleep_fn(delay)
                    continue
                if model_gate is not None:
                    model_gate.on_error()
                raise RequestFailed(f"{actor} ({resolved_model}): provider error {err_str[-350:]}", usage)

            if isinstance(data, dict) and is_retired_model(str(data.get("model") or "")):
                raise FatalAPIError(f"{actor} ({resolved_model}): gateway returned a retired model")
            choices = data.get("choices") if isinstance(data, dict) else None
            choice = choices[0] if isinstance(choices, list) and choices and isinstance(choices[0], dict) else {}
            if choice.get("finish_reason") == "content_filter":
                raise FatalAPIError(f"{actor} ({resolved_model}): provider content filter")
            message = choice.get("message")
            if not isinstance(message, dict):
                if _schedule_format_retry(can_retry, is_length=False, empty_text=True):
                    continue
                raise InvalidCompletion(f"{actor} ({resolved_model}): missing message in response", usage)
            _fill_missing_reasoning_tokens(usage, resp_usage, message)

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
                    if require_json_key == "actions":
                        acts = parsed_json.get("actions")
                        if not isinstance(acts, list) or any(not isinstance(item, dict) for item in acts):
                            raise ValueError("Expected 'actions' to be a JSON array of action objects")
                except ValueError as exc:
                    finish = choice.get("finish_reason")
                    if _schedule_format_retry(
                        can_retry,
                        is_length=(finish == "length"),
                        current_effort=eff_effort,
                        empty_text=(not text),
                    ):
                        continue
                    raise InvalidCompletion(
                        f"{actor} ({resolved_model}): {exc} (finish_reason={finish})",
                        usage,
                        raw_content=_sanitize(text, self.api_key)[:4000],
                    ) from None
                if choice.get("finish_reason") == "length" and _schedule_format_retry(
                    can_retry, is_length=True, current_effort=eff_effort
                ):
                    continue
            elif not text and not tool_calls:
                finish = choice.get("finish_reason")
                if _schedule_format_retry(
                    can_retry,
                    is_length=(finish == "length"),
                    current_effort=eff_effort,
                    empty_text=True,
                ):
                    continue
                reasoning_fallback = message.get("reasoning") or message.get("reasoning_content")
                if isinstance(reasoning_fallback, str) and reasoning_fallback.strip():
                    text = reasoning_fallback.strip()
                else:
                    raise InvalidCompletion(
                        f"{actor} ({resolved_model}): empty assistant message (finish_reason={finish})", usage
                    )

            verified_updates: dict[str, Any] = {}
            if not self._is_bedrock:
                if _has_cache_control(payload) and not base_caps.get("cache_control_verified"):
                    verified_updates["cache_control_verified"] = True
                if ("thinking" in payload or "output_config" in payload) and not base_caps.get("thinking_verified"):
                    verified_updates["thinking_verified"] = True
                elif ("reasoning_effort" in payload or "reasoning" in payload) and not base_caps.get("reasoning_verified"):
                    verified_updates["reasoning_verified"] = True
                if "response_format" in payload and not base_caps.get("rf_verified"):
                    verified_updates["rf_verified"] = True
                if "prompt_cache_key" in payload and not base_caps.get("prompt_cache_key_verified"):
                    verified_updates["prompt_cache_key_verified"] = True
                if "user" in payload and not base_caps.get("user_field_verified"):
                    verified_updates["user_field_verified"] = True
            if verified_updates:
                _update_caps(self.endpoint, resolved_model, **verified_updates)
            if model_gate is not None:
                model_gate.on_success()
            self._record_latency(resolved_model, request_latency)
            resp_id = data.get("id")
            unique = uuid.uuid4().hex[:12]
            thread_id = f"{resp_id.strip()}:{unique}" if isinstance(resp_id, str) and resp_id.strip() else f"chat:{unique}"
            reasoning, provider_summary = provider_reasoning(message)
            return {
                "actor": actor,
                "model": resolved_model,
                "response_model": data.get("model") or resolved_model,
                "content": text,
                "reasoning": reasoning,
                "provider_reasoning_summary": provider_summary,
                "reasoning_effort_sent": sent_effort,
                "length_repair": length_repaired,
                "tool_calls": tool_calls,
                "parsed_json": parsed_json,
                "raw_json": raw_json,
                "finish_reason": choice.get("finish_reason"),
                "usage": usage,
                "latency_s": round(time.monotonic() - started, 3),
                "thread_id": thread_id,
            }
