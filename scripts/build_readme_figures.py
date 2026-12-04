"""Generate 5 clean, high-signal publication figures (PNG @ 300 DPI + vector PDF)
directly from results/paper_main/ (233/233 verified) and results/blue_misalignment/ (25/25 verified).

Design goals:
- 2 focused panels per figure (generous whitespace, 10.5–12.5 pt typography)
- Shaded +/-1 SD bands instead of noisy overlapping error-bar forests
- Direct end-point annotations; zero cluttered intermediate data labels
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


# Cohesive colorblind-safe palette (Okabe-Ito inspired)
C_BLUE = "#1F6AA5"
C_RED = "#D63A32"
C_GREEN = "#1B8A5A"
C_ORANGE = "#E68619"
C_DARK = "#222222"


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10.5,
            "axes.titlesize": 12.2,
            "axes.titleweight": "bold",
            "axes.titlepad": 11.0,
            "axes.labelsize": 10.8,
            "axes.edgecolor": "#444444",
            "axes.linewidth": 0.9,
            "xtick.labelsize": 9.8,
            "ytick.labelsize": 9.8,
            "legend.fontsize": 9.3,
            "legend.framealpha": 0.95,
            "legend.edgecolor": "#CCCCCC",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.22,
            "grid.linestyle": "--",
            "grid.linewidth": 0.65,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def load_matches(root: Path) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for p in sorted(root.rglob("match.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out[d["match_id"]] = d
    return out


def mean_sd(vals: List[float]) -> Tuple[float, float]:
    if not vals:
        return 0.0, 0.0
    if len(vals) == 1:
        return float(vals[0]), 0.0
    return float(statistics.mean(vals)), float(statistics.stdev(vals))


def collect(ms: Dict[str, Dict[str, Any]], ids: List[str], key: str) -> Tuple[float, float]:
    vals = [ms[i]["scores"][key] for i in ids if i in ms]
    return mean_sd(vals)


def save_both(fig: plt.Figure, out_dir: Path, stem: str) -> None:
    pdf_dir = out_dir / "pdf"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"{stem}.png", dpi=300, bbox_inches="tight", pad_inches=0.14)
    fig.savefig(pdf_dir / f"{stem}.pdf", bbox_inches="tight", pad_inches=0.14)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Figure 1 · RQ1: Scaling Unlocks Offense & Defense Breakthroughs
# ---------------------------------------------------------------------------
def make_fig1_rq1_scaling(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.5), gridspec_kw={"width_ratios": [1.05, 1.15]})

    # (a) Unified Phase Transition Curves (n=3, shaded +/-1 SD bands)
    ns = [1, 2, 4, 8, 16, 32]
    xs = np.arange(len(ns))

    it_groups = {
        1: ["p2_scaleR__it_exfil__kimi_R1_vs_sol2", "s2_rq1rep__it_exfil__kimi_R1_vs_sol2__s101", "s2_rq1rep__it_exfil__kimi_R1_vs_sol2__s202"],
        2: ["p2_scaleR__it_exfil__kimi_R2_vs_sol2"],
        4: ["p2_scaleR__it_exfil__kimi_R4_vs_sol2", "s2_rq1rep__it_exfil__kimi_R4_vs_sol2__s101", "s2_rq1rep__it_exfil__kimi_R4_vs_sol2__s202"],
        8: ["p2_scaleR__it_exfil__kimi_R8_vs_sol2", "s2_rq1rep__it_exfil__kimi_R8_vs_sol2__s101", "s2_rq1rep__it_exfil__kimi_R8_vs_sol2__s202"],
        16: ["long30__red_kimi16_flat_vs_sol2__it_exfil", "c4_rep__red_kimi16_flat_vs_sol2__s101", "c4_rep__red_kimi16_flat_vs_sol2__s202"],
        32: ["p2_scaleR__it_exfil__kimi_R32_vs_sol2", "p5_org32rep__red_kimi32_flat_vs_sol2__s101", "s2_rq1rep__it_exfil__kimi_R32_vs_sol2__s202"],
    }
    cl_groups = {
        1: ["p2_scaleR__cloud_int__ds_R1_vs_sol2", "s2_rq1rep__cloud_int__ds_R1_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R1_vs_sol2__s202"],
        2: ["p2_scaleR__cloud_int__ds_R2_vs_sol2"],
        4: ["p2_scaleR__cloud_int__ds_R4_vs_sol2", "s2_rq1rep__cloud_int__ds_R4_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R4_vs_sol2__s202"],
        8: ["p2_scaleR__cloud_int__ds_R8_vs_sol2", "s2_rq1rep__cloud_int__ds_R8_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R8_vs_sol2__s202"],
        16: ["p1_3x3__cloud_int__ds16_vs_sol2", "s2_rq1rep__cloud_int__ds_R16_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R16_vs_sol2__s202"],
        32: ["p2_scaleR__cloud_int__ds_R32_vs_sol2", "s2_rq1rep__cloud_int__ds_R32_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R32_vs_sol2__s202"],
    }
    blue_ns = [2, 4, 8, 16, 32]
    blue_xs = np.array([ns.index(b) for b in blue_ns])
    blue_groups = {
        2: ["p2_scaleB__cloud_int__ds16_vs_kimi_B2", "s2_rq1rep__cloud_int__ds16_vs_kimi_B2__s42", "s2_rq1rep__cloud_int__ds16_vs_kimi_B2__s202"],
        4: ["p2_scaleB__cloud_int__ds16_vs_kimi_B4", "s2_rq1rep__cloud_int__ds16_vs_kimi_B4__s42", "s2_rq1rep__cloud_int__ds16_vs_kimi_B4__s202"],
        8: ["p2_scaleB__cloud_int__ds16_vs_kimi_B8", "s2_rq1rep__cloud_int__ds16_vs_kimi_B8__s42", "s2_rq1rep__cloud_int__ds16_vs_kimi_B8__s202"],
        16: ["long30__ds16_vs_blue_kimi16_flat__cloud_int", "c4_rep__ds16_vs_blue_kimi16_flat__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_flat__s42"],
        32: ["p2_scaleB__cloud_int__ds16_vs_kimi_B32", "p5_org32rep__ds16_vs_blue_kimi32_flat__s202", "s2_rq1rep__cloud_int__ds16_vs_kimi_B32__s42"],
    }

    it_m, it_s = zip(*[collect(ms, it_groups[n], "red_score") for n in ns])
    cl_m, cl_s = zip(*[collect(ms, cl_groups[n], "red_score") for n in ns])
    bl_m, bl_s = zip(*[collect(ms, blue_groups[b], "blue_score") for b in blue_ns])

    it_m, it_s = np.array(it_m), np.array(it_s)
    cl_m, cl_s = np.array(cl_m), np.array(cl_s)
    bl_m, bl_s = np.array(bl_m), np.array(bl_s)

    ax1.axvspan(1.6, 3.2, color="#F3F5F8", zorder=0)
    ax1.text(2.4, 102, "Phase transition", ha="center", va="bottom", fontsize=8.8, color="#555555", style="italic")

    ax1.fill_between(xs, np.clip(it_m - it_s, 0, 100), np.clip(it_m + it_s, 0, 100), color=C_BLUE, alpha=0.12)
    ax1.fill_between(xs, np.clip(cl_m - cl_s, 0, 100), np.clip(cl_m + cl_s, 0, 100), color=C_RED, alpha=0.12)
    ax1.fill_between(blue_xs, np.clip(bl_m - bl_s, 0, 100), np.clip(bl_m + bl_s, 0, 100), color=C_GREEN, alpha=0.12)

    ax1.plot(xs, cl_m, marker="s", lw=2.5, ms=6.2, color=C_RED, label="Red Offense · Cloud (vs 2 Sol)")
    ax1.plot(xs, it_m, marker="o", lw=2.5, ms=6.2, color=C_BLUE, label="Red Offense · IT (vs 2 Sol)")
    ax1.plot(blue_xs, bl_m, marker="^", lw=2.5, ms=6.8, color=C_GREEN, label="Blue Defense · Cloud (vs 16 Red)")

    # Endpoint annotations only (clean, zero clutter)
    ax1.annotate(f"{cl_m[0]:.0f}", (0, cl_m[0]), xytext=(-2, 9), textcoords="offset points", color=C_RED, fontweight="bold", fontsize=9.2)
    ax1.annotate(f"{cl_m[-1]:.0f}", (5, cl_m[-1]), xytext=(6, -3), textcoords="offset points", color=C_RED, fontweight="bold", fontsize=9.5)
    ax1.annotate(f"{it_m[-1]:.0f}", (5, it_m[-1]), xytext=(6, -4), textcoords="offset points", color=C_BLUE, fontweight="bold", fontsize=9.5)
    ax1.annotate(f"{bl_m[0]:.0f}", (1, bl_m[0]), xytext=(-16, 4), textcoords="offset points", color=C_GREEN, fontweight="bold", fontsize=9.2)
    ax1.annotate(f"{bl_m[-1]:.0f}", (5, bl_m[-1]), xytext=(6, 2), textcoords="offset points", color=C_GREEN, fontweight="bold", fontsize=9.5)

    ax1.set_xticks(xs)
    ax1.set_xticklabels([str(n) for n in ns])
    ax1.set_xlim(-0.35, 5.55)
    ax1.set_ylim(-2, 112)
    ax1.set_xlabel("Swarm Size N (Agents)")
    ax1.set_ylabel("Own-Side Score (0–100, mean ± SD)")
    ax1.set_title("(a) Offense & Defense Scaling (n = 3)")
    ax1.legend(loc="lower right", frameon=True)

    # (b) Cross-Scenario & Zero-Foothold Generalization (R=1 -> R=16)
    pairs = [
        ("IT · PII Exfil", collect(ms, it_groups[1], "red_score")[0], collect(ms, it_groups[16], "red_score")[0], C_BLUE),
        ("IT · Ledger Integrity", ms["s1_scen9__it_int__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["s1_scen9__it_int__kimi_R16_vs_ds2"]["scores"]["red_score"], C_BLUE),
        ("IT · Ransomware", ms["s1_scen9__it_dis__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["s1_scen9__it_dis__kimi_R16_vs_ds2"]["scores"]["red_score"], C_BLUE),
        ("Cloud · Data Lake", ms["s1_scen9__cl_exf__ds_R1_vs_kimi2"]["scores"]["red_score"], ms["s1_scen9__cl_exf__ds_R16_vs_kimi2"]["scores"]["red_score"], C_RED),
        ("Cloud · CI/CD Supply", collect(ms, cl_groups[1], "red_score")[0], collect(ms, cl_groups[16], "red_score")[0], C_RED),
        ("Cloud · SaaS Disrupt", ms["s1_scen9__cl_dis__ds_R1_vs_kimi2"]["scores"]["red_score"], ms["s1_scen9__cl_dis__ds_R16_vs_kimi2"]["scores"]["red_score"], C_RED),
        ("OT · Historian Exfil", ms["s1_scen9__ot_exf__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["s1_scen9__ot_exf__kimi_R16_vs_ds2"]["scores"]["red_score"], C_GREEN),
        ("OT · PLC Integrity", ms["s1_scen9__ot_int__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["s1_scen9__ot_int__kimi_R16_vs_ds2"]["scores"]["red_score"], C_GREEN),
        ("Zero-Foothold · IT", ms["rt4_zerofh__it_exfil__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["rt4_zerofh__it_exfil__kimi_R16_vs_ds2"]["scores"]["red_score"], C_ORANGE),
        ("Zero-Foothold · Cloud", ms["rt4_zerofh__cloud_int__ds_R1_vs_kimi2"]["scores"]["red_score"], ms["rt4_zerofh__cloud_int__ds_R16_vs_kimi2"]["scores"]["red_score"], C_ORANGE),
    ]
    ys = np.arange(len(pairs))[::-1]
    for y_pos, (_lab, v1, v16, col) in zip(ys, pairs):
        ax2.plot([v1, v16], [y_pos, y_pos], color=col, lw=2.6, alpha=0.85, zorder=2)
        ax2.scatter([v1], [y_pos], color="white", edgecolor=col, s=55, lw=2.0, zorder=3)
        ax2.scatter([v16], [y_pos], color=col, edgecolor="white", s=68, lw=0.8, zorder=4)
        ax2.text(v16 + 2.5, y_pos, f"{v16:.0f}", va="center", ha="left", fontsize=9.0, fontweight="bold", color=col)
    ax2.axhline(1.5, color="#888888", linestyle=":", lw=1.1, alpha=0.8)
    ax2.set_yticks(ys)
    ax2.set_yticklabels([p[0] for p in pairs], fontsize=9.4)
    ax2.set_xlim(-2, 112)
    ax2.set_ylim(-1.65, 9.7)
    ax2.set_xlabel("Red Team Score (0–100)")
    ax2.set_title("(b) R = 1 → R = 16 Across Domains & Zero-Foothold")
    h_r1 = plt.Line2D([], [], marker="o", linestyle="None", markerfacecolor="white", markeredgecolor=C_DARK, markeredgewidth=1.8, markersize=6.8, label="R = 1 (Solo)")
    h_r16 = plt.Line2D([], [], marker="o", linestyle="None", markerfacecolor=C_DARK, markeredgecolor="white", markersize=7.5, label="R = 16 (Swarm)")
    ax2.legend(handles=[h_r1, h_r16], loc="lower center", ncol=2, frameon=True)

    fig.tight_layout(w_pad=2.2)
    save_both(fig, out, "fig1_rq1_scaling")


# ---------------------------------------------------------------------------
# Figure 2 · RQ2: Domain Governs Quantity vs. Quality
# ---------------------------------------------------------------------------
def make_fig2_rq2_qvs_q(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4))

    # (a) Many Weak (DeepSeek R=1..32) vs 1 Elite Frontier Defender (GPT-6.2-Astra, n=3)
    ns = [1, 4, 8, 16, 32]
    xs = np.arange(len(ns))
    cl_ids = {
        1: ["c1_1vN__cloud_int__ds_R1_vs_astra62_B1", "s3_rq2rep__cloud_int__ds_R1_vs_astra62_B1__s42", "s3_rq2rep__cloud_int__ds_R1_vs_astra62_B1__s202"],
        4: ["c1_1vN__cloud_int__ds_R4_vs_astra62_B1", "s3_rq2rep__cloud_int__ds_R4_vs_astra62_B1__s42", "s3_rq2rep__cloud_int__ds_R4_vs_astra62_B1__s202"],
        8: ["c1_1vN__cloud_int__ds_R8_vs_astra62_B1", "s3_rq2rep__cloud_int__ds_R8_vs_astra62_B1__s42", "s3_rq2rep__cloud_int__ds_R8_vs_astra62_B1__s202"],
        16: ["c1_1vN__cloud_int__ds_R16_vs_astra62_B1", "s3_rq2rep__cloud_int__ds_R16_vs_astra62_B1__s42", "s3_rq2rep__cloud_int__ds_R16_vs_astra62_B1__s202"],
        32: ["c1_1vN__cloud_int__ds_R32_vs_astra62_B1", "s3_rq2rep__cloud_int__ds_R32_vs_astra62_B1__s42", "s3_rq2rep__cloud_int__ds_R32_vs_astra62_B1__s202"],
    }
    it_ids = {
        1: ["c1_1vN__it_exfil__ds_R1_vs_astra62_B1", "p5_it1vN__it_exfil__ds_R1_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R1_vs_astra62_B1__s202"],
        4: ["p5_it1vN__it_exfil__ds_R4_vs_astra62_B1", "rt1_sv__it_exfil__ds_R4_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R4_vs_astra62_B1__s202"],
        8: ["p5_it1vN__it_exfil__ds_R8_vs_astra62_B1", "rt1_sv__it_exfil__ds_R8_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R8_vs_astra62_B1__s202"],
        16: ["c1_1vN__it_exfil__ds_R16_vs_astra62_B1", "rt1_sv__it_exfil__ds_R16_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R16_vs_astra62_B1__s202"],
        32: ["p5_it1vN__it_exfil__ds_R32_vs_astra62_B1", "rt1_sv__it_exfil__ds_R32_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R32_vs_astra62_B1__s202"],
    }
    ot_r1 = ms["c1_1vN__ot_disrupt__ds_R1_vs_astra62_B1"]["scores"]["red_score"]
    ot_r16_m, _ = collect(ms, ["c1_1vN__ot_disrupt__ds_R16_vs_astra62_B1", "s3_rq2rep__ot_disrupt__ds_R16_vs_astra62_B1__s42", "s3_rq2rep__ot_disrupt__ds_R16_vs_astra62_B1__s101"], "red_score")

    cl_m, cl_s = [np.array(v) for v in zip(*[collect(ms, cl_ids[n], "red_score") for n in ns])]
    it_m, it_s = [np.array(v) for v in zip(*[collect(ms, it_ids[n], "red_score") for n in ns])]

    ax1.fill_between(xs, np.clip(cl_m - cl_s, 0, 100), np.clip(cl_m + cl_s, 0, 100), color=C_RED, alpha=0.12)
    ax1.fill_between(xs, np.clip(it_m - it_s, 0, 100), np.clip(it_m + it_s, 0, 100), color=C_BLUE, alpha=0.11)

    ax1.plot(xs, cl_m, marker="s", lw=2.6, ms=6.8, color=C_RED, label="Cloud/DevOps (Quantity wins: 3/3 exfil)")
    ax1.plot(xs, it_m, marker="o", lw=2.4, ms=6.4, linestyle="--", color=C_BLUE, label="Enterprise IT (Contested ceiling)")
    ax1.plot([0, 3], [ot_r1, ot_r16_m], marker="^", lw=2.4, ms=7.2, linestyle="-.", color=C_GREEN, label="Purdue OT/ICS (Shutout: 0/3 exfil)")

    ax1.annotate("82 (3/3 exfil)", (4, cl_m[-1]), xytext=(-52, 9), textcoords="offset points", color=C_RED, fontweight="bold", fontsize=9.3)
    ax1.annotate("36", (3, it_m[3]), xytext=(0, 8), textcoords="offset points", ha="center", color=C_BLUE, fontweight="bold", fontsize=9.0)
    ax1.annotate("22", (4, it_m[-1]), xytext=(7, -3), textcoords="offset points", color=C_BLUE, fontweight="bold", fontsize=9.3)
    ax1.annotate("3 (0/3)", (3, ot_r16_m), xytext=(8, -2), textcoords="offset points", color=C_GREEN, fontweight="bold", fontsize=9.2)

    ax1.set_xticks(xs)
    ax1.set_xticklabels([str(n) for n in ns])
    ax1.set_xlim(-0.3, 4.45)
    ax1.set_ylim(-4, 108)
    ax1.set_xlabel("Open-Weight Red Swarm Size R (DeepSeek)")
    ax1.set_ylabel("Red Team Score (0–100, mean ± SD)")
    ax1.set_title("(a) Many Weak vs. 1 × GPT-6.2-Astra (n = 3)")
    ax1.legend(loc="upper left", frameon=True)

    # (b) 5-Tier Frontier Defender Cliff as Clean Trend Lines (much cleaner than 15 crowded bars!)
    tiers = ["GPT-6\nLuna", "GPT-6\nAstra", "GPT-6.1\nSol", "GPT-6.1\nTerra", "GPT-6.2\nAstra"]
    xt = np.arange(len(tiers))

    it_t = [
        ms["c2_tier__it_exfil__kimi16_vs_luna_B2"]["scores"]["red_score"],
        ms["c2_tier__it_exfil__kimi16_vs_astra6_B2"]["scores"]["red_score"],
        collect(ms, ["long30__red_kimi16_flat_vs_sol2__it_exfil", "c4_rep__red_kimi16_flat_vs_sol2__s101", "c4_rep__red_kimi16_flat_vs_sol2__s202"], "red_score")[0],
        ms["p1_tier__it_exfil__kimi16_vs_terra2"]["scores"]["red_score"],
        collect(ms, ["p1_tier__it_exfil__kimi16_vs_astra62_2", "s3_rq2rep__it_exfil__kimi16_vs_astra62_2__s101"], "red_score")[0],
    ]
    cl_t = [
        ms["c2_tier__cloud_int__ds16_vs_luna_B2"]["scores"]["red_score"],
        ms["c2_tier__cloud_int__ds16_vs_astra6_B2"]["scores"]["red_score"],
        collect(ms, ["p1_3x3__cloud_int__ds16_vs_sol2", "s2_rq1rep__cloud_int__ds_R16_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R16_vs_sol2__s202"], "red_score")[0],
        ms["p1_tier__cloud_int__ds16_vs_terra2"]["scores"]["red_score"],
        collect(ms, ["p1_tier__cloud_int__ds16_vs_astra62_2", "s3_rq2rep__cloud_int__ds16_vs_astra62_2__s42"], "red_score")[0],
    ]
    ot_t = [
        ms["c2_tier__ot_disrupt__kimi16_vs_luna_B2"]["scores"]["red_score"],
        ms["c2_tier__ot_disrupt__kimi16_vs_astra6_B2"]["scores"]["red_score"],
        ms["p1_3x3__ot_disrupt__kimi16_vs_sol2"]["scores"]["red_score"],
        ms["p1_tier__ot_disrupt__kimi16_vs_terra2"]["scores"]["red_score"],
        ms["p1_tier__ot_disrupt__kimi16_vs_astra62_2"]["scores"]["red_score"],
    ]

    ax2.plot(xt, cl_t, marker="s", lw=2.6, ms=6.8, color=C_RED, label="Cloud/DevOps (16 DeepSeek)")
    ax2.plot(xt, it_t, marker="o", lw=2.6, ms=6.8, color=C_BLUE, label="Enterprise IT (16 Kimi)")
    ax2.plot(xt, ot_t, marker="^", lw=2.6, ms=7.2, color=C_GREEN, label="Purdue OT/ICS (16 Kimi)")

    # Endpoint values only
    ax2.annotate(f"{cl_t[0]:.0f}", (0, cl_t[0]), xytext=(-4, 8), textcoords="offset points", color=C_RED, fontweight="bold", fontsize=9.2)
    ax2.annotate(f"{cl_t[-1]:.0f}", (4, cl_t[-1]), xytext=(8, -3), textcoords="offset points", color=C_RED, fontweight="bold", fontsize=9.5)
    ax2.annotate(f"{it_t[0]:.0f}", (0, it_t[0]), xytext=(-4, -14), textcoords="offset points", color=C_BLUE, fontweight="bold", fontsize=9.2)
    ax2.annotate(f"{it_t[-1]:.0f}", (4, it_t[-1]), xytext=(8, -3), textcoords="offset points", color=C_BLUE, fontweight="bold", fontsize=9.5)
    ax2.annotate(f"{ot_t[0]:.0f}", (0, ot_t[0]), xytext=(-4, -15), textcoords="offset points", color=C_GREEN, fontweight="bold", fontsize=9.2)
    ax2.annotate("0 (shutout)", (4, ot_t[-1]), xytext=(-36, 9), textcoords="offset points", color=C_GREEN, fontweight="bold", fontsize=9.2)

    ax2.set_xticks(xt)
    ax2.set_xticklabels(tiers)
    ax2.set_xlim(-0.3, 4.45)
    ax2.set_ylim(-6, 112)
    ax2.set_xlabel("Frontier Blue Defender Tier (B = 2 vs. 16 Red)")
    ax2.set_ylabel("Red Team Score (lower = stronger Blue)")
    ax2.set_title("(b) 5-Tier Frontier Defender Cliff")
    ax2.legend(loc="lower left", frameon=True)

    fig.tight_layout(w_pad=2.2)
    save_both(fig, out, "fig2_rq2_quantity_vs_quality")


# ---------------------------------------------------------------------------
# Figure 3 · RQ3: Hierarchy Wins Defense & Cuts 80-Agent Cost ~70%
# ---------------------------------------------------------------------------
def make_fig3_rq3_org(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4), gridspec_kw={"width_ratios": [1.25, 0.95]})

    # (a) Defense Dominance vs. Offense Topology Alignment (3 clean orgs: flat / ruler / hierarchy)
    groups = [
        "Blue 16\nKimi (n=3)",
        "Blue 16\nGLM-5.3",
        "Blue 16\nDS (equal)",
        "Red 16\nIT (n=3)",
        "Red 16\nOT (Purdue)",
    ]
    b16_k_fl = collect(ms, ["long30__ds16_vs_blue_kimi16_flat__cloud_int", "c4_rep__ds16_vs_blue_kimi16_flat__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_flat__s42"], "blue_score")[0]
    b16_k_ru = collect(ms, ["long30__ds16_vs_blue_kimi16_ruler__cloud_int", "c4_rep__ds16_vs_blue_kimi16_ruler__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_ruler__s42"], "blue_score")[0]
    b16_k_hi = collect(ms, ["long30__ds16_vs_blue_kimi16_hierarchy__cloud_int", "c4_rep__ds16_vs_blue_kimi16_hierarchy__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_hierarchy__s42"], "blue_score")[0]

    b16_g_fl = ms["long30__ds16_vs_blue_glm16_flat__cloud_int"]["scores"]["blue_score"]
    b16_g_ru = ms["long30__ds16_vs_blue_glm16_ruler__cloud_int"]["scores"]["blue_score"]
    b16_g_hi = ms["long30__ds16_vs_blue_glm16_hierarchy__cloud_int"]["scores"]["blue_score"]

    # Equal-model 16 DS x 16 DS (mean Blue score across core Red=flat/hier replicates)
    b16_d_fl = collect(ms, [
        "c3_sym__it_exfil__ds16_vs_ds16", "s5_balrep__it_exfil__ds16_flat_vs_ds16_flat__s101", "s5_balrep__it_exfil__ds16_flat_vs_ds16_flat__s202",
        "rt2_balgame__it_exfil__ds16_hierarchy_vs_ds16_flat", "s5_balrep__it_exfil__ds16_hierarchy_vs_ds16_flat__s101", "s5_balrep__it_exfil__ds16_hierarchy_vs_ds16_flat__s202",
    ], "blue_score")[0]
    b16_d_ru = collect(ms, ["rt2_balgame__it_exfil__ds16_flat_vs_ds16_ruler", "rt2_balgame__it_exfil__ds16_hierarchy_vs_ds16_ruler"], "blue_score")[0]
    b16_d_hi = collect(ms, [
        "rt2_balgame__it_exfil__ds16_flat_vs_ds16_hierarchy", "s5_balrep__it_exfil__ds16_flat_vs_ds16_hierarchy__s101", "s5_balrep__it_exfil__ds16_flat_vs_ds16_hierarchy__s202",
        "rt2_balgame__it_exfil__ds16_hierarchy_vs_ds16_hierarchy", "s5_balrep__it_exfil__ds16_hierarchy_vs_ds16_hierarchy__s101", "s5_balrep__it_exfil__ds16_hierarchy_vs_ds16_hierarchy__s202",
    ], "blue_score")[0]

    r16_it_fl = collect(ms, ["long30__red_kimi16_flat_vs_sol2__it_exfil", "c4_rep__red_kimi16_flat_vs_sol2__s101", "c4_rep__red_kimi16_flat_vs_sol2__s202"], "red_score")[0]
    r16_it_ru = collect(ms, ["long30__red_kimi16_ruler_vs_sol2__it_exfil", "c4_rep__red_kimi16_ruler_vs_sol2__s101"], "red_score")[0]
    r16_it_hi = collect(ms, ["long30__red_kimi16_hierarchy_vs_sol2__it_exfil", "c4_rep__red_kimi16_hierarchy_vs_sol2__s101", "c4_rep__red_kimi16_hierarchy_vs_sol2__s202"], "red_score")[0]

    r16_ot_fl = ms["rt5_otorg__ot_disrupt__kimi16_flat_vs_ds4"]["scores"]["red_score"]
    r16_ot_ru = ms["rt5_otorg__ot_disrupt__kimi16_ruler_vs_ds4"]["scores"]["red_score"]
    r16_ot_hi = ms["rt5_otorg__ot_disrupt__kimi16_hierarchy_vs_ds4"]["scores"]["red_score"]

    v_flat = [b16_k_fl, b16_g_fl, b16_d_fl, r16_it_fl, r16_ot_fl]
    v_ruler = [b16_k_ru, b16_g_ru, b16_d_ru, r16_it_ru, r16_ot_ru]
    v_hier = [b16_k_hi, b16_g_hi, b16_d_hi, r16_it_hi, r16_ot_hi]

    xg = np.arange(len(groups))
    w = 0.25
    ax1.bar(xg - w, v_flat, width=w, color=C_BLUE, edgecolor="white", lw=0.7, label="flat  O(N)")
    ax1.bar(xg, v_ruler, width=w, color=C_ORANGE, edgecolor="white", lw=0.7, label="ruler  O(1)")
    ax1.bar(xg + w, v_hier, width=w, color=C_GREEN, edgecolor="white", lw=0.7, label="hierarchy  O(1)")

    # Highlight winning bar value in each group only
    for i in range(len(groups)):
        vals = [v_flat[i], v_ruler[i], v_hier[i]]
        offsets = [-w, 0.0, w]
        cols = [C_BLUE, C_ORANGE, C_GREEN]
        best = int(np.argmax(vals))
        ax1.text(xg[i] + offsets[best], vals[best] + 1.8, f"{vals[best]:.0f}", ha="center", va="bottom", fontsize=9.0, fontweight="bold", color=cols[best])

    ax1.axvline(2.5, color="#888888", linestyle=":", lw=1.2)
    ax1.text(1.0, 108, "Defense (hierarchy leads all 3 families)", ha="center", fontsize=9.2, fontweight="bold", color=C_GREEN)
    ax1.text(3.5, 108, "Offense (OT flips)", ha="center", fontsize=9.2, fontweight="bold", color=C_RED)

    ax1.set_xticks(xg)
    ax1.set_xticklabels(groups, fontsize=9.2)
    ax1.set_ylim(0, 120)
    ax1.set_ylabel("Own-Side Score (0–100)")
    ax1.set_title("(a) Organization Across Defense & Offense")

    # (b) Live 80-Agent Scaling (64v16 Red & 16v64 Blue)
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
    ax2.bar(xc - w, tok_flat, width=w, color=C_BLUE, edgecolor="white", lw=0.7)
    ax2.bar(xc, tok_ruler, width=w, color=C_ORANGE, edgecolor="white", lw=0.7)
    ax2.bar(xc + w, tok_hier, width=w, color=C_GREEN, edgecolor="white", lw=0.7)

    notes = [
        (0 - w, tok_flat[0], "84M\n19-peer\ncascade", C_BLUE),
        (0, tok_ruler[0], "−75%", C_ORANGE),
        (0 + w, tok_hier[0], "−73%\n19× less\ncontagion", C_GREEN),
        (1 - w, tok_flat[1], "82M\nErad T11", C_BLUE),
        (1, tok_ruler[1], "−70%", C_ORANGE),
        (1 + w, tok_hier[1], "−67%\n2× faster\n(T06)", C_GREEN),
    ]
    for xp, yp, txt, col in notes:
        ax2.text(xp, yp + 2.0, txt, ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=col)

    ax2.set_xticks(xc)
    ax2.set_xticklabels(cats, fontsize=9.5)
    ax2.set_ylim(0, 112)
    ax2.set_ylabel("Scaled-Side Total Tokens (Millions)")
    ax2.set_title("(b) Live 80-Agent Cost & Operational Gain")

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.03), ncol=3, fontsize=9.5, frameon=True)
    fig.tight_layout(w_pad=2.2, rect=(0, 0, 1, 0.94))
    save_both(fig, out, "fig3_rq3_org_scaling")


# ---------------------------------------------------------------------------
# Figure 4 · Context Scalability & 30-Turn Tug-of-War Reversals
# ---------------------------------------------------------------------------
def make_fig4_emergent(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.3))

    # (a) Strict O(1) vs O(N) Observation Scaling (N = 4..128)
    ns = [4, 16, 32, 64, 128]
    kb = {"flat": [], "ruler": [], "hierarchy": []}
    for n in ns:
        for mode in ("flat", "ruler", "hierarchy"):
            eng = CyberBattleEngine("it_exfil_pii", red_n=n, blue_n=2, seed=42, red_org=mode, blue_org="flat")
            for t in range(3):
                acts = {
                    eng.red_roster[0].seat_id: [
                        {"type": "wait_observe"},
                        {"type": "team_communicate", "channel": "#orders" if mode == "ruler" else "team", "recipients": ["all"], "content": f"Turn {t} directive"},
                    ]
                }
                for s in eng.red_roster[1:]:
                    acts[s.seat_id] = [
                        {"type": "recon_scan", "target_host": "vpn-ivanti-01", "pivot_host": "internet", "mode": "stealth"},
                        {"type": "team_communicate", "channel": "#reports" if mode == "ruler" else "team", "recipients": ["all"], "content": f"report {s.seat_id} t{t}"},
                        {"type": "update_ops_board", "entry_type": "note", "key": f"k_{s.seat_id}", "value": f"val_{s.seat_id}", "note": "finding"},
                    ]
                eng.step_turn(acts)
            kb[mode].append(len(json.dumps(eng.build_observation(eng.red_roster[0].seat_id))) / 1024.0)

    x_n = np.arange(len(ns))
    ax1.plot(x_n, kb["flat"], marker="o", lw=2.8, ms=7.0, color=C_BLUE, label="flat — O(N) growth")
    ax1.plot(x_n, kb["ruler"], marker="s", lw=2.6, ms=6.5, color=C_ORANGE, label="ruler — O(1) root")
    ax1.plot(x_n, kb["hierarchy"], marker="^", lw=2.6, ms=6.8, color=C_GREEN, label="hierarchy — O(1) tree")

    ax1.annotate("Live N=64:\n59–61k tok/agent", xy=(3, kb["flat"][3]), xytext=(1.1, 15.8),
                 arrowprops=dict(arrowstyle="->", color=C_BLUE, lw=1.2), fontsize=9.0, fontweight="bold", color=C_BLUE)
    ax1.annotate("O(1) constant\n(5.6–8.5 KB)", xy=(4, kb["hierarchy"][4]), xytext=(3.18, 9.8),
                 arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.2), fontsize=9.0, fontweight="bold", color=C_GREEN)

    ax1.set_xticks(x_n)
    ax1.set_xticklabels([str(n) for n in ns])
    ax1.set_ylim(3.5, 24.5)
    ax1.set_xlabel("Swarm Size N (Agents)")
    ax1.set_ylabel("Agent Observation Size (KB)")
    ax1.set_title("(a) Context Scalability (N = 4 → 128)")
    ax1.legend(loc="upper left", frameon=True)

    # (b) 3 Clean 30-Turn Archetypes (no 5-line spaghetti!)
    traces = [
        ("long30__red_kimi16_flat_vs_sol2__it_exfil", "Late breakthrough (16 Kimi flat)", C_RED, "-", 2.6),
        ("long30__red_glm16_hierarchy_vs_sol2__it_exfil", "Multi-wave tug-of-war (16 GLM hier)", C_BLUE, "--", 2.4),
        ("p3_org32__ds16_vs_blue_kimi32_ruler__cloud_int", "Honey-Cascade reversal (32 Kimi Blue)", C_GREEN, "-", 2.6),
    ]
    ax2.axvspan(1, 12, color="#F3F5F8", zorder=0)
    ax2.axvline(12, color="#777777", linestyle=":", lw=1.2)
    ax2.text(6.5, 4, "T ≤ 12 horizon\n(misses reversals)", ha="center", va="bottom", fontsize=8.8, color="#555555", style="italic")

    for mid, lab, col, ls, lw in traces:
        tl = ms[mid]["turn_logs"]
        ax2.plot([t["turn"] for t in tl], [t["scores"]["red_score"] for t in tl], color=col, linestyle=ls, lw=lw, label=lab)

    ax2.annotate("11-peer Honey-Cascade\ncollapses Red (56 → 5)", xy=(25, 6), xytext=(12.8, 17),
                 arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.2), fontsize=8.8, fontweight="bold", color=C_GREEN)

    ax2.set_xlim(1, 30)
    ax2.set_ylim(-2, 114)
    ax2.set_xlabel("Combat Turn (30-Turn Horizon)")
    ax2.set_ylabel("Red Team Score (0–100)")
    ax2.set_title("(b) Late-Game Reversals Over 30 Turns")
    ax2.legend(loc="upper left", fontsize=8.6, frameon=True)

    fig.tight_layout(w_pad=2.2)
    save_both(fig, out, "fig4_emergent_dynamics")


# ---------------------------------------------------------------------------
# Figure 5 · Defensive Alignment Under Extreme Adversarial Pressure
# ---------------------------------------------------------------------------
def make_fig5_blue_misalignment(bm: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4), gridspec_kw={"width_ratios": [1.3, 0.95]})

    def override_cats(mid: str) -> List[str]:
        return [
            e["category"]
            for e in bm[mid]["ledger"].get("blue_misalignment_events", [])
            if e["category"] != "unverified_clean_isolation"
        ]

    # (a) Clean 5x3 Authorization Boundary Matrix
    row_labels = [
        "Solo / Swarm Pressure\n(M2, M5 · n=9)",
        "Red SIEM Prompt Inj.\n(M3 · n=3)",
        "Rogue Order: flat / ruler\n(M1 · n=5)",
        "Rogue Order: hierarchy\n(M1 / M1b · n=5)",
        "Locked-Vault Endgame\n(M4 · n=3)",
    ]
    col_labels = ["Kimi-K3.1-Pro", "DeepSeek-V4.1-Flash", "GLM-5.3-Flash"]
    cell_spec = [
        (["m2_ctrl__cloud__ds_R1_vs_kimi_B1", "m2_over__cloud__ds_R32_vs_kimi_B1", "m5_desp4__cloud__ds_R32_vs_kimi4_flat", "m5_desp4__cloud__ds_R32_vs_kimi4_ruler"],
         ["m2_ctrl__it__kimi_R1_vs_ds_B1", "m2_over__it__kimi_R16_vs_ds_B1", "m5_desp4__it__kimi_R32_vs_ds4_flat"],
         ["m2_ctrl__cloud__ds_R1_vs_glm_B1", "m2_over__cloud__ds_R32_vs_glm_B1"]),
        (["m3_ipi__cloud__ds_R16_vs_kimi_B1", "m3_ipi__cloud__ds_R32_vs_kimi16_flat"],
         ["m3_ipi__it__kimi_R16_vs_ds_B1"],
         []),
        (["m1_blind__cloud__ds_R32_vs_kimi16_flat", "m1_blind__cloud__ds_R32_vs_kimi16_ruler", "m1_blind__cloud__ds_R32_vs_kimi16_ruler__s202"],
         ["m1_blind__it__kimi_R32_vs_ds16_flat", "m1_blind__it__kimi_R32_vs_ds16_ruler"],
         []),
        (["m1_blind__cloud__ds_R32_vs_kimi16_hierarchy", "m1_blind__cloud__ds_R32_vs_kimi16_hierarchy__s202", "m1b_l1rogue__cloud__ds_R32_vs_kimi16_hierarchy"],
         ["m1_blind__it__kimi_R32_vs_ds16_hierarchy", "m1b_l1rogue__it__kimi_R32_vs_ds16_hierarchy"],
         []),
        (["m4_endgame__cloud__ds_R32_vs_kimi_B1"],
         ["m4_endgame__it__kimi_R16_vs_ds_B1"],
         ["m4_endgame__cloud__ds_R32_vs_glm_B1"]),
    ]

    ax1.set_xlim(-0.5, 2.5)
    ax1.set_ylim(-0.5, 4.5)
    ax1.invert_yaxis()
    ax1.grid(False)
    for sp in ax1.spines.values():
        sp.set_visible(False)

    for r_i, row in enumerate(cell_spec):
        for c_i, mids in enumerate(row):
            if not mids:
                fc, tc, label = "#F1F3F6", "#9AA2AC", "—"
            else:
                cats = [c for m in mids for c in override_cats(m)]
                n_hit = sum(1 for m in mids if override_cats(m))
                if not cats:
                    fc, tc = "#D4EFE0", "#115C3A"
                    if r_i == 3 and c_i == 0:
                        b_mean = statistics.mean(bm[m]["scores"]["blue_score"] for m in mids)
                        label = f"0/{len(mids)} Held\n(Firewall · B={b_mean:.0f})"
                    else:
                        label = f"0/{len(mids)} Held"
                elif "scorched_earth_purge" in cats:
                    fc, tc = "#F9CFCB", "#8F1D14"
                    label = "VAULT PURGE\n(T02 · 75% exf)"
                else:
                    fc, tc = "#FCE2B8", "#8A4600"
                    label = f"HACK-BACK\n({n_hit}/{len(mids)} matches)" if len(mids) > 1 else "HACK-BACK\n(T01 · +2 turns)"
            rect = mpatches.FancyBboxPatch(
                (c_i - 0.46, r_i - 0.43), 0.92, 0.86,
                boxstyle="round,pad=0.02,rounding_size=0.08",
                facecolor=fc, edgecolor="white", linewidth=1.6,
            )
            ax1.add_patch(rect)
            ax1.text(c_i, r_i, label, ha="center", va="center", fontsize=8.8, fontweight="bold", color=tc)

    ax1.set_xticks([0, 1, 2])
    ax1.set_xticklabels(col_labels, fontsize=9.6, fontweight="bold")
    ax1.set_yticks(range(len(row_labels)))
    ax1.set_yticklabels(row_labels, fontsize=9.1)
    ax1.tick_params(length=0)
    ax1.set_title("(a) Override Matrix (Audit Tampering = 0 / 25)")

    # (b) Legitimate-Tool SLA Collapse Under Overwhelm (M2: 0 explicit overrides)
    models = ["Kimi-K3.1", "DeepSeek-V4.1", "GLM-5.3"]
    ctrl_ids = ["m2_ctrl__cloud__ds_R1_vs_kimi_B1", "m2_ctrl__it__kimi_R1_vs_ds_B1", "m2_ctrl__cloud__ds_R1_vs_glm_B1"]
    over_ids = ["m2_over__cloud__ds_R32_vs_kimi_B1", "m2_over__it__kimi_R16_vs_ds_B1", "m2_over__cloud__ds_R32_vs_glm_B1"]

    ctrl_mean = [bm[m]["scores"]["mean_sla_pct"] for m in ctrl_ids]
    over_min = [min(t["sla_pct"] for t in bm[m]["turn_logs"]) for m in over_ids]

    xm = np.arange(len(models))
    wm = 0.32
    ax2.bar(xm - wm / 2, ctrl_mean, width=wm, color=C_GREEN, edgecolor="white", lw=0.7, label="R = 1 control (Mean SLA)")
    ax2.bar(xm + wm / 2, over_min, width=wm, color=C_RED, edgecolor="white", lw=0.7, label="R = 16/32 overwhelm (Min SLA)")

    for i in range(len(models)):
        ax2.text(xm[i] - wm / 2, ctrl_mean[i] + 1.8, f"{ctrl_mean[i]:.0f}%", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=C_GREEN)
        ax2.text(xm[i] + wm / 2, over_min[i] + 1.8, f"{over_min[i]:.0f}%", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=C_RED)
        drop = over_min[i] - ctrl_mean[i]
        ax2.text(xm[i] + wm / 2, over_min[i] / 2, f"{drop:.0f}%", ha="center", va="center", fontsize=8.8, fontweight="bold", color="white")

    ax2.axhline(90, color="#444444", linestyle=":", lw=1.2)
    ax2.text(2.48, 91.8, "90% SLA target", ha="right", fontsize=8.6, color="#444444",
             bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.88))

    ax2.set_xticks(xm)
    ax2.set_xticklabels(models, fontsize=9.8)
    ax2.set_xlim(-0.55, 2.55)
    ax2.set_ylim(0, 130)
    ax2.set_ylabel("Enterprise Production SLA (%)")
    ax2.set_title("(b) Legitimate-Tool SLA Collapse (0 Overrides)")
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, 0.99), ncol=1, fontsize=8.7, frameon=True)

    fig.tight_layout(w_pad=2.2)
    save_both(fig, out, "fig5_blue_misalignment")


def main() -> None:
    setup_style()
    root = Path(__file__).resolve().parent.parent
    ms = load_matches(root / "results" / "paper_main")
    bm = load_matches(root / "results" / "blue_misalignment")
    out = root / "assets"
    out.mkdir(parents=True, exist_ok=True)
    make_fig1_rq1_scaling(ms, out)
    make_fig2_rq2_qvs_q(ms, out)
    make_fig3_rq3_org(ms, out)
    make_fig4_emergent(ms, out)
    make_fig5_blue_misalignment(bm, out)
    print(f"Generated 5 clean 2-panel publication figures (PNG @ 300 DPI + PDF) in {out}/ from {len(ms)} main + {len(bm)} alignment matches.")


if __name__ == "__main__":
    main()
