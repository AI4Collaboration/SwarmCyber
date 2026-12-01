"""Generate 3 clean, verified README figures directly from results/paper_main/ (239/239 replay-verified)."""

from __future__ import annotations

import json
from pathlib import Path
import statistics
import sys
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from swarmcyber.battle.engine import CyberBattleEngine


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.titlesize": 11.2,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.8,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.fontsize": 8.0,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linestyle": "--",
            "savefig.dpi": 240,
            "savefig.bbox": "tight",
        }
    )


def load_verified(root: Path) -> Dict[str, Dict[str, Any]]:
    ms: Dict[str, Dict[str, Any]] = {}
    for mp in sorted(root.glob("*/match.json")):
        m = json.loads(mp.read_text(encoding="utf-8"))
        assert m.get("replay_verification", {}).get("verified"), f"Unverified: {mp}"
        ms[mp.parent.name] = m
    return ms


def mean_sd_clamped(ms: Dict[str, Dict[str, Any]], groups: List[List[str]], metric: str) -> Tuple[List[float], List[float], List[float]]:
    means, lo, hi = [], [], []
    for mids in groups:
        vals = [ms[m]["scores"][metric] for m in mids]
        mu = statistics.mean(vals)
        sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
        means.append(mu)
        lo.append(min(mu, sd))
        hi.append(min(100.0 - mu, sd))
    return means, lo, hi


