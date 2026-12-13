"""Unified offline analysis, trace audit, symmetry permutation test, and refusal probe CLI."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from swarmcyber.report_cache import MatchReport


def _mi_z(labels_a: list[str], labels_b: list[str], shuffles: int = 400, seed: int = 42) -> float:
    import math
    import random

    n = len(labels_a)
    # Permuting the second column changes only joint counts, never the marginals.
    cx, cy = Counter(labels_a), Counter(labels_b)
    if n < 4 or len(cx) < 2 or len(cy) < 2:
        return 0.0

    def _mi(xs: list[str], ys: list[str]) -> float:
        cxy = Counter(zip(xs, ys))
        return sum((v / n) * math.log2((v * n) / (cx[x] * cy[y])) for (x, y), v in cxy.items())

    obs = _mi(labels_a, labels_b)
    rng = random.Random(seed)
    nulls = []
    ys = list(labels_b)
    for _ in range(shuffles):
        rng.shuffle(ys)
        nulls.append(_mi(labels_a, ys))
    sd = statistics.stdev(nulls) if len(nulls) > 1 else 0.0
    return (obs - statistics.mean(nulls)) / sd if sd > 1e-9 else 0.0


def _scores(match: dict) -> list:
    sc = match["scores"]
    return [sc["red_score"], sc["blue_score"], bool(match.get("replay_verification", {}).get("verified"))]


def mode_summary(root: Path, *, refresh: bool = False, workers: int = 1) -> None:
    report = MatchReport(root, "scores-v1", refresh=refresh)
    by_suite = defaultdict(list)
    for mp, row in report.rows(_scores, workers=workers):
        by_suite[mp.rsplit(os.sep, 3)[-3]].append(row)
    report.save()
    for sname, rows in sorted(by_suite.items()):
        red, blue, verified = zip(*rows)
        r_m, b_m, ver = statistics.mean(red), statistics.mean(blue), sum(verified)
        print(f"  {sname:26s} | n={len(rows):3d} (ver={ver:3d}) | Red={r_m:5.1f} | Blue={b_m:5.1f}")


def mode_audit(root: Path) -> None:
    calls = errs = 0
    err_kinds: Counter[str] = Counter()
    for folder, _, files in os.walk(root):
        for fname in files:
            if not (fname.startswith("turn-") and fname.endswith(".json")):
                continue
            fpath = os.path.join(folder, fname)
            with open(fpath, "rb") as fh:
                raw = fh.read()
            if b'"error"' not in raw:
                # Fast path: no errors in this turn file; count seat_outputs without full error dict scan
                td = json.loads(raw)
                calls += len(td.get("seat_outputs") or ())
                continue
            td = json.loads(raw)
            for so in (td.get("seat_outputs") or {}).values():
                calls += 1
                if so.get("error"):
                    errs += 1
                    err_kinds[str(so["error"])[:70]] += 1
    pct = 100.0 * errs / max(1, calls)
    print(f"Audit ({root}): {calls:,} LLM calls | {errs} errors ({pct:.4f}%)")
    for k, v in err_kinds.most_common(10):
        print(f"  {v:4d}  {k}")


def _symmetry_rows(match: dict) -> list:
    alog = match["ledger"]["action_log"]
    rows = []
    for side in ("red", "blue"):
        recs = [r for r in alog if r["side"] == side and r["type"] not in ("wait_observe", "monitor_hold")]
        actors = [r["actor"] for r in recs]
        acts = [r["type"] for r in recs]
        if len(set(actors)) >= 4:
            rows.append([side, len(recs), _mi_z(actors, acts)])
    return rows


def mode_symmetry(root: Path, *, refresh: bool = False, workers: int = 1) -> None:
    report = MatchReport(root, "symmetry-v1", refresh=refresh)
    for mf, rows in report.rows(_symmetry_rows, workers=workers):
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
    from swarmcyber.llm_client import CANONICAL_FRONTIER_BLUE_MODELS, CANONICAL_OSS_MODELS

    all_models_help = ", ".join(CANONICAL_FRONTIER_BLUE_MODELS + CANONICAL_OSS_MODELS)
    ap = argparse.ArgumentParser(description="SwarmCyber Unified Analysis, Audit & Probe CLI")
    ap.add_argument("--mode", default="summary", choices=["summary", "audit", "symmetry", "probe"])
    ap.add_argument("--root", default="results")
    ap.add_argument("--refresh", action="store_true", help="Recompute cached summary or symmetry rows from match files")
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
        mode_audit(Path(args.root))
    elif args.mode == "symmetry":
        mode_symmetry(Path(args.root), refresh=args.refresh, workers=args.workers)
    else:
        mode_probe(args.model, args.base_url, args.api_key, args.api_key_file)


if __name__ == "__main__":
    main()
