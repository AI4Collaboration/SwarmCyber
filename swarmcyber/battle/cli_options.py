"""Shared request options for the single-match and batch command lines."""

import math
from argparse import ArgumentParser, ArgumentTypeError

from swarmcyber.llm_client import parse_model_map

MATCH_TIMEOUT = 420.0
PER_MODEL_CONCURRENCY = 48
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
    group.add_argument("--base-url", help="OpenAI-compatible base URL (default: OPENAI_BASE_URL or OpenRouter)")
    group.add_argument("--api-key", help="API key (default: OPENAI_API_KEY / OPENROUTER_API_KEY)")
    group.add_argument("--api-key-file")
    group.add_argument("--model-map", type=parse_model_map, help="Model alias overrides as JSON or 'alias=id,*=default'")
    group.add_argument("--max-concurrency", type=nonnegative_int, default=0,
                       help="Global concurrent POST cap (0 = unlimited)")
    group.add_argument("--per-model-concurrency", type=nonnegative_int, default=PER_MODEL_CONCURRENCY,
                       help="Per-model concurrent POST cap (0 = unlimited)")
    group.add_argument("--max-retries", type=nonnegative_int, default=MAX_RETRIES, help="Retries per model call")
    group.add_argument("--max-api-calls", type=nonnegative_int,
                       help="Maximum POSTs per invocation, including preflight, retries and backups")
    group.add_argument("--hedge-after-s", type=_delay, default=0.0,
                       help="Opt into potentially billable backup requests (seconds; default: off)")
