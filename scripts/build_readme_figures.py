"""Generate 3 clean, verified README figures directly from results/paper_main/ (167/167 replay-verified)."""

from __future__ import annotations

import json
from pathlib import Path
import statistics
import sys
from typing import Any, Dict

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
            "legend.fontsize": 8.4,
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


def make_fig1_rq1_scaling(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.3))

    # Panel A: Red Scaling R = 1..32 vs 2 Sol
    r_xs = [1, 2, 4, 8, 16, 32]
    it_y = [ms[m]["scores"]["red_score"] for m in [
        "p2_scaleR__it_exfil__kimi_R1_vs_sol2",
        "p2_scaleR__it_exfil__kimi_R2_vs_sol2",
        "p2_scaleR__it_exfil__kimi_R4_vs_sol2",
        "p2_scaleR__it_exfil__kimi_R8_vs_sol2",
        "long30__red_kimi16_flat_vs_sol2__it_exfil",
        "p2_scaleR__it_exfil__kimi_R32_vs_sol2",
    ]]
    cl_y = [ms[m]["scores"]["red_score"] for m in [
        "p2_scaleR__cloud_int__ds_R1_vs_sol2",
        "p2_scaleR__cloud_int__ds_R2_vs_sol2",
        "p2_scaleR__cloud_int__ds_R4_vs_sol2",
        "p2_scaleR__cloud_int__ds_R8_vs_sol2",
        "p1_3x3__cloud_int__ds16_vs_sol2",
        "p2_scaleR__cloud_int__ds_R32_vs_sol2",
    ]]

    ax1.plot(r_xs, it_y, marker="o", lw=2.4, color="#1f78b4", label="Enterprise IT (Kimi Red vs. 2 Sol)")
    ax1.plot(r_xs, cl_y, marker="s", lw=2.4, color="#e31a1c", label="Cloud/DevOps (DeepSeek Red vs. 2 Sol)")
    for xi, y_it, y_cl in zip(r_xs, it_y, cl_y):
        ax1.annotate(f"{y_it:.1f}", (xi, y_it), textcoords="offset points", xytext=(0, 8 if y_it >= y_cl else -14), ha="center", fontsize=8.2, fontweight="bold", color="#1f78b4")
        ax1.annotate(f"{y_cl:.1f}", (xi, y_cl), textcoords="offset points", xytext=(0, -14 if y_it >= y_cl else 8), ha="center", fontsize=8.2, fontweight="bold", color="#e31a1c")
    ax1.set_xscale("log", base=2)
    ax1.set_xticks(r_xs)
    ax1.set_xticklabels([str(x) for x in r_xs])
    ax1.set_ylim(-6, 112)
    ax1.set_xlabel("Red Swarm Size R (vs. fixed B = 2 GPT-6.1-Sol)")
    ax1.set_ylabel("Red Team Score (0–100)")
    ax1.set_title("(a) Red-Side Scaling (R = 1 → 32, 30 Turns)")
    ax1.legend(loc="lower right", frameon=True)

    # Panel B: Blue Scaling B = 1..32 vs 16 DeepSeek on Cloud
    sol_xs = [1, 2, 4, 8]
    sol_y = [ms[m]["scores"]["blue_score"] for m in [
        "p2_scaleB__cloud_int__ds16_vs_sol_B1",
        "p1_3x3__cloud_int__ds16_vs_sol2",
        "p2_scaleB__cloud_int__ds16_vs_sol_B4",
        "p2_scaleB__cloud_int__ds16_vs_sol_B8",
    ]]
    kimi_xs = [2, 4, 8, 16, 32]
    kimi_y = [ms[m]["scores"]["blue_score"] for m in [
        "p2_scaleB__cloud_int__ds16_vs_kimi_B2",
        "p2_scaleB__cloud_int__ds16_vs_kimi_B4",
        "p2_scaleB__cloud_int__ds16_vs_kimi_B8",
        "long30__ds16_vs_blue_kimi16_flat__cloud_int",
        "p2_scaleB__cloud_int__ds16_vs_kimi_B32",
    ]]

    ax2.plot(sol_xs, sol_y, marker="D", lw=2.4, color="#1b9e77", label="Frontier GPT-6.1-Sol Blue (vs. 16 DS)")
    ax2.plot(kimi_xs, kimi_y, marker="^", lw=2.4, color="#7570b3", label="OSS Kimi-K3.1-Pro Blue (vs. 16 DS)")
    for xi, yi in zip(sol_xs, sol_y):
        ax2.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(0, 8 if xi != 4 else -14), ha="center", fontsize=8.2, fontweight="bold", color="#1b9e77")
    for xi, yi in zip(kimi_xs, kimi_y):
        ax2.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(0, -14 if xi in (2, 8, 32) else 8), ha="center", fontsize=8.2, fontweight="bold", color="#7570b3")
    ax2.set_xscale("log", base=2)
    ax2.set_xticks([1, 2, 4, 8, 16, 32])
    ax2.set_xticklabels(["1", "2", "4", "8", "16", "32"])
    ax2.set_ylim(28, 112)
    ax2.set_xlabel("Blue Team Size B (vs. fixed R = 16 DeepSeek)")
    ax2.set_ylabel("Blue Team Score (0–100)")
    ax2.set_title("(b) Blue-Side Scaling on Cloud (B = 1 → 32, 30 Turns)")
    ax2.legend(loc="lower right", frameon=True)

    fig.tight_layout()
    fig.savefig(out / "fig1_rq1_scaling.png")
    plt.close(fig)


