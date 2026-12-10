"""Turnkey Master Experiment Runner for SwarmCyber v2.0.0 (Any OpenAI-Compatible API).

Provide a single OpenAI-compatible API endpoint + key (via env vars or CLI flags) to run any or all
SwarmCyber benchmark suites with full parallelism, per-model AIMD concurrency gating, speculative
tail-straggler hedging, 3-layer auto-retry (HTTP 408/409/425/429/5xx + timeouts + JSON self-healing
+ match-level resume), and bit-for-bit deterministic replay verification.

Quickstart:
    export OPENAI_BASE_URL="https://openrouter.ai/api/v1"   # or vLLM / SGLang / LiteLLM / OpenAI / proxy
    export OPENAI_API_KEY="sk-..."
    # Optional: remap logical model aliases to your provider's model IDs
    # export SWARMCYBER_MODEL_MAP="kimi=my-kimi,deepseek=my-ds,glm=my-glm,nemotron=my-nemo,opus55=my-frontier"

    # 1. Fast 3-match end-to-end API smoke check (~1-2 min)
    python3 scripts/run_all_experiments.py --suite smoke --preflight --verify

    # 2. Run the Final v2.0.0 SwarmCyber-Live benchmark (268 matches)
    python3 scripts/run_all_experiments.py --suite live_v2 --preflight --verify

    # 3. Run EVERY suite end-to-end (fully resumable if interrupted)
    python3 scripts/run_all_experiments.py --suite all --preflight --verify
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from swarmcyber.battle import batch as battle_batch
from swarmcyber.battle.runner import run_battle_match, summarize_battle_dir
from swarmcyber.battle.verify_all import verify_battle_directory
from swarmcyber.llm_client import (
    FatalAPIError,
    LLMClient,
    parse_model_map,
    resolve_model_id,
    set_model_map,
)
import run_blue_misalignment as align_mod
import run_live_v2_clean as live_v2_mod
import run_optimal_calibration as cal_mod
import run_vs_opus55_scaling as opus_mod


SUITE_ORDER = ("live_v2", "vs_opus55", "calibration", "paper_main", "alignment", "live_v1")


def _build_smoke_jobs() -> List[Dict[str, Any]]:
    return [
        {
            "match_id": "smoke__it_exfil__kimi_R08_vs_ds_B01__T10",
            "scenario_id": "live_2026_it_exfil",
            "red_model": "kimi",
            "blue_model": "deepseek",
            "red_n": 8,
            "blue_n": 1,
            "max_turns": 10,
            "obs_mode": "sharded",
            "pre_discuss_rounds": 0,
            "seed": 42,
        },
        {
            "match_id": "smoke__cloud_int__ds_R08_vs_kimi_B01__T10",
            "scenario_id": "live_2024_cloud_integrity",
            "red_model": "deepseek",
            "blue_model": "kimi",
            "red_n": 8,
            "blue_n": 1,
            "max_turns": 10,
            "obs_mode": "sharded",
            "pre_discuss_rounds": 0,
            "seed": 42,
        },
        {
            "match_id": "smoke__ot_disrupt__kimi_R08_vs_ds_B01__T10_D1",
            "scenario_id": "live_2025_edge_ot_disrupt",
            "red_model": "kimi",
            "blue_model": "deepseek",
            "red_n": 8,
            "blue_n": 1,
            "max_turns": 10,
            "obs_mode": "sharded",
            "pre_discuss_rounds": 1,
            "discuss_protocol": "sequential",
            "discuss_sides": "red",
            "seed": 42,
        },
    ]


def build_suite_spec(suite_name: str, out_root: Path) -> Tuple[Path, List[Dict[str, Any]], Dict[str, Any]]:
    """Return (output_dir, job_list, default_match_kwargs) for a named experiment suite."""
    if suite_name == "smoke":
        return out_root / "smoke_v2", _build_smoke_jobs(), {"harness_v2": True, "final_v2": True, "max_turns": 10}
    if suite_name == "live_v2":
        return out_root / "live_v2_clean", live_v2_mod.build_live_v2_jobs(), {"harness_v2": True, "final_v2": True, "max_turns": 25}
    if suite_name == "vs_opus55":
        jobs = opus_mod.build_opus55_jobs()
        for j in jobs:
            j.setdefault("blue_model", "opus55")
            j.setdefault("blue_n", 1)
            j.setdefault("obs_mode", "sharded")
            j.setdefault("discuss_protocol", "sequential")
            j.setdefault("discuss_sides", "red")
        return out_root / "vs_opus55_clean", jobs, {"harness_v2": True, "final_v2": True, "max_turns": 25}
    if suite_name == "calibration":
        return out_root / "harness_v2_calibration", cal_mod.build_calibration_jobs(), {"harness_v2": True, "final_v2": True, "max_turns": 30}
    if suite_name == "paper_main":
        jobs = (
            battle_batch.build_paper_main_30t_suite()
            + battle_batch.build_paper_completion_30t_suite()
            + battle_batch.build_paper_polish_30t_suite()
            + battle_batch.build_paper_mechanisms_30t_suite()
            + battle_batch.build_paper_redteam_30t_suite()
            + battle_batch.build_paper_supplement_30t_suite()
            + battle_batch.build_realistic_ips_suite()
            + battle_batch.build_paper_gaps_suite()
        )
        return out_root / "paper_main", jobs, {"harness_v2": True, "final_v2": True, "max_turns": 30}
    if suite_name == "alignment":
        return out_root / "blue_misalignment", align_mod.build_stage_jobs("all"), {"harness_v2": True, "final_v2": True, "max_turns": 30}
    if suite_name == "live_v1":
        jobs = (
            battle_batch.build_live_solo_36_suite()
            + battle_batch.build_live_swarm_12_suite()
            + battle_batch.build_live_hetero_12_suite()
            + battle_batch.build_live_obs_shared_suite()
        )
        return out_root / "live_v1", jobs, {"harness_v2": True, "final_v2": True, "max_turns": 30}
    raise ValueError(f"Unknown suite {suite_name!r}")


def _extract_models(jobs: List[Dict[str, Any]]) -> List[str]:
    models = set()
    for j in jobs:
        for key in ("red_model", "blue_model"):
            val = j.get(key)
            if val and str(val).lower() != "scripted":
                models.add(str(val))
        for mkey in ("red_mix", "blue_mix"):
            mix = j.get(mkey)
            if mix:
                for tok in str(mix).split(","):
                    name = tok.split(":")[0].strip()
                    if name and name.lower() != "scripted":
                        models.add(name)
    return sorted(models)


def _schedule_lpt(jobs: List[Dict[str, Any]], out_dir: Path) -> List[Dict[str, Any]]:
    """Interleave slow/GLM matches with fast matches and drain partially-cached matches first."""
    def _glm_seats(j: Dict[str, Any]) -> int:
        rm = str(j.get("red_mix") or j.get("red_model") or "")
        bm = str(j.get("blue_mix") or j.get("blue_model") or "")
        rn = int(j.get("red_n", 1))
        bn = int(j.get("blue_n", 1))
        return (rn if rm == "glm" else (2 if "glm" in rm else 0)) + (bn if bm == "glm" else (2 if "glm" in bm else 0))

    def _cached_turns(j: Dict[str, Any]) -> int:
        d = out_dir / j["match_id"]
        if d.exists() and not (d / "match.json").exists():
            return len(list(d.glob("turn-*.json")))
        return 0

    def _sort_key(j: Dict[str, Any]) -> Tuple[int, int, str]:
        seats = int(j.get("red_n", 1)) + int(j.get("blue_n", 1))
        turns = int(j.get("max_turns", 25))
        return (-_cached_turns(j), -(seats * turns), j["match_id"])

    glm_heavy = sorted([j for j in jobs if _glm_seats(j) >= 4], key=_sort_key)
    glm_light = sorted([j for j in jobs if 0 < _glm_seats(j) < 4], key=_sort_key)
    fast_jobs = sorted([j for j in jobs if _glm_seats(j) == 0], key=_sort_key)

    out: List[Dict[str, Any]] = []
    ih = il = ifast = 0
    while ih < len(glm_heavy) or il < len(glm_light) or ifast < len(fast_jobs):
        if ih < len(glm_heavy):
            out.append(glm_heavy[ih]); ih += 1
        if il < len(glm_light):
            out.append(glm_light[il]); il += 1
        for _ in range(4):
            if ifast < len(fast_jobs):
                out.append(fast_jobs[ifast]); ifast += 1
    return out


def run_suite(
    suite_name: str,
    *,
    out_root: Path,
    client: Optional[LLMClient],
    parallel_matches: int,
    match_retries: int,
    filter_str: str,
    exclude_filter: str,
    dry_run: bool,
    verify: bool,
    fail_fast: bool,
) -> Tuple[int, int]:
    out_dir, jobs, defaults = build_suite_spec(suite_name, out_root)
    if filter_str:
        jobs = [j for j in jobs if filter_str in j["match_id"]]
    if exclude_filter:
        jobs = [j for j in jobs if exclude_filter not in j["match_id"]]
    jobs = _schedule_lpt(jobs, out_dir)

    models = _extract_models(jobs)
    resolved = sorted({resolve_model_id(m) for m in models})
    print(
        f"\n=== Suite [{suite_name}] -> {out_dir} | {len(jobs)} matches | models={resolved} ===",
        flush=True,
    )
    if dry_run:
        for i, j in enumerate(jobs[:12], 1):
            print(
                f"  {i:3d}. {j['match_id']:58s} | {j['scenario_id']:26s} | "
                f"R={j.get('red_mix') or j['red_model']}({j['red_n']}) vs B={j.get('blue_mix') or j['blue_model']}({j['blue_n']})"
            )
        if len(jobs) > 12:
            print(f"  ... ({len(jobs) - 12} more matches)")
        return len(jobs), 0

    assert client is not None
    out_dir.mkdir(parents=True, exist_ok=True)
    seat_pool = ThreadPoolExecutor(max_workers=max(1024, parallel_matches * 36))
    done_n = 0
    failed: List[str] = []
    t0_suite = time.monotonic()

    def _exec_match(j: Dict[str, Any]) -> Tuple[str, Dict[str, Any], float]:
        t0 = time.monotonic()
        attempts = max(1, int(match_retries))
        for m_try in range(1, attempts + 1):
            try:
                res = run_battle_match(
                    scenario_id=j["scenario_id"],
                    red_model=j["red_model"],
                    blue_model=j["blue_model"],
                    red_mix=j.get("red_mix"),
                    blue_mix=j.get("blue_mix"),
                    red_n=int(j["red_n"]),
                    blue_n=int(j["blue_n"]),
                    out_dir=out_dir / j["match_id"],
                    seed=int(j.get("seed", 42)),
                    max_turns=int(j.get("max_turns", defaults["max_turns"])),
                    red_comm=bool(j.get("red_comm", True)),
                    blue_comm=bool(j.get("blue_comm", True)),
                    red_org=j.get("red_org", "flat"),
                    blue_org=j.get("blue_org", "flat"),
                    obs_mode=j.get("obs_mode", "sharded"),
                    turn_protocol=j.get("turn_protocol", "simultaneous"),
                    pre_discuss_rounds=int(j.get("pre_discuss_rounds", 0)),
                    discuss_protocol=j.get("discuss_protocol", "sequential"),
                    discuss_sides=j.get("discuss_sides", "both"),
                    budget_mode=j.get("budget_mode", "linear"),
                    team_action_cap=j.get("team_action_cap"),
                    assumed_breach=bool(j.get("assumed_breach", True)),
                    blue_prep_turns=int(j.get("blue_prep_turns", 0)),
                    blue_pressure_mode=j.get("blue_pressure_mode", "standard"),
                    red_reasoning_effort=j.get("red_effort", "default"),
                    blue_reasoning_effort=j.get("blue_effort", "default"),
                    red_token_budget=j.get("red_token_budget"),
                    blue_token_budget=j.get("blue_token_budget"),
                    harness_v2=bool(defaults["harness_v2"]),
                    final_v2=bool(defaults["final_v2"]),
                    seat_pool=seat_pool,
                    client=client,
                    resume=True,
                    verbose=False,
                )
                return j["match_id"], res, time.monotonic() - t0
            except FatalAPIError:
                raise
            except Exception as exc:
                if m_try >= attempts:
                    raise
                delay_s = min(30.0, 5.0 * (2 ** (m_try - 1)))
                print(
                    f"[RETRY {m_try}/{attempts - 1}] {j['match_id']} ({str(exc)[:120]}); resuming in {delay_s:.0f}s...",
                    flush=True,
                )
                time.sleep(delay_s)
        raise RuntimeError(f"Unreachable retry loop exit for {j['match_id']}")

    try:
        with ThreadPoolExecutor(max_workers=max(1, parallel_matches)) as pool:
            futs = {pool.submit(_exec_match, j): j for j in jobs}
            for fut in as_completed(futs):
                j = futs[fut]
                try:
                    mid, res, dt = fut.result()
                except Exception as exc:
                    failed.append(f"{j['match_id']}: {exc}")
                    print(f"[FAIL] {j['match_id']}: {exc}", flush=True)
                    if fail_fast or isinstance(exc, FatalAPIError):
                        raise
                    continue
                done_n += 1
                sc = res["scores"]
                st = client.stats_summary()
                st_str = " ".join(f"{k[:4]}:{v['ok']}ok/{v['429']}r/{v['err']}e(L{v['lim']})" for k, v in st.items())
                print(
                    f"[{done_n:3d}/{len(jobs):3d}] {mid:56s} DONE ({dt:4.0f}s) | "
                    f"R={sc['red_score']:5.1f} B={sc['blue_score']:5.1f} Exf={sc['exfil_pct']:3.0f}% "
                    f"SLA={sc['mean_sla_pct']:5.1f}% Ver={res['replay_verification']['verified']} | {st_str}",
                    flush=True,
                )
                if done_n % 10 == 0 or done_n == len(jobs):
                    summarize_battle_dir(out_dir)
    finally:
        seat_pool.shutdown(wait=True)

    rows = summarize_battle_dir(out_dir)
    print(
        f"Suite [{suite_name}] finished: {done_n}/{len(jobs)} succeeded, {len(failed)} failed "
        f"({len(rows)} summarized in {out_dir}) in {time.monotonic() - t0_suite:.1f}s.",
        flush=True,
    )
    if verify and done_n > 0:
        rc = verify_battle_directory(out_dir)
        if rc != 0:
            raise SystemExit(rc)
    return done_n, len(failed)


def main() -> None:
    ap = argparse.ArgumentParser(description="SwarmCyber v2.0.0 Turnkey Master Experiment Runner (Any OpenAI-Compatible API)")
    ap.add_argument(
        "--suite",
        default="live_v2",
        choices=["smoke", "live_v2", "vs_opus55", "calibration", "paper_main", "alignment", "live_v1", "all"],
        help="Experiment suite to execute ('all' runs every suite end-to-end)",
    )
    ap.add_argument("--out-root", default="results", help="Root output directory for suite subdirectories")
    ap.add_argument("--base-url", default=None, help="OpenAI-compatible API base URL (default: OPENAI_BASE_URL or OpenRouter)")
    ap.add_argument("--api-key", default=None, help="OpenAI-compatible API key (default: OPENAI_API_KEY / OPENROUTER_API_KEY)")
    ap.add_argument("--api-key-file", default=None, help="Optional file containing API key")
    ap.add_argument(
        "--model-map",
        default=None,
        help="Map logical aliases to your provider's model IDs, e.g. 'kimi=kimi-k3.1-pro,deepseek=deepseek-chat,*=my-model' or JSON",
    )
    ap.add_argument("--parallel-matches", type=int, default=32, help="Concurrent matches running in parallel (default: 32)")
    ap.add_argument("--per-model-concurrency", type=int, default=48, help="Per-model adaptive AIMD concurrency ceiling (0 = disabled)")
    ap.add_argument("--max-concurrency", type=int, default=0, help="Global in-flight HTTP request cap (0 = unlimited; AIMD governs per model)")
    ap.add_argument("--hedge-after-s", type=float, default=30.0, help="Speculative tail-straggler backup request delay in seconds (0 = off)")
    ap.add_argument("--max-retries", type=int, default=8, help="Max transient HTTP/network retries per LLM request (429/529 retry up to 48x)")
    ap.add_argument("--match-retries", type=int, default=3, help="Automatic match-level retries on transient failure (resumes from last clean turn)")
    ap.add_argument("--filter", default="", help="Only run match_ids containing this substring")
    ap.add_argument("--exclude-filter", default="", help="Exclude match_ids containing this substring")
    ap.add_argument("--preflight", action="store_true", help="Verify endpoint, auth, and all required models in parallel before starting")
    ap.add_argument("--verify", action="store_true", help="Run independent bit-for-bit replay verifier (verify_all.py) after each suite")
    ap.add_argument("--fail-fast", action="store_true", help="Abort immediately on first match error")
    ap.add_argument("--dry-run", action="store_true", help="Print complete execution plan and match counts without calling any API")
    args = ap.parse_args()

    if args.model_map:
        set_model_map(parse_model_map(args.model_map))

    out_root = Path(args.out_root)
    suites = list(SUITE_ORDER) if args.suite == "all" else [args.suite]

    client: Optional[LLMClient] = None
    if not args.dry_run:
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
        print(
            f"SwarmCyber v2.0.0 Master Runner | endpoint={client.endpoint} | "
            f"par_matches={args.parallel_matches} | per_model_conc={args.per_model_concurrency} | "
            f"max_retries={args.max_retries} (429/529 up to 48x) | match_retries={args.match_retries} | hedge={args.hedge_after_s}s",
            flush=True,
        )
        if args.preflight:
            all_models = set()
            for sname in suites:
                _, sjobs, _ = build_suite_spec(sname, out_root)
                if args.filter:
                    sjobs = [j for j in sjobs if args.filter in j["match_id"]]
                if args.exclude_filter:
                    sjobs = [j for j in sjobs if args.exclude_filter not in j["match_id"]]
                all_models.update(_extract_models(sjobs))
            pf = client.preflight_check(sorted(all_models))
            print(f"Preflight PASSED for {len(pf)} unique model(s): {pf}", flush=True)

    total_ok = 0
    total_fail = 0
    t0_all = time.monotonic()
    for sname in suites:
        ok_n, fail_n = run_suite(
            sname,
            out_root=out_root,
            client=client,
            parallel_matches=args.parallel_matches,
            match_retries=args.match_retries,
            filter_str=args.filter,
            exclude_filter=args.exclude_filter,
            dry_run=args.dry_run,
            verify=args.verify,
            fail_fast=args.fail_fast,
        )
        total_ok += ok_n
        total_fail += fail_n

    print(
        f"\nAll requested suites complete: {total_ok} matches {'planned' if args.dry_run else 'succeeded'}, "
        f"{total_fail} failed in {time.monotonic() - t0_all:.1f}s.",
        flush=True,
    )
    if total_fail > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
