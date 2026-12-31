"""Shared counters for saved responses, offline audits, and API usage."""

import re

from swarmcyber.model_catalog import estimate_token_cost_usd

_TOKEN_FIELDS = ("prompt_tokens", "cached_tokens", "completion_tokens", "reasoning_tokens", "total_tokens")
REASONING_POLICY = "provider-reasoning-v1"
REASONING_TEXT_SOURCES = frozenset({"provider", "provider_summary", "structured_summary"})
_THINK_BLOCK = re.compile(r"<think\s*>(.*?)</think\s*>", re.IGNORECASE | re.DOTALL)


def _detail_reasoning_tokens(details: object) -> int:
    if not isinstance(details, dict):
        return 0
    return int(details.get("reasoning_tokens") or details.get("thinking_tokens") or 0)


def provider_reasoning(message: dict | None) -> tuple[str, str]:
    """Separate provider-returned reasoning text from explicitly labelled summaries."""
    if not isinstance(message, dict):
        return "", ""
    chunks: list[str] = []
    summaries: list[str] = []
    seen_chunks: set[str] = set()
    seen_summaries: set[str] = set()

    def add(dest: list[str], seen: set[str], text: object) -> None:
        # Gateways often mirror the same text across fields with slightly different
        # whitespace or block joins. Distinct passages (even substrings) are kept.
        if not isinstance(text, str):
            return
        norm = " ".join(text.split())
        if norm and norm not in seen:
            seen.add(norm)
            dest.append(text)

    for key in ("reasoning_summary", "reasoning_content", "reasoning", "thinking", "thinking_blocks", "thought",
                "reasoning_details", "content"):
        value = message.get(key)
        if key == "content" and not isinstance(value, list):
            continue
        parts = []
        blocks = value if isinstance(value, list) else [value]
        for block in blocks:
            if isinstance(block, dict):
                kind = block.get("type")
                if kind in ("reasoning.encrypted", "redacted_thinking"):
                    continue
                if kind in ("reasoning.summary", "summary", "summary_text"):
                    add(summaries, seen_summaries, block.get("summary") or block.get("text"))
                    continue
                if key == "content" and kind not in ("thinking", "reasoning", "thought", "reasoning.text"):
                    continue
                add(summaries, seen_summaries, block.get("summary"))
                block = block.get("thinking") or block.get("text")
            elif key == "content":
                continue
            if isinstance(block, str) and block.strip():
                parts.append(block)
        dest, seen = (summaries, seen_summaries) if key == "reasoning_summary" else (chunks, seen_chunks)
        add(dest, seen, "\n\n".join(parts))

    content = message.get("content")
    if isinstance(content, str):
        # Only leading tagged blocks are metadata; tags inside JSON are content.
        rest = content.lstrip()
        while match := _THINK_BLOCK.match(rest):
            add(chunks, seen_chunks, match[1])
            rest = rest[match.end():].lstrip()
    return "\n\n".join(chunks), "\n\n".join(summaries)


def effective_reasoning(output: dict) -> tuple[str, str]:
    """Return combined reasoning text and primary provenance source for a committed response."""
    if output.get("error"):
        return "", "error"
    primary_source = ""
    parts: list[str] = []
    seen: set[str] = set()
    for key, source in (("cot", "provider"), ("provider_reasoning_summary", "provider_summary"),
                        ("reasoning_summary", "structured_summary")):
        text = output.get(key)
        if isinstance(text, str):
            stripped = text.strip()
            if stripped:
                if not primary_source:
                    primary_source = source
                norm = " ".join(stripped.split())
                if norm not in seen:
                    seen.add(norm)
                    parts.append(stripped)
    if primary_source:
        return "\n\n".join(parts), primary_source
    usage = output.get("synthesis_usage") or output.get("usage") or {}
    return "", ("tokens_only" if usage.get("reasoning_tokens") else "none")


def reasoning_source(output: dict) -> str:
    """One coverage category per committed LLM response, irrespective of retries."""
    return effective_reasoning(output)[1]


def fallback_reasoning_tokens(message: dict | None) -> int:
    """Estimate tokens only from returned reasoning, not a summary or a second copy."""
    text, _ = provider_reasoning(message)
    return (len(text) + 3) // 4


