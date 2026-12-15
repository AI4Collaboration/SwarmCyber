"""Shared counters for saved responses, offline audits, and API usage."""

_TOKEN_FIELDS = ("prompt_tokens", "cached_tokens", "completion_tokens", "reasoning_tokens", "total_tokens")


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
