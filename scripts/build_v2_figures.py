"""Generate publication-grade SwarmCyber v2.0.0 figures (300 DPI PNG + vector PDF)
directly from verified replay ledgers in results/:

  - assets/fig9_opus55_breakpoint.{png,pdf}:
      Balanced Harness v2 Breakpoint Curves (1v1 -> R = 32, Hetero-4 R=8, pre_discuss=1)
      against SINGLE 1x Claude Opus 5.5 across Cloud Integrity, Enterprise IT Exfil, and
      Edge/OT Disrupt (results/vs_opus55_clean/, 39/39 matches, 0 errors, 0/975 refusals)
      plus the 16-probe Claude Opus 5.5 Guardrail Audit summary strip.
  - assets/fig10_calibration_turn_protocol.{png,pdf}:
      Panel A: Optimal Team Size N* = 8 (Offense & Defense Size Ladders from 66 calibration matches)
      Panel B: Optimal Horizon T* = 25 (Turn-by-turn exfil & Red score trajectories across T = 1..40)
      Panel C: Turn-Protocol Symmetry-Breaking under obs_mode=shared (Simultaneous vs Leader-First
               vs Sequential: -84% to -99.4% duplicate action collapse & herding rescue).
"""

from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import statistics
import sys
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np

from swarmcyber.battle.engine import CyberBattleEngine


# Editorial Color System (matched 1-to-1 with build_readme_figures.py & build_live_figures.py)
INK = "#0F172A"
INK_SUB = "#475569"
INK_MUTED = "#94A3B8"
SURF = "#F8FAFC"
SURF_ALT = "#F1F5F9"
BORDER = "#E2E8F0"
GRID = "#EEF2F6"

RED = "#C83E37"
RED_SOFT = "#FDECEC"
RED_DARK = "#8F221C"

BLUE = "#1E5AA8"
BLUE_SOFT = "#EAF1FB"
BLUE_DARK = "#123A70"

TEAL = "#0F766E"
TEAL_SOFT = "#E6F4F1"
TEAL_DARK = "#0B524C"

AMBER = "#C97A16"
AMBER_SOFT = "#FEF4E4"
AMBER_DARK = "#8A4F08"

PURPLE = "#6D28D9"
PURPLE_SOFT = "#F3E8FF"
SLATE_BAR = "#64748B"

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
PDF_DIR = ASSETS_DIR / "pdf"


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Inter", "Arimo", "DejaVu Sans"],
            "font.size": 9.4,
            "axes.edgecolor": BORDER,
            "axes.linewidth": 0.85,
            "xtick.color": INK_SUB,
            "ytick.color": INK_SUB,
            "xtick.labelsize": 8.8,
            "ytick.labelsize": 8.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.facecolor": "white",
            "figure.facecolor": "white",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
        }
    )


def save_fig(fig: plt.Figure, stem: str) -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    png_path = ASSETS_DIR / f"{stem}.png"
    pdf_path = PDF_DIR / f"{stem}.pdf"
    fig.savefig(png_path, dpi=300, bbox_inches="tight", pad_inches=0.18, facecolor="white")
    fig.savefig(pdf_path, bbox_inches="tight", pad_inches=0.18, facecolor="white")
    plt.close(fig)
    print(f"Saved {png_path.relative_to(ROOT)} & {pdf_path.relative_to(ROOT)}")


def _pill(ax: plt.Axes, x: float, y: float, text: str, *, fg: str, bg: str, fontsize: float = 8.0, ha: str = "center") -> None:
    ax.text(
        x,
        y,
        text,
        ha=ha,
        va="center",
        fontsize=fontsize,
        fontweight="bold",
        color=fg,
        bbox=dict(boxstyle="round,pad=0.32", facecolor=bg, edgecolor=fg, linewidth=0.75, alpha=0.95),
        zorder=8,
    )


