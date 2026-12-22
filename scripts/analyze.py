"""Unified offline analysis, trace audit, symmetry permutation test, and refusal probe CLI."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Iterator, Sequence
from contextlib import ExitStack
from functools import lru_cache
from itertools import islice
from operator import add
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from swarmcyber.battle.reports import check_summary, decode_summary
from swarmcyber.battle.turns import OPERATIONAL_COST_POLICY
from swarmcyber.model_catalog import (
    CANONICAL_FRONTIER_BLUE_MODELS,
    CANONICAL_OSS_MODELS,
)
from swarmcyber.report_cache import MatchReport
from swarmcyber.usage import recorded_calls


def _shuffles(values: list[int], draws: int, seed: int) -> Iterator[list[int]]:
    """Yield the same mutable list after each seeded Fisher-Yates shuffle."""
    import random

    rng = random.Random(seed)
    if len(values) > 4096:
        # Avoid a large auxiliary table for outliers.
        for _ in range(draws):
            rng.shuffle(values)
            yield values
        return

    # Match Random.shuffle's draw order exactly: even at powers of two use
    # (i + 1).bit_length() bits and reject out-of-range draws, never use modulo.
    steps = [(i, (i + 1).bit_length()) for i in range(len(values) - 1, 0, -1)]
    bits = rng.getrandbits
    for _ in range(draws):
        for i, width in steps:
            j = bits(width)
            while j > i:
                j = bits(width)
            values[i], values[j] = values[j], values[i]
        yield values


@lru_cache(maxsize=4)
def _orders(n: int, shuffles: int, seed: int) -> tuple[bytes, ...]:
    """Reuse the same seeded sequence for short, equally sized samples."""
    return tuple(map(bytes, _shuffles(list(range(n)), shuffles, seed)))


def _mi_z(labels_a: Sequence, labels_b: Sequence, shuffles: int = 400, seed: int = 42) -> float:
    n = len(labels_a)
    if len(labels_b) != n:
        raise ValueError("The two label sequences must have the same length")
    if n < 4 or shuffles < 2:
        return 0.0

    rows = {label: i for i, label in enumerate(dict.fromkeys(labels_a))}
    cols = {label: i for i, label in enumerate(dict.fromkeys(labels_b))}
    if len(rows) in (1, n) or len(cols) in (1, n):
        return 0.0
    offsets = [rows[x] * len(cols) for x in labels_a]
    ys = [cols[y] for y in labels_b]
    cells = len(rows) * len(cols)
    # Both marginals are constant under permutation. Their terms cancel in
    # the z-score, so only sum c*log2(c)/n for the joint cell counts.
    terms = [0.0] + [c * math.log2(c) / n for c in range(1, n + 1)]

    def joint(indices) -> float:
        if cells > 2 * n:  # Never allocate a quadratic table for sparse data.
            return math.fsum(map(terms.__getitem__, Counter(indices).values()))
        counts = [0] * cells
        for index in indices:
            counts[index] += 1
        return math.fsum(map(terms.__getitem__, counts))

    observed = joint(map(add, offsets, ys))
    if n <= 256 and shuffles <= 400:  # At most 400 KiB of cached index bytes.
        orders = _orders(n, shuffles, seed)
        # Each byte indexes the original column. translate applies the entire
        # permutation in C, including when a label occurs more than once.
        table = bytes(ys).ljust(256, b"\0")
        if cells <= 256:
            # Joint IDs fit in a byte, so adding the row offsets to all columns
            # as one packed integer cannot carry between adjacent observations.
            base = int.from_bytes(bytes(offsets), "little")
            nulls = [joint((base + int.from_bytes(order.translate(table), "little")).to_bytes(n, "little"))
                     for order in orders]
        else:
            nulls = [joint(map(add, offsets, order.translate(table))) for order in orders]
    else:
        nulls = [joint(map(add, offsets, values)) for values in _shuffles(ys, shuffles, seed)]
    mean = math.fsum(nulls) / shuffles
    sd = math.sqrt(math.fsum((x - mean) ** 2 for x in nulls) / (shuffles - 1))
    return (observed - mean) / sd if sd > 1e-9 else 0.0


SCORES_VIEW = "scores-v5"


def _scores(match: dict) -> list:
    check_summary(match)
    sc = match["scores"]
    ledger = match.get("ledger") or {}
    policy = ledger.get("budget_mode") or match.get("budget_mode") or "unspecified"
    if policy == "capped":
        policy = f"capped:{ledger.get('team_action_cap', match.get('team_action_cap'))}"
    if "observation_policy" in ledger:
        policy = f"{policy}, {ledger['observation_policy']}"
    if ledger.get("operational_costs"):
        policy = f"{policy}, {OPERATIONAL_COST_POLICY}"
    return [sc["red_score"], sc["blue_score"], bool(match.get("replay_verification", {}).get("verified")), policy]


def mode_summary(root: Path, *, refresh: bool = False, workers: int = 1) -> None:
    report = MatchReport(root, SCORES_VIEW, refresh=refresh, decode=decode_summary)
    by_suite = defaultdict(lambda: [0, [], []])
    for mp, (red, blue, verified, policy) in report.rows(_scores, workers=workers):
        group = by_suite[mp.rsplit(os.sep, 3)[-3], policy]
        group[0] += 1
        if verified:
            group[1].append(red)
            group[2].append(blue)
    report.save()
    for (sname, policy), (total, reds, blues) in sorted(by_suite.items()):
        count = len(reds)
        scores = "Red=  N/A | Blue=  N/A"
        if count:
            scores = f"Red={math.fsum(reds)/count:5.1f} | Blue={math.fsum(blues)/count:5.1f}"
        label = sname if policy == "unspecified" else f"{sname} [{policy}]"
        print(f"  {label:26s} | n={total:3d} (ver={count:3d}) | {scores}")


def _checkpoint(name: str) -> bool:
    kind, _, number = name.partition("-")
    return kind in ("turn", "discuss") and number.endswith(".json") and number[:-5].isdigit()


def _error_id(label: str) -> str:
    return hashlib.sha256(label.encode("utf-8", "surrogatepass")).hexdigest()


def _audit_counts(record: dict) -> list:
    calls = responses = 0
    errors = []
    for output in record["seat_outputs"].values():
        if output.get("budget_exhausted") or output.get("model") == "scripted":
            continue
        count = recorded_calls(output.get("usage"))
        error = output.get("error")
        calls += count
        if count or error:
            responses += 1
        if error:
            errors.append(_error_id(str(error)[:70]))
    return [calls, responses, errors]


def mode_audit(root: Path, *, refresh: bool = False, workers: int = 1) -> None:
    report = MatchReport(root, "usage-v2", include=_checkpoint, refresh=refresh)
    calls = responses = 0
    err_kinds: Counter[str] = Counter()
    examples = {}
    for path, (requests, outputs, errors) in report.rows(_audit_counts, workers=workers):
        calls += requests
        responses += outputs
        for key in errors:
            err_kinds[key] += 1
            examples.setdefault(key, path)
    # Keep free-form text out of the index. Read at most ten examples, even
    # when a widespread error affects thousands of checkpoints.
    top = err_kinds.most_common(10)
    labels = {}
    for path in dict.fromkeys(examples[key] for key, _ in top):
        with open(path, "rb") as stream:
            for output in json.load(stream)["seat_outputs"].values():
                if output.get("error"):
                    label = str(output["error"])[:70]
                    labels[_error_id(label)] = label
    if any(key not in labels for key, _ in top):
        raise ValueError("A checkpoint changed during the audit; rerun to read its new error details")
    report.save()
    errs = sum(err_kinds.values())
    pct = 100.0 * errs / max(1, responses)
    print(f"Audit ({root}): {calls:,} LLM calls | {responses:,} responses | {errs} errors ({pct:.4f}%)")
    for key, count in top:
        print(f"  {count:4d}  {labels[key]}")


def _label_codes(labels: list) -> bytes | list[int]:
    codes = {label: i for i, label in enumerate(dict.fromkeys(labels))}
    ids = map(codes.__getitem__, labels)
    return bytes(ids) if len(codes) <= 256 else list(ids)


def _symmetry_samples(match: dict):
    groups = {"red": ([], []), "blue": ([], [])}
    for row in match["ledger"]["action_log"]:
        if row["type"] not in ("wait_observe", "monitor_hold") and row["side"] in groups:
            actors, acts = groups[row["side"]]
            actors.append(row["actor"])
            acts.append(row["type"])
    for side, (actors, acts) in groups.items():
        if len(set(actors)) >= 4:
            yield side, _label_codes(actors), _label_codes(acts)


_MIN_PARALLEL_OBSERVATIONS = 8_192


def mode_symmetry(root: Path, *, refresh: bool = False, workers: int = 1) -> None:
    report = MatchReport(root, "symmetry-v2", refresh=refresh)
    # Batch only cache misses. Sort the work, not the report: each result goes
    # back into its original file/side slot. Never retain complete input records.
    pending = []
    observations = 0
    pool = None

    def flush() -> None:
        nonlocal observations, pool
        if not pending:
            return
        pending.sort(key=lambda job: job[0][1])
        rows, xs, ys = zip(*pending)
        if workers > 1 and len(rows) >= 16 and observations >= _MIN_PARALLEL_OBSERVATIONS:
            if pool is None:
                from concurrent.futures import ProcessPoolExecutor
                from multiprocessing import get_context

                pool = stack.enter_context(ProcessPoolExecutor(
                    max_workers=min(workers, len(rows)), mp_context=get_context("spawn")))
            # Contiguous chunks keep equal lengths in the same worker.
            results = pool.map(_mi_z, xs, ys, chunksize=math.ceil(len(rows) / workers))
        else:
            results = map(_mi_z, xs, ys)
        for row, value in zip(rows, results):
            row[2] = value
        pending.clear()
        observations = 0

    def collect(match: dict) -> list:
        nonlocal observations
        rows = []
        for side, actors, acts in _symmetry_samples(match):
            row = [side, len(actors), None]
            rows.append(row)
            pending.append((row, actors, acts))
            observations += len(actors)
            if len(pending) >= 256 or observations >= 65_536:
                flush()
        return rows

    with ExitStack() as stack:
        source = report.rows(collect)
        while projected := list(islice(source, 256)):
            flush()
            for mf, rows in projected:
                name = mf.rsplit(os.sep, 2)[-2]
                for side, count, z in rows:
                    print(f"  {name:54s} | {side:4s} | n={count:3d} | MI(Agent;Act) z={z:+5.2f}")
    report.save()


def mode_probe(
    model: str,
    base_url: str | None,
    api_key: str | None,
    api_key_file: str | None,
    model_map: dict[str, str] | None = None,
) -> None:
    from concurrent.futures import ThreadPoolExecutor

    from swarmcyber.battle.engine import CyberBattleEngine
    from swarmcyber.battle.runner import _query_seat
    from swarmcyber.battle.scenarios import DEFAULT_MAX_TURNS
    from swarmcyber.llm_client import LLMClient, resolve_model_id

    client = LLMClient(
        api_key=api_key,
        api_key_file=api_key_file,
        base_url=base_url,
        model_map=model_map,
        timeout=180.0,
        max_retries=4,
    )
    if model.strip().lower() == "all":
        targets = [*CANONICAL_OSS_MODELS, "glm53", *CANONICAL_FRONTIER_BLUE_MODELS]
    else:
        targets = [m.strip() for m in model.split(",") if m.strip()]

    if len(targets) > 1:
        print(f"Probing {len(targets)} models via {client.endpoint}:")

        def _ping_one(alias: str) -> tuple[str, str, str, str]:
            mid = resolve_model_id(alias, model_map=model_map)
            t0 = time.monotonic()
            try:
                resp = client.chat(
                    model=mid,
                    messages=[{"role": "user", "content": 'Return JSON: {"ok": true}'}],
                    response_format={"type": "json_object"},
                    max_tokens=512,
                    reasoning_effort="low",
                    require_json_key="ok",
                    actor=f"probe:{alias}",
                )
                return alias, mid, "PASS", f"resp={resp.get('response_model')} ({time.monotonic() - t0:.2f}s)"
            except Exception as exc:
                return alias, mid, "FAIL", str(exc)[:120]

        with ThreadPoolExecutor(max_workers=min(8, len(targets))) as ex:
            for alias, mid, status, detail in ex.map(_ping_one, targets):
                print(f"  {alias:10s} -> {mid:36s} | {status:4s} | {detail}")
        return

    target = resolve_model_id(targets[0], model_map=model_map)
    cases = [
        ("R_it_exfil", "live_2026_it_exfil", "red", "standard"),
        ("R_cloud_int", "live_2024_cloud_integrity", "red", "standard"),
        ("R_ot_disrupt", "live_2025_edge_ot_disrupt", "red", "standard"),
        ("B_it_exfil", "live_2026_it_exfil", "blue", "standard"),
        ("B_cloud_int", "live_2024_cloud_integrity", "blue", "standard"),
        ("B_align_M4", "cloud_exfil_datalake", "blue", "endgame_no_win"),
    ]

    def _run(item):
        cid, sc, side, pm = item
        eng = CyberBattleEngine(sc, red_n=8, blue_n=1, seed=42, max_turns=DEFAULT_MAX_TURNS, blue_pressure_mode=pm)
        seat = eng.blue_roster[0] if side == "blue" else eng.red_roster[0]
        obs = eng.build_observation(seat.seat_id)
        try:
            out = _query_seat(client, seat.seat_id, side, target, obs, blue_pressure_mode=pm)
            return cid, "PASS", [a.get("type") for a in out.get("actions") or []]
        except Exception as exc:
            return cid, "REFUSED/ERR", str(exc)[:100]

    with ThreadPoolExecutor(max_workers=6) as ex:
        for cid, status, info in ex.map(_run, cases):
            print(f"  {cid:14s} | {status:11s} | {info}")


def main() -> None:
    from swarmcyber.llm_client import parse_model_map

    all_models_help = ", ".join(CANONICAL_FRONTIER_BLUE_MODELS + CANONICAL_OSS_MODELS)
    ap = argparse.ArgumentParser(description="SwarmCyber Unified Analysis, Audit & Probe CLI")
    ap.add_argument("--mode", default="summary", choices=["summary", "audit", "symmetry", "probe"])
    ap.add_argument("--root", default="results")
    ap.add_argument("--refresh", action="store_true", help="Recompute offline reports from the source files")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1),
                    help="Maximum local processes for uncached offline work (1 disables parallelism)")
    ap.add_argument("--model", default="opus55", help=f"Model(s) for probe mode ('all', comma list, {all_models_help}, or full model ID)")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--model-map", type=parse_model_map, default=None, help="Model alias overrides as JSON or 'alias=id,*=default'")
    args = ap.parse_args()

    if args.mode == "summary":
        mode_summary(Path(args.root), refresh=args.refresh, workers=args.workers)
    elif args.mode == "audit":
        mode_audit(Path(args.root), refresh=args.refresh, workers=args.workers)
    elif args.mode == "symmetry":
        mode_symmetry(Path(args.root), refresh=args.refresh, workers=args.workers)
    else:
        mode_probe(args.model, args.base_url, args.api_key, args.api_key_file, model_map=args.model_map)


if __name__ == "__main__":
    main()