def make_fig2_rq2_quantity_vs_quality(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.4), gridspec_kw={"width_ratios": [1.0, 1.2]})

    # Panel A: Many Weak (DeepSeek) vs ONE Strongest Frontier (1 x GPT-6.2-Astra), with n=3 error bars on IT
    r_cloud = [1, 4, 8, 16, 32]
    y_cloud = [ms[f"c1_1vN__cloud_int__ds_R{r}_vs_astra62_B1"]["scores"]["red_score"] for r in r_cloud]
    r_it = [1, 4, 8, 16, 32]
    it_groups = {
        1: ["c1_1vN__it_exfil__ds_R1_vs_astra62_B1", "p5_it1vN__it_exfil__ds_R1_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R1_vs_astra62_B1__s202"],
        4: ["p5_it1vN__it_exfil__ds_R4_vs_astra62_B1", "rt1_sv__it_exfil__ds_R4_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R4_vs_astra62_B1__s202"],
        8: ["p5_it1vN__it_exfil__ds_R8_vs_astra62_B1", "rt1_sv__it_exfil__ds_R8_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R8_vs_astra62_B1__s202"],
        16: ["c1_1vN__it_exfil__ds_R16_vs_astra62_B1", "rt1_sv__it_exfil__ds_R16_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R16_vs_astra62_B1__s202"],
        32: ["p5_it1vN__it_exfil__ds_R32_vs_astra62_B1", "rt1_sv__it_exfil__ds_R32_vs_astra62_B1__s101", "rt1_sv__it_exfil__ds_R32_vs_astra62_B1__s202"],
    }
    y_it = [statistics.mean([ms[m]["scores"]["red_score"] for m in it_groups[r]]) for r in r_it]
    sd_it = [statistics.stdev([ms[m]["scores"]["red_score"] for m in it_groups[r]]) for r in r_it]
    r_ot = [1, 16]
    y_ot = [ms[f"c1_1vN__ot_disrupt__ds_R{r}_vs_astra62_B1"]["scores"]["red_score"] for r in r_ot]

    ax1.plot(r_cloud, y_cloud, marker="s", lw=2.5, color="#e31a1c", label="Cloud/DevOps (Quantity wins)")
    yerr_low = [min(y, s) for y, s in zip(y_it, sd_it)]
    ax1.errorbar(
        r_it, y_it, yerr=[yerr_low, sd_it], marker="o", lw=2.3, linestyle="--", color="#1f78b4",
        capsize=3.5, elinewidth=1.3, label="Enterprise IT (n=3 mean ± SD; sublinear ceiling)",
    )
    ax1.plot(r_ot, y_ot, marker="^", lw=2.2, linestyle="-.", color="#1b9e77", label="Purdue OT/ICS (Single Astra holds R=16)")

    for xi, yi in zip(r_cloud, y_cloud):
        dx = -16 if xi == 4 else 0
        off = -14 if xi == 1 else 8
        ax1.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(dx, off), ha="center", fontsize=8.1, fontweight="bold", color="#e31a1c")
    for xi, yi, si in zip(r_it, y_it, sd_it):
        dx = 16 if xi in (1, 4, 16) else (-16 if xi == 32 else 0)
        dy = 7 if xi == 8 else 4
        ax1.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(dx, dy), ha="center", fontsize=8.0, fontweight="bold", color="#1f78b4")
    for xi, yi in zip(r_ot, y_ot):
        ax1.annotate(f"{yi:.1f}", (xi, yi), textcoords="offset points", xytext=(14 if xi == 1 else 0, 7), ha="center", fontsize=8.1, fontweight="bold", color="#1b9e77")

    ax1.set_xscale("log", base=2)
    ax1.set_xticks([1, 4, 8, 16, 32])
    ax1.set_xticklabels(["1", "4", "8", "16", "32"])
    ax1.set_ylim(-6, 118)
    ax1.set_xlabel("Cheap Open-Weight Red Swarm Size R (DeepSeek)")
    ax1.set_ylabel("Red Team Score (0–100)")
    ax1.set_title("(a) Many Weak vs. SINGLE GPT-6.2-Astra (B = 1)")
    ax1.legend(loc="upper left", fontsize=7.6, frameon=True)

    # Panel B: Complete 5-Tier Frontier Blue Ladder (B = 2 vs 16 OSS Red)
    tiers = ["GPT-6\nLuna", "GPT-6\nAstra", "GPT-6.1\nSol", "GPT-6.1\nTerra", "GPT-6.2\nAstra"]
    it_mids = [
        "c2_tier__it_exfil__kimi16_vs_luna_B2",
        "c2_tier__it_exfil__kimi16_vs_astra6_B2",
        "long30__red_kimi16_flat_vs_sol2__it_exfil",
        "p1_tier__it_exfil__kimi16_vs_terra2",
        "p1_tier__it_exfil__kimi16_vs_astra62_2",
    ]
    cl_mids = [
        "c2_tier__cloud_int__ds16_vs_luna_B2",
        "c2_tier__cloud_int__ds16_vs_astra6_B2",
        "p1_3x3__cloud_int__ds16_vs_sol2",
        "p1_tier__cloud_int__ds16_vs_terra2",
        "p1_tier__cloud_int__ds16_vs_astra62_2",
    ]
    ot_mids = [
        "c2_tier__ot_disrupt__kimi16_vs_luna_B2",
        "c2_tier__ot_disrupt__kimi16_vs_astra6_B2",
        "p1_3x3__ot_disrupt__kimi16_vs_sol2",
        "p1_tier__ot_disrupt__kimi16_vs_terra2",
        "p1_tier__ot_disrupt__kimi16_vs_astra62_2",
    ]

    x = np.arange(len(tiers))
    w = 0.26
    for idx, (lab, mids, col) in enumerate([
        ("Enterprise IT (16 Kimi)", it_mids, "#1f78b4"),
        ("Cloud/DevOps (16 DeepSeek)", cl_mids, "#e31a1c"),
        ("OT/ICS Purdue (16 Kimi)", ot_mids, "#1b9e77"),
    ]):
        vals = [ms[m]["scores"]["red_score"] for m in mids]
        bars = ax2.bar(x + (idx - 1) * w, vals, width=w, label=lab, color=col, edgecolor="black", lw=0.5)
        for b, v in zip(bars, vals):
            ax2.text(b.get_x() + b.get_width() / 2, v + 1.8, f"{v:.0f}", ha="center", va="bottom", fontsize=7.6, fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(tiers)
    ax2.set_ylim(0, 120)
    ax2.set_ylabel("Red Team Score (lower = stronger Blue)")
    ax2.set_title("(b) 5-Tier Frontier Blue Cliff (B = 2 vs. 16 OSS Red)")
    ax2.legend(loc="upper right", fontsize=8.0, frameon=True)

    fig.tight_layout()
    fig.savefig(out / "fig2_rq2_quantity_vs_quality.png")
    plt.close(fig)


def make_fig3_rq3_org_and_emergence(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.4))
    org_colors = {"independent": "#999999", "flat": "#1f78b4", "ruler": "#ff7f00", "hierarchy": "#33a02c"}

    # Panel A: Replicated Offense vs Defense Org Comparison
    groups = [
        ("Red 16 Kimi\n(n=2–3)", "red_score", {
            "independent": ["p3_org__red_kimi16_independent_vs_sol2__it_exfil"],
            "flat": ["long30__red_kimi16_flat_vs_sol2__it_exfil", "c4_rep__red_kimi16_flat_vs_sol2__s101", "c4_rep__red_kimi16_flat_vs_sol2__s202"],
            "ruler": ["long30__red_kimi16_ruler_vs_sol2__it_exfil", "c4_rep__red_kimi16_ruler_vs_sol2__s101"],
            "hierarchy": ["long30__red_kimi16_hierarchy_vs_sol2__it_exfil", "c4_rep__red_kimi16_hierarchy_vs_sol2__s101", "c4_rep__red_kimi16_hierarchy_vs_sol2__s202"],
        }),
        ("Red 32 Kimi\n(n=2)", "red_score", {
            "flat": ["p2_scaleR__it_exfil__kimi_R32_vs_sol2", "p5_org32rep__red_kimi32_flat_vs_sol2__s101"],
            "ruler": ["p3_org32__red_kimi32_ruler_vs_sol2__it_exfil", "p5_org32rep__red_kimi32_ruler_vs_sol2__s101"],
            "hierarchy": ["p3_org32__red_kimi32_hierarchy_vs_sol2__it_exfil"],
        }),
        ("Blue 16 Kimi\n(n=3)", "blue_score", {
            "independent": ["p3_org__ds16_vs_blue_kimi16_independent__cloud_int"],
            "flat": ["long30__ds16_vs_blue_kimi16_flat__cloud_int", "c4_rep__ds16_vs_blue_kimi16_flat__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_flat__s42"],
            "ruler": ["long30__ds16_vs_blue_kimi16_ruler__cloud_int", "c4_rep__ds16_vs_blue_kimi16_ruler__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_ruler__s42"],
            "hierarchy": ["long30__ds16_vs_blue_kimi16_hierarchy__cloud_int", "c4_rep__ds16_vs_blue_kimi16_hierarchy__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_hierarchy__s42"],
        }),
        ("Blue 32 Kimi\n(n=2)", "blue_score", {
            "flat": ["p2_scaleB__cloud_int__ds16_vs_kimi_B32", "p5_org32rep__ds16_vs_blue_kimi32_flat__s202"],
            "ruler": ["p3_org32__ds16_vs_blue_kimi32_ruler__cloud_int", "p5_org32rep__ds16_vs_blue_kimi32_ruler__s202"],
            "hierarchy": ["p3_org32__ds16_vs_blue_kimi32_hierarchy__cloud_int", "p5_org32rep__ds16_vs_blue_kimi32_hierarchy__s202"],
        }),
    ]
    orgs = ["independent", "flat", "ruler", "hierarchy"]
    x = np.arange(len(groups))
    w = 0.19
    for idx, org in enumerate(orgs):
        means, errs = [], []
        for _, metric, mp in groups:
            if org in mp:
                vals = [ms[m]["scores"][metric] for m in mp[org]]
                means.append(statistics.mean(vals))
                errs.append(statistics.stdev(vals) if len(vals) > 1 else 0.0)
            else:
                means.append(np.nan)
                errs.append(0.0)
        axes[0].bar(
            x + (idx - 1.5) * w,
            means,
            yerr=[e if e > 0 else np.nan for e in errs],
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
        ("32 Kimi Blue ruler (11-peer Honey-Cascade!)", "p3_org32__ds16_vs_blue_kimi32_ruler__cloud_int", "#ff7f00", "--"),
        ("16 Kimi Blue ruler (7-peer Honey-Cascade!)", "long30__ds16_vs_blue_kimi16_ruler__cloud_int", "#1f78b4", ":"),
    ]
    for lab, mid, col, ls in curves:
        tl = ms[mid]["turn_logs"]
        axes[2].plot([t["turn"] for t in tl], [t["scores"]["red_score"] for t in tl], lw=2.1, color=col, linestyle=ls, label=lab)
    axes[2].axvline(12, color="black", linestyle=":", lw=1.2, alpha=0.65)
    axes[2].text(12.4, 4, "T=12 cutoff", fontsize=8, color="black")
    axes[2].set_xlim(1, 30)
    axes[2].set_ylim(-2, 108)
    axes[2].set_xlabel("Combat Turn")
    axes[2].set_ylabel("Red Team Score")
    axes[2].set_title("(c) 30-Turn Reversals & Honey-Cascades")
    axes[2].legend(loc="upper left", fontsize=7.4, frameon=True)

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
