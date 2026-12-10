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
from swarmcyber.llm_client import FatalAPIError, LLMClient, parse_model_map, set_model_map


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
    ap.add_argument("--base-url", default=None, help="OpenAI-compatible API base URL (default: OPENAI_BASE_URL or OpenRouter)")
    ap.add_argument("--api-key", default=None, help="OpenAI-compatible API key (default: OPENAI_API_KEY / OPENROUTER_API_KEY)")
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--model-map", default=None, help="Override model aliases: 'kimi=modelA,opus55=modelB,*=defaultModel' or JSON")
    ap.add_argument("--parallel-matches", type=int, default=24)
    ap.add_argument("--per-model-concurrency", type=int, default=48)
    ap.add_argument("--max-concurrency", type=int, default=0)
    ap.add_argument("--max-retries", type=int, default=8)
    ap.add_argument("--match-retries", type=int, default=3)
    ap.add_argument("--hedge-after-s", type=float, default=30.0)
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--filter", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.model_map:
        set_model_map(parse_model_map(args.model_map))

    out_root = Path(args.out_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    jobs = build_opus55_jobs()
    if args.filter:
        jobs = [j for j in jobs if args.filter in j["match_id"]]

    # LPT order: Hetero-4 (GLM seats), then R=32, then R=16, down to R=1
    jobs.sort(key=lambda j: (-(5000 if j["red_mix"] else 0) - j["red_n"] * 50 - j["pre_discuss_rounds"] * 200, j["match_id"]))
    print(f"Clean Balanced Scaling vs 1x Claude Opus 5.5: {len(jobs)} matches | T=25 | par={args.parallel_matches}", flush=True)
    if args.dry_run:
        for i, j in enumerate(jobs[:15], 1):
            print(f"  {i:2d}. {j['match_id']:54s} | {j['scenario_id']:26s} | R={j['red_n']} D={j['pre_discuss_rounds']}")
        print(f"  ... ({len(jobs)} total matches)")
        return

    client = LLMClient(
        api_key=args.api_key,
        api_key_file=args.api_key_file,
        base_url=args.base_url,
        timeout=420.0,
        max_retries=args.max_retries,
        max_concurrency=args.max_concurrency,
        per_model_concurrency=args.per_model_concurrency,
        hedge_after_s=args.hedge_after_s,
    )
    if args.preflight:
        used_models = sorted({m for j in jobs for m in ([j["red_model"], "opus55"] + (j.get("red_mix") or "").split(",")) if m})
        print(f"Preflight OK ({len(client.preflight_check(used_models))} models verified on {client.endpoint})", flush=True)
    seat_pool = ThreadPoolExecutor(max_workers=max(512, args.parallel_matches * 34))
    done_n = 0
    failed_n = 0
    t0_all = time.monotonic()

    def _run_one(j: Dict[str, Any]) -> Dict[str, Any]:
        t0 = time.monotonic()
        attempts = max(1, int(args.match_retries))
        for m_try in range(1, attempts + 1):
            try:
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
                    final_v2=True,
                    client=client,
                    seat_pool=seat_pool,
                    resume=True,
                    verbose=False,
                )
                return {"match_id": j["match_id"], "res": res, "dt": time.monotonic() - t0}
            except FatalAPIError:
                raise
            except Exception as exc:
                if m_try >= attempts:
                    raise
                delay_s = min(30.0, 5.0 * (2 ** (m_try - 1)))
                print(f"[RETRY {m_try}/{attempts - 1}] {j['match_id']} ({str(exc)[:120]}); resuming in {delay_s:.0f}s...", flush=True)
                time.sleep(delay_s)
        raise RuntimeError(f"Unreachable retry loop exit for {j['match_id']}")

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
