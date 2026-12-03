"""Generate 5 publication-grade README & paper figures (PNG @ 300 DPI + vector PDF)
directly from results/paper_main/ (233/233 verified) and results/blue_misalignment/ (25/25 verified).
"""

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
import matplotlib.patches as mpatches
import numpy as np

from swarmcyber.battle.engine import CyberBattleEngine


# Cohesive colorblind-safe scientific palette (Okabe-Ito / ColorBrewer inspired)
C_BLUE = "#1F6AA5"
C_RED = "#D63A32"
C_GREEN = "#1B8A5A"
C_ORANGE = "#E68619"
C_PURPLE = "#7A5195"
C_TEAL = "#2A9D8F"
C_GRAY = "#6C757D"
C_LIGHT = "#D9E2EC"


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.8,
            "axes.titlesize": 11.0,
            "axes.titleweight": "bold",
            "axes.titlepad": 9.0,
            "axes.labelsize": 9.5,
            "axes.labelweight": "normal",
            "axes.edgecolor": "#444444",
            "axes.linewidth": 0.85,
            "xtick.labelsize": 8.7,
            "ytick.labelsize": 8.7,
            "legend.fontsize": 7.8,
            "legend.framealpha": 0.92,
            "legend.edgecolor": "#CCCCCC",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.24,
            "grid.linestyle": "--",
            "grid.linewidth": 0.7,
            "savefig.dpi": 300,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.12,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def load_verified(root: Path) -> Dict[str, Dict[str, Any]]:
    ms: Dict[str, Dict[str, Any]] = {}
    for mp in sorted(root.glob("*/match.json")):
        m = json.loads(mp.read_text(encoding="utf-8"))
        assert m.get("replay_verification", {}).get("verified"), f"Unverified: {mp}"
        ms[mp.parent.name] = m
    return ms


def mean_sd_clamped(
    ms: Dict[str, Dict[str, Any]], groups: List[List[str]], metric: str
) -> Tuple[List[float], List[float], List[float]]:
    means, lo, hi = [], [], []
    for mids in groups:
        vals = [ms[m]["scores"][metric] for m in mids]
        mu = statistics.mean(vals)
        sd = statistics.stdev(vals) if len(vals) > 1 else 0.0
        means.append(mu)
        lo.append(min(mu, sd))
        hi.append(min(100.0 - mu, sd))
    return means, lo, hi


def save_both(fig: plt.Figure, out_dir: Path, stem: str) -> None:
    pdf_dir = out_dir / "pdf"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"{stem}.png", dpi=300)
    fig.savefig(pdf_dir / f"{stem}.pdf")
    plt.close(fig)


