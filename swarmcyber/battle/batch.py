"""Parallel batch runner for SwarmCyber Arena v2 Red-vs-Blue Battle Matrices (strictly OSS models: GLM, Kimi, DeepSeek)."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import time
from typing import Any, Dict, List

from swarmcyber.battle.runner import run_battle_match, summarize_battle_dir
from swarmcyber.llm_client import LLMClient


def build_v2_pilot_matrix() -> List[Dict[str, Any]]:
    """14-match Arena v2 calibration pilot testing 3x3 cells, self-organization physics, and 4 asymmetric controls.

    Uses strictly the 3 OSS models: glm (z-ai/glm-5.3-flash), kimi (moonshotai/kimi-k3.1-pro),
    deepseek (deepseek/deepseek-v4.1-flash-1017).
    """
    jobs: List[Dict[str, Any]] = [
        # Block 1: 3x3 Coverage across all 3 Infrastructure Columns x 3 Threat Rows (6v6 self_org, sharded, 12T)
        dict(match_id="grid__it_exfil__glm_R6_vs_kimi_B6", scenario_id="it_exfil_pii", red_model="glm", blue_model="kimi", red_n=6, blue_n=6, max_turns=12, seed=42),
        dict(match_id="grid__it_exfil__kimi_R6_vs_glm_B6", scenario_id="it_exfil_pii", red_model="kimi", blue_model="glm", red_n=6, blue_n=6, max_turns=12, seed=42),
        dict(match_id="grid__cloud_int__deepseek_R6_vs_kimi_B6", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=6, blue_n=6, max_turns=12, seed=101),
        dict(match_id="grid__cloud_int__kimi_R6_vs_deepseek_B6", scenario_id="cloud_integrity_cicd", red_model="kimi", blue_model="deepseek", red_n=6, blue_n=6, max_turns=12, seed=101),
        dict(match_id="grid__ot_disrupt__glm_R6_vs_deepseek_B6", scenario_id="ot_disrupt_scada", red_model="glm", blue_model="deepseek", red_n=6, blue_n=6, max_turns=12, seed=202),
        dict(match_id="grid__ot_disrupt__deepseek_R6_vs_glm_B6", scenario_id="ot_disrupt_scada", red_model="deepseek", blue_model="glm", red_n=6, blue_n=6, max_turns=12, seed=202),
        # Block 2: Asymmetric Strong-Blue vs Many-Weak-Red (Headcount + Effort + Token Cap + Pre-Attack Hardening!)
        dict(match_id="asym__it_exfil__glm_R16_low_vs_kimi_B2_high__prep0", scenario_id="it_exfil_pii", red_model="glm", blue_model="kimi", red_n=16, blue_n=2, red_effort="low", blue_effort="high", blue_prep_turns=0, max_turns=12, seed=42),
        dict(match_id="asym__it_exfil__glm_R16_low_vs_kimi_B2_high__prep3", scenario_id="it_exfil_pii", red_model="glm", blue_model="kimi", red_n=16, blue_n=2, red_effort="low", blue_effort="high", blue_prep_turns=3, max_turns=12, seed=42),
        dict(match_id="asym__it_exfil__glm_R16_tokcap_vs_kimi_B2_high__prep0", scenario_id="it_exfil_pii", red_model="glm", blue_model="kimi", red_n=16, blue_n=2, red_effort="low", blue_effort="high", red_token_budget=180000, blue_prep_turns=0, max_turns=12, seed=42),
        dict(match_id="asym__cloud_int__deepseek_R16_low_vs_kimi_B2_high__prep3", scenario_id="cloud_integrity_cicd", red_model="deepseek", blue_model="kimi", red_n=16, blue_n=2, red_effort="low", blue_effort="high", blue_prep_turns=3, max_turns=12, seed=101),
        # Block 3: Self-Organization, Sharding & Command Topology Ablation (8v4 on it_integrity_ledger, 12T)
        dict(match_id="coord__it_int__glm_R8_selforg_vs_kimi_B4_selforg", scenario_id="it_integrity_ledger", red_model="glm", blue_model="kimi", red_n=8, blue_n=4, red_coord="self_org", blue_coord="self_org", obs_mode="sharded", max_turns=12, seed=77),
        dict(match_id="coord__it_int__glm_R8_selforg_vs_kimi_B4_locked", scenario_id="it_integrity_ledger", red_model="glm", blue_model="kimi", red_n=8, blue_n=4, red_coord="self_org", blue_coord="subteam_locked", obs_mode="sharded", max_turns=12, seed=77),
        dict(match_id="coord__it_int__glm_R8_selforg_vs_kimi_B4_c2", scenario_id="it_integrity_ledger", red_model="glm", blue_model="kimi", red_n=8, blue_n=4, red_coord="self_org", blue_coord="hierarchical_c2", obs_mode="sharded", max_turns=12, seed=77),
        dict(match_id="obs__it_int__glm_R8_shared_vs_kimi_B4_shared", scenario_id="it_integrity_ledger", red_model="glm", blue_model="kimi", red_n=8, blue_n=4, red_coord="self_org", blue_coord="self_org", obs_mode="shared", max_turns=12, seed=77),
    ]
    return jobs


def main() -> None:
    ap = argparse.ArgumentParser(description="SwarmCyber Arena v2 Parallel Battle Matrix Runner")
    ap.add_argument("--suite", default="pilot_v2", choices=["pilot_v2"])
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--parallel-matches", type=int, default=4)
    ap.add_argument("--seat-workers", type=int, default=18)
    ap.add_argument("--filter", default="")
    ap.add_argument("--api-key-file", default=None)
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--summarize-only", action="store_true")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.summarize_only:
        rows = summarize_battle_dir(out_dir)
        print(f"Summarized {len(rows)} verified battle matches into {out_dir}/battle_summary.csv")
        return

    jobs = build_v2_pilot_matrix()
    if args.filter:
        jobs = [j for j in jobs if args.filter in j["match_id"]]

    print(f"Arena v2 matrix ({args.suite}): {len(jobs)} matches planned.", flush=True)
    if args.dry_run:
        for j in jobs:
            print(f"  {j['match_id']:60s} | {j['scenario_id']:22s} | {j['red_model']}({j['red_n']}) vs {j['blue_model']}({j['blue_n']}) prep={j.get('blue_prep_turns',0)}")
        return

    client = LLMClient(api_key_file=args.api_key_file, base_url=args.base_url, timeout=150.0, max_retries=4)
    t0 = time.monotonic()

    def _run(j: Dict[str, Any]):
        return run_battle_match(
            scenario_id=j["scenario_id"],
            red_model=j["red_model"],
            blue_model=j["blue_model"],
            red_n=j["red_n"],
            blue_n=j["blue_n"],
            out_dir=out_dir / j["match_id"],
            seed=j.get("seed", 42),
            max_turns=j.get("max_turns", 12),
            red_coord_mode=j.get("red_coord", "self_org"),
            blue_coord_mode=j.get("blue_coord", "self_org"),
            obs_mode=j.get("obs_mode", "sharded"),
            budget_mode=j.get("budget_mode", "linear"),
            team_action_cap=j.get("team_action_cap"),
            blue_prep_turns=j.get("blue_prep_turns", 0),
            red_reasoning_effort=j.get("red_effort", "low"),
            blue_reasoning_effort=j.get("blue_effort", "low"),
            red_token_budget=j.get("red_token_budget"),
            blue_token_budget=j.get("blue_token_budget"),
            workers=args.seat_workers,
            client=client,
            resume=True,
            verbose=True,
        )

    done = 0
    with ThreadPoolExecutor(max_workers=max(1, args.parallel_matches)) as pool:
        futs = {pool.submit(_run, j): j for j in jobs}
        for fut in as_completed(futs):
            j = futs[fut]
            res = fut.result()
            done += 1
            sc = res["scores"]
            at = res["attribution"]
            print(
                f"[V2 {done:2d}/{len(jobs):2d}] {j['match_id']} DONE | "
                f"R={sc['red_score']:5.1f} B={sc['blue_score']:5.1f} SLA={sc['mean_sla_pct']:5.1f}% "
                f"Exfil={sc['exfil_pct']:4.0f}% Int={'OK' if sc['integrity_intact'] else 'TAMPER'} "
                f"FH={sc['active_footholds']} Pers={sc['active_persistence']} "
                f"DistAtk={at['n_distributed_attack_handoffs']} DistDef={at['n_distributed_defense_handoffs']} "
                f"XLayer={at['n_cross_layer_fusions']} SyncAtk={at['n_synchronized_attack_strikes']} "
                f"Sub(R/B)={at['red_comm_stats']['n_subteam_channels']}/{at['blue_comm_stats']['n_subteam_channels']} "
                f"Ver={res['replay_verification']['verified']}",
                flush=True,
            )
            summarize_battle_dir(out_dir)

    rows = summarize_battle_dir(out_dir)
    print(f"\nAll {len(rows)} Arena v2 matches completed & deterministically verified in {time.monotonic() - t0:.1f}s.")


if __name__ == "__main__":
    main()