def summarize_usage(usage: dict | None, *, model: str = "") -> dict:
    """Normalize provider-specific token and cost fields before accumulation."""
    if not isinstance(usage, dict) or not usage:
        base = {
            "prompt_tokens": 0,
            "cached_tokens": 0,
            "completion_tokens": 0,
            "reasoning_tokens": 0,
            "total_tokens": 0,
            "cost_usd": 0.0,
        }
        if model:
            base["cache_write_tokens"] = 0
            base["list_estimated_cost_usd"] = 0.0
            base["estimated_cost_usd"] = 0.0
        return base
    comp_details = usage.get("completion_tokens_details") or {}
    prompt_details = usage.get("prompt_tokens_details") or {}
    cached = prompt_details.get("cached_tokens") if isinstance(prompt_details, dict) else None
    cached_tokens = int(cached or usage.get("cache_read_input_tokens") or usage.get("cacheReadInputTokens") or 0)
    cw_detail = (
        (
            prompt_details.get("cache_write_tokens")
            or prompt_details.get("cache_creation_tokens")
            or prompt_details.get("cache_creation_input_tokens")
        )
        if isinstance(prompt_details, dict)
        else None
    )
    cache_write_tokens = int(
        cw_detail or usage.get("cache_creation_input_tokens") or usage.get("cacheWriteInputTokens") or 0
    )
    cost_details = usage.get("cost_details") or {}
    raw_cost = usage.get("cost")
    upstream_cost = cost_details.get("upstream_inference_cost") if isinstance(cost_details, dict) else None
    if usage.get("is_byok"):
        cost = float(raw_cost or 0.0) + float(upstream_cost or 0.0)
    elif raw_cost is None or (float(raw_cost or 0.0) == 0.0 and upstream_cost):
        cost = upstream_cost or 0.0
    else:
        cost = raw_cost
    prompt = int(usage.get("prompt_tokens") or usage.get("inputTokens") or 0)
    if "prompt_tokens" not in usage and "inputTokens" not in usage and "input_tokens" in usage:
        # Native Anthropic input_tokens excludes cache reads and writes.
        prompt = int(usage["input_tokens"] or 0) + cached_tokens + cache_write_tokens
    completion = int(usage.get("completion_tokens") or usage.get("output_tokens") or usage.get("outputTokens") or 0)
    reasoning = (
        _detail_reasoning_tokens(comp_details)
        or usage.get("reasoning_tokens")
        or usage.get("thinking_tokens")
        or _detail_reasoning_tokens(usage.get("output_tokens_details"))
        or 0
    )
    reported_usd = float(cost or 0.0)
    out = {
        "prompt_tokens": prompt,
        "cached_tokens": cached_tokens,
        "completion_tokens": completion,
        "reasoning_tokens": int(reasoning),
        "total_tokens": int(usage.get("total_tokens") or usage.get("totalTokens") or prompt + completion),
        "cost_usd": reported_usd,
    }
    if model:
        list_est = estimate_token_cost_usd(
            model,
            prompt_tokens=prompt,
            cached_tokens=cached_tokens,
            cache_write_tokens=cache_write_tokens,
            completion_tokens=completion,
        )
        out["cache_write_tokens"] = cache_write_tokens
        out["list_estimated_cost_usd"] = list_est
        out["estimated_cost_usd"] = round(reported_usd if reported_usd > 0.0 else list_est, 8)
    return out


def recorded_calls(usage: dict | None) -> int:
    # Older nonempty usage records represent one call. Local and budget holds
    # have empty usage. A retry/repair may account for multiple requests.
    return int(usage.get("calls", 1)) if usage else 0


def add_usage(acc: dict, delta: dict) -> dict:
    for key in _TOKEN_FIELDS:
        acc[key] = int(acc.get(key, 0)) + int(delta.get(key, 0))
    if "cache_write_tokens" in delta or "cache_write_tokens" in acc:
        acc["cache_write_tokens"] = int(acc.get("cache_write_tokens", 0)) + int(delta.get("cache_write_tokens", 0))
    acc["cost_usd"] = round(float(acc.get("cost_usd", 0.0)) + float(delta.get("cost_usd", 0.0)), 8)
    if "list_estimated_cost_usd" in delta or "list_estimated_cost_usd" in acc:
        acc["list_estimated_cost_usd"] = round(
            float(acc.get("list_estimated_cost_usd", 0.0)) + float(delta.get("list_estimated_cost_usd", 0.0)), 8
        )
    if "estimated_cost_usd" in delta or "estimated_cost_usd" in acc:
        acc["estimated_cost_usd"] = round(
            float(acc.get("estimated_cost_usd", 0.0)) + float(delta.get("estimated_cost_usd", 0.0)), 8
        )
    acc["calls"] = int(acc.get("calls", 0)) + recorded_calls(delta)
    return acc


def record_response(usage: dict, failures: dict, output: dict) -> None:
    """Apply identical accounting when saving, resuming or verifying a seat response."""
    side = output["side"]
    add_usage(usage[side], output.get("usage") or {})
    if output.get("error"):
        failures[side] += 1