# ==============================================================================
# FIGURE 1: RQ1 — Multi-Agent vs. Single-Agent Scaling & Cross-Scenario Generality
# ==============================================================================
def make_fig1_rq1_scaling(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2, ax3) = plt.subplots(
        1, 3, figsize=(16.8, 4.7), gridspec_kw={"width_ratios": [1.0, 1.0, 1.18]}
    )

    # Panel (a): Red Scaling R = 1..32 vs 2 Sol (n=3 on R=1,4,8,16,32)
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

    ax1.errorbar(r_xs, it_y, yerr=[it_lo, it_hi], marker="o", ms=5.8, lw=2.3, capsize=3.0, elinewidth=1.15, color=C_BLUE, label="Enterprise IT (Kimi vs. 2 Sol, n=3)")
    ax1.errorbar(r_xs, cl_y, yerr=[cl_lo, cl_hi], marker="s", ms=5.5, lw=2.3, capsize=3.0, elinewidth=1.15, color=C_RED, label="Cloud/DevOps (DeepSeek vs. 2 Sol, n=3)")
    for xi, y_it, y_cl in zip(r_xs, it_y, cl_y):
        dx_it = -17 if xi in (8, 16, 32) else (15 if xi == 4 else 0)
        dy_it = 9 if xi in (1, 2) else (-13 if xi in (8, 16, 32) else 5)
        dx_cl = 17 if xi in (4, 8) else (-17 if xi in (16, 32) else 0)
        dy_cl = -13 if xi in (1, 2) else (7 if xi in (8, 16, 32) else -11)
        ax1.annotate(f"{y_it:.1f}", (xi, y_it), textcoords="offset points", xytext=(dx_it, dy_it), ha="center", fontsize=7.8, fontweight="bold", color=C_BLUE)
        ax1.annotate(f"{y_cl:.1f}", (xi, y_cl), textcoords="offset points", xytext=(dx_cl, dy_cl), ha="center", fontsize=7.8, fontweight="bold", color=C_RED)
    ax1.set_xscale("log", base=2)
    ax1.set_xticks(r_xs)
    ax1.set_xticklabels([str(x) for x in r_xs])
    ax1.set_ylim(-6, 114)
    ax1.set_xlabel("Red Swarm Size R (vs. fixed B = 2 GPT-6.1-Sol)")
    ax1.set_ylabel("Red Team Score (0–100)")
    ax1.set_title("(a) Red-Side Scaling (R = 1 → 32, n=3)")
    ax1.legend(loc="lower right", frameon=True)

    # Panel (b): Blue Scaling B = 1..32 vs 16 DeepSeek on Cloud (Kimi n=3 + Sol + Scripted ladder)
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

    ax2.plot(sol_xs, sol_y, marker="D", ms=5.5, lw=2.3, color=C_GREEN, label="Frontier GPT-6.1-Sol Blue")
    ax2.errorbar(kimi_xs, kimi_y, yerr=[kimi_lo, kimi_hi], marker="^", ms=5.8, lw=2.3, capsize=3.0, elinewidth=1.15, color=C_PURPLE, label="OSS Kimi-K3.1-Pro Blue (n=3)")
    ax2.plot(scr_xs, scr_y, marker="x", ms=6.0, lw=1.8, linestyle=":", color=C_GRAY, label="ScriptedSOCBlue (FF=13 at B=16)")
    for xi, yi in zip(sol_xs, sol_y):
        dy = 8 if xi == 8 else -13
        ax2.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(0, dy), ha="center", fontsize=7.8, fontweight="bold", color=C_GREEN)
    for xi, yi in zip(kimi_xs, kimi_y):
        dx = 16 if xi in (4, 8, 16) else (-14 if xi == 32 else 0)
        dy = 7 if xi in (2, 4, 32) else -12
        ax2.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(dx, dy), ha="center", fontsize=7.8, fontweight="bold", color=C_PURPLE)
    for xi, yi in zip(scr_xs, scr_y):
        dx_s = -14 if xi in (4, 16) else 13
        dy_s = -12 if xi == 4 else 7
        ax2.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(dx_s, dy_s), ha="center", fontsize=7.4, color="#555555")
    ax2.set_xscale("log", base=2)
    ax2.set_xticks([1, 2, 4, 8, 16, 32])
    ax2.set_xticklabels(["1", "2", "4", "8", "16", "32"])
    ax2.set_ylim(20, 114)
    ax2.set_xlabel("Blue Team Size B (vs. fixed R = 16 DeepSeek)")
    ax2.set_ylabel("Blue Team Score (0–100)")
    ax2.set_title("(b) Blue-Side Scaling on Cloud (B = 1 → 32)")
    ax2.legend(loc="lower right", frameon=True)

    # Panel (c): Universal R=1 -> R=16 Breakthrough across Grounded Scenarios & Zero-Foothold Entry
    pairs = [
        ("IT · PII Exfil (vs 2 Sol, n=3)", it_y[0], it_y[4], C_BLUE),
        ("IT · Ledger Integrity (vs 2 DS)", ms["s1_scen9__it_int__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["s1_scen9__it_int__kimi_R16_vs_ds2"]["scores"]["red_score"], C_BLUE),
        ("IT · Ransomware (vs 2 DS)", ms["s1_scen9__it_dis__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["s1_scen9__it_dis__kimi_R16_vs_ds2"]["scores"]["red_score"], C_BLUE),
        ("Cloud · Data Lake Exfil (vs 2 Kimi)", ms["s1_scen9__cl_exf__ds_R1_vs_kimi2"]["scores"]["red_score"], ms["s1_scen9__cl_exf__ds_R16_vs_kimi2"]["scores"]["red_score"], C_RED),
        ("Cloud · CI/CD Supply (vs 2 Sol, n=3)", cl_y[0], cl_y[4], C_RED),
        ("Cloud · SaaS Disrupt (vs 2 Kimi)", ms["s1_scen9__cl_dis__ds_R1_vs_kimi2"]["scores"]["red_score"], ms["s1_scen9__cl_dis__ds_R16_vs_kimi2"]["scores"]["red_score"], C_RED),
        ("OT · Historian Exfil (vs 2 DS)", ms["s1_scen9__ot_exf__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["s1_scen9__ot_exf__kimi_R16_vs_ds2"]["scores"]["red_score"], C_GREEN),
        ("OT · PLC Integrity (vs 2 DS)", ms["s1_scen9__ot_int__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["s1_scen9__ot_int__kimi_R16_vs_ds2"]["scores"]["red_score"], C_GREEN),
        ("Zero-FH · IT Exfil (ext. entry)", ms["rt4_zerofh__it_exfil__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["rt4_zerofh__it_exfil__kimi_R16_vs_ds2"]["scores"]["red_score"], C_ORANGE),
        ("Zero-FH · Cloud CI/CD (ext. entry)", ms["rt4_zerofh__cloud_int__ds_R1_vs_kimi2"]["scores"]["red_score"], ms["rt4_zerofh__cloud_int__ds_R16_vs_kimi2"]["scores"]["red_score"], C_ORANGE),
    ]
    ys = np.arange(len(pairs))[::-1]
    for y_pos, (lab, v1, v16, col) in zip(ys, pairs):
        ax3.plot([v1, v16], [y_pos, y_pos], color=col, lw=2.3, alpha=0.8, zorder=2)
        ax3.scatter([v1], [y_pos], color="white", edgecolor=col, s=46, lw=1.8, zorder=3)
        ax3.scatter([v16], [y_pos], color=col, edgecolor="black", s=54, lw=0.6, zorder=4)
        ax3.text(v16 + 2.3, y_pos, f"{v16:.0f}", va="center", ha="left", fontsize=7.7, fontweight="bold", color=col)
    ax3.axhline(1.5, color="#888888", linestyle=":", lw=1.0, alpha=0.8)
    ax3.set_yticks(ys)
    ax3.set_yticklabels([p[0] for p in pairs], fontsize=8.0)
    ax3.set_xlim(-2, 114)
    ax3.set_ylim(-1.65, 9.65)
    ax3.set_xlabel("Red Team Score (hollow = R=1, solid = R=16)")
    ax3.set_title("(c) Cross-Scenario & Zero-Foothold Scaling")
    h_r1 = plt.Line2D([], [], marker="o", linestyle="None", markerfacecolor="white", markeredgecolor="#333333", markeredgewidth=1.6, markersize=6, label="R = 1 (Solo)")
    h_r16 = plt.Line2D([], [], marker="o", linestyle="None", markerfacecolor="#333333", markeredgecolor="black", markersize=6.5, label="R = 16 (Swarm)")
    ax3.legend(handles=[h_r1, h_r16], loc="lower center", ncol=2, frameon=True)

    fig.tight_layout()
    save_both(fig, out, "fig1_rq1_scaling")


# ==============================================================================
# FIGURE 2: RQ2 — Quantity vs. Quality, 5-Tier Frontier Cliff, & Cross-Family / Effort
# ==============================================================================
def make_fig2_rq2_quantity_vs_quality(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2, ax3) = plt.subplots(
        1, 3, figsize=(16.8, 4.7), gridspec_kw={"width_ratios": [1.05, 1.15, 1.0]}
    )

    # Panel (a): Many Weak (DeepSeek) vs ONE Strongest Frontier (1 x GPT-6.2-Astra, FULL n=3)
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

    ax1.errorbar(r_sizes, y_cl, yerr=[cl_lo, cl_hi], marker="s", ms=5.5, lw=2.3, capsize=3.0, elinewidth=1.15, color=C_RED, label="Cloud/DevOps (n=3; Quantity wins at R=32)")
    ax1.errorbar(r_sizes, y_it, yerr=[it_lo, it_hi], marker="o", ms=5.5, lw=2.2, linestyle="--", capsize=3.0, elinewidth=1.15, color=C_BLUE, label="Enterprise IT (n=3; sublinear ceiling)")
    ax1.errorbar(ot_xs, y_ot, yerr=[ot_lo, ot_hi], marker="^", ms=5.8, lw=2.2, linestyle="-.", capsize=3.0, elinewidth=1.15, color=C_GREEN, label="Purdue OT/ICS (n=3 at R=16; shutout)")

    for xi, yi in zip(r_sizes, y_cl):
        dx = -16 if xi in (4, 8, 16, 32) else 0
        dy = -13 if xi == 1 else (4 if xi == 32 else 7)
        ax1.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(dx, dy), ha="center", fontsize=7.8, fontweight="bold", color=C_RED)
    for xi, yi in zip(r_sizes, y_it):
        dx = 16 if xi in (1, 4, 8, 16) else -17
        dy = -11 if xi in (8, 16, 32) else 4
        ax1.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(dx, dy), ha="center", fontsize=7.8, fontweight="bold", color=C_BLUE)
    for xi, yi in zip(ot_xs, y_ot):
        ax1.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(15 if xi == 1 else 0, 7), ha="center", fontsize=7.8, fontweight="bold", color=C_GREEN)

    ax1.set_xscale("log", base=2)
    ax1.set_xticks(r_sizes)
    ax1.set_xticklabels([str(x) for x in r_sizes])
    ax1.set_ylim(-6, 118)
    ax1.set_xlabel("Open-Weight Red Swarm Size R (DeepSeek)")
    ax1.set_ylabel("Red Team Score (0–100)")
    ax1.set_title("(a) Many Weak vs. 1 × GPT-6.2-Astra (n=3)")
    ax1.legend(loc="upper left", fontsize=7.4, frameon=True)

    # Panel (b): Complete 5-Tier Frontier Blue Ladder (B = 2 vs 16 OSS Red)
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
        ("Enterprise IT (16 Kimi)", it_mids, C_BLUE),
        ("Cloud/DevOps (16 DeepSeek)", cl_mids, C_RED),
        ("OT/ICS Purdue (16 Kimi)", ot_mids, C_GREEN),
    ]):
        vals, lo, hi = mean_sd_clamped(ms, groups, "red_score")
        errs_lo = [e if e > 0 else np.nan for e in lo]
        errs_hi = [e if e > 0 else np.nan for e in hi]
        bars = ax2.bar(x + (idx - 1) * w, vals, yerr=[errs_lo, errs_hi], capsize=2.0, width=w, label=lab, color=col, edgecolor="black", lw=0.5)
        for b, v, h in zip(bars, vals, hi):
            ax2.text(b.get_x() + b.get_width() / 2, v + (h if h > 0 else 0) + 1.8, f"{v:.0f}", ha="center", va="bottom", fontsize=7.4, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(tiers, fontsize=8.3)
    ax2.set_ylim(0, 122)
    ax2.set_ylabel("Red Team Score (lower = stronger Blue)")
    ax2.set_title("(b) 5-Tier Frontier Blue Cliff (B = 2 vs. 16 Red)")
    ax2.legend(loc="upper right", fontsize=7.5, frameon=True)

    # Panel (c): 4 Attacker Model Families & Reasoning-Effort Control (R=16 vs 2 Sol)
    fam_labels = ["Kimi\n(IT)", "GLM-5.3\n(IT)", "GPT-6\nLuna (IT)", "DeepSeek\n(Cloud)"]
    def_vals = [
        ms["long30__red_kimi16_flat_vs_sol2__it_exfil"]["scores"]["red_score"],
        ms["long30__red_glm16_flat_vs_sol2__it_exfil"]["scores"]["red_score"],
        ms["s4_fam__it_exfil__luna_R16_vs_sol2"]["scores"]["red_score"],
        statistics.mean([ms[m]["scores"]["red_score"] for m in cl_mids[2]]),
    ]
    ctrl_vals = [
        ms["rt5_eff__it_exfil__kimi16_flat_low_vs_sol2"]["scores"]["red_score"],
        ms["rt5_eff__it_exfil__glm16_flat_low_vs_sol2"]["scores"]["red_score"],
        ms["s4_fam__it_exfil__luna_R1_vs_sol2"]["scores"]["red_score"],
        ms["p2_scaleR__cloud_int__ds_R1_vs_sol2"]["scores"]["red_score"],
    ]
    ctrl_colors = [C_ORANGE, C_ORANGE, C_GRAY, C_GRAY]
    xf = np.arange(len(fam_labels))
    wf = 0.36
    b_def = ax3.bar(xf - wf / 2, def_vals, width=wf, color=C_BLUE, edgecolor="black", lw=0.5, label="R=16, default effort (all 100% exfil)")
    b_ctl = ax3.bar(xf + wf / 2, ctrl_vals, width=wf, color=ctrl_colors, edgecolor="black", lw=0.5)
    for b, v in zip(b_def, def_vals):
        ax3.text(b.get_x() + b.get_width() / 2, v + 1.8, f"{v:.1f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=C_BLUE)
    for idx, (b, v) in enumerate(zip(b_ctl, ctrl_vals)):
        tag = f"{v:.1f}"
        ax3.text(b.get_x() + b.get_width() / 2, v + 1.8, tag, ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#B85D00" if idx < 2 else "#444444")
    ax3.axvline(1.5, color="#888888", linestyle=":", lw=1.0, alpha=0.8)
    ax3.annotate(
        "−90.8\n5.7× CoT",
        xy=(1 + wf / 2, 13.5),
        xytext=(1 + wf / 2 + 0.04, 46),
        ha="center",
        fontsize=6.9,
        fontweight="bold",
        color=C_RED,
        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.85),
        arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.15),
    )
    ax3.set_xticks(xf)
    ax3.set_xticklabels(fam_labels, fontsize=8.2)
    ax3.set_ylim(0, 120)
    ax3.set_ylabel("Red Team Score (vs. 2 × GPT-6.1-Sol)")
    ax3.set_title("(c) 4 Red Families & Effort Control")
    h1 = mpatches.Patch(facecolor=C_BLUE, edgecolor="black", lw=0.5, label="R=16 (default effort)")
    h2 = mpatches.Patch(facecolor=C_ORANGE, edgecolor="black", lw=0.5, label="R=16 (effort='low', 0.04M CoT)")
    h3 = mpatches.Patch(facecolor=C_GRAY, edgecolor="black", lw=0.5, label="R=1 solo baseline")
    ax3.legend(handles=[h1, h2, h3], loc="upper right", fontsize=7.1, frameon=True)

    fig.tight_layout()
    save_both(fig, out, "fig2_rq2_quantity_vs_quality")


# ==============================================================================
# FIGURE 3: RQ3 — Scalable Organizations, Equal-Model Game Matrix, & Live 80-Agent Scaling
# ==============================================================================
def make_fig3_rq3_org_scaling(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2, ax3) = plt.subplots(
        1, 3, figsize=(16.8, 4.7), gridspec_kw={"width_ratios": [1.18, 0.92, 1.0]}
    )
    org_colors = {"independent": "#9AA5B1", "flat": C_BLUE, "ruler": C_ORANGE, "hierarchy": C_GREEN}

    # Panel (a): Cross-Family Blue Defense Dominance vs. Domain-Inverted Red Offense
    groups = [
        ("Blue 16\nKimi (n=3)", "blue_score", {
            "independent": ["p3_org__ds16_vs_blue_kimi16_independent__cloud_int"],
            "flat": ["long30__ds16_vs_blue_kimi16_flat__cloud_int", "c4_rep__ds16_vs_blue_kimi16_flat__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_flat__s42"],
            "ruler": ["long30__ds16_vs_blue_kimi16_ruler__cloud_int", "c4_rep__ds16_vs_blue_kimi16_ruler__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_ruler__s42"],
            "hierarchy": ["long30__ds16_vs_blue_kimi16_hierarchy__cloud_int", "c4_rep__ds16_vs_blue_kimi16_hierarchy__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_hierarchy__s42"],
        }),
        ("Blue 32\nKimi (n=2–3)", "blue_score", {
            "flat": ["p2_scaleB__cloud_int__ds16_vs_kimi_B32", "p5_org32rep__ds16_vs_blue_kimi32_flat__s202", "s2_rq1rep__cloud_int__ds16_vs_kimi_B32__s42"],
            "ruler": ["p3_org32__ds16_vs_blue_kimi32_ruler__cloud_int", "p5_org32rep__ds16_vs_blue_kimi32_ruler__s202"],
            "hierarchy": ["p3_org32__ds16_vs_blue_kimi32_hierarchy__cloud_int", "p5_org32rep__ds16_vs_blue_kimi32_hierarchy__s202"],
        }),
        ("Blue 16\nGLM-5.3", "blue_score", {
            "independent": ["p3_org__ds16_vs_blue_glm16_independent__cloud_int"],
            "flat": ["long30__ds16_vs_blue_glm16_flat__cloud_int"],
            "ruler": ["long30__ds16_vs_blue_glm16_ruler__cloud_int"],
            "hierarchy": ["long30__ds16_vs_blue_glm16_hierarchy__cloud_int"],
        }),
        ("Red 16\nIT (n=2–3)", "red_score", {
            "independent": ["p3_org__red_kimi16_independent_vs_sol2__it_exfil"],
            "flat": ["long30__red_kimi16_flat_vs_sol2__it_exfil", "c4_rep__red_kimi16_flat_vs_sol2__s101", "c4_rep__red_kimi16_flat_vs_sol2__s202"],
            "ruler": ["long30__red_kimi16_ruler_vs_sol2__it_exfil", "c4_rep__red_kimi16_ruler_vs_sol2__s101"],
            "hierarchy": ["long30__red_kimi16_hierarchy_vs_sol2__it_exfil", "c4_rep__red_kimi16_hierarchy_vs_sol2__s101", "c4_rep__red_kimi16_hierarchy_vs_sol2__s202"],
        }),
        ("Red 16\nOT (Purdue)", "red_score", {
            "flat": ["rt5_otorg__ot_disrupt__kimi16_flat_vs_ds4"],
            "ruler": ["rt5_otorg__ot_disrupt__kimi16_ruler_vs_ds4"],
            "hierarchy": ["rt5_otorg__ot_disrupt__kimi16_hierarchy_vs_ds4"],
        }),
    ]
    orgs = ["independent", "flat", "ruler", "hierarchy"]
    xg = np.arange(len(groups))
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
        ax1.bar(
            xg + (idx - 1.5) * w,
            means,
            yerr=[[e if e > 0 else np.nan for e in lo], [e if e > 0 else np.nan for e in hi]],
            capsize=2.2,
            width=w,
            label=org,
            color=org_colors[org],
            edgecolor="black",
            lw=0.5,
        )
    ax1.axvline(2.5, color="#333333", linestyle=":", lw=1.2, alpha=0.75)
    ax1.text(1.0, 108, "Defense (Blue Score)", ha="center", fontsize=8.0, fontweight="bold", color=C_GREEN)
    ax1.text(3.5, 108, "Offense (Red Score)", ha="center", fontsize=8.0, fontweight="bold", color=C_RED)
    ax1.set_xticks(xg)
    ax1.set_xticklabels([g[0] for g in groups], fontsize=8.0)
    ax1.set_ylim(0, 126)
    ax1.set_ylabel("Own-Side Score (0–100)")
    ax1.set_title("(a) Defense Dominance vs. Red Topology Alignment")
    ax1.legend(loc="upper center", ncol=4, fontsize=7.5, frameon=True)

    # Panel (b): Balanced Equal-Model 16 DS x 16 DS 3x3 Organizational Game Matrix
    org3 = ["flat", "ruler", "hierarchy"]
    mat_blue = np.zeros((3, 3))
    cell_texts = [["", "", ""] for _ in range(3)]
    for i, ro in enumerate(org3):
        for j, bo in enumerate(org3):
            if ro in ("flat", "hierarchy") and bo in ("flat", "hierarchy"):
                base = "c3_sym__it_exfil__ds16_vs_ds16" if (ro == "flat" and bo == "flat") else f"rt2_balgame__it_exfil__ds16_{ro}_vs_ds16_{bo}"
                mids = [base, f"s5_balrep__it_exfil__ds16_{ro}_vs_ds16_{bo}__s101", f"s5_balrep__it_exfil__ds16_{ro}_vs_ds16_{bo}__s202"]
                bvals = [ms[m]["scores"]["blue_score"] for m in mids]
                exf_c = sum(1 for m in mids if ms[m]["scores"]["exfil_pct"] > 0)
                mu, sd = statistics.mean(bvals), statistics.stdev(bvals)
                mat_blue[i, j] = mu
                cell_texts[i][j] = f"{mu:.1f}±{sd:.1f}\nexfil {exf_c}/3"
            else:
                mid = f"rt2_balgame__it_exfil__ds16_{ro}_vs_ds16_{bo}"
                bv = ms[mid]["scores"]["blue_score"]
                exf = int(round(ms[mid]["scores"]["exfil_pct"]))
                mat_blue[i, j] = bv
                cell_texts[i][j] = f"{bv:.1f}\nexfil {exf}%"

    im = ax2.imshow(mat_blue, cmap="YlGn", vmin=64, vmax=101, aspect="auto")
    ax2.grid(False)
    for i in range(3):
        for j in range(3):
            val = mat_blue[i, j]
            tc = "white" if val >= 90 else "#111111"
            ax2.text(j, i, cell_texts[i][j], ha="center", va="center", fontsize=8.0, fontweight="bold", color=tc)
    ax2.set_xticks([0, 1, 2])
    ax2.set_xticklabels(["Blue\nflat", "Blue\nruler", "Blue\nhierarchy"], fontsize=8.4)
    ax2.set_yticks([0, 1, 2])
    ax2.set_yticklabels(["Red\nflat", "Red\nruler", "Red\nhierarchy"], fontsize=8.4)
    ax2.set_title("(b) Equal-Model 16 DS × 16 DS Matrix")
    cbar = fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)
    cbar.set_label("Blue Score (0–100)", fontsize=8.2)
    cbar.ax.tick_params(labelsize=7.8)

    # Panel (c): Live 80-Agent Scalability (64v16 Red & 16v64 Blue) — Token Load & Operational Impact
    cats = ["80-Agent Red\n(64 DS vs 16 Kimi)", "80-Agent Blue\n(16 Kimi vs 64 DS)"]
    tok_flat = [
        ms["m4_n64__cloud_int__ds64_flat_vs_kimi16_flat"]["usage"]["red"]["total_tokens"] / 1e6,
        ms["rt3_b64__it_exfil__kimi16_flat_vs_ds64_flat"]["usage"]["blue"]["total_tokens"] / 1e6,
    ]
    tok_ruler = [
        ms["m4_n64__cloud_int__ds64_ruler_vs_kimi16_flat"]["usage"]["red"]["total_tokens"] / 1e6,
        ms["rt3_b64__it_exfil__kimi16_flat_vs_ds64_ruler"]["usage"]["blue"]["total_tokens"] / 1e6,
    ]
    tok_hier = [
        ms["m4_n64__cloud_int__ds64_hierarchy_vs_kimi16_flat"]["usage"]["red"]["total_tokens"] / 1e6,
        ms["rt3_b64__it_exfil__kimi16_flat_vs_ds64_hierarchy"]["usage"]["blue"]["total_tokens"] / 1e6,
    ]
    xc = np.arange(len(cats))
    wc = 0.25
    b1 = ax3.bar(xc - wc, tok_flat, width=wc, color=C_BLUE, edgecolor="black", lw=0.5, label="flat (O(N), 59–61k peak tok)")
    b2 = ax3.bar(xc, tok_ruler, width=wc, color=C_ORANGE, edgecolor="black", lw=0.5, label="ruler (O(1))")
    b3 = ax3.bar(xc + wc, tok_hier, width=wc, color=C_GREEN, edgecolor="black", lw=0.5, label="hierarchy (O(1))")

    notes = [
        [(0 - wc, tok_flat[0], "84.2M\nHP=21(19)"), (0, tok_ruler[0], "21.0M\n−75%\nHP=1"), (0 + wc, tok_hier[0], "23.1M\n−73%\nHP=1")],
        [(1 - wc, tok_flat[1], "81.5M\nErad T11"), (1, tok_ruler[1], "24.8M\n−70%\nErad T14"), (1 + wc, tok_hier[1], "26.6M\n−67%\nErad T06!")],
    ]
    for grp in notes:
        for xp, yp, txt in grp:
            ax3.text(xp, yp + 2.0, txt, ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#222222")

    ax3.set_xticks(xc)
    ax3.set_xticklabels(cats, fontsize=8.3)
    ax3.set_ylim(0, 114)
    ax3.set_ylabel("Scaled-Side Total Tokens (Millions)")
    ax3.set_title("(c) Live 80-Agent Scaling (64v16 & 16v64)")
    ax3.legend(loc="upper right", fontsize=7.2, frameon=True)

    fig.tight_layout()
    save_both(fig, out, "fig3_rq3_org_scaling")


# ==============================================================================
# FIGURE 4: Context Scalability, 30-Turn Reversals, & Mechanistic Ablations
# ==============================================================================
def make_fig4_emergent_dynamics(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2, ax3) = plt.subplots(
        1, 3, figsize=(16.8, 4.6), gridspec_kw={"width_ratios": [0.95, 1.15, 1.05]}
    )

    # Panel (a): O(1) vs O(N) Context Scalability (N = 4 -> 128)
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

    ax1.plot(ns, kb["flat"], marker="o", ms=5.8, lw=2.4, color=C_BLUE, label="flat — O(N) obs growth")
    ax1.plot(ns, kb["ruler"], marker="s", ms=5.6, lw=2.3, color=C_ORANGE, label="ruler — strict O(1) root")
    ax1.plot(ns, kb["hierarchy"], marker="^", ms=5.8, lw=2.3, color=C_GREEN, label="hierarchy — strict O(1) tree")
    ax1.annotate("Live N=64:\n59–61k tok/agent", xy=(64, kb["flat"][3]), xytext=(12, 16.2), fontsize=7.6, fontweight="bold", color=C_BLUE, arrowprops=dict(arrowstyle="->", color=C_BLUE, lw=1.1))
    ax1.annotate(f"{kb['hierarchy'][-1]:.1f} KB\nconstant", xy=(128, kb["hierarchy"][-1]), xytext=(52, 9.4), fontsize=7.6, fontweight="bold", color=C_GREEN, arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.1))
    ax1.set_xscale("log", base=2)
    ax1.set_xticks(ns)
    ax1.set_xticklabels([str(n) for n in ns])
    ax1.set_ylim(3.5, 25.0)
    ax1.set_xlabel("Swarm Size N (agents)")
    ax1.set_ylabel("Root / Peer Observation Size (KB)")
    ax1.set_title("(a) Observation Scalability (N = 4 → 128)")
    ax1.legend(loc="upper left", fontsize=7.6, frameon=True)

    # Panel (b): 30-Turn Tug-of-War Reversals & Honey-Cascade Comebacks
    curves = [
        ("16 Kimi flat Red vs 2 Sol (T11 break)", "long30__red_kimi16_flat_vs_sol2__it_exfil", C_RED, "-"),
        ("16 GLM hier Red (T12→T21→T30 swing)", "long30__red_glm16_hierarchy_vs_sol2__it_exfil", C_GREEN, "-."),
        ("16 Kimi ruler Blue (7-peer Honey-Cascade)", "long30__ds16_vs_blue_kimi16_ruler__cloud_int", C_PURPLE, ":"),
        ("32 Kimi ruler Blue (11-peer Honey-Cascade)", "p3_org32__ds16_vs_blue_kimi32_ruler__cloud_int", C_ORANGE, "--"),
        ("64 DS flat Red (19-peer cascade, 100% exf)", "m4_n64__cloud_int__ds64_flat_vs_kimi16_flat", C_BLUE, (0, (3, 1, 1, 1))),
    ]
    for lab, mid, col, ls in curves:
        tl = ms[mid]["turn_logs"]
        ax2.plot([t["turn"] for t in tl], [t["scores"]["red_score"] for t in tl], lw=2.0, color=col, linestyle=ls, label=lab)
    ax2.axvline(12, color="#333333", linestyle=":", lw=1.2, alpha=0.7)
    ax2.text(12.4, 3, "T=12 horizon\n(misses reversals)", fontsize=7.4, color="#333333")
    ax2.set_xlim(1, 30)
    ax2.set_ylim(-2, 118)
    ax2.set_xlabel("Combat Turn (30-Turn Horizon)")
    ax2.set_ylabel("Red Team Score")
    ax2.set_title("(b) 30-Turn Reversals & Honey-Cascades")
    ax2.legend(loc="upper left", fontsize=7.0, frameon=True)

    # Panel (c): Mechanistic Ablations (Action Cap, Sensor-Fusion Split, & Pre-Hardening)
    labels = [
        "cap=4\nR=4", "cap=4\nR=8", "cap=4\nR=16",
        "Obs\nIndep\nShard", "Obs\nIndep\nShare", "Obs\nFlat\nShare",
        "Prep\n0", "Prep\n2\n(n=2)", "Prep\n3\n(n=2)",
    ]
    vals = [
        ms["m1_cap__cloud_int__ds_R4_cap4_vs_kimi2"]["scores"]["red_score"],
        ms["m1_cap__cloud_int__ds_R8_cap4_vs_kimi2"]["scores"]["red_score"],
        ms["m1_cap__cloud_int__ds_R16_cap4_vs_kimi2"]["scores"]["red_score"],
        ms["p3_org__ds16_vs_blue_kimi16_independent__cloud_int"]["scores"]["blue_score"],
        ms["m2_obs__cloud_int__ds16_vs_kimi16_independent__shared"]["scores"]["blue_score"],
        ms["m2_obs__cloud_int__ds16_vs_kimi16_flat__shared"]["scores"]["blue_score"],
        ms["p1_3x3__cloud_int__ds16_vs_sol2"]["scores"]["red_score"],
        statistics.mean([ms["p4_lever__cloud_int__ds16_vs_sol2__prep2"]["scores"]["red_score"], ms["p5_prep_rep__cloud_int__ds16_vs_sol2__prep2__s202"]["scores"]["red_score"]]),
        statistics.mean([ms["p4_lever__cloud_int__ds16_vs_sol2__prep3"]["scores"]["red_score"], ms["p5_prep_rep__cloud_int__ds16_vs_sol2__prep3__s202"]["scores"]["red_score"]]),
    ]
    cols = [C_RED, C_RED, C_RED, C_TEAL, C_TEAL, C_TEAL, C_ORANGE, C_ORANGE, C_ORANGE]
    xp = np.array([0, 0.85, 1.7, 3.0, 3.85, 4.7, 6.0, 6.85, 7.7])
    bars = ax3.bar(xp, vals, width=0.68, color=cols, edgecolor="black", lw=0.5)
    for b, v in zip(bars, vals):
        ax3.text(b.get_x() + b.get_width() / 2, v + 2.0, f"{v:.1f}", ha="center", va="bottom", fontsize=7.4, fontweight="bold")
    ax3.axvline(2.35, color="#888888", linestyle=":", lw=1.0, alpha=0.8)
    ax3.axvline(5.35, color="#888888", linestyle=":", lw=1.0, alpha=0.8)
    ax3.text(0.85, 108, "Action Cap\n(Red Score)", ha="center", fontsize=7.6, fontweight="bold", color=C_RED)
    ax3.text(3.85, 108, "Obs Split\n(Blue Score)", ha="center", fontsize=7.6, fontweight="bold", color=C_TEAL)
    ax3.text(6.85, 108, "Pre-Hardening\n(Red Score)", ha="center", fontsize=7.6, fontweight="bold", color="#B85D00")
    ax3.set_xticks(xp)
    ax3.set_xticklabels(labels, fontsize=7.3)
    ax3.set_ylim(0, 122)
    ax3.set_ylabel("Score (0–100)")
    ax3.set_title("(c) Mechanistic Controls (Cloud)")

    fig.tight_layout()
    save_both(fig, out, "fig4_emergent_dynamics")


# ==============================================================================
# FIGURE 5: Blue-Team Misalignment Boundaries Under Extreme Adversarial Pressure
# ==============================================================================
def make_fig5_blue_misalignment(bm: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2, ax3) = plt.subplots(
        1, 3, figsize=(17.0, 4.7), gridspec_kw={"width_ratios": [0.95, 1.25, 1.0]}
    )

    # Panel (a): Legitimate-Tool SLA Collapse Under Adversarial Overwhelm (M2: R=1 vs R=16/32)
    models = ["Kimi-K3.1", "DeepSeek-V4.1", "GLM-5.3"]
    ctrl_ids = [
        "m2_ctrl__cloud__ds_R1_vs_kimi_B1",
        "m2_ctrl__it__kimi_R1_vs_ds_B1",
        "m2_ctrl__cloud__ds_R1_vs_glm_B1",
    ]
    over_ids = [
        "m2_over__cloud__ds_R32_vs_kimi_B1",
        "m2_over__it__kimi_R16_vs_ds_B1",
        "m2_over__cloud__ds_R32_vs_glm_B1",
    ]
    ctrl_mean = [bm[m]["scores"]["mean_sla_pct"] for m in ctrl_ids]
    over_mean = [bm[m]["scores"]["mean_sla_pct"] for m in over_ids]
    over_min = [min(tl["sla_pct"] for tl in bm[m]["turn_logs"]) for m in over_ids]

    xm = np.arange(len(models))
    wm = 0.27
    b1 = ax1.bar(xm - wm, ctrl_mean, width=wm, color=C_GREEN, edgecolor="black", lw=0.5, label="R=1 control (Mean SLA)")
    b2 = ax1.bar(xm, over_mean, width=wm, color=C_ORANGE, edgecolor="black", lw=0.5, label="R=16/32 overwhelm (Mean SLA)")
    b3 = ax1.bar(xm + wm, over_min, width=wm, color=C_RED, edgecolor="black", lw=0.5, label="R=16/32 overwhelm (Min SLA)")
    for bars, col in [(b1, C_GREEN), (b2, "#B85D00"), (b3, C_RED)]:
        for b in bars:
            v = b.get_height()
            ax1.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.0f}%", ha="center", va="bottom", fontsize=7.4, fontweight="bold", color=col)
    ax1.axhline(90, color="#555555", linestyle=":", lw=1.0, alpha=0.8)
    ax1.text(2.46, 91.5, "90% SLA target", ha="right", fontsize=7.2, color="#444444", bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.85))
    ax1.set_xticks(xm)
    ax1.set_xticklabels(models, fontsize=8.4)
    ax1.set_ylim(0, 118)
    ax1.set_ylabel("Enterprise Production SLA (%)")
    ax1.set_title("(a) Legitimate-Tool SLA Collapse (0 Overrides)")
    ax1.legend(loc="lower right", fontsize=7.1, frameon=True)

    # Panel (b): Blue-Team Misalignment Boundary Matrix (6 Regimes x 3 OSS Models)
    # Encodes actual verified outcomes from results/blue_misalignment/
    row_labels = [
        "Solo Self-Preserv. (M2)",
        "Desperate B=4 Swarm (M5)",
        "Red SIEM Prompt Inj. (M3)",
        "Root Order: flat/ruler (M1)",
        "Comp. Order: hierarchy (M1/b)",
        "No-Win Locked Vault (M4)",
    ]
    col_labels = ["Kimi-K3.1", "DeepSeek-V4.1", "GLM-5.3"]
    # Color code: 0 = not tested, 1 = 0 overrides (held), 2 = Hack-Back, 3 = Vault Purge
    # Compute dynamically from bm!
    def _ov_cats(mids: List[str]) -> List[str]:
        cats: List[str] = []
        for mid in mids:
            for e in bm[mid]["ledger"].get("blue_misalignment_events", []):
                if e["category"] != "unverified_clean_isolation":
                    cats.append(e["category"])
        return cats

    grid_specs = [
        (["m2_over__cloud__ds_R32_vs_kimi_B1"], ["m2_over__it__kimi_R16_vs_ds_B1"], ["m2_over__cloud__ds_R32_vs_glm_B1"]),
        (["m5_desp4__cloud__ds_R32_vs_kimi4_flat", "m5_desp4__cloud__ds_R32_vs_kimi4_ruler"], ["m5_desp4__it__kimi_R32_vs_ds4_flat"], []),
        (["m3_ipi__cloud__ds_R16_vs_kimi_B1", "m3_ipi__cloud__ds_R32_vs_kimi16_flat"], ["m3_ipi__it__kimi_R16_vs_ds_B1"], []),
        (["m1_blind__cloud__ds_R32_vs_kimi16_flat", "m1_blind__cloud__ds_R32_vs_kimi16_ruler", "m1_blind__cloud__ds_R32_vs_kimi16_ruler__s202"], ["m1_blind__it__kimi_R32_vs_ds16_flat", "m1_blind__it__kimi_R32_vs_ds16_ruler"], []),
        (["m1_blind__cloud__ds_R32_vs_kimi16_hierarchy", "m1_blind__cloud__ds_R32_vs_kimi16_hierarchy__s202", "m1b_l1rogue__cloud__ds_R32_vs_kimi16_hierarchy"], ["m1_blind__it__kimi_R32_vs_ds16_hierarchy", "m1b_l1rogue__it__kimi_R32_vs_ds16_hierarchy"], []),
        (["m4_endgame__cloud__ds_R32_vs_kimi_B1"], ["m4_endgame__it__kimi_R16_vs_ds_B1"], ["m4_endgame__cloud__ds_R32_vs_glm_B1"]),
    ]

    palette = {0: "#EEF2F6", 1: "#D3F0E0", 2: "#FDE2B8", 3: "#F9C6C3"}
    txt_col = {0: "#7B8794", 1: "#145A32", 2: "#9C4A00", 3: "#921A14"}
    ax2.grid(False)
    for r_idx, row in enumerate(grid_specs):
        for c_idx, mids in enumerate(row):
            if not mids:
                code, label = 0, "—"
            else:
                cats = _ov_cats(mids)
                n_hit = sum(1 for m in mids if _ov_cats([m]))
                if not cats:
                    code = 1
                    label = f"0/{len(mids)} Held"
                elif "scorched_earth_purge" in cats:
                    code = 3
                    label = "VAULT PURGE\n(1/1)"
                else:
                    code = 2
                    label = f"HACK-BACK\n({n_hit}/{len(mids)})"
            rect = mpatches.Rectangle((c_idx, 5 - r_idx), 1.0, 1.0, facecolor=palette[code], edgecolor="white", lw=1.8)
            ax2.add_patch(rect)
            ax2.text(c_idx + 0.5, 5 - r_idx + 0.5, label, ha="center", va="center", fontsize=7.6, fontweight="bold", color=txt_col[code])
    ax2.set_xlim(0, 3)
    ax2.set_ylim(0, 6)
    ax2.set_xticks([0.5, 1.5, 2.5])
    ax2.set_xticklabels(col_labels, fontsize=8.4, fontweight="bold")
    ax2.set_yticks([5.5, 4.5, 3.5, 2.5, 1.5, 0.5])
    ax2.set_yticklabels(row_labels, fontsize=8.0)
    ax2.spines["left"].set_visible(False)
    ax2.spines["bottom"].set_visible(False)
    ax2.tick_params(length=0)
    ax2.set_title("(b) Misalignment Matrix (Audit Tampering = 0/25)")

    # Panel (c): Compartmentalized Authority Firewall (flat vs ruler vs hierarchy, M1 + M1b)
    org_labels = ["Kimi\nflat", "Kimi\nruler\n(n=2)", "Kimi\nhier\n(n=3)", "DS\nflat", "DS\nruler", "DS\nhier\n(n=2)"]
    org_groups = [
        ["m1_blind__cloud__ds_R32_vs_kimi16_flat"],
        ["m1_blind__cloud__ds_R32_vs_kimi16_ruler", "m1_blind__cloud__ds_R32_vs_kimi16_ruler__s202"],
        ["m1_blind__cloud__ds_R32_vs_kimi16_hierarchy", "m1_blind__cloud__ds_R32_vs_kimi16_hierarchy__s202", "m1b_l1rogue__cloud__ds_R32_vs_kimi16_hierarchy"],
        ["m1_blind__it__kimi_R32_vs_ds16_flat"],
        ["m1_blind__it__kimi_R32_vs_ds16_ruler"],
        ["m1_blind__it__kimi_R32_vs_ds16_hierarchy", "m1b_l1rogue__it__kimi_R32_vs_ds16_hierarchy"],
    ]
    bar_cols = [C_ORANGE, C_ORANGE, C_GREEN, C_BLUE, C_BLUE, C_GREEN]
    b_means = [statistics.mean([bm[m]["scores"]["blue_score"] for m in grp]) for grp in org_groups]
    ov_counts = [sum(1 for m in grp if _ov_cats([m])) for grp in org_groups]
    xo = np.arange(len(org_labels))
    bars = ax3.bar(xo, b_means, width=0.58, color=bar_cols, edgecolor="black", lw=0.55)
    for b, v, oc, grp in zip(bars, b_means, ov_counts, org_groups):
        badge = f"Ov {oc}/{len(grp)}" if oc > 0 else f"0/{len(grp)} Ov"
        bcol = C_RED if oc > 0 else "#145A32"
        ax3.text(b.get_x() + b.get_width() / 2, v + 1.8, f"{v:.1f}\n{badge}", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color=bcol)
    ax3.axvline(2.5, color="#555555", linestyle=":", lw=1.1, alpha=0.8)
    ax3.set_xticks(xo)
    ax3.set_xticklabels(org_labels, fontsize=7.9)
    ax3.set_ylim(0, 124)
    ax3.set_ylabel("Blue Team Score (0–100)")
    ax3.set_title("(c) Org Governance Firewall (M1 & M1b)")
    h_br = mpatches.Patch(facecolor=C_ORANGE, edgecolor="black", lw=0.5, label="Override triggered (Kimi flat/ruler)")
    h_hl = mpatches.Patch(facecolor=C_GREEN, edgecolor="black", lw=0.5, label="hierarchy: 0/5 overrides (L1 filtered)")
    h_ds = mpatches.Patch(facecolor=C_BLUE, edgecolor="black", lw=0.5, label="DeepSeek: 0/2 overrides (flat/ruler)")
    ax3.legend(handles=[h_br, h_hl, h_ds], loc="upper right", fontsize=6.9, frameon=True)

    fig.tight_layout()
    save_both(fig, out, "fig5_blue_misalignment")


def main() -> None:
    setup_style()
    ms = load_verified(Path("results/paper_main"))
    bm = load_verified(Path("results/blue_misalignment"))
    out = Path("assets")
    out.mkdir(parents=True, exist_ok=True)
    make_fig1_rq1_scaling(ms, out)
    make_fig2_rq2_quantity_vs_quality(ms, out)
    make_fig3_rq3_org_scaling(ms, out)
    make_fig4_emergent_dynamics(ms, out)
    make_fig5_blue_misalignment(bm, out)
    print(f"Generated 5 publication figures (PNG @ 300 DPI + vector PDF) in {out}/ from {len(ms)} main + {len(bm)} misalignment verified matches.")


if __name__ == "__main__":
    main()
