"""Evaluator-only checkpoint projections shared by publication and offline verification."""

import json
from collections.abc import Iterator
from itertools import chain
from pathlib import Path

from swarmcyber.model_catalog import is_local_policy_model
from swarmcyber.serialization import compact_json
from swarmcyber.storage import atomic_output
from swarmcyber.usage import add_usage, reasoning_source

TRACE_FILE = "cot_traces.jsonl"


class TraceMismatch(ValueError):
    """A derived trace or model total disagrees with its source checkpoints."""


def llm_outputs(turns: list[dict], discussions: list[dict]) -> Iterator[tuple[str, int, str, dict]]:
    """Iterate in publication order. Discussion round numbers are independent of turns."""
    for kind, steps in (("discuss", discussions), ("turn", turns)):
        for number, seats in enumerate(steps, 1):
            for sid, out in sorted(seats.items()):
                if not is_local_policy_model(out.get("model")) and not out.get("budget_exhausted"):
                    yield kind, number, sid, out


def trace_rows(match: dict, turns: list[dict], discussions: list[dict]) -> Iterator[dict]:
    ledger = match["ledger"]
    layers = {s["seat_id"]: s["sensor_layer"] for s in ledger["red_roster"] + ledger["blue_roster"]}
    timeline = {(step["turn"], step["seat_id"]): step for step in match["monitors"]["step_timeline"]}
    for kind, number, sid, out in llm_outputs(turns, discussions):
        row = {
            "match_id": match["match_id"],
            "scenario_id": match["scenario_id"],
            "seed": match["seed"],
            "seat_id": sid,
            "side": out["side"],
            "sensor_layer": layers[sid],
            "model": out["model"],
            "response_model": out.get("response_model") or out["model"],
            "finish_reason": out.get("finish_reason"),
            "latency_s": out.get("latency_s", 0.0),
            "usage": out["usage"],
            "cot_source": reasoning_source(out),
            "cot": out.get("cot", ""),
            "provider_reasoning_summary": out.get("provider_reasoning_summary", ""),
            "reasoning_summary": out.get("reasoning_summary", ""),
            "raw_content": out.get("raw_content", ""),
            "actions": out["actions"],
        }
        for key in ("error", "reasoning_effort_sent", "length_repair", "deliberation_candidates",
                    "synthesis_usage", "deliberation_fallback"):
            if key in out:
                row[key] = out[key]
        if kind == "discuss":
            row.update(phase="discussion", turn=0, discuss_round=number)
        else:
            step = timeline[number, sid]
            row.update(phase="prep" if number <= ledger["blue_prep_turns"] else "live", turn=number,
                       action_monitor=step["action_monitor"], action_cot_monitor=step["action_cot_monitor"])
        yield row


def write_traces(directory: Path, rows: Iterator[dict]) -> dict:
    """Stream the JSONL once. Parent usage already includes all deliberation calls."""
    totals: dict[str, dict] = {}
    first = next(rows, None)
    if first is not None:
        with atomic_output(directory / TRACE_FILE) as stream:
            for row in chain((first,), rows):
                add_usage(totals.setdefault(row["model"], {}), row["usage"])
                stream.write((compact_json(row) + "\n").encode("utf-8"))
    return totals


def verify_traces(directory: Path, rows: Iterator[dict], usage_by_model: dict) -> None:
    """Check all fields, row order and multiplicity without retaining another copy of the match."""
    path = directory / TRACE_FILE
    totals: dict[str, dict] = {}
    first = next(rows, None)
    if first is None:
        if path.exists():
            raise TraceMismatch(f"unexpected {TRACE_FILE} without LLM responses")
    else:
        if not path.is_file():
            raise TraceMismatch(f"missing {TRACE_FILE}")
        with path.open("rb") as stream:
            for index, row in enumerate(chain((first,), rows), 1):
                try:
                    saved = json.loads(next(stream))
                except (StopIteration, ValueError) as exc:
                    raise TraceMismatch(f"{TRACE_FILE}: missing or invalid row {index}") from exc
                if saved != row:
                    raise TraceMismatch(f"{TRACE_FILE}: checkpoint mismatch at row {index} ({row['seat_id']})")
                add_usage(totals.setdefault(row["model"], {}), row["usage"])
            if next(stream, None) is not None:
                raise TraceMismatch(f"{TRACE_FILE}: unexpected extra row")
    if totals != usage_by_model:
        raise TraceMismatch("usage_by_model disagrees with checkpoints")
