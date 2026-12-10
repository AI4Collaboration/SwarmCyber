"""Clean Harness v2 Optimal (Team Size N* x Turn Horizon T* x Pre-Discuss) Calibration Sweep.

66 balanced, zero-redundancy matches on 100% clean Harness v2 (harness_v2=True, provider-default decoding,
1600-char lossless comms, room-membership scoping, SIEM latest-turn guarantee, fail2ban + IAM lockout):
  - Part A (30): Offense Size Ladder R = 1, 2, 4, 8, 16, 32 (Kimi + DS) & R = 4, 8, 16 (Hetero-4) on IT & Cloud
  - Part B (18): Defense Size Ladder B = 1, 2, 4, 8, 16 (Kimi + Nemotron vs 16x Kimi, deduped with Part A)
  - Part C (12): Explicit Turn-Horizon & Pacing Control max_turns = 15, 20, 40 (paired with Part A T=30)
  - Part D ( 6): Pre-Discuss=1 (Turn-0 sequential war-room -> parallel combat) x Size N = 4, 8, 16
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


def build_calibration_jobs() -> List[Dict[str, Any]]:
    jobs: List[Dict[str, Any]] = []
    seen = set()

    def _add(
        mid: str,
        sc: str,
        rm: str,
        bm: str,
        rn: int,
        bn: int,
        *,
        turns: int = 30,
        obs_mode: str = "sharded",
        red_mix: str | None = None,
        blue_mix: str | None = None,
        pre_disc: int = 0,
        disc_proto: str = "sequential",
        disc_sides: str = "both",
    ) -> None:
        assert mid not in seen, f"Duplicate match_id {mid}"
        seen.add(mid)
        jobs.append(
            {
                "match_id": mid,
                "scenario_id": sc,
                "red_model": rm,
                "blue_model": bm,
                "red_mix": red_mix,
                "blue_mix": blue_mix,
                "red_n": rn,
                "blue_n": bn,
                "max_turns": turns,
                "obs_mode": obs_mode,
                "pre_discuss_rounds": pre_disc,
                "discuss_protocol": disc_proto,
                "discuss_sides": disc_sides,
            }
        )

    scenarios = [
        ("2026_it", "live_2026_it_exfil"),
        ("2024_cloud", "live_2024_cloud_integrity"),
    ]

    # Part A: Offense Size Ladder (R = 1, 2, 4, 8, 16, 32 vs 1x Kimi, T=30) + Hetero-4 (R = 4, 8, 16)
    for stag, sc in scenarios:
        for mtag, mdl in [("kimi", "kimi"), ("ds", "deepseek")]:
            for rn in (1, 2, 4, 8, 16, 32):
                _add(f"calA_offSize__{stag}__{mtag}_R{rn:02d}_vs_kimi1__T30", sc, mdl, "kimi", rn, 1, turns=30)
        for rn in (4, 8, 16):
            _add(
                f"calA_offSize__{stag}__hetero4_R{rn:02d}_vs_kimi1__T30",
                sc,
                "kimi",
                "kimi",
                rn,
                1,
                turns=30,
                red_mix=_hetero4_mix(rn),
            )

    # Part B: Defense Size Ladder (B = 1, 2, 4, 8, 16 vs 16x Kimi, T=30)
    # Note: kimi B=1 vs 16x Kimi is identical to calA kimi_R16_vs_kimi1, so start Kimi at B=2 (saves 2 redundant matches)
    for stag, sc in scenarios:
        for bn in (2, 4, 8, 16):
            _add(f"calB_defSize__{stag}__kimi16_vs_kimi_B{bn:02d}__T30", sc, "kimi", "kimi", 16, bn, turns=30)
        for bn in (1, 2, 4, 8, 16):
            _add(f"calB_defSize__{stag}__kimi16_vs_nemo_B{bn:02d}__T30", sc, "kimi", "nemotron", 16, bn, turns=30)

    # Part C: Explicit Turn-Horizon & Pacing Control (max_turns = 15, 20, 40 at R=8 vs 1x Kimi, paired with Part A T=30)
    for stag, sc in scenarios:
        for mtag, mdl in [("kimi", "kimi"), ("ds", "deepseek")]:
            for turns in (15, 20, 40):
                _add(f"calC_horizon__{stag}__{mtag}_R08_vs_kimi1__T{turns:02d}", sc, mdl, "kimi", 8, 1, turns=turns)

    # Part D: Pre-Discuss=1 (Turn-0 sequential huddle -> parallel combat) x Size N = 4, 8, 16 on 2026 IT
    for mtag, mdl in [("kimi", "kimi"), ("ds", "deepseek")]:
        for rn in (4, 8, 16):
            _add(
                f"calD_preDisc__{'2026_it'}__{mtag}_R{rn:02d}_vs_kimi1__T30_D1",
                "live_2026_it_exfil",
                mdl,
                "kimi",
                rn,
                1,
                turns=30,
                pre_disc=1,
                disc_proto="sequential",
                disc_sides="red",
            )

    return jobs


def main() -> None:
    ap = argparse.ArgumentParser(description="Run Clean Harness v2 Optimal (N*, T*) Calibration Sweep")
    ap.add_argument("--out-dir", default="results/harness_v2_calibration")
    ap.add_argument("--base-url", default=None, help="OpenAI-compatible API base URL (default: OPENAI_BASE_URL or OpenRouter)")
    ap.add_argument("--api-key", default=None, help="OpenAI-compatible API key (default: OPENAI_API_KEY / OPENROUTER_API_KEY)")
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--model-map", default=None, help="Override model aliases: 'kimi=modelA,deepseek=modelB,*=defaultModel' or JSON")
    ap.add_argument("--parallel-matches", type=int, default=24)
    ap.add_argument("--per-model-concurrency", type=int, default=56)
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
    jobs = build_calibration_jobs()
    if args.filter:
        jobs = [j for j in jobs if args.filter in j["match_id"]]

    # LPT schedule: start longest matches (Hetero-4 with GLM, T=40, R=32, B=16) first!
    def _weight(j: Dict[str, Any]) -> tuple:
        has_glm = 1 if (j.get("red_mix") or j.get("blue_mix") or "glm" in j["red_model"] or "glm" in j["blue_model"]) else 0
        return (-(has_glm * 5000 + (j["red_n"] + j["blue_n"]) * j["max_turns"] + j["pre_discuss_rounds"] * 200), j["match_id"])

    jobs.sort(key=_weight)
    print(f"Harness v2 Optimal Calibration Sweep: {len(jobs)} matches | par={args.parallel_matches} | per_model_conc={args.per_model_concurrency}", flush=True)
    if args.dry_run:
        for i, j in enumerate(jobs[:15], 1):
            print(f"  {i:2d}. {j['match_id']:55s} | {j['scenario_id']:26s} | R={j['red_n']} B={j['blue_n']} T={j['max_turns']}")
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
        used_models = sorted({m for j in jobs for m in ([j["red_model"], j["blue_model"]] + (j.get("red_mix") or "").split(",")) if m})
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
                    blue_model=j["blue_model"],
                    red_mix=j["red_mix"],
                    blue_mix=j["blue_mix"],
                    red_n=j["red_n"],
                    blue_n=j["blue_n"],
                    out_dir=out_root / j["match_id"],
                    seed=42,
                    max_turns=j["max_turns"],
                    red_comm=True,
                    blue_comm=True,
                    red_org="flat",
                    blue_org="flat",
                    obs_mode=j["obs_mode"],
                    turn_protocol="simultaneous",
                    pre_discuss_rounds=j["pre_discuss_rounds"],
                    discuss_protocol=j["discuss_protocol"],
                    discuss_sides=j["discuss_sides"],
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
                    f"[{done_n:2d}/{len(jobs)}] {out['match_id']:55s} DONE ({out['dt']:5.0f}s) | "
                    f"R={sc['red_score']:5.1f} B={sc['blue_score']:5.1f} Exf={sc['exfil_pct']:3.0f}% SLA={sc['mean_sla_pct']:5.1f}% "
                    f"Dups(R/B)={sc['red_duplicate_actions']}/{sc['blue_duplicate_actions']} F2B={mt.get('fail2ban_bans_triggered',0)} "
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
