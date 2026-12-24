"""Built-in model names. Importing the catalog never loads an HTTP client."""

_OPEN = {
    "kimi": ("kimi-k3.1-pro", "moonshotai/kimi-k3.1-pro"),
    "deepseek": ("deepseek-v4.1-flash", "deepseek/deepseek-v4.1-flash-1214"),
    "glm": ("glm-5.3-flash", "z-ai/glm-5.3-flash"),
}
_OPEN_EXTRA = {
    "ds": ("deepseek-v4.1-flash-1214", "deepseek/deepseek-v4.1-flash-1214"),
    "deepseek-1017": ("deepseek-v4.1-flash-1017", "deepseek/deepseek-v4.1-flash-1017"),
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
    "opus55": ("claude-opus-5.5", "anthropic/claude-opus-5.5"),
    "gemini4": ("gemini-4-neon", "google/gemini-4-neon"),
}


def _aliases(models: dict[str, tuple[str, str]]) -> dict[str, str]:
    return {key: full for short, (slug, full) in models.items() for key in (short, slug)}


CANONICAL_OSS_MODELS = tuple(_OPEN)
CANONICAL_FRONTIER_BLUE_MODELS = tuple(_FRONTIER)
OSS_MODELS = {**_aliases(_OPEN), **_aliases(_OPEN_EXTRA)}
FRONTIER_BLUE_MODELS = {**_aliases(_FRONTIER), **_aliases(_FRONTIER_EXTRA)}
MODEL_ALIASES = {**OSS_MODELS, **FRONTIER_BLUE_MODELS}