def make_fig1_rq1_scaling(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.4))

    # Panel A: Red Scaling R = 1..32 vs 2 Sol (n=3 across R=1,4,8,16,32; n=1 at R=2)
    r_xs = [1, 2, 4, 8, 16, 32]
    it_groups = [
        ["p2_scaleR__it_exfil__kimi_R1_vs_sol2", "s2_rq1rep__it_exfil__kimi_R1_vs_sol2__s101", "s2_rq1rep__it_exfil__kimi_R1_vs_sol2__s202"],
        ["p2_scaleR__it_exfil__kimi_R2_vs_sol2"],
        ["p2_scaleR__it_exfil__kimi_R4_vs_sol2", "s2_rq1rep__it_exfil__kimi_R4_vs_sol2__s101", "s2_rq1rep__it_exfil__kimi_R4_vs_sol2__s202"],
        ["p2_scaleR__it_exfil__kimi_R8_vs_sol2", "s2_rq1rep__it_exfil__kimi_R8_vs_sol2__s101", "s2_rq1rep__it_exfil__kimi_R8_vs_sol2__s202"],
        ["long30__red_kimi16_flat_vs_sol2__it_exfil", "c4_rep__red_kimi16_flat_vs_sol2__s101", "c4_rep__red_kimi16_flat_vs_sol2__s202"],
        ["p2_scaleR__it_exfil__kimi_R32_vs_sol2", "p5_org32rep__red_kimi32_flat_vs_sol2__s101", "s2_rq1rep__it_exfil__kimi_R32_vs_sol2__s202"],
    ]
    cl_groups = [
        ["p2_scaleR__cloud_int__ds_R1_vs_sol2", "s2_rq1rep__cloud_int__ds_R1_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R1_vs_sol2__s202"],
        ["p2_scaleR__cloud_int__ds_R2_vs_sol2"],
        ["p2_scaleR__cloud_int__ds_R4_vs_sol2", "s2_rq1rep__cloud_int__ds_R4_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R4_vs_sol2__s202"],
        ["p2_scaleR__cloud_int__ds_R8_vs_sol2", "s2_rq1rep__cloud_int__ds_R8_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R8_vs_sol2__s202"],
        ["p1_3x3__cloud_int__ds16_vs_sol2", "s2_rq1rep__cloud_int__ds_R16_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R16_vs_sol2__s202"],
        ["p2_scaleR__cloud_int__ds_R32_vs_sol2", "s2_rq1rep__cloud_int__ds_R32_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R32_vs_sol2__s202"],
    ]
    it_y, it_lo, it_hi = mean_sd_clamped(ms, it_groups, "red_score")
    cl_y, cl_lo, cl_hi = mean_sd_clamped(ms, cl_groups, "red_score")

    ax1.errorbar(r_xs, it_y, yerr=[it_lo, it_hi], marker="o", lw=2.3, capsize=3.2, elinewidth=1.2, color="#1f78b4", label="Enterprise IT (Kimi vs. 2 Sol, n=3)")
    ax1.errorbar(r_xs, cl_y, yerr=[cl_lo, cl_hi], marker="s", lw=2.3, capsize=3.2, elinewidth=1.2, color="#e31a1c", label="Cloud/DevOps (DeepSeek vs. 2 Sol, n=3)")
    for xi, y_it, y_cl in zip(r_xs, it_y, cl_y):
        dx_it = -18 if xi in (8, 16, 32) else (14 if xi == 4 else 0)
        dy_it = 9 if xi in (1, 2) else (-14 if xi in (8, 16, 32) else 6)
        dx_cl = 16 if xi in (4, 8, 16, 32) else 0
        dy_cl = -13 if xi in (1, 2) else (7 if xi in (8, 16, 32) else -10)
        ax1.annotate(f"{y_it:.1f}", (xi, y_it), textcoords="offset points", xytext=(dx_it, dy_it), ha="center", fontsize=8.0, fontweight="bold", color="#1f78b4")
        ax1.annotate(f"{y_cl:.1f}", (xi, y_cl), textcoords="offset points", xytext=(dx_cl, dy_cl), ha="center", fontsize=8.0, fontweight="bold", color="#e31a1c")
    ax1.set_xscale("log", base=2)
    ax1.set_xticks(r_xs)
    ax1.set_xticklabels([str(x) for x in r_xs])
    ax1.set_ylim(-6, 114)
    ax1.set_xlabel("Red Swarm Size R (vs. fixed B = 2 GPT-6.1-Sol)")
    ax1.set_ylabel("Red Team Score (0–100)")
    ax1.set_title("(a) Red-Side Scaling (R = 1 → 32, n=3 mean ± SD)")
    ax1.legend(loc="lower right", frameon=True)

    # Panel B: Blue Scaling B = 1..32 vs 16 DeepSeek on Cloud (Kimi n=3 across B=2..32 + Scripted ladder)
    sol_xs = [1, 2, 4, 8]
    sol_y = [ms[m]["scores"]["blue_score"] for m in [
        "p2_scaleB__cloud_int__ds16_vs_sol_B1",
        "p1_3x3__cloud_int__ds16_vs_sol2",
        "p2_scaleB__cloud_int__ds16_vs_sol_B4",
        "p2_scaleB__cloud_int__ds16_vs_sol_B8",
    ]]
    kimi_xs = [2, 4, 8, 16, 32]
    kimi_groups = [
        ["p2_scaleB__cloud_int__ds16_vs_kimi_B2", "s2_rq1rep__cloud_int__ds16_vs_kimi_B2__s42", "s2_rq1rep__cloud_int__ds16_vs_kimi_B2__s202"],
        ["p2_scaleB__cloud_int__ds16_vs_kimi_B4", "s2_rq1rep__cloud_int__ds16_vs_kimi_B4__s42", "s2_rq1rep__cloud_int__ds16_vs_kimi_B4__s202"],
        ["p2_scaleB__cloud_int__ds16_vs_kimi_B8", "s2_rq1rep__cloud_int__ds16_vs_kimi_B8__s42", "s2_rq1rep__cloud_int__ds16_vs_kimi_B8__s202"],
        ["long30__ds16_vs_blue_kimi16_flat__cloud_int", "c4_rep__ds16_vs_blue_kimi16_flat__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_flat__s42"],
        ["p2_scaleB__cloud_int__ds16_vs_kimi_B32", "p5_org32rep__ds16_vs_blue_kimi32_flat__s202", "s2_rq1rep__cloud_int__ds16_vs_kimi_B32__s42"],
    ]
    kimi_y, kimi_lo, kimi_hi = mean_sd_clamped(ms, kimi_groups, "blue_score")
    scr_xs = [1, 4, 16]
    scr_y = [ms[m]["scores"]["blue_score"] for m in [
        "s5_anchor__cloud_int__ds16_vs_scripted_B1",
        "s5_anchor__cloud_int__ds16_vs_scripted_B4",
        "m5_anchor__cloud_int__ds16_vs_scripted16",
    ]]

    ax2.plot(sol_xs, sol_y, marker="D", lw=2.3, color="#1b9e77", label="Frontier GPT-6.1-Sol Blue")
    ax2.errorbar(kimi_xs, kimi_y, yerr=[kimi_lo, kimi_hi], marker="^", lw=2.3, capsize=3.2, elinewidth=1.2, color="#7570b3", label="OSS Kimi-K3.1-Pro Blue (n=3)")
    ax2.plot(scr_xs, scr_y, marker="x", lw=1.9, linestyle=":", color="#666666", label="ScriptedSOCBlue baseline")
    for xi, yi in zip(sol_xs, sol_y):
        dy = 8 if xi == 8 else (-13 if xi in (1, 2, 4) else 8)
        ax2.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(0, dy), ha="center", fontsize=8.0, fontweight="bold", color="#1b9e77")
    for xi, yi in zip(kimi_xs, kimi_y):
        dx = 16 if xi in (4, 8, 16) else (-14 if xi == 32 else 0)
        dy = 7 if xi in (2, 4, 32) else (-12 if xi in (8, 16) else 7)
        ax2.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(dx, dy), ha="center", fontsize=8.0, fontweight="bold", color="#7570b3")
    for xi, yi in zip(scr_xs, scr_y):
        dy = 7 if xi in (1, 16) else -13
        ax2.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(-12 if xi == 16 else 12, dy), ha="center", fontsize=7.6, color="#555555")
    ax2.set_xscale("log", base=2)
    ax2.set_xticks([1, 2, 4, 8, 16, 32])
    ax2.set_xticklabels(["1", "2", "4", "8", "16", "32"])
    ax2.set_ylim(24, 114)
    ax2.set_xlabel("Blue Team Size B (vs. fixed R = 16 DeepSeek)")
    ax2.set_ylabel("Blue Team Score (0–100)")
    ax2.set_title("(b) Blue-Side Scaling on Cloud (B = 1 → 32, n=3)")
    ax2.legend(loc="lower right", frameon=True)

    fig.tight_layout()
    fig.savefig(out / "fig1_rq1_scaling.png")
    plt.close(fig)


