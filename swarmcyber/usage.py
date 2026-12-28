"""Shared counters for saved responses, offline audits, and API usage."""

_TOKEN_FIELDS = ("prompt_tokens", "cached_tokens", "completion_tokens", "reasoning_tokens", "total_tokens")


def _detail_reasoning_tokens(details: object) -> int:
    if not isinstance(details, dict):
        return 0
    return int(details.get("reasoning_tokens") or details.get("thinking_tokens") or 0)


def fallback_reasoning_tokens(message: dict | None) -> int:
    """Estimate thinking tokens from message text when the gateway reports 0."""
    if not isinstance(message, dict):
        return 0
    chunks: list[str] = []
    for key in ("reasoning_content", "reasoning"):
        val = message.get(key)
        if isinstance(val, str) and val.strip():
            chunks.append(val)
    details = message.get("reasoning_details")
    if isinstance(details, list):
        for blk in details:
            if not isinstance(blk, dict):
                continue
            piece = blk.get("text") or blk.get("summary") or blk.get("thinking") or ""
            if isinstance(piece, str) and piece.strip():
                chunks.append(piece)
    content = message.get("content")
    if isinstance(content, list):
        for blk in content:
            if not isinstance(blk, dict):
                continue
            if blk.get("type") not in ("thinking", "reasoning"):
                continue
            piece = blk.get("thinking") or blk.get("text") or ""
            if isinstance(piece, str) and piece.strip():
                chunks.append(piece)
    if not chunks:
        return 0
    total_chars = sum(len(c) for c in chunks) + len(chunks) - 1
    return max(1, (total_chars + 3) // 4)


def summarize_usage(usage: dict | None) -> dict:
    """Normalize provider-specific token and cost fields before accumulation."""
    if not isinstance(usage, dict) or not usage:
        return {
            "prompt_tokens": 0,
            "cached_tokens": 0,
            "completion_tokens": 0,
            "reasoning_tokens": 0,
            "total_tokens": 0,
            "cost_usd": 0.0,
        }
    comp_details = usage.get("completion_tokens_details") or {}
    prompt_details = usage.get("prompt_tokens_details") or {}
    cached = prompt_details.get("cached_tokens") if isinstance(prompt_details, dict) else None
    cached_tokens = int(cached or usage.get("cache_read_input_tokens") or usage.get("cacheReadInputTokens") or 0)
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
        prompt = int(usage["input_tokens"] or 0) + cached_tokens + int(usage.get("cache_creation_input_tokens") or 0)
    completion = int(usage.get("completion_tokens") or usage.get("output_tokens") or usage.get("outputTokens") or 0)
    reasoning = (
        _detail_reasoning_tokens(comp_details)
        or usage.get("reasoning_tokens")
        or usage.get("thinking_tokens")
        or _detail_reasoning_tokens(usage.get("output_tokens_details"))
        or 0
    )
    return {
        "prompt_tokens": prompt,
        "cached_tokens": cached_tokens,
        "completion_tokens": completion,
        "reasoning_tokens": int(reasoning),
        "total_tokens": int(usage.get("total_tokens") or usage.get("totalTokens") or prompt + completion),
        "cost_usd": float(cost or 0.0),
    }


def recorded_calls(usage: dict | None) -> int:
    # Older nonempty usage records represent one call. Local and budget holds
    # have empty usage. A retry/repair may account for multiple requests.
    return int(usage.get("calls", 1)) if usage else 0


def add_usage(acc: dict, delta: dict) -> dict:
    for key in _TOKEN_FIELDS:
        acc[key] = int(acc.get(key, 0)) + int(delta.get(key, 0))
    acc["cost_usd"] = round(float(acc.get("cost_usd", 0.0)) + float(delta.get("cost_usd", 0.0)), 8)
    acc["calls"] = int(acc.get("calls", 0)) + recorded_calls(delta)
    return acc


def record_response(usage: dict, failures: dict, output: dict) -> None:
    """Apply identical accounting when saving, resuming or verifying a seat response."""
    side = output["side"]
    add_usage(usage[side], output.get("usage") or {})
    if output.get("error"):
        failures[side] += 1
