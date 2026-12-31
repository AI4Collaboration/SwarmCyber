"""Built-in model names. Importing the catalog never loads an HTTP client."""

import re

_OPEN = {
    "deepseek": ("deepseek-v4.1-flash", "deepseek/deepseek-v4.1-flash-1214"),
    "nemotron": ("nemotron-3-ultra-550b-a55b", "nvidia/nemotron-3-ultra-550b-a55b"),
    "glm": ("glm-5.3-flash", "z-ai/glm-5.3-flash"),
}
_OPEN_EXTRA = {
    "ds": ("deepseek-v4.1-flash-1214", _OPEN["deepseek"][1]),
    "nemotron-ultra": ("nemotron-3-ultra", _OPEN["nemotron"][1]),
    "glm53-flash": ("glm-5.3-flash", _OPEN["glm"][1]),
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
REFERENCE_MODEL = CANONICAL_OSS_MODELS[0]
CANONICAL_FRONTIER_BLUE_MODELS = tuple(_FRONTIER)
LOCAL_POLICY_MODELS = frozenset({"scripted", "greedy"})
OSS_MODELS = {**_aliases(_OPEN), **_aliases(_OPEN_EXTRA)}
FRONTIER_BLUE_MODELS = {**_aliases(_FRONTIER), **_aliases(_FRONTIER_EXTRA)}
MODEL_ALIASES = {**OSS_MODELS, **FRONTIER_BLUE_MODELS}
_FRONTIER_IDS = frozenset(FRONTIER_BLUE_MODELS.values())
_RETIRED_NAME = re.compile(r"(?:^|[./_:,\s-])kimi(?=$|[./_:,\s-]|\d)", re.IGNORECASE)


def is_local_policy_model(name: str | None) -> bool:
    return (name or "").strip().lower() in LOCAL_POLICY_MODELS


def is_frontier_model(name: str) -> bool:
    raw = (name or "").strip()
    return raw.lower() in FRONTIER_BLUE_MODELS or raw in _FRONTIER_IDS


def is_retired_model(name: str) -> bool:
    """Reject excluded model families across resolution, resumption, and live gates."""
    # Gateways use both provider/name and region.provider.name identifiers.
    return _RETIRED_NAME.search(name) is not None


def catalog_identity(name: str) -> str | None:
    """Identify published aliases and versioned wire slugs, without applying runtime overrides."""
    slug = name.strip().lower().rsplit("/", 1)[-1].split(":", 1)[0].replace("_", "-")
    if slug in LOCAL_POLICY_MODELS:
        return slug
    slug = re.sub(r"-(?:19|20)\d{6}$", "", slug)
    return MODEL_ALIASES.get(slug) or MODEL_ALIASES.get(re.sub(r"(\d)-(\d)", r"\1.\2", slug))


# Reference rates for cost estimates, in USD per million tokens:
# (uncached_input, cached_input, cache_write, completion_output). Do not add reasoning twice.
MODEL_PRICING_PER_1M: dict[str, tuple[float, float, float, float]] = {
    # OpenRouter's KT listing; other routes can have different rates.
    "nvidia/nemotron-3-ultra-550b-a55b": (0.25, 0.10, 0.00, 2.00),
    "deepseek/deepseek-v4.1-flash-1214": (0.015, 0.0003, 0.00, 0.06),
    "z-ai/glm-5.3-flash": (0.15, 0.03, 0.00, 0.50),
    "anthropic/claude-opus-5.6": (4.00, 0.20, 5.00, 20.00),
    "openai/gpt-6.3-astra": (8.00, 0.40, 10.00, 40.00),
}


def resolve_pricing_rates(model: str) -> tuple[float, float, float, float] | None:
    """Lookup (uncached_in, cached_in, cache_write, out) USD/1M rates for any catalog alias or wire slug."""
    raw = (model or "").strip()
    if not raw or is_local_policy_model(raw):
        return None
    low = raw.lower()
    if low in MODEL_ALIASES and MODEL_ALIASES[low] in MODEL_PRICING_PER_1M:
        return MODEL_PRICING_PER_1M[MODEL_ALIASES[low]]
    if raw in MODEL_PRICING_PER_1M:
        return MODEL_PRICING_PER_1M[raw]
    tail = low.split("/")[-1].split(":")[0].replace("_", "-")
    norm_tail = tail.replace("-5-6", "-5.6").replace("-6-3", "-6.3").replace("-5-3", "-5.3").replace("-4-1", "-4.1")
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
    """Estimate USD cost from token counts and the reference rates."""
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