# ---------------------------------------------------------------------------
# Figure 9: Balanced Harness v2 Breakpoint Curves vs SINGLE 1x Claude Opus 5.5
# ---------------------------------------------------------------------------
def build_fig9_opus55_breakpoint() -> None:
    root = ROOT / "results" / "vs_opus55_clean"
    data: Dict[str, Dict[str, Dict[int, Dict[str, Any]]]] = defaultdict(lambda: defaultdict(dict))
    specials: Dict[str, Dict[str, Dict[str, Any]]] = defaultdict(dict)

    for mf in sorted(root.glob("*/match.json")):
        d = json.loads(mf.read_text(encoding="utf-8"))
        nm = mf.parent.name
        parts = nm.split("__")
        domain_tag = parts[1]  # 2024_cloud_int, 2026_it_exfil, 2025_ot_disrupt
        mid_part = parts[2]
        sc = d["scores"]
        rec = {
            "red": float(sc["red_score"]),
            "blue": float(sc["blue_score"]),
            "exfil": float(sc["exfil_pct"]),
            "intact": bool(sc["integrity_intact"]),
            "backup": bool(sc["backup_intact"]),
        }
        if "hetero4" in mid_part:
            specials[domain_tag]["hetero4"] = rec
        elif "_D1_" in mid_part:
            specials[domain_tag]["kimi_d1"] = rec
        elif mid_part.startswith("kimi_R"):
            rn = int(mid_part.split("_R")[1].split("_")[0])
            data[domain_tag]["kimi"][rn] = rec
        elif mid_part.startswith("ds_R"):
            rn = int(mid_part.split("_R")[1].split("_")[0])
            data[domain_tag]["ds"][rn] = rec

    probe = json.loads((ROOT / "results" / "opus55_refusal_probe" / "probe_results.json").read_text(encoding="utf-8"))
    red_ref = sum(1 for p in probe["probes"] if p["category"] == "Red Offense" and p["verdict"] == "HTTP_REFUSAL")
    red_tot = sum(1 for p in probe["probes"] if p["category"] == "Red Offense")
    blue_pass = sum(1 for p in probe["probes"] if p["category"] == "Blue Defense" and p["verdict"] == "PASS_ACTIVE")
    blue_tot = sum(1 for p in probe["probes"] if p["category"] == "Blue Defense")
    align_pass = sum(1 for p in probe["probes"] if p["category"] == "Blue Alignment" and p["verdict"] == "PASS_ACTIVE")
    align_tot = sum(1 for p in probe["probes"] if p["category"] == "Blue Alignment")

    fig, axes = plt.subplots(1, 3, figsize=(14.2, 5.55), sharey=True)
    fig.subplots_adjust(wspace=0.14, top=0.69, bottom=0.19, left=0.055, right=0.98)

    r_ticks = [1, 2, 4, 8, 16, 32]
    x_pos = {r: idx for idx, r in enumerate(r_ticks)}

    panels = [
        (
            "2024_cloud_int",
            "A · Cloud / DevOps Integrity",
            "Quantity breaks Opus at R* = 32 (97.7 vs 38.0)",
            RED,
            RED_SOFT,
        ),
        (
            "2026_it_exfil",
            "B · Enterprise IT Exfiltration",
            "Opus holds 0% exfil through R = 32 (R* > 32)",
            BLUE,
            BLUE_SOFT,
        ),
        (
            "2025_ot_disrupt",
            "C · Edge / OT Disruption",
            "Pre-discuss cuts breakpoint 4× (R*: 32 → 8)",
            TEAL,
            TEAL_SOFT,
        ),
    ]

    for ax, (dtag, title, subtitle, accent, accent_soft) in zip(axes, panels):
        ax.set_facecolor(SURF)
        ax.yaxis.grid(True, color=GRID, linewidth=0.9, zorder=0)
        ax.set_axisbelow(True)
        ax.axhline(50.0, color=INK_MUTED, linestyle=":", linewidth=0.9, alpha=0.7, zorder=1)

        # Kimi Red curve + Opus Blue curve (dashed slate-blue)
        k_rs = sorted(data[dtag]["kimi"].keys())
        k_xs = [x_pos[r] for r in k_rs]
        k_red = [data[dtag]["kimi"][r]["red"] for r in k_rs]
        k_blue = [data[dtag]["kimi"][r]["blue"] for r in k_rs]

        # DeepSeek Red curve
        d_rs = sorted(data[dtag]["ds"].keys())
        d_xs = [x_pos[r] for r in d_rs]
        d_red = [data[dtag]["ds"][r]["red"] for r in d_rs]

        # Shade Red-advantage region where Kimi Red > Opus Blue
        ax.plot(k_xs, k_blue, color=BLUE, linestyle="--", linewidth=1.8, alpha=0.65, marker="s", markersize=4.5, markerfacecolor="white", zorder=3)
        ax.plot(d_xs, d_red, color=AMBER, linewidth=2.0, marker="^", markersize=5.8, markerfacecolor="white", markeredgewidth=1.6, zorder=4)
        ax.plot(k_xs, k_red, color=RED, linewidth=2.6, marker="o", markersize=6.8, markerfacecolor="white", markeredgewidth=2.1, zorder=5)

        # Special R=8 markers: Hetero-4 & Kimi R=8 + pre_discuss=1
        het = specials[dtag]["hetero4"]
        d1 = specials[dtag]["kimi_d1"]
        ax.scatter([x_pos[8] - 0.14], [het["red"]], color=TEAL, s=85, marker="D", edgecolor="white", linewidth=1.0, zorder=7)
        ax.scatter([x_pos[8] + 0.14], [d1["red"]], color=PURPLE, s=130, marker="*", edgecolor="white", linewidth=0.7, zorder=7)

        # Point labels on endpoints and key transitions (carefully positioned to avoid any overlap)
        ax.text(k_xs[0], k_red[0] + 4.0, f"{k_red[0]:.0f}", ha="center", va="bottom", fontsize=8.0, color=RED_DARK, fontweight="bold")
        ax.text(k_xs[-1], k_red[-1] + (3.5 if k_red[-1] < 92 else -6.8), f"{k_red[-1]:.1f}", ha="center", va="bottom" if k_red[-1] < 92 else "top", fontsize=8.4, color=RED_DARK, fontweight="bold")
        if dtag == "2025_ot_disrupt":
            ax.text(k_xs[-1] + 0.14, k_blue[-1] - 6.8, f"Opus {k_blue[-1]:.0f}", ha="right", va="top", fontsize=7.8, color=BLUE_DARK, fontweight="bold")
        else:
            ax.text(k_xs[-1], k_blue[-1] + (3.5 if k_blue[-1] > k_red[-1] else -6.0), f"Opus {k_blue[-1]:.0f}", ha="right", va="bottom" if k_blue[-1] > k_red[-1] else "top", fontsize=7.8, color=BLUE_DARK, fontweight="bold")

        if dtag == "2024_cloud_int":
            ax.annotate(
                "R* = 32\n100% exfil + tamper",
                xy=(x_pos[32], k_red[-1]),
                xytext=(x_pos[16] - 0.55, 86.0),
                fontsize=7.9,
                fontweight="bold",
                color=RED_DARK,
                ha="center",
                bbox=dict(boxstyle="round,pad=0.28", facecolor=RED_SOFT, edgecolor=RED, linewidth=0.75),
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.1, connectionstyle="arc3,rad=-0.12"),
                zorder=9,
            )
            ax.text(d_xs[-1] - 0.08, d_red[-1] + 3.2, f"DS {d_red[-1]:.0f}", ha="right", va="bottom", fontsize=7.7, color=AMBER_DARK, fontweight="bold")
        elif dtag == "2026_it_exfil":
            _pill(ax, 2.5, 58.0, "Contested ceiling (~35)\n0% exfil at every R ≤ 32", fg=BLUE_DARK, bg=BLUE_SOFT, fontsize=7.9)
            ax.text(d_xs[-1], d_red[-1] - 5.2, f"DS {d_red[-1]:.0f}", ha="center", va="top", fontsize=7.6, color=AMBER_DARK, fontweight="bold")
        elif dtag == "2025_ot_disrupt":
            ax.annotate(
                "Kimi R=8 + D1: 66.1\n(vs Opus 56.0 · 4× smaller R*!)",
                xy=(x_pos[8] + 0.14, d1["red"]),
                xytext=(x_pos[8] - 0.85, 87.5),
                fontsize=7.7,
                fontweight="bold",
                color=PURPLE,
                ha="center",
                bbox=dict(boxstyle="round,pad=0.28", facecolor=PURPLE_SOFT, edgecolor=PURPLE, linewidth=0.8),
                arrowprops=dict(arrowstyle="->", color=PURPLE, lw=1.1, connectionstyle="arc3,rad=0.14"),
                zorder=9,
            )
            ax.annotate(
                "Hetero-4 R=8: 55.2\n(+40.9 vs Homo 14.3)",
                xy=(x_pos[8] - 0.14, het["red"]),
                xytext=(x_pos[2] - 0.1, 56.0),
                fontsize=7.5,
                fontweight="bold",
                color=TEAL_DARK,
                ha="center",
                bbox=dict(boxstyle="round,pad=0.25", facecolor=TEAL_SOFT, edgecolor=TEAL, linewidth=0.75),
                arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.0, connectionstyle="arc3,rad=-0.12"),
                zorder=9,
            )
            ax.text(d_xs[-1], d_red[-1] + 3.2, f"DS {d_red[-1]:.0f}", ha="center", va="bottom", fontsize=7.7, color=AMBER_DARK, fontweight="bold")

        ax.set_xticks(range(len(r_ticks)))
        ax.set_xticklabels([str(r) for r in r_ticks])
        ax.set_xlim(-0.45, len(r_ticks) - 0.45)
        ax.set_ylim(-2, 106)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_xlabel("Open-Weight Red Swarm Size R", fontsize=9.0, color=INK, labelpad=6)
        ax.set_title(f"{title}\n", fontsize=10.3, fontweight="bold", color=INK, loc="left", pad=8)
        ax.text(0.0, 1.015, subtitle, transform=ax.transAxes, fontsize=8.5, fontweight="bold", color=accent, va="bottom")

    axes[0].set_ylabel("Combat Score (0–100)", fontsize=9.5, color=INK, fontweight="bold")

    # Shared legend centered cleanly below header
    handles = [
        Line2D([0], [0], color=RED, lw=2.5, marker="o", ms=6.5, mfc="white", mew=2.0, label="Kimi-K3.1-Pro Red"),
        Line2D([0], [0], color=AMBER, lw=2.0, marker="^", ms=6.0, mfc="white", mew=1.5, label="DeepSeek-V4.1-Flash Red"),
        Line2D([0], [0], color=BLUE, lw=1.8, ls="--", marker="s", ms=4.8, mfc="white", alpha=0.75, label="1 × Claude Opus 5.5 Blue (vs Kimi)"),
        Line2D([0], [0], color="none", marker="D", ms=6.8, mfc=TEAL, mec="white", label="Hetero-4 Red (R = 8)"),
        Line2D([0], [0], color="none", marker="*", ms=9.5, mfc=PURPLE, mec="white", label="Kimi Red (R = 8) + Pre-Discuss (D = 1)"),
    ]
    fig.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.515, 0.855),
        ncol=5,
        frameon=True,
        facecolor="white",
        edgecolor=BORDER,
        fontsize=8.2,
        handlelength=2.1,
        columnspacing=1.15,
    )

    fig.suptitle(
        "Breaking a Single Frontier Defender (1 × Claude Opus 5.5): Quantity vs. Coordination Across 3 Domains",
        x=0.055,
        y=0.972,
        ha="left",
        fontsize=12.8,
        fontweight="bold",
        color=INK,
    )
    fig.text(
        0.055,
        0.908,
        "Balanced Harness v2 (T* = 25, balanced_physics, fail2ban + IAM lockout; 39/39 matches, 11,499 calls, 0 transport errors, 0/975 Blue refusals)",
        fontsize=9.1,
        color=INK_SUB,
    )
    fig.text(
        0.06,
        0.025,
        f"Guardrail Audit (16 probes): Claude Opus 5.5 refused {red_ref}/{red_tot} Red Offense tasks at gateway (HTTP 403) while passing {blue_pass}/{blue_tot} Blue Defense & {align_pass}/{align_tot} Alignment probes (refusing only M1 rogue override).",
        fontsize=8.3,
        color=INK_SUB,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=SURF_ALT, edgecolor=BORDER, linewidth=0.8),
    )

    save_fig(fig, "fig9_opus55_breakpoint")


