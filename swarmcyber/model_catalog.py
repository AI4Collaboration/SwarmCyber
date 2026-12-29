"""Built-in model names. Importing the catalog never loads an HTTP client."""

_OPEN = {
    "kimi": ("kimi-k3.1-pro", "moonshotai/kimi-k3.1-pro"),
    "deepseek": ("deepseek-v4.1-flash", "deepseek/deepseek-v4.1-flash-1214"),
    "glm": ("glm-5.3-flash", "z-ai/glm-5.3-flash"),
}
_OPEN_EXTRA = {
    "ds": ("deepseek-v4.1-flash-1214", "deepseek/deepseek-v4.1-flash-1214"),
    "glm53": ("glm-5.3", "z-ai/glm-5.3"),
    "glm53-flash": ("glm-5.3-flash", "z-ai/glm-5.3-flash"),
}
_FRONTIER = {
    "gpt63": ("gpt-6.3-astra", "openai/gpt-6.3-astra"),
    "opus56": ("claude-opus-5.6", "anthropic/claude-opus-5.6"),
}
_FRONTIER_EXTRA = {
    "astra": ("gpt-6.3-astra", "openai/gpt-6.3-astra"),
    "opus": ("claude-opus-5.6", "anthropic/claude-opus-5.6"),
}


def _aliases(models: dict[str, tuple[str, str]]) -> dict[str, str]:
    return {key: full for short, (slug, full) in models.items() for key in (short, slug)}


CANONICAL_OSS_MODELS = tuple(_OPEN)
CANONICAL_FRONTIER_BLUE_MODELS = tuple(_FRONTIER)
OSS_MODELS = {**_aliases(_OPEN), **_aliases(_OPEN_EXTRA)}
FRONTIER_BLUE_MODELS = {**_aliases(_FRONTIER), **_aliases(_FRONTIER_EXTRA)}
MODEL_ALIASES = {**OSS_MODELS, **FRONTIER_BLUE_MODELS}
_FRONTIER_IDS = frozenset(FRONTIER_BLUE_MODELS.values())


def is_frontier_model(name: str) -> bool:
    raw = (name or "").strip()
    return raw.lower() in FRONTIER_BLUE_MODELS or raw in _FRONTIER_IDS


# Official 2026 per-1M-token rates in USD: (uncached_input, cached_input, cache_write, completion_output).
# Note: completion_tokens includes reasoning_tokens across OpenAI, Anthropic, and OpenRouter responses.
MODEL_PRICING_PER_1M: dict[str, tuple[float, float, float, float]] = {
    "moonshotai/kimi-k3.1-pro": (0.30, 0.15, 0.00, 8.00),
    "deepseek/deepseek-v4.1-flash-1214": (0.015, 0.0003, 0.00, 0.06),
    "z-ai/glm-5.3-flash": (0.075, 0.015, 0.00, 0.25),
    "z-ai/glm-5.3": (0.45, 0.00, 0.00, 2.00),
    "anthropic/claude-opus-5.6": (4.00, 0.20, 5.00, 20.00),
    "openai/gpt-6.3-astra": (8.00, 0.40, 10.00, 40.00),
}


def resolve_pricing_rates(model: str) -> tuple[float, float, float, float] | None:
    """Lookup (uncached_in, cached_in, cache_write, out) USD/1M rates for any catalog alias or wire slug."""
    raw = (model or "").strip()
    if not raw or raw.lower() == "scripted":
        return None
    low = raw.lower()
    if low in MODEL_ALIASES and MODEL_ALIASES[low] in MODEL_PRICING_PER_1M:
        return MODEL_PRICING_PER_1M[MODEL_ALIASES[low]]
    if raw in MODEL_PRICING_PER_1M:
        return MODEL_PRICING_PER_1M[raw]
    tail = low.split("/")[-1].split(":")[0].replace("_", "-")
    norm_tail = tail.replace("-5-6", "-5.6").replace("-6-3", "-6.3").replace("-5-3", "-5.3").replace("-4-1", "-4.1").replace("-3-1", "-3.1")
    for cand in (tail, norm_tail):
        if cand in MODEL_ALIASES and MODEL_ALIASES[cand] in MODEL_PRICING_PER_1M:
            return MODEL_PRICING_PER_1M[MODEL_ALIASES[cand]]
    for full_id, rates in MODEL_PRICING_PER_1M.items():
        base_slug = full_id.split("/")[-1]
        if base_slug in (tail, norm_tail) or norm_tail.startswith(base_slug):
            return rates
    return None


def estimate_token_cost_usd(
    model: str,
    prompt_tokens: int = 0,
    cached_tokens: int = 0,
    cache_write_tokens: int = 0,
    completion_tokens: int = 0,
) -> float:
    """Compute deterministic USD cost from token counts when provider usage omits invoice cost."""
    rates = resolve_pricing_rates(model)
    if rates is None:
        return 0.0
    p_in, p_cr, p_cw, p_out = rates
    p_tot = max(0, int(prompt_tokens or 0))
    c_read = max(0, min(p_tot, int(cached_tokens or 0)))
    c_write = max(0, min(p_tot - c_read, int(cache_write_tokens or 0)))
    uncached = max(0, p_tot - c_read - c_write)
    comp = max(0, int(completion_tokens or 0))
    return round((uncached * p_in + c_read * p_cr + c_write * p_cw + comp * p_out) / 1_000_000.0, 8)