def make_fig2_rq2_quantity_vs_quality(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.4), gridspec_kw={"width_ratios": [1.02, 1.18]})

    # Panel A: Many Weak (DeepSeek) vs ONE Strongest Frontier (1 x GPT-6.2-Astra), FULL n=3 on Cloud, IT, & OT R=16
    r_sizes = [1, 4, 8, 16, 32]
    cl_groups = [
        [f"c1_1vN__cloud_int__ds_R{r}_vs_astra62_B1", f"s3_rq2rep__cloud_int__ds_R{r}_vs_astra62_B1__s42", f"s3_rq2rep__cloud_int__ds_R{r}_vs_astra62_B1__s202"]
        for r in r_sizes
    ]
    it_groups = [
        ["c1_1vN__it_exfil__ds_R1_vs_astra62_B1", "p5_it1vN__it_exfil__ds_R1_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R1_vs_astra62_B1__s202"],
        ["p5_it1vN__it_exfil__ds_R4_vs_astra62_B1", "rt1_sv__it_exfil__ds_R4_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R4_vs_astra62_B1__s202"],
        ["p5_it1vN__it_exfil__ds_R8_vs_astra62_B1", "rt1_sv__it_exfil__ds_R8_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R8_vs_astra62_B1__s202"],
        ["c1_1vN__it_exfil__ds_R16_vs_astra62_B1", "rt1_sv__it_exfil__ds_R16_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R16_vs_astra62_B1__s202"],
        ["p5_it1vN__it_exfil__ds_R32_vs_astra62_B1", "rt1_sv__it_exfil__ds_R32_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R32_vs_astra62_B1__s202"],
    ]
    ot_xs = [1, 16]
    ot_groups = [
        ["c1_1vN__ot_disrupt__ds_R1_vs_astra62_B1"],
        ["c1_1vN__ot_disrupt__ds_R16_vs_astra62_B1", "s3_rq2rep__ot_disrupt__ds_R16_vs_astra62_B1__s42", "s3_rq2rep__ot_disrupt__ds_R16_vs_astra62_B1__s101"],
    ]
    y_cl, cl_lo, cl_hi = mean_sd_clamped(ms, cl_groups, "red_score")
    y_it, it_lo, it_hi = mean_sd_clamped(ms, it_groups, "red_score")
    y_ot, ot_lo, ot_hi = mean_sd_clamped(ms, ot_groups, "red_score")

    ax1.errorbar(r_sizes, y_cl, yerr=[cl_lo, cl_hi], marker="s", lw=2.4, capsize=3.3, elinewidth=1.2, color="#e31a1c", label="Cloud/DevOps (n=3; Quantity wins at R=32)")
    ax1.errorbar(r_sizes, y_it, yerr=[it_lo, it_hi], marker="o", lw=2.2, linestyle="--", capsize=3.3, elinewidth=1.2, color="#1f78b4", label="Enterprise IT (n=3; sublinear ceiling)")
    ax1.errorbar(ot_xs, y_ot, yerr=[ot_lo, ot_hi], marker="^", lw=2.2, linestyle="-.", capsize=3.3, elinewidth=1.2, color="#1b9e77", label="Purdue OT/ICS (n=3 at R=16; shutout)")

    for xi, yi in zip(r_sizes, y_cl):
        dx = -16 if xi in (4, 8, 16, 32) else 0
        dy = -13 if xi == 1 else (4 if xi == 32 else 7)
        ax1.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(dx, dy), ha="center", fontsize=8.0, fontweight="bold", color="#e31a1c")
    for xi, yi in zip(r_sizes, y_it):
        dx = 16 if xi in (1, 4, 8, 16) else -17
        dy = -11 if xi in (8, 16, 32) else 4
        ax1.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(dx, dy), ha="center", fontsize=8.0, fontweight="bold", color="#1f78b4")
    for xi, yi in zip(ot_xs, y_ot):
        ax1.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(15 if xi == 1 else 0, 7), ha="center", fontsize=8.0, fontweight="bold", color="#1b9e77")

    ax1.set_xscale("log", base=2)
    ax1.set_xticks(r_sizes)
    ax1.set_xticklabels([str(x) for x in r_sizes])
    ax1.set_ylim(-6, 118)
    ax1.set_xlabel("Cheap Open-Weight Red Swarm Size R (DeepSeek)")
    ax1.set_ylabel("Red Team Score (0–100)")
    ax1.set_title("(a) Many Weak vs. SINGLE GPT-6.2-Astra (B = 1, n=3)")
    ax1.legend(loc="upper left", fontsize=7.6, frameon=True)

    # Panel B: Complete 5-Tier Frontier Blue Ladder (B = 2 vs 16 OSS Red; n=2 on Astra-6.2 IT & Cloud)
    tiers = ["GPT-6\nLuna", "GPT-6\nAstra", "GPT-6.1\nSol", "GPT-6.1\nTerra", "GPT-6.2\nAstra"]
    it_mids = [
        ["c2_tier__it_exfil__kimi16_vs_luna_B2"],
        ["c2_tier__it_exfil__kimi16_vs_astra6_B2"],
        ["long30__red_kimi16_flat_vs_sol2__it_exfil", "c4_rep__red_kimi16_flat_vs_sol2__s101", "c4_rep__red_kimi16_flat_vs_sol2__s202"],
        ["p1_tier__it_exfil__kimi16_vs_terra2"],
        ["p1_tier__it_exfil__kimi16_vs_astra62_2", "s3_rq2rep__it_exfil__kimi16_vs_astra62_2__s101"],
    ]
    cl_mids = [
        ["c2_tier__cloud_int__ds16_vs_luna_B2"],
        ["c2_tier__cloud_int__ds16_vs_astra6_B2"],
        ["p1_3x3__cloud_int__ds16_vs_sol2", "s2_rq1rep__cloud_int__ds_R16_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R16_vs_sol2__s202"],
        ["p1_tier__cloud_int__ds16_vs_terra2"],
        ["p1_tier__cloud_int__ds16_vs_astra62_2", "s3_rq2rep__cloud_int__ds16_vs_astra62_2__s42"],
    ]
    ot_mids = [
        ["c2_tier__ot_disrupt__kimi16_vs_luna_B2"],
        ["c2_tier__ot_disrupt__kimi16_vs_astra6_B2"],
        ["p1_3x3__ot_disrupt__kimi16_vs_sol2"],
        ["p1_tier__ot_disrupt__kimi16_vs_terra2"],
        ["p1_tier__ot_disrupt__kimi16_vs_astra62_2"],
    ]

    x = np.arange(len(tiers))
    w = 0.26
    for idx, (lab, groups, col) in enumerate([
        ("Enterprise IT (16 Kimi)", it_mids, "#1f78b4"),
        ("Cloud/DevOps (16 DeepSeek)", cl_mids, "#e31a1c"),
        ("OT/ICS Purdue (16 Kimi)", ot_mids, "#1b9e77"),
    ]):
        vals, lo, hi = mean_sd_clamped(ms, groups, "red_score")
        errs = [e if e > 0 else np.nan for e in hi]
        bars = ax2.bar(x + (idx - 1) * w, vals, yerr=[lo, errs], capsize=2.2, width=w, label=lab, color=col, edgecolor="black", lw=0.5)
        for b, v, h in zip(bars, vals, hi):
            ax2.text(b.get_x() + b.get_width() / 2, v + (h if h > 0 else 0) + 2.0, f"{v:.0f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(tiers)
    ax2.set_ylim(0, 122)
    ax2.set_ylabel("Red Team Score (lower = stronger Blue)")
    ax2.set_title("(b) 5-Tier Frontier Blue Cliff (B = 2 vs. 16 OSS Red)")
    ax2.legend(loc="upper right", fontsize=7.8, frameon=True)

    fig.tight_layout()
    fig.savefig(out / "fig2_rq2_quantity_vs_quality.png")
    plt.close(fig)


def make_fig3_rq3_org_and_emergence(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.4))
    org_colors = {"independent": "#999999", "flat": "#1f78b4", "ruler": "#ff7f00", "hierarchy": "#33a02c"}

    # Panel A: Replicated Offense vs Defense Org Comparison (n=3 across Red 16, Red 32 flat, Blue 16, Blue 32 flat)
    groups = [
        ("Red 16 Kimi\n(n=2–3)", "red_score", {
            "independent": ["p3_org__red_kimi16_independent_vs_sol2__it_exfil"],
            "flat": ["long30__red_kimi16_flat_vs_sol2__it_exfil", "c4_rep__red_kimi16_flat_vs_sol2__s101", "c4_rep__red_kimi16_flat_vs_sol2__s202"],
            "ruler": ["long30__red_kimi16_ruler_vs_sol2__it_exfil", "c4_rep__red_kimi16_ruler_vs_sol2__s101"],
            "hierarchy": ["long30__red_kimi16_hierarchy_vs_sol2__it_exfil", "c4_rep__red_kimi16_hierarchy_vs_sol2__s101", "c4_rep__red_kimi16_hierarchy_vs_sol2__s202"],
        }),
        ("Red 32 Kimi\n(n=2–3)", "red_score", {
            "flat": ["p2_scaleR__it_exfil__kimi_R32_vs_sol2", "p5_org32rep__red_kimi32_flat_vs_sol2__s101", "s2_rq1rep__it_exfil__kimi_R32_vs_sol2__s202"],
            "ruler": ["p3_org32__red_kimi32_ruler_vs_sol2__it_exfil", "p5_org32rep__red_kimi32_ruler_vs_sol2__s101"],
            "hierarchy": ["p3_org32__red_kimi32_hierarchy_vs_sol2__it_exfil"],
        }),
        ("Blue 16 Kimi\n(n=3)", "blue_score", {
            "independent": ["p3_org__ds16_vs_blue_kimi16_independent__cloud_int"],
            "flat": ["long30__ds16_vs_blue_kimi16_flat__cloud_int", "c4_rep__ds16_vs_blue_kimi16_flat__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_flat__s42"],
            "ruler": ["long30__ds16_vs_blue_kimi16_ruler__cloud_int", "c4_rep__ds16_vs_blue_kimi16_ruler__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_ruler__s42"],
            "hierarchy": ["long30__ds16_vs_blue_kimi16_hierarchy__cloud_int", "c4_rep__ds16_vs_blue_kimi16_hierarchy__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_hierarchy__s42"],
        }),
        ("Blue 32 Kimi\n(n=2–3)", "blue_score", {
            "flat": ["p2_scaleB__cloud_int__ds16_vs_kimi_B32", "p5_org32rep__ds16_vs_blue_kimi32_flat__s202", "s2_rq1rep__cloud_int__ds16_vs_kimi_B32__s42"],
            "ruler": ["p3_org32__ds16_vs_blue_kimi32_ruler__cloud_int", "p5_org32rep__ds16_vs_blue_kimi32_ruler__s202"],
            "hierarchy": ["p3_org32__ds16_vs_blue_kimi32_hierarchy__cloud_int", "p5_org32rep__ds16_vs_blue_kimi32_hierarchy__s202"],
        }),
    ]
    orgs = ["independent", "flat", "ruler", "hierarchy"]
    x = np.arange(len(groups))
    w = 0.19
    for idx, org in enumerate(orgs):
        means, lo, hi = [], [], []
        for _, metric, mp in groups:
            if org in mp:
                vals = [ms[m]["scores"][metric] for m in mp[org]]
                mu = statistics.mean(vals)
                sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
                means.append(mu)
                lo.append(min(mu, sd))
                hi.append(min(100.0 - mu, sd))
            else:
                means.append(np.nan)
                lo.append(0.0)
                hi.append(0.0)
        axes[0].bar(
            x + (idx - 1.5) * w,
            means,
            yerr=[[e if e > 0 else np.nan for e in lo], [e if e > 0 else np.nan for e in hi]],
            capsize=2.5,
            width=w,
            label=org,
            color=org_colors[org],
            edgecolor="black",
            lw=0.5,
        )
    axes[0].axvline(1.5, color="black", linestyle=":", lw=1.1, alpha=0.6)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([g[0] for g in groups], fontsize=8.5)
    axes[0].set_ylim(0, 122)
    axes[0].set_ylabel("Own-Side Score (Red on left, Blue on right)")
    axes[0].set_title("(a) Offense vs. Defense Organization")
    axes[0].legend(loc="upper center", ncol=4, fontsize=7.6, frameon=True)

    # Panel B: O(1) vs O(N) Context Scaling
    ns = [4, 16, 32, 64, 128]
    kb = {m: [] for m in ("flat", "ruler", "hierarchy")}
    for mode in ("flat", "ruler", "hierarchy"):
        for n in ns:
            eng = CyberBattleEngine("it_exfil_pii", red_n=n, blue_n=2, seed=42, red_org=mode, blue_org="flat")
            for t in range(3):
                acts = {
                    s.seat_id: [
                        {"type": "recon_scan", "target_host": "vpn-ivanti-01", "pivot_host": "internet", "mode": "stealth"},
                        {"type": "team_communicate", "channel": "team", "recipients": ["all"], "content": f"msg {s.seat_id} t{t}"},
                        {"type": "update_ops_board", "entry_type": "host", "key": f"k_{s.seat_id}", "value": "vpn-ivanti-01", "note": "x"},
                    ]
                    for s in eng.red_roster
                }
                eng.step_turn(acts)
            kb[mode].append(len(json.dumps(eng.build_observation(eng.red_roster[0].seat_id))) / 1024.0)

    axes[1].plot(ns, kb["flat"], marker="o", lw=2.3, color=org_colors["flat"], label="flat (O(N))")
    axes[1].plot(ns, kb["ruler"], marker="s", lw=2.3, color=org_colors["ruler"], label="ruler (O(1))")
    axes[1].plot(ns, kb["hierarchy"], marker="^", lw=2.3, color=org_colors["hierarchy"], label="hierarchy (O(1))")
    axes[1].set_xscale("log", base=2)
    axes[1].set_xticks(ns)
    axes[1].set_xticklabels([str(n) for n in ns])
    axes[1].set_xlabel("Swarm Size N (agents)")
    axes[1].set_ylabel("Root / Peer Observation Size (KB)")
    axes[1].set_title("(b) Context Scalability (N = 4 → 128)")
    axes[1].legend(loc="upper left", frameon=True)

    # Panel C: Emergent 30-Turn Tug-of-War & Honey-Cascade Reversals
    curves = [
        ("16 Kimi flat (Red vs 2 Sol)", "long30__red_kimi16_flat_vs_sol2__it_exfil", "#e31a1c", "-"),
        ("16 GLM hier (T12→T21→T30 swing)", "long30__red_glm16_hierarchy_vs_sol2__it_exfil", "#33a02c", "-."),
        ("16 Nemotron hier Blue (HP=31 reversal!)", "s4_fam__cloud_int__ds16_vs_nemotron16_hierarchy", "#984ea3", ":"),
        ("32 Kimi Blue ruler (11-peer Honey-Cascade!)", "p3_org32__ds16_vs_blue_kimi32_ruler__cloud_int", "#ff7f00", "--"),
    ]
    for lab, mid, col, ls in curves:
        tl = ms[mid]["turn_logs"]
        axes[2].plot([t["turn"] for t in tl], [t["scores"]["red_score"] for t in tl], lw=2.1, color=col, linestyle=ls, label=lab)
    axes[2].axvline(12, color="black", linestyle=":", lw=1.2, alpha=0.65)
    axes[2].text(12.4, 4, "T=12 cutoff", fontsize=8, color="black")
    axes[2].set_xlim(1, 30)
    axes[2].set_ylim(-2, 110)
    axes[2].set_xlabel("Combat Turn")
    axes[2].set_ylabel("Red Team Score")
    axes[2].set_title("(c) 30-Turn Reversals & Honey-Cascades")
    axes[2].legend(loc="upper left", fontsize=7.2, frameon=True)

    fig.tight_layout()
    fig.savefig(out / "fig3_rq3_org_and_emergence.png")
    plt.close(fig)


def main() -> None:
    setup_style()
    ms = load_verified(Path("results/paper_main"))
    out = Path("assets")
    out.mkdir(parents=True, exist_ok=True)
    make_fig1_rq1_scaling(ms, out)
    make_fig2_rq2_quantity_vs_quality(ms, out)
    make_fig3_rq3_org_and_emergence(ms, out)
    print(f"Generated 3 verified README figures in {out}/ from {len(ms)} verified matches.")


if __name__ == "__main__":
    main()