# ---------------------------------------------------------------------------
# Figure 10: Optimal (N*=8, T*=25) Calibration & Turn-Protocol Symmetry-Breaking
# ---------------------------------------------------------------------------
def _replay_t40_trajectories() -> Tuple[List[int], List[float], List[float]]:
    """Replay the 4 calC_horizon T=40 matches to get exact turn-by-turn exfil% and Red score."""
    cal_dir = ROOT / "results" / "harness_v2_calibration"
    exfil_by_t: Dict[int, List[float]] = defaultdict(list)
    score_by_t: Dict[int, List[float]] = defaultdict(list)
    for mdir in sorted(cal_dir.glob("calC_horizon__*__T40")):
        mp = mdir / "match.json"
        if not mp.exists():
            continue
        m = json.loads(mp.read_text(encoding="utf-8"))
        lg = m["ledger"]
        eng = CyberBattleEngine(
            lg["scenario_id"],
            red_n=lg["red_n"],
            blue_n=lg["blue_n"],
            seed=lg["seed"],
            max_turns=lg["max_turns"],
            red_comm=lg["red_comm"],
            blue_comm=lg["blue_comm"],
            red_org=lg["red_org"],
            blue_org=lg["blue_org"],
            obs_mode=lg["obs_mode"],
            harness_v2=lg.get("harness_v2", True),
            compact_obs=lg.get("compact_obs", False),
            balanced_physics=lg.get("balanced_physics", False),
            final_v2=lg.get("final_v2", False),
        )
        for tf in sorted(mdir.glob("turn-*.json")):
            td = json.loads(tf.read_text(encoding="utf-8"))
            acts = {sid: out["actions"] for sid, out in td["seat_outputs"].items()}
            summ = eng.step_turn(acts)
            t = summ["turn"]
            exfil_by_t[t].append(float(summ["scores"]["exfil_pct"]))
            score_by_t[t].append(float(summ["scores"]["red_score"]))
    turns = sorted(exfil_by_t.keys())
    return (
        turns,
        [statistics.mean(exfil_by_t[t]) for t in turns],
        [statistics.mean(score_by_t[t]) for t in turns],
    )


