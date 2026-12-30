"""Shared request options for the single-match and batch command lines."""

import math
from argparse import ArgumentParser, ArgumentTypeError

from swarmcyber.llm_client import parse_model_map

MATCH_TIMEOUT = 360.0
PER_MODEL_CONCURRENCY = 64
MAX_RETRIES = 8


def nonnegative_int(raw: str) -> int:
    value = int(raw)
    if value < 0:
        raise ArgumentTypeError("must be non-negative")
    return value


def _delay(raw: str) -> float:
    seconds = float(raw)
    if not math.isfinite(seconds) or seconds < 0:
        raise ArgumentTypeError("must be finite and non-negative")
    return seconds


def add_request_options(parser: ArgumentParser) -> None:
    group = parser.add_argument_group("Model requests and billing limits")
    group.add_argument("--base-url", help="Shared OpenAI-compatible base URL (default: OPENAI_BASE_URL or OpenRouter)")
    group.add_argument("--api-key", help="Shared API key (default: OPENAI_API_KEY / OPENROUTER_API_KEY)")
    group.add_argument("--api-key-file")
    group.add_argument("--model-map", type=parse_model_map, help="Shared model alias overrides as JSON or 'alias=id,*=default'")
    group.add_argument("--red-base-url", help="Optional Red-side OpenAI-compatible base URL (overrides --base-url for Red)")
    group.add_argument("--red-api-key", help="Optional Red-side API key (overrides --api-key for Red)")
    group.add_argument("--red-api-key-file", help="Optional Red-side API key file")
    group.add_argument("--red-model-map", type=parse_model_map, help="Optional Red-side model alias overrides")
    group.add_argument("--blue-base-url", help="Optional Blue-side OpenAI-compatible base URL (overrides --base-url for Blue)")
    group.add_argument("--blue-api-key", help="Optional Blue-side API key (overrides --api-key for Blue)")
    group.add_argument("--blue-api-key-file", help="Optional Blue-side API key file")
    group.add_argument("--blue-model-map", type=parse_model_map, help="Optional Blue-side model alias overrides")
    group.add_argument("--frontier-base-url", help="Optional Frontier-model base URL (routes gpt63/opus56 seats while keeping OSS seats on --base-url)")
    group.add_argument("--frontier-api-key", help="Optional Frontier-model API key (for gpt63/opus56 seats)")
    group.add_argument("--frontier-api-key-file", help="Optional Frontier-model API key file")
    group.add_argument("--frontier-model-map", type=parse_model_map, help="Optional Frontier-model alias overrides")
    group.add_argument("--max-concurrency", type=nonnegative_int, default=0,
                       help="Global concurrent POST cap (0 = unlimited)")
    group.add_argument("--per-model-concurrency", type=nonnegative_int, default=PER_MODEL_CONCURRENCY,
                       help="Per-model concurrent POST cap (0 = unlimited)")
    group.add_argument("--max-retries", type=nonnegative_int, default=MAX_RETRIES, help="Retries per model call")
    group.add_argument("--max-api-calls", type=nonnegative_int,
                       help="Maximum POSTs per invocation, including preflight, retries and backups")
    group.add_argument("--hedge-after-s", type=_delay, default=0.0,
                       help="Opt into potentially billable backup requests (seconds; default: off)")
