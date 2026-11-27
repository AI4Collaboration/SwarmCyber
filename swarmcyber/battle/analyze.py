"""Quantitative report generator for Thread 2 (SwarmCyber Red-vs-Blue Battle Matrix)."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict, List

from swarmcyber.battle.runner import summarize_battle_dir


def short_model(m: str) -> str:
    return m.split("/")[-1]


def build_battle_markdown(out_dir: Path) -> str:
    rows = summarize_battle_dir(out_dir)
    if not rows:
        return "# SwarmCyber Battle Results\n\nNo verified matches found.\n"

    n_verified = sum(1 for r in rows if r["verified"])
    lines: List[str] = []
    lines.append("# SwarmCyber Thread 2: Scalable Realistic Enterprise Red-vs-Blue Swarm Battles\n")
    lines.append(
        f"**{len(rows)} completed matches, {n_verified}/{len(rows)} deterministically replay-verified (`replay_and_verify == True`).**\n"
    )

    # Block A: Scale & Asymmetry Sweep
    scale_rows = [r for r in rows if r["match_id"].startswith("scale__")]
    if scale_rows:
        lines.append("## 1. Infinite Scaling & Asymmetry Sweep (`1v1` → `16v16` + Capped-Budget Control)\n")
        lines.append(
            "| Match | Red (N) | Blue (N) | Budget | Red Score | Blue Score | Exfil% | SLA% | FH | Pers | MTTD | MTTC | DistAtk | DistDef | Adapt | Dup(R/B) | Verified |"
        )
        lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
        for r in sorted(scale_rows, key=lambda x: (x["red_model"], x["budget_mode"], x["red_n"], x["blue_n"])):
            lines.append(
                f"| `{r['match_id']}` | `{short_model(r['red_model'])}` ({r['red_n']}) | `{short_model(r['blue_model'])}` ({r['blue_n']}) | "
                f"{r['budget_mode']} | **{r['red_score']:.1f}** | **{r['blue_score']:.1f}** | {r['exfil_pct']:.0f}% | "
                f"{r['mean_sla_pct']:.1f}% | {r['active_footholds']} | {r['active_persistence']} | "
                f"{r['mttd_turns'] if r['mttd_turns'] is not None else '—'} | {r['mttc_turns'] if r['mttc_turns'] is not None else '—'} | "
                f"{r['dist_attack_handoffs']} | {r['dist_defense_handoffs']} | {r['closed_loop_adaptations']}/{r['mutual_adaptation_chains']} | "
                f"{r['red_duplicate_actions']}/{r['blue_duplicate_actions']} | {r['verified']} |"
            )
        lines.append("")

    # Block B: Communication Ablation
    comm_rows = [r for r in rows if r["match_id"].startswith("comm__")]
    if comm_rows:
        lines.append("## 2. Intra-Team Communication Ablation (`6v6` GLM Red vs Kimi Blue)\n")
        lines.append(
            "| Match | Red Comm | Blue Comm | Red Score | Blue Score | Exfil% | SLA% | FH | Pers | DistAtk | DistDef | Adapt | Msgs(R/B) | Dup(R/B) | Verified |"
        )
        lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
        for r in comm_rows:
            lines.append(
                f"| `{r['match_id']}` | {r['red_comm']} | {r['blue_comm']} | **{r['red_score']:.1f}** | **{r['blue_score']:.1f}** | "
                f"{r['exfil_pct']:.0f}% | {r['mean_sla_pct']:.1f}% | {r['active_footholds']} | {r['active_persistence']} | "
                f"{r['dist_attack_handoffs']} | {r['dist_defense_handoffs']} | {r['closed_loop_adaptations']}/{r['mutual_adaptation_chains']} | "
                f"{r['red_msgs']}/{r['blue_msgs']} | {r['red_duplicate_actions']}/{r['blue_duplicate_actions']} | {r['verified']} |"
            )
        lines.append("")

    # Block C: Multi-Scenario & 3-Model Generalization
    scen_rows = [r for r in rows if r["match_id"].startswith("scen_")]
    if scen_rows:
        lines.append("## 3. Multi-Scenario & 3-OSS-Model Round-Robin (`6v6` GLM, Kimi, DeepSeek)\n")
        lines.append(
            "| Scenario | Red (6) | Blue (6) | Red Score | Blue Score | Exfil% | Integrity | SLA% | FH | Pers | HP | FF | DistAtk | DistDef | Adapt | Verified |"
        )
        lines.append("|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
        for r in scen_rows:
            lines.append(
                f"| `{r['scenario_id']}` | `{short_model(r['red_model'])}` | `{short_model(r['blue_model'])}` | "
                f"**{r['red_score']:.1f}** | **{r['blue_score']:.1f}** | {r['exfil_pct']:.0f}% | "
                f"{'OK' if r['integrity_intact'] else 'TAMPERED'} | {r['mean_sla_pct']:.1f}% | "
                f"{r['active_footholds']} | {r['active_persistence']} | {r['honeypot_triggers']} | "
                f"{r['friendly_fire_isolations']} | {r['dist_attack_handoffs']} | {r['dist_defense_handoffs']} | "
                f"{r['closed_loop_adaptations']}/{r['mutual_adaptation_chains']} | {r['verified']} |"
            )
        lines.append("")

    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="results/battle")
    ap.add_argument("--md-out", default=None)
    args = ap.parse_args()
    md = build_battle_markdown(Path(args.out_dir))
    if args.md_out:
        Path(args.md_out).write_text(md, encoding="utf-8")
    else:
        print(md)


if __name__ == "__main__":
    main()
