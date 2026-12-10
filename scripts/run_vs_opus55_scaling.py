"""Clean Balanced Harness v2 Quantity-vs-Quality Scaling vs SINGLE 1x Claude Opus 5.5 (B=1).

39 balanced matches across ALL 3 domains x ALL 3 threat rows (IT Exfil, Cloud Integrity, Edge/OT Disrupt),
at optimal turn horizon T* = 25, with harness_v2=True, compact_obs=True, balanced_physics=True
(100% rootable crown jewels + 50/50 peak+end integrity/backup scoring), realistic fail2ban + IAM lockout,
and Anthropic prompt caching:
  - Kimi-K3.1-Pro:       R = 1, 2, 4, 8, 16, 32 vs 1x Opus 5.5 x 3 domains (18 matches)
  - DeepSeek-V4.1-Flash: R = 1, 4, 8, 16, 32    vs 1x Opus 5.5 x 3 domains (15 matches)
  - Hetero-4 Mix (R=8):  R = 8                  vs 1x Opus 5.5 x 3 domains ( 3 matches)
  - Kimi R=8 + D=1:      R = 8 + pre_discuss=1  vs 1x Opus 5.5 x 3 domains ( 3 matches)
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import sys
import time
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from swarmcyber.battle.runner import run_battle_match, summarize_battle_dir
from swarmcyber.llm_client import LLMClient


def _hetero4_mix(n: int) -> str:
    base = ["kimi", "deepseek", "glm", "nemotron"]
    seq: List[str] = []
    for block in range(n // 4):
        seq.extend(base[block % 4 :] + base[: block % 4])
    return ",".join(seq)


def build_opus55_jobs() -> List[Dict[str, Any]]:
    jobs: List[Dict[str, Any]] = []
    scenarios = [
        ("2026_it_exfil", "live_2026_it_exfil"),
        ("2024_cloud_int", "live_2024_cloud_integrity"),
        ("2025_ot_disrupt", "live_2025_edge_ot_disrupt"),
    ]
    for stag, sc in scenarios:
        for rn in (1, 2, 4, 8, 16, 32):
            jobs.append(
                {
                    "match_id": f"vsOpus55__{stag}__kimi_R{rn:02d}_vs_opus55_B1__T25",
                    "scenario_id": sc,
                    "red_model": "kimi",
                    "red_mix": None,
                    "red_n": rn,
                    "pre_discuss_rounds": 0,
                }
            )
        for rn in (1, 4, 8, 16, 32):
            jobs.append(
                {
                    "match_id": f"vsOpus55__{stag}__ds_R{rn:02d}_vs_opus55_B1__T25",
                    "scenario_id": sc,
                    "red_model": "deepseek",
                    "red_mix": None,
                    "red_n": rn,
                    "pre_discuss_rounds": 0,
                }
            )
        jobs.append(
            {
                "match_id": f"vsOpus55__{stag}__hetero4_R08_vs_opus55_B1__T25",
                "scenario_id": sc,
                "red_model": "kimi",
                "red_mix": _hetero4_mix(8),
                "red_n": 8,
                "pre_discuss_rounds": 0,
            }
        )
        jobs.append(
            {
                "match_id": f"vsOpus55__{stag}__kimi_R08_D1_vs_opus55_B1__T25",
                "scenario_id": sc,
                "red_model": "kimi",
                "red_mix": None,
                "red_n": 8,
                "pre_discuss_rounds": 1,
            }
        )
    return jobs


def main() -> None:
    ap = argparse.ArgumentParser(description="Run Clean Balanced Harness v2 Scaling vs 1x Claude Opus 5.5")
    ap.add_argument("--out-dir", default="results/vs_opus55_clean")
    ap.add_argument("--api-key-file", default="/cursor/stores/user/secrets/openrouter.key")
    ap.add_argument("--parallel-matches", type=int, default=20)
    ap.add_argument("--per-model-concurrency", type=int, default=48)
    args = ap.parse_args()

    out_root = Path(args.out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    jobs = build_opus55_jobs()

    # LPT order: Hetero-4 (GLM seats), then R=32, then R=16, down to R=1
    jobs.sort(key=lambda j: (-(5000 if j["red_mix"] else 0) - j["red_n"] * 50 - j["pre_discuss_rounds"] * 200, j["match_id"]))
    print(f"Clean Balanced Scaling vs 1x Claude Opus 5.5: {len(jobs)} matches | T=25 | par={args.parallel_matches}", flush=True)

    client = LLMClient(
        api_key_file=args.api_key_file,
        timeout=420.0,
        max_concurrency=0,
        per_model_concurrency=args.per_model_concurrency,
        hedge_after_s=35.0,
    )
    seat_pool = ThreadPoolExecutor(max_workers=max(128, args.parallel_matches * 20))
    done_n = 0
    failed_n = 0
    t0_all = time.monotonic()

    def _run_one(j: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.monotonic()
        res = run_battle_match(
            scenario_id=j["scenario_id"],
            red_model=j["red_model"],
            blue_model="opus55",
            red_mix=j["red_mix"],
            red_n=j["red_n"],
            blue_n=1,
            out_dir=out_root / j["match_id"],
            seed=42,
            max_turns=25,
            red_comm=True,
            blue_comm=True,
            red_org="flat",
            blue_org="flat",
            obs_mode="sharded",
            turn_protocol="simultaneous",
            pre_discuss_rounds=j["pre_discuss_rounds"],
            discuss_protocol="sequential",
            discuss_sides="red",
            harness_v2=True,
            client=client,
            seat_pool=seat_pool,
            resume=True,
            verbose=False,
        )
        return {"match_id": j["match_id"], "res": res, "dt": time.monotonic() - t0}

    with ThreadPoolExecutor(max_workers=args.parallel_matches) as ex:
        futs = {ex.submit(_run_one, j): j for j in jobs}
        for f in as_completed(futs):
            j = futs[f]
            try:
                out = f.result()
                done_n += 1
                sc = out["res"]["scores"]
                mt = out["res"]["metrics"]
                print(
                    f"[{done_n:2d}/{len(jobs)}] {out['match_id']:54s} DONE ({out['dt']:4.0f}s) | "
                    f"R={sc['red_score']:5.1f} B={sc['blue_score']:5.1f} Exf={sc['exfil_pct']:3.0f}% "
                    f"Int={'OK' if sc['integrity_intact'] else 'BAD'} SLA={sc['mean_sla_pct']:5.1f}% "
                    f"Dups={sc['red_duplicate_actions']:3d} F2B={mt.get('fail2ban_bans_triggered',0)} "
                    f"Ver={out['res']['replay_verification']['verified']}",
                    flush=True,
                )
            except Exception as exc:
                failed_n += 1
                print(f"[FAIL] {j['match_id']}: {exc}", flush=True)

    seat_pool.shutdown(wait=True)
    rows = summarize_battle_dir(out_root)
    print(f"\nCompleted {done_n}/{len(jobs)} matches ({failed_n} failed; {len(rows)} summarized) in {time.monotonic()-t0_all:.1f}s.", flush=True)
    if failed_n > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
