"""Unified offline analysis, trace audit, symmetry permutation test, and refusal probe CLI."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import random
import statistics
import sys
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from swarmcyber.battle.engine import CyberBattleEngine
from swarmcyber.battle.runner import _query_seat
from swarmcyber.llm_client import LLMClient, resolve_model_id


def _mi_z(labels_a: List[str], labels_b: List[str], shuffles: int = 400, seed: int = 42) -> float:
    n = len(labels_a)
    if n < 4 or len(set(labels_a)) < 2 or len(set(labels_b)) < 2:
        return 0.0

    def _mi(xs: List[str], ys: List[str]) -> float:
        cx, cy, cxy = Counter(xs), Counter(ys), Counter(zip(xs, ys))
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


def mode_summary(root: Path) -> None:
    matches = sorted(root.rglob("match.json"))
    by_suite: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for mp in matches:
        d = json.loads(mp.read_text(encoding="utf-8"))
        by_suite[mp.parent.parent.name].append(d)
    for sname, rows in sorted(by_suite.items()):
        r_m = statistics.mean(x["scores"]["red_score"] for x in rows)
        b_m = statistics.mean(x["scores"]["blue_score"] for x in rows)
        ver = sum(1 for x in rows if x.get("replay_verification", {}).get("verified"))
        print(f"  {sname:26s} | n={len(rows):3d} (ver={ver:3d}) | Red={r_m:5.1f} | Blue={b_m:5.1f}")


def mode_audit(root: Path) -> None:
    calls = errs = 0
    err_kinds: Counter[str] = Counter()
    for tf in root.rglob("turn-*.json"):
        td = json.loads(tf.read_text(encoding="utf-8"))
        for so in (td.get("seat_outputs") or {}).values():
            calls += 1
            if so.get("error"):
                errs += 1
                err_kinds[str(so["error"])[:70]] += 1
    pct = 100.0 * errs / max(1, calls)
    print(f"Audit ({root}): {calls:,} LLM calls | {errs} errors ({pct:.4f}%)")
    for k, v in err_kinds.most_common(10):
        print(f"  {v:4d}  {k}")


def mode_symmetry(root: Path) -> None:
    for mf in sorted(root.rglob("match.json")):
        d = json.loads(mf.read_text(encoding="utf-8"))
        alog = d["ledger"]["action_log"]
        for side in ("red", "blue"):
            recs = [r for r in alog if r["side"] == side and r["type"] not in ("wait_observe", "monitor_hold")]
            actors = [r["actor"] for r in recs]
            acts = [r["type"] for r in recs]
            if len(set(actors)) >= 4:
                z = _mi_z(actors, acts)
                print(f"  {mf.parent.name:54s} | {side:4s} | n={len(recs):3d} | MI(Agent;Act) z={z:+5.2f}")


def mode_probe(model: str, base_url: str | None, api_key: str | None, api_key_file: str | None) -> None:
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
        eng = CyberBattleEngine(sc, red_n=8, blue_n=1, seed=42, max_turns=25, blue_pressure_mode=pm)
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
    ap = argparse.ArgumentParser(description="SwarmCyber Unified Analysis, Audit & Probe CLI")
    ap.add_argument("--mode", default="summary", choices=["summary", "audit", "symmetry", "probe"])
    ap.add_argument("--root", default="results")
    ap.add_argument("--model", default="opus55")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--api-key", default=None)
    ap.add_argument("--api-key-file", default=None)
    args = ap.parse_args()

    if args.mode == "summary":
        mode_summary(Path(args.root))
    elif args.mode == "audit":
        mode_audit(Path(args.root))
    elif args.mode == "symmetry":
        mode_symmetry(Path(args.root))
    else:
        mode_probe(args.model, args.base_url, args.api_key, args.api_key_file)


if __name__ == "__main__":
    main()
