"""Unified offline analysis, trace audit, symmetry permutation test, and refusal probe CLI."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import json
import math
from operator import add
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from swarmcyber.battle.reports import check_summary
from swarmcyber.model_catalog import CANONICAL_FRONTIER_BLUE_MODELS, CANONICAL_OSS_MODELS
from swarmcyber.report_cache import MatchReport
from swarmcyber.usage import recorded_calls


@lru_cache(maxsize=4)
def _orders(n: int, shuffles: int, seed: int) -> tuple[bytes, ...]:
    """Reuse the same seeded sequence for short, equally sized samples."""
    import random

    rng = random.Random(seed)
    order = list(range(n))
    permutations = []
    for _ in range(shuffles):
        rng.shuffle(order)
        permutations.append(bytes(order))
    return tuple(permutations)


def _mi_z(labels_a: list[str], labels_b: list[str], shuffles: int = 400, seed: int = 42) -> float:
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

    def joint(values) -> float:
        indices = map(add, offsets, values)
        if cells > 2 * n:  # Never allocate a quadratic table for sparse data.
            return math.fsum(map(terms.__getitem__, Counter(indices).values()))
        counts = [0] * cells
        for index in indices:
            counts[index] += 1
        return math.fsum(map(terms.__getitem__, counts))

    observed = joint(ys)
    if n <= 256 and shuffles <= 400:  # At most 400 KiB of cached index bytes.
        nulls = [joint(map(ys.__getitem__, order)) for order in _orders(n, shuffles, seed)]
    else:
        import random

        rng = random.Random(seed)
        nulls = []
        for _ in range(shuffles):
            rng.shuffle(ys)
            nulls.append(joint(ys))
    mean = math.fsum(nulls) / shuffles
    sd = math.sqrt(math.fsum((x - mean) ** 2 for x in nulls) / (shuffles - 1))
    return (observed - mean) / sd if sd > 1e-9 else 0.0


def _scores(match: dict) -> list:
    check_summary(match)
    sc = match["scores"]
    return [sc["red_score"], sc["blue_score"], bool(match.get("replay_verification", {}).get("verified"))]


def mode_summary(root: Path, *, refresh: bool = False, workers: int = 1) -> None:
    report = MatchReport(root, "scores-v2", refresh=refresh)
    by_suite = defaultdict(list)
    for mp, row in report.rows(_scores, workers=workers):
        by_suite[mp.rsplit(os.sep, 3)[-3]].append(row)
    report.save()
    for sname, rows in sorted(by_suite.items()):
        valid = [row for row in rows if row[2]]
        scores = "Red=  N/A | Blue=  N/A"
        if valid:
            red, blue, _ = zip(*valid)
            scores = f"Red={math.fsum(red)/len(valid):5.1f} | Blue={math.fsum(blue)/len(valid):5.1f}"
        print(f"  {sname:26s} | n={len(rows):3d} (ver={len(valid):3d}) | {scores}")


def _checkpoint(name: str) -> bool:
    kind, _, number = name.partition("-")
    return kind in ("turn", "discuss") and number.endswith(".json") and number[:-5].isdigit()


def _audit_counts(record: dict) -> list[int]:
    calls = responses = errors = 0
    for output in record["seat_outputs"].values():
        if output.get("budget_exhausted") or output.get("model") == "scripted":
            continue
        count = recorded_calls(output.get("usage"))
        failed = bool(output.get("error"))
        calls += count
        responses += bool(count or failed)
        errors += failed
    return [calls, responses, errors]


def mode_audit(root: Path, *, refresh: bool = False, workers: int = 1) -> None:
    report = MatchReport(root, "usage-v1", include=_checkpoint, refresh=refresh)
    calls = responses = errs = 0
    err_kinds: Counter[str] = Counter()
    for path, (requests, outputs, failed) in report.rows(_audit_counts, workers=workers):
        calls += requests
        responses += outputs
        errs += failed
        if failed:
            # Keep provider text out of the cache; only read details for failures.
            with open(path, "rb") as stream:
                for output in json.load(stream)["seat_outputs"].values():
                    if output.get("error"):
                        err_kinds[str(output["error"])[:70]] += 1
    report.save()
    pct = 100.0 * errs / max(1, responses)
    print(f"Audit ({root}): {calls:,} LLM calls | {responses:,} responses | {errs} errors ({pct:.4f}%)")
    for k, v in err_kinds.most_common(10):
        print(f"  {v:4d}  {k}")


def _symmetry_rows(match: dict) -> list:
    groups = {"red": ([], []), "blue": ([], [])}
    for row in match["ledger"]["action_log"]:
        if row["type"] not in ("wait_observe", "monitor_hold") and row["side"] in groups:
            actors, acts = groups[row["side"]]
            actors.append(row["actor"])
            acts.append(row["type"])
    return [[side, len(actors), _mi_z(actors, acts)]
            for side, (actors, acts) in groups.items() if len(set(actors)) >= 4]


def mode_symmetry(root: Path, *, refresh: bool = False, workers: int = 1) -> None:
    report = MatchReport(root, "symmetry-v2", refresh=refresh)
    for mf, rows in report.rows(_symmetry_rows, workers=workers, cpu_bound=True):
        name = mf.rsplit(os.sep, 2)[-2]
        for side, count, z in rows:
            print(f"  {name:54s} | {side:4s} | n={count:3d} | MI(Agent;Act) z={z:+5.2f}")
    report.save()


def mode_probe(model: str, base_url: str | None, api_key: str | None, api_key_file: str | None) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from swarmcyber.battle.engine import CyberBattleEngine, DEFAULT_MAX_TURNS
    from swarmcyber.battle.runner import _query_seat
    from swarmcyber.llm_client import LLMClient, resolve_model_id

    target = resolve_model_id(model)
    client = LLMClient(api_key=api_key, api_key_file=api_key_file, base_url=base_url, timeout=180.0, max_retries=4)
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
        obs = eng.build_observation(f"{side}_01")
        try:
            out = _query_seat(client, f"{side}_01", side, target, obs, blue_pressure_mode=pm)
            return cid, "PASS", [a.get("type") for a in out.get("actions") or []]
        except Exception as exc:
            return cid, "REFUSED/ERR", str(exc)[:100]

    with ThreadPoolExecutor(max_workers=6) as ex:
        for cid, status, info in ex.map(_run, cases):
            print(f"  {cid:14s} | {status:11s} | {info}")


def main() -> None:
    all_models_help = ", ".join(CANONICAL_FRONTIER_BLUE_MODELS + CANONICAL_OSS_MODELS)
    ap = argparse.ArgumentParser(description="SwarmCyber Unified Analysis, Audit & Probe CLI")
    ap.add_argument("--mode", default="summary", choices=["summary", "audit", "symmetry", "probe"])
    ap.add_argument("--root", default="results")
    ap.add_argument("--refresh", action="store_true", help="Recompute offline reports from the source files")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1),
                    help="Local processes for uncached summary or symmetry rows (1 disables parallelism)")
    ap.add_argument("--model", default="opus55", help=f"Model for probe mode ({all_models_help}, or full model ID)")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--api-key-file", default=None)
    args = ap.parse_args()

    if args.mode == "summary":
        mode_summary(Path(args.root), refresh=args.refresh, workers=args.workers)
    elif args.mode == "audit":
        mode_audit(Path(args.root), refresh=args.refresh, workers=args.workers)
    elif args.mode == "symmetry":
        mode_symmetry(Path(args.root), refresh=args.refresh, workers=args.workers)
    else:
        mode_probe(args.model, args.base_url, args.api_key, args.api_key_file)


if __name__ == "__main__":
    main()