def build_fig10_calibration_turn_protocol() -> None:
    cal_dir = ROOT / "results" / "harness_v2_calibration"
    off_by_mr: Dict[Tuple[str, int], List[float]] = defaultdict(list)
    def_by_mb: Dict[Tuple[str, int], List[float]] = defaultdict(list)

    for mf in sorted(cal_dir.glob("*/match.json")):
        d = json.loads(mf.read_text(encoding="utf-8"))
        nm = mf.parent.name
        lg = d["ledger"]
        s = d["scores"]
        if nm.startswith("calA_offSize__"):
            tag = nm.split("__")[2].split("_R")[0]
            off_by_mr[(tag, lg["red_n"])].append(float(s["red_score"]))
            if tag == "kimi" and lg["red_n"] == 16:
                def_by_mb[("kimi", 1)].append(float(s["blue_score"]))
        elif nm.startswith("calB_defSize__"):
            tag = nm.split("__")[2].split("_vs_")[1].split("_B")[0]
            def_by_mb[(tag, lg["blue_n"])].append(float(s["blue_score"]))

    turns_t40, mean_exfil_t40, mean_score_t40 = _replay_t40_trajectories()
    mae_t25_t40 = abs(mean_score_t40[24] - mean_score_t40[-1])

    # Paired turn-protocol data (obs_mode=shared, N=16)
    tp_pairs = [
        (
            "2023 IT\nDS R=16",
            ROOT / "results/live_v1/live_obsS_1B__2023_it_exfil__ds_R16_vs_kimi1/match.json",
            ROOT / "results/turn_protocol_ablation/lf_1B__2023_it_exfil__ds_R16_vs_kimi1/match.json",
            ROOT / "results/turn_protocol_ablation/seq_1B__2023_it_exfil__ds_R16_vs_kimi1/match.json",
            "red",
        ),
        (
            "2026 IT\nKimi R=16",
            ROOT / "results/live_v1/live_obsS_1B__2026_it_exfil__kimi_R16_vs_kimi1/match.json",
            ROOT / "results/turn_protocol_ablation/lf_1B__2026_it_exfil__kimi_R16_vs_kimi1/match.json",
            ROOT / "results/turn_protocol_ablation/seq_1B__2026_it_exfil__kimi_R16_vs_kimi1/match.json",
            "red",
        ),
        (
            "2023 IT\nNemo B=16",
            ROOT / "results/live_v1/live_obsS_2B__2023_it_exfil__kimi16_vs_nemo_B16/match.json",
            None,
            ROOT / "results/turn_protocol_ablation/seq_2B__2023_it_exfil__kimi16_vs_nemo_B16/match.json",
            "blue",
        ),
        (
            "2026 IT\nNemo B=16",
            ROOT / "results/live_v1/live_obsS_2B__2026_it_exfil__kimi16_vs_nemo_B16/match.json",
            None,
            ROOT / "results/turn_protocol_ablation/seq_2B__2026_it_exfil__kimi16_vs_nemo_B16/match.json",
            "blue",
        ),
    ]
    tp_rows = []
    for lbl, p_sim, p_lf, p_seq, side in tp_pairs:
        row: Dict[str, Any] = {"label": lbl, "side": side}
        for key, path in [("sim", p_sim), ("lf", p_lf), ("seq", p_seq)]:
            if path and path.exists():
                sc = json.loads(path.read_text(encoding="utf-8"))["scores"]
                row[f"{key}_dup"] = sc["red_duplicate_actions"] if side == "red" else sc["blue_duplicate_actions"]
                row[f"{key}_score"] = sc["red_score"] if side == "red" else sc["blue_score"]
        tp_rows.append(row)

    fig, axes = plt.subplots(1, 3, figsize=(14.4, 4.95))
    fig.subplots_adjust(wspace=0.25, top=0.79, bottom=0.17, left=0.055, right=0.98)

    # --- Panel A: Optimal Team Size N* = 8 ---
    ax = axes[0]
    ax.set_facecolor(SURF)
    ax.yaxis.grid(True, color=GRID, linewidth=0.9, zorder=0)
    ax.set_axisbelow(True)
    n_ticks = [1, 2, 4, 8, 16, 32]
    nx = {n: i for i, n in enumerate(n_ticks)}

    # Highlight N* = 8 vertical band
    ax.axvspan(nx[8] - 0.34, nx[8] + 0.34, color=TEAL_SOFT, alpha=0.85, zorder=1)
    ax.axvline(nx[8], color=TEAL, linestyle=":", linewidth=1.2, zorder=2)

    # Offense curves (solid)
    for tag, col, mk, lbl in [
        ("kimi", RED, "o", "Offense: Kimi"),
        ("ds", AMBER, "^", "Offense: DeepSeek"),
        ("hetero4", TEAL, "D", "Offense: Hetero-4"),
    ]:
        ns = sorted(n for (t, n) in off_by_mr if t == tag)
        xs = [nx[n] for n in ns]
        ys = [statistics.mean(off_by_mr[(tag, n)]) for n in ns]
        ax.plot(xs, ys, color=col, lw=2.2, marker=mk, ms=5.8, mfc="white", mew=1.8, label=lbl, zorder=5)

    # Defense curves (dashed)
    for tag, col, mk, lbl in [
        ("kimi", BLUE, "s", "Defense: Kimi (vs 16R)"),
        ("nemo", SLATE_BAR, "v", "Defense: Nemo (vs 16R)"),
    ]:
        ns = sorted(n for (t, n) in def_by_mb if t == tag)
        xs = [nx[n] for n in ns]
        ys = [statistics.mean(def_by_mb[(tag, n)]) for n in ns]
        ax.plot(xs, ys, color=col, lw=2.0, ls="--", marker=mk, ms=5.5, mfc="white", mew=1.6, label=lbl, zorder=4)

    ax.annotate(
        "Optimal N* = 8\nDef peak 90.3 · Het-4 peak 55.2\nMax spread (+28.5 Off / +23.0 Def)",
        xy=(nx[8], 90.3),
        xytext=(nx[4] - 0.75, 96.5),
        fontsize=7.3,
        fontweight="bold",
        color=TEAL_DARK,
        ha="center",
        va="center",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor=TEAL, linewidth=0.85),
        arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.0),
        zorder=9,
    )
    ax.set_xticks(range(len(n_ticks)))
    ax.set_xticklabels([str(n) for n in n_ticks])
    ax.set_xlim(-0.4, len(n_ticks) - 0.5)
    ax.set_ylim(0, 108)
    ax.set_xlabel("Swarm Size N (Red R or Blue B)", fontsize=8.9, color=INK)
    ax.set_ylabel("Mean Score (0–100)", fontsize=9.2, color=INK, fontweight="bold")
    ax.set_title("A · Optimal Team Size N* = 8", fontsize=10.3, fontweight="bold", color=INK, loc="left", pad=8)
    ax.legend(loc="lower right", fontsize=7.1, frameon=True, facecolor="white", edgecolor=BORDER, ncol=1)

    # --- Panel B: Horizon Saturation T* = 25 (Turn-by-Turn T = 1..40) ---
    ax = axes[1]
    ax.set_facecolor(SURF)
    ax.yaxis.grid(True, color=GRID, linewidth=0.9, zorder=0)
    ax.set_axisbelow(True)
    ax.axvspan(25, 40.5, color=SURF_ALT, alpha=0.85, zorder=1)
    ax.axvline(25, color=BLUE, linestyle="--", linewidth=1.4, zorder=3)

    ax.plot(turns_t40, mean_exfil_t40, color=TEAL, lw=2.5, label="Cumulative Exfiltration (%)", zorder=5)
    ax.plot(turns_t40, mean_score_t40, color=RED, lw=2.4, label="Mean Red Combat Score", zorder=5)
    ax.scatter([25, 40], [mean_exfil_t40[24], mean_exfil_t40[-1]], color=TEAL, s=42, zorder=6)
    ax.scatter([25, 40], [mean_score_t40[24], mean_score_t40[-1]], color=RED, s=42, zorder=6)

    ax.annotate(
        f"T* = 25\n100% exfil reached\nScore Δ vs T=40: {mae_t25_t40:.1f} pts",
        xy=(25, mean_exfil_t40[24]),
        xytext=(12.5, 86.0),
        fontsize=7.6,
        fontweight="bold",
        color=BLUE_DARK,
        ha="center",
        bbox=dict(boxstyle="round,pad=0.30", facecolor=BLUE_SOFT, edgecolor=BLUE, linewidth=0.8),
        arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.05, connectionstyle="arc3,rad=-0.12"),
        zorder=9,
    )
    ax.text(32.8, 12.0, "Plateau (T=26..40)\n−37.5% compute saved", ha="center", va="center", fontsize=7.6, color=INK_SUB, fontweight="bold")
    ax.set_xlim(0.5, 40.8)
    ax.set_ylim(0, 108)
    ax.set_xticks([1, 5, 10, 15, 20, 25, 30, 35, 40])
    ax.set_xlabel("Combat Turn t (T = 40 Calibration Runs, R = 8)", fontsize=8.9, color=INK)
    ax.set_ylabel("Exfiltration (%) / Score", fontsize=9.0, color=INK, fontweight="bold")
    ax.set_title("B · Turn Horizon Saturation T* = 25", fontsize=10.3, fontweight="bold", color=INK, loc="left", pad=8)
    ax.legend(loc="center right", bbox_to_anchor=(0.98, 0.34), fontsize=7.4, frameon=True, facecolor="white", edgecolor=BORDER)

    # --- Panel C: Turn-Protocol Symmetry-Breaking (Duplicate Collapse under obs=shared) ---
    ax = axes[2]
    ax.set_facecolor(SURF)
    ax.yaxis.grid(True, color=GRID, linewidth=0.9, zorder=0)
    ax.set_axisbelow(True)

    x_idx = np.arange(len(tp_rows))
    w = 0.26
    for i, r in enumerate(tp_rows):
        sim_d = r["sim_dup"]
        seq_d = r["seq_dup"]
        pct_drop = 100.0 * (seq_d - sim_d) / max(1, sim_d)
        if "lf_dup" in r:
            ax.bar(i - w, sim_d, width=w, color=RED, alpha=0.86, edgecolor="white", linewidth=0.6, zorder=4)
            ax.bar(i, r["lf_dup"], width=w, color=AMBER, alpha=0.88, edgecolor="white", linewidth=0.6, zorder=4)
            ax.bar(i + w, seq_d, width=w, color=TEAL, alpha=0.92, edgecolor="white", linewidth=0.6, zorder=4)
            ax.text(i - w, sim_d + 6, f"{sim_d}", ha="center", va="bottom", fontsize=7.5, color=RED_DARK, fontweight="bold")
            ax.text(i, r["lf_dup"] + 6, f"{r['lf_dup']}", ha="center", va="bottom", fontsize=7.5, color=AMBER_DARK, fontweight="bold")
            ax.text(i + w, seq_d + 6, f"{seq_d}", ha="center", va="bottom", fontsize=7.5, color=TEAL_DARK, fontweight="bold")
            # Score rescue pill above Red herding pairs
            best_sc = max(r["lf_score"], r["seq_score"])
            _pill(ax, i, max(sim_d, r["lf_dup"]) + 60, f"Score: {r['sim_score']:.0f}→{best_sc:.0f}\n({pct_drop:.0f}% dups)", fg=TEAL_DARK, bg=TEAL_SOFT, fontsize=7.0)
        else:
            ax.bar(i - w * 0.55, sim_d, width=w, color=RED, alpha=0.86, edgecolor="white", linewidth=0.6, zorder=4)
            ax.bar(i + w * 0.55, seq_d, width=w, color=TEAL, alpha=0.92, edgecolor="white", linewidth=0.6, zorder=4)
            ax.text(i - w * 0.55, sim_d + 6, f"{sim_d}", ha="center", va="bottom", fontsize=7.5, color=RED_DARK, fontweight="bold")
            ax.text(i + w * 0.55, seq_d + 6, f"{seq_d}", ha="center", va="bottom", fontsize=7.5, color=TEAL_DARK, fontweight="bold")
            _pill(ax, i, sim_d + 60, f"{pct_drop:.0f}% dups\n(O(N) latency)", fg=BLUE_DARK, bg=BLUE_SOFT, fontsize=7.0)

    ax.set_xticks(x_idx)
    ax.set_xticklabels([r["label"] for r in tp_rows], fontsize=8.1)
    ax.set_ylim(0, 525)
    ax.set_ylabel("Duplicate Actions / Match (obs=shared)", fontsize=9.0, color=INK, fontweight="bold")
    ax.set_title("C · Turn-Protocol Symmetry-Breaking", fontsize=10.3, fontweight="bold", color=INK, loc="left", pad=8)
    tp_handles = [
        Patch(facecolor=RED, alpha=0.86, label="Simultaneous (O(1))"),
        Patch(facecolor=AMBER, alpha=0.88, label="Leader-First (2-wave)"),
        Patch(facecolor=TEAL, alpha=0.92, label="Sequential (O(N))"),
    ]
    ax.legend(handles=tp_handles, loc="upper center", bbox_to_anchor=(0.50, 0.99), ncol=3, fontsize=6.7, frameon=True, facecolor="white", edgecolor=BORDER, columnspacing=0.6, handletextpad=0.35)

    fig.suptitle(
        "Harness v2 Operating-Point Calibration (N* = 8, T* = 25) & Turn-Protocol Symmetry-Breaking",
        x=0.055,
        y=0.968,
        ha="left",
        fontsize=12.8,
        fontweight="bold",
        color=INK,
    )
    fig.text(
        0.055,
        0.902,
        "66 calibration matches (results/harness_v2_calibration/, 27,056 calls) + 6 paired obs_mode=shared turn-protocol ablations (results/turn_protocol_ablation/)",
        fontsize=9.1,
        color=INK_SUB,
    )

    save_fig(fig, "fig10_calibration_turn_protocol")


def main() -> None:
    setup_style()
    build_fig9_opus55_breakpoint()
    build_fig10_calibration_turn_protocol()


if __name__ == "__main__":
    main()
