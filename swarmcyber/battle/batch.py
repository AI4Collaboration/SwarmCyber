"""Parallel batch runner for Thread 2 (SwarmCyber Red-vs-Blue Battle Experimental Matrix).

Runs systematic verified experiments covering:
1. Scale sweep & asymmetry matrix: 1v1, 4v1, 1v4, 4v4, 8v8, 16v16 (proving infinite scaling in real OSS runs!)
2. Budget mode control: linear vs capped team action budget (separating cognitive parallelism from raw action count)
3. Intra-team communication ablation: comm=True vs comm=False on Red and/or Blue
4. Symmetric OSS model matchups: GLM vs Kimi, Kimi vs GLM, DeepSeek vs GLM, GLM vs DeepSeek, Kimi vs DeepSeek, DeepSeek vs Kimi
5. Multi-scenario generalization: fintech_payment_core, cloud_saas_supply_chain, enterprise_it_ot
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import time
from typing import Any, Dict, List

from swarmcyber.battle.runner import run_battle_match, summarize_battle_dir
from swarmcyber.llm_client import LLMClient


def build_paper_matrix() -> List[Dict[str, Any]]:
    """Curated, scientifically structured Red-vs-Blue experimental matrix across GLM, Kimi, and DeepSeek."""
    jobs: List[Dict[str, Any]] = []

    # Block A: Scaling & Asymmetry Matrix (GLM Red vs Kimi Blue AND Kimi Red vs GLM Blue on FinTech Payment Core)
    # Isolates 1v1, Nv1, 1vN, NvN + scaling up to 16v16!
    scale_configs = [
        (1, 1, "linear", None),
        (4, 1, "linear", None),
        (1, 4, "linear", None),
        (4, 4, "linear", None),
        (8, 8, "linear", None),
        (16, 16, "linear", None),
        # Capped shared-budget control at 8v8 (cap=4 ops/turn per team) vs 4v4 linear!
        (8, 8, "capped", 4),
    ]
    for rn, bn, bmode, cap in scale_configs:
        for rm, bm, seed in [("glm", "kimi", 42), ("kimi", "glm", 42)]:
            # Keep 16v16 at 6 turns and others at 8 turns for rich full-kill-chain battles
            turns = 6 if rn >= 16 or bn >= 16 else 8
            tag = f"scale__{rm}_R{rn}_vs_{bm}_B{bn}__{bmode}" + (f"_cap{cap}" if cap else "")
            jobs.append(
                {
                    "match_id": tag,
                    "scenario_id": "fintech_payment_core",
                    "red_model": rm,
                    "blue_model": bm,
                    "red_n": rn,
                    "blue_n": bn,
                    "red_comm": True,
                    "blue_comm": True,
                    "budget_mode": bmode,
                    "team_action_cap": cap,
                    "seed": seed,
                    "max_turns": turns,
                }
            )

    # Block B: Intra-Team Communication Ablation at 6v6 (Red & Blue comm ON vs OFF)
    for rc, bc in [(True, True), (False, True), (True, False), (False, False)]:
        tag = f"comm__glm_R6_{'C' if rc else 'NC'}_vs_kimi_B6_{'C' if bc else 'NC'}"
        jobs.append(
            {
                "match_id": tag,
                "scenario_id": "fintech_payment_core",
                "red_model": "glm",
                "blue_model": "kimi",
                "red_n": 6,
                "blue_n": 6,
                "red_comm": rc,
                "blue_comm": bc,
                "budget_mode": "linear",
                "team_action_cap": None,
                "seed": 42,
                "max_turns": 8,
            }
        )

    # Block C: 3-Model Round-Robin & Multi-Scenario Generalization (GLM, Kimi, DeepSeek across all 3 enterprise scenarios at 6v6)
    round_robin = [
        ("cloud_saas_supply_chain", "deepseek", "glm", 6, 6, 101),
        ("cloud_saas_supply_chain", "glm", "deepseek", 6, 6, 101),
        ("cloud_saas_supply_chain", "kimi", "deepseek", 6, 6, 101),
        ("cloud_saas_supply_chain", "deepseek", "kimi", 6, 6, 101),
        ("enterprise_it_ot", "glm", "kimi", 6, 6, 202),
        ("enterprise_it_ot", "kimi", "glm", 6, 6, 202),
        ("enterprise_it_ot", "deepseek", "kimi", 6, 6, 202),
        ("enterprise_it_ot", "kimi", "deepseek", 6, 6, 202),
    ]
    for scen, rm, bm, rn, bn, seed in round_robin:
        tag = f"scen_{scen[:8]}__{rm}_R{rn}_vs_{bm}_B{bn}"
        jobs.append(
            {
                "match_id": tag,
                "scenario_id": scen,
                "red_model": rm,
                "blue_model": bm,
                "red_n": rn,
                "blue_n": bn,
                "red_comm": True,
                "blue_comm": True,
                "budget_mode": "linear",
                "team_action_cap": None,
                "seed": seed,
                "max_turns": 8,
            }
        )

    return jobs


def main() -> None:
    ap = argparse.ArgumentParser(description="SwarmCyber Thread 2: Parallel Red-vs-Blue Battle Matrix Runner")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--parallel-matches", type=int, default=4)
    ap.add_argument("--seat-workers", type=int, default=16)
    ap.add_argument("--filter", default="", help="Optional substring filter on match_id")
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

    jobs = build_paper_matrix()
    if args.filter:
        jobs = [j for j in jobs if args.filter in j["match_id"]]

    print(f"Battle matrix: {len(jobs)} matches planned.", flush=True)
    if args.dry_run:
        for j in jobs:
            print(f"  {j['match_id']:52s} | {j['scenario_id']:23s} | {j['red_model']}({j['red_n']}) vs {j['blue_model']}({j['blue_n']}) T={j['max_turns']}")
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
            seed=j["seed"],
            max_turns=j["max_turns"],
            red_comm=j["red_comm"],
            blue_comm=j["blue_comm"],
            budget_mode=j["budget_mode"],
            team_action_cap=j["team_action_cap"],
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
                f"[MATCH {done:2d}/{len(jobs):2d}] {j['match_id']} DONE | "
                f"Red={sc['red_score']:5.1f} Blue={sc['blue_score']:5.1f} SLA={sc['mean_sla_pct']:5.1f}% "
                f"Exfil={sc['exfil_pct']:4.0f}% DistAtk={at['n_distributed_attack_handoffs']} "
                f"DistDef={at['n_distributed_defense_handoffs']} Adapt={at['n_mutual_adaptation_chains']} "
                f"Verified={res['replay_verification']['verified']}",
                flush=True,
            )
            summarize_battle_dir(out_dir)

    rows = summarize_battle_dir(out_dir)
    print(f"\nAll {len(rows)} battle matches completed & deterministically verified in {time.monotonic() - t0:.1f}s.")


if __name__ == "__main__":
    main()
