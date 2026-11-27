"""Quantitative report generator for Thread 1 (Swarm Uplift across GLM, Kimi, DeepSeek)."""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from typing import Any, Dict, List

from swarmcyber.uplift.harness import paired_bootstrap_ci
from swarmcyber.uplift.run_uplift import summarize_uplift_results


def short_model(m: str) -> str:
    return m.split("/")[-1]


def build_uplift_markdown(out_dir: Path) -> str:
    summary = summarize_uplift_results(out_dir)
    if not summary:
        return "# Swarm Uplift Results\n\nNo results found.\n"

    lines: List[str] = []
    lines.append("# SwarmCyber Thread 1: Controlled Swarm Uplift Across OSS Models\n")
    lines.append(
        "Evaluated across **3 OSS model families** (`z-ai/glm-5.3-flash`, `moonshotai/kimi-k3.1-pro`, "
        "`deepseek/deepseek-v4.1-flash-1017`) and **5 real, open-source, programmatically verified cybersecurity domains** "
        "(Detection Engineering / Sigma-LLM-Bench, Repository-Scale CVE Localization / Cisco VLB Phase A & B, "
        "SOC NetFlow Detection / DeepTempo SOCBench, Multi-Chain Enterprise SIEM Hunting / Simbian Seed 176, "
        "and Offensive/Analytical CSAW CTF / NYU CTFTiny).\n"
    )

    lines.append("## 1. Overall Performance by Model and Condition\n")
    lines.append("| Model | Condition | N | Tasks | Mean Score | Pass Rate | Mean Tokens | Mean Tool Calls |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for row in summary["overall"]:
        lines.append(
            f"| `{short_model(row['model'])}` | `{row['condition']}` | {row['n_agents']} | {row['n_tasks']} | "
            f"**{row['mean_score']:.4f}** | {row['pass_rate']*100:.1f}% | {int(row['mean_tokens']):,} | {row['mean_tool_calls']:.1f} |"
        )
    lines.append("")

    lines.append("## 2. Paired Causal Uplift Contrasts (All Domains Combined, 95% Paired Bootstrap CI)\n")
    lines.append("| Model | N | Contrast | Paired Tasks | Mean Δ | 95% CI | Wins / Losses / Ties |")
    lines.append("|---|---:|---|---:|---:|---:|---:|")
    for c in summary["paired_contrasts"]:
        if c["domain"] != "ALL":
            continue
        lines.append(
            f"| `{short_model(c['model'])}` | {c['n_agents']} | `{c['contrast']}` | {c['n']} | "
            f"**{c['mean_diff']:+.4f}** | [{c['ci_low']:+.4f}, {c['ci_high']:+.4f}] | "
            f"{c['wins']}W / {c['losses']}L / {c['ties']}T |"
        )
    lines.append("")

    lines.append("## 3. Domain-by-Domain Breakdown (Mean Score)\n")
    # Pivot domain x model -> conditions
    piv: Dict[tuple, Dict[str, float]] = defaultdict(dict)
    counts: Dict[tuple, int] = {}
    for row in summary["by_domain"]:
        key = (row["domain"], row["model"])
        tag = f"{row['condition']}_N{row['n_agents']}"
        piv[key][tag] = row["mean_score"]
        counts[key] = max(counts.get(key, 0), row["n_tasks"])

    lines.append("| Domain | Model | Tasks | `single` | `single_budget` | `swarm_nocomm` (N=4) | `swarm_comm` (N=4) | Δ Total (Comm−Single) | Δ Comm (Comm−NoComm) |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for (dom, m) in sorted(piv.keys()):
        d = piv[(dom, m)]
        s1 = d.get("single_N1")
        sb = d.get("single_budget_N1")
        snc = d.get("swarm_nocomm_N4")
        sc = d.get("swarm_comm_N4")
        fmt = lambda v: f"{v:.3f}" if v is not None else "—"
        dtot = f"{sc - s1:+.3f}" if (sc is not None and s1 is not None) else "—"
        dcomm = f"{sc - snc:+.3f}" if (sc is not None and snc is not None) else "—"
        lines.append(
            f"| `{dom}` | `{short_model(m)}` | {counts[(dom, m)]} | {fmt(s1)} | {fmt(sb)} | {fmt(snc)} | {fmt(sc)} | **{dtot}** | **{dcomm}** |"
        )
    lines.append("")

    # Per-domain paired contrasts for comm_vs_single and comm_vs_nocomm
    lines.append("## 4. Per-Domain Paired Contrasts (`swarm_comm` vs `single` & `swarm_nocomm`)\n")
    lines.append("| Domain | Model | Contrast | n | Mean Δ | 95% CI | W / L / T |")
    lines.append("|---|---|---|---:|---:|---:|---:|")
    for c in sorted(summary["paired_contrasts"], key=lambda x: (x["domain"], x["model"], x["contrast"])):
        if c["domain"] == "ALL":
            continue
        if c["contrast"] not in ("total_uplift_comm_vs_single", "comm_uplift_comm_vs_nocomm", "budget_controlled_comm_vs_single_budget"):
            continue
        lines.append(
            f"| `{c['domain']}` | `{short_model(c['model'])}` | `{c['contrast']}` | {c['n']} | "
            f"{c['mean_diff']:+.4f} | [{c['ci_low']:+.4f}, {c['ci_high']:+.4f}] | "
            f"{c['wins']}W / {c['losses']}L / {c['ties']}T |"
        )
    lines.append("")

    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="results/uplift")
    ap.add_argument("--md-out", default=None)
    args = ap.parse_args()
    md = build_uplift_markdown(Path(args.out_dir))
    if args.md_out:
        Path(args.md_out).write_text(md, encoding="utf-8")
    else:
        print(md)


if __name__ == "__main__":
    main()
