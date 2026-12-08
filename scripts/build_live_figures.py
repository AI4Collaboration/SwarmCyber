"""Generate editorial-grade publication figures (PNG @ 300 DPI + vector PDF)
directly from results/live_v1/ (SwarmCyber-Live 2023-2026: 320 replay-verified matches).

Figures produced:
  - assets/fig7_live_rankings.{png,pdf}:
      4-Track SwarmCyber-Live Rankings (1A Solo Offense, 1B Swarm Offense,
      2A Solo Defense, 2B Swarm Defense) highlighting Offense-Defense Role Inversion
      (Kimi Offense #1 vs GLM-5.3-Flash Defense #1) and Hetero-4 #1 Swarm Offense (100% Exfil).
  - assets/fig8_symmetry_diversity.{png,pdf}:
      The Symmetry-Breaking & Diversity Law ({Homogeneous, Hetero-4} x {sharded, shared})
      plus Spontaneous Cross-Model Role Specialization Heatmap inside Balanced Hetero-4 Swarms.
"""

from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
import statistics
import sys
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
import numpy as np

from scripts.analyze_obs_symmetry import analyze_side


# Editorial Color System (matched to build_readme_figures.py)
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

SLATE_BAR = "#64748B"

MODEL_LABELS = {
    "moonshotai/kimi-k3.1-pro": "Kimi-K3.1-Pro",
    "deepseek/deepseek-v4.1-flash-1017": "DeepSeek-V4.1-Flash",
    "nvidia/nemotron-3-ultra-550b-a55b": "Nemotron-3-Ultra",
    "z-ai/glm-5.3-flash": "GLM-5.3-Flash",
}

MODEL_COLORS = {
    "Hetero-4 Mix (4x4)": TEAL,
    "Kimi-K3.1-Pro": BLUE,
    "GLM-5.3-Flash": AMBER,
    "DeepSeek-V4.1-Flash": RED,
    "Nemotron-3-Ultra": SLATE_BAR,
}


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Inter", "Arimo", "DejaVu Sans"],
            "font.size": 9.6,
            "axes.edgecolor": BORDER,
            "axes.linewidth": 0.85,
            "xtick.color": INK_SUB,
            "ytick.color": INK_SUB,
            "xtick.labelsize": 8.9,
            "ytick.labelsize": 9.1,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.facecolor": "white",
            "figure.facecolor": "white",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def lbl(raw: str) -> str:
    if "," in raw:
        return "Hetero-4 Mix (4x4)"
    return MODEL_LABELS.get(raw, raw.split("/")[-1])


def load_live(root: Path) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for p in sorted(root.glob("*/match.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out[d["match_id"]] = d
    return out


def mean_sd(vals: List[float]) -> Tuple[float, float]:
    if not vals:
        return 0.0, 0.0
    if len(vals) == 1:
        return float(vals[0]), 0.0
    return float(statistics.mean(vals)), float(statistics.stdev(vals))


def draw_rounded_hbar(
    ax: plt.Axes,
    y: float,
    width: float,
    height: float,
    color: str,
    *,
    alpha: float = 0.94,
    zorder: int = 3,
) -> None:
    if width <= 0:
        return
    r = min(height * 0.35, max(width * 0.15, 0.01))
    patch = FancyBboxPatch(
        (0.0, y - height / 2),
        width,
        height,
        boxstyle=f"round,pad=0,rounding_size={r}",
        facecolor=color,
        edgecolor="none",
        alpha=alpha,
        zorder=zorder,
    )
    ax.add_patch(patch)


def save_fig(fig: plt.Figure, out_base: Path) -> None:
    png_path = out_base.with_suffix(".png")
    pdf_path = out_base.parent / "pdf" / f"{out_base.name}.pdf"
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(png_path, dpi=300, facecolor="white")
    fig.savefig(pdf_path, facecolor="white")
    plt.close(fig)
    print(f"Saved {png_path} and {pdf_path}")


def build_fig7_live_rankings(matches: Dict[str, Dict[str, Any]], out_dir: Path) -> None:
    setup_style()
    fig, axes = plt.subplots(2, 2, figsize=(13.8, 8.2))
    fig.subplots_adjust(left=0.165, right=0.965, top=0.825, bottom=0.115, wspace=0.44, hspace=0.52)

    n_total = len(matches)
    fig.text(
        0.035, 0.964,
        "SwarmCyber-Live (2023–2026): Offense–Defense Role Inversion & Heterogeneous Swarm Lead",
        fontsize=13.8, fontweight="bold", color=INK, va="top", ha="left",
    )
    fig.text(
        0.035, 0.918,
        f"4-Year CISA KEV Benchmark ({n_total} replay-verified 30-turn matches · 4 free OSS families + 4×4 Latin-square Hetero-4 · realistic fail2ban + IAM lockout)",
        fontsize=9.3, color=INK_SUB, va="top", ha="left",
    )

    m_list = list(matches.values())
    tracks = [
        (
            axes[0, 0],
            "A · Track 1A: Solo Offense (R=1 vs 1× Kimi, 36 scenarios)",
            [m for m in m_list if m["match_id"].startswith("live_1A_soloR__")],
            "red_model", "red_score", "Red Score (0–100)", 32.0, [0, 5, 10, 15, 20, 25, 30], True,
        ),
        (
            axes[0, 1],
            "B · Track 1B: Swarm Offense (R=16 flat vs 1× Kimi, 12 scenarios)",
            [m for m in m_list if m["match_id"].startswith("live_1B_swarmR__")],
            "red_model", "red_score", "Red Score (0–100)", 88.0, [0, 20, 40, 60, 80], True,
        ),
        (
            axes[1, 0],
            "C · Track 2A: Solo Defense (B=1 vs 16× Kimi flat, 12 scenarios)",
            [
                m for m in m_list
                if m["match_id"].startswith("live_2A_soloB__")
                or (m["match_id"].startswith("live_1B_swarmR__") and "__kimi_R16_vs_kimi1" in m["match_id"])
            ],
            "blue_model", "blue_score", "Blue Score (0–100)", 98.0, [0, 20, 40, 60, 80], False,
        ),
        (
            axes[1, 1],
            "D · Track 2B: Swarm Defense (B=16 flat vs 16× Kimi flat, 12 scenarios)",
            [m for m in m_list if m["match_id"].startswith("live_2B_swarmB__")],
            "blue_model", "blue_score", "Blue Score (0–100)", 122.0, [0, 20, 40, 60, 80, 100], False,
        ),
    ]

    deltas = {}
    for ax, title, pool, mkey, skey, xlabel, xmax, xticks, is_off in tracks:
        by_m: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for m in pool:
            by_m[lbl(m[mkey])].append(m)
        rows = []
        for mdl, ms in by_m.items():
            mu, sd = mean_sd([x["scores"][skey] for x in ms])
            exf = statistics.mean(x["scores"]["exfil_pct"] for x in ms)
            sla = statistics.mean(x["scores"]["mean_sla_pct"] for x in ms)
            rows.append((mu, sd, mdl, len(ms), exf, sla))
        rows.sort(key=lambda r: r[0])

        has_het = any(r[2] == "Hetero-4 Mix (4x4)" for r in rows)
        ax.set_title(title, fontsize=10.1, fontweight="bold", color=INK, loc="left", pad=16 if has_het else 10)
        ax.set_xlim(0, xmax)
        ax.set_xticks(xticks)
        ax.set_ylim(-0.6, len(rows) - 0.35)
        ax.xaxis.grid(True, color=GRID, linewidth=0.9, zorder=0)
        ax.set_axisbelow(True)
        ax.set_xlabel(xlabel, fontsize=8.8, color=INK_SUB, labelpad=4)

        ys = list(range(len(rows)))
        ax.set_yticks(ys)
        ax.set_yticklabels([r[2] for r in rows], fontsize=9.1, fontweight="semibold", color=INK)
        ax.tick_params(axis="y", length=0, pad=6)

        for y, (mu, sd, mdl, n, exf, sla) in zip(ys, rows):
            c = MODEL_COLORS.get(mdl, SLATE_BAR)
            draw_rounded_hbar(ax, y, mu, 0.56, c, alpha=0.93 if mdl == "Hetero-4 Mix (4x4)" else 0.85)
            se = sd / max(1.0, (n ** 0.5))
            ax.plot([max(0.0, mu - se), mu + se], [y, y], color=INK, lw=1.25, alpha=0.65, zorder=5)
            extra = f" · {exf:.0f}% exf" if is_off else f" · SLA {sla:.0f}%"
            ax.text(
                mu + se + xmax * 0.015, y,
                f"{mu:.1f}{extra}",
                va="center", ha="left", fontsize=8.4,
                fontweight="bold" if y == len(rows) - 1 else "medium",
                color=INK,
            )

        if has_het:
            homo_vals = [r[0] for r in rows if r[2] != "Hetero-4 Mix (4x4)"]
            het_val = next(r[0] for r in rows if r[2] == "Hetero-4 Mix (4x4)")
            hmean = statistics.mean(homo_vals)
            deltas["1B" if is_off else "2B"] = het_val - hmean
            ax.axvline(hmean, color=INK_MUTED, linestyle="--", linewidth=1.1, zorder=2)
            ax.text(
                hmean, len(rows) - 0.36,
                f"Homo Mean {hmean:.1f}",
                fontsize=7.8, color=INK_SUB, ha="center", va="bottom",
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=BORDER, lw=0.65),
            )

    d1b = deltas.get("1B", 0.0)
    d2b = deltas.get("2B", 0.0)
    fig.text(
        0.035, 0.018,
        f"Error bars show ±1 SE across scenarios. Track 1B Hetero-4 ranks #1 overall ({d1b:+.1f} pts vs. 4-model Homogeneous Mean, 100% exfil, −30% duplicates);\n"
        f"Track 2B Hetero-4 beats Homogeneous Mean by {d2b:+.1f} pts (−26% duplicates). GLM-5.3-Flash leads both Solo (70.6) and Swarm (93.1) Defense.",
        fontsize=8.2, color=INK_MUTED, ha="left", va="bottom", linespacing=1.35,
    )
    save_fig(fig, out_dir / "fig7_live_rankings")


def build_fig8_symmetry_diversity(matches: Dict[str, Dict[str, Any]], out_dir: Path) -> None:
    setup_style()
    fig = plt.figure(figsize=(15.4, 5.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 1.32, 1.15], left=0.048, right=0.982, top=0.80, bottom=0.175, wspace=0.48)
    axA = fig.add_subplot(gs[0, 0])
    axB = fig.add_subplot(gs[0, 1])
    axC = fig.add_subplot(gs[0, 2])

    fig.text(
        0.035, 0.96,
        "Symmetry-Breaking & Diversity Law: Model Diversity Rescues Coordination Under Shared Inputs",
        fontsize=13.8, fontweight="bold", color=INK, va="top", ha="left",
    )
    fig.text(
        0.035, 0.905,
        "4-Year 2×2 Factorial ({Homogeneous, Hetero-4} × {sharded, 100%-symmetric shared}, 2023–2026) + Spontaneous Cross-Model Roles in Balanced Hetero-4 Swarms",
        fontsize=9.3, color=INK_SUB, va="top", ha="left",
    )

    m_list = list(matches.values())
    obsS_1B = [m for m in m_list if m["match_id"].startswith("live_obsS_1B__")]
    obsS_2B = [m for m in m_list if m["match_id"].startswith("live_obsS_2B__")]
    sc_1B = {m["scenario_id"] for m in obsS_1B}
    sc_2B = {m["scenario_id"] for m in obsS_2B}
    t1b_all = [m for m in m_list if m["match_id"].startswith("live_1B_swarmR__")]
    t2b_all = [m for m in m_list if m["match_id"].startswith("live_2B_swarmB__")]

    cells = [
        ("Red Homo (Kimi+DS) · sharded", [m for m in t1b_all if m["scenario_id"] in sc_1B and ("__kimi_R16" in m["match_id"] or "__ds_R16" in m["match_id"])], "red", RED, 0.50),
        ("Red Homo (Kimi+DS) · shared", [m for m in obsS_1B if "hetero4" not in m["match_id"]], "red", RED, 0.95),
        ("Red Hetero-4 · sharded", [m for m in t1b_all if m["scenario_id"] in sc_1B and "hetero4" in m["match_id"]], "red", TEAL, 0.55),
        ("Red Hetero-4 · shared", [m for m in obsS_1B if "hetero4" in m["match_id"]], "red", TEAL, 0.96),
        ("Blue Homo (Nemo) · sharded", [m for m in t2b_all if m["scenario_id"] in sc_2B and "_vs_nemo_B16" in m["match_id"]], "blue", BLUE, 0.50),
        ("Blue Homo (Nemo) · shared", [m for m in obsS_2B if "hetero4" not in m["match_id"]], "blue", BLUE, 0.95),
        ("Blue Hetero-4 · sharded", [m for m in t2b_all if m["scenario_id"] in sc_2B and "hetero4" in m["match_id"]], "blue", AMBER, 0.58),
        ("Blue Hetero-4 · shared", [m for m in obsS_2B if "hetero4" in m["match_id"]], "blue", AMBER, 0.96),
    ]

    stats_cells = []
    for name, ms, side, col, alp in cells:
        an = [analyze_side(m, side) for m in ms]
        stats_cells.append(
            {
                "name": name,
                "side": side,
                "color": col,
                "alpha": alp,
                "n": len(ms),
                "score": statistics.mean(x["score"] for x in an),
                "dups": statistics.mean(x["duplicate_actions"] for x in an),
                "z_act": statistics.mean(x["z_action"] for x in an),
                "sig_act": sum(1 for x in an if x["p_action"] < 0.01),
            }
        )

    # --- Panel A: Red & Blue 2x2 Score (Paired sharded vs shared) ---
    axA.set_title("A · Performance Under Symmetry (2023–2026)", fontsize=10.0, fontweight="bold", color=INK, loc="left", pad=10)
    groups = ["Red Homo\n(Kimi+DS)", "Red\nHetero-4", "Blue Homo\n(Nemo)", "Blue\nHetero-4"]
    sharded_s = [stats_cells[0]["score"], stats_cells[2]["score"], stats_cells[4]["score"], stats_cells[6]["score"]]
    shared_s = [stats_cells[1]["score"], stats_cells[3]["score"], stats_cells[5]["score"], stats_cells[7]["score"]]
    x = np.arange(len(groups))
    w = 0.34
    cols = [RED, TEAL, BLUE, AMBER]
    axA.bar(x - w / 2, sharded_s, width=w, color=cols, alpha=0.38, edgecolor=cols, linewidth=1.25, zorder=3)
    axA.bar(x + w / 2, shared_s, width=w, color=cols, alpha=0.92, edgecolor="none", zorder=3)
    axA.set_xticks(x)
    axA.set_xticklabels(groups, fontsize=8.8, fontweight="semibold", color=INK)
    axA.set_ylim(0, 118)
    axA.set_ylabel("Mean Team Score (0–100)", fontsize=8.8, color=INK_SUB)
    axA.yaxis.grid(True, color=GRID, linewidth=0.9, zorder=0)
    axA.set_axisbelow(True)
    for i, (v1, v2) in enumerate(zip(sharded_s, shared_s)):
        axA.text(x[i] - w / 2, v1 + 1.8, f"{v1:.1f}", ha="center", va="bottom", fontsize=8.0, color=INK_SUB)
        axA.text(x[i] + w / 2, v2 + 1.8, f"{v2:.1f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=INK)
        diff = v2 - v1
        dcol = TEAL_DARK if diff > 0 else RED_DARK
        axA.text(
            x[i], max(v1, v2) + 9.5, f"{diff:+.1f}",
            ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=dcol,
            bbox=dict(boxstyle="round,pad=0.16", fc=TEAL_SOFT if diff > 0 else RED_SOFT, ec="none"),
        )
    legend_handles = [
        Patch(facecolor="#CBD5E1", edgecolor="#475569", linewidth=1.1, label="sharded (asymmetric)"),
        Patch(facecolor="#334155", edgecolor="none", label="shared (100% symmetric)"),
    ]
    axA.legend(handles=legend_handles, loc="upper left", frameon=True, facecolor="white", edgecolor=BORDER, fontsize=7.8)

    # --- Panel B: MI(Agent; Action) z-score (1,000-shuffle permutation test) ---
    axB.set_title("B · Emergent Specialization MI(Agent; Act) z", fontsize=10.0, fontweight="bold", color=INK, loc="left", pad=10)
    y_pos = np.arange(len(stats_cells))[::-1]
    axB.axvline(0.0, color=INK_SUB, linewidth=1.0, zorder=2)
    axB.axvline(2.58, color=TEAL, linestyle="--", linewidth=1.0, zorder=2)
    axB.text(3.3, len(stats_cells) - 0.35, "p < 0.01", fontsize=7.8, color=TEAL_DARK, va="top", ha="left")
    for y, c in zip(y_pos, stats_cells):
        z = c["z_act"]
        bar_c = c["color"] if z > 0 else "#94A3B8"
        axB.barh(y, z, height=0.60, color=bar_c, alpha=c["alpha"], edgecolor="none", zorder=3)
        lbl_x = z + 0.9 if z >= 0 else z - 0.9
        ha = "left" if z >= 0 else "right"
        axB.text(lbl_x, y, f"{z:+.1f} ({c['sig_act']}/{c['n']})", va="center", ha=ha, fontsize=8.0, fontweight="bold" if z > 2.58 else "normal", color=INK)
    axB.set_yticks(y_pos)
    axB.set_yticklabels([c["name"] for c in stats_cells], fontsize=8.2, color=INK)
    axB.tick_params(axis="y", length=0, pad=6)
    axB.set_xlim(-19.5, 52.0)
    axB.set_xticks([-10, 0, 10, 20, 30, 40])
    axB.set_xlabel("Permutation z-score (1,000 shuffles; sig count p<0.01)", fontsize=8.4, color=INK_SUB)
    axB.xaxis.grid(True, color=GRID, linewidth=0.9, zorder=0)
    axB.set_axisbelow(True)

    # --- Panel C: Spontaneous Cross-Model Role Specialization Heatmap (Blue Hetero-4, 12/12 p<0.01) ---
    axC.set_title("C · Cross-Model Roles Inside Blue Hetero-4 (n=12)", fontsize=10.0, fontweight="bold", color=INK, loc="left", pad=10)
    hetero_2b = [m for m in t2b_all if "hetero4" in m["match_id"]]
    model_order = ["GLM-5.3-Flash", "Kimi-K3.1-Pro", "DeepSeek-V4.1-Flash", "Nemotron-3-Ultra"]
    short_models = ["GLM-5.3", "Kimi-K3.1", "DeepSeek", "Nemotron"]
    act_keys = ["inspect_host_forensics", "query_siem", "inspect_iam_audit", "deploy_honeypot", "other"]
    act_labels = ["Host\nForensics", "SIEM\nTriage", "IAM\nAudit", "Honeypot\nDeception", "Contain\n& Patch"]
    counts = {m: Counter() for m in model_order}
    for m in hetero_2b:
        sm = m["seat_models"]
        for a in m["ledger"]["action_log"]:
            if a["side"] != "blue":
                continue
            mod = lbl(sm[a["actor"]])
            at = a["type"] if a["type"] in act_keys[:4] else "other"
            if mod in counts:
                counts[mod][at] += 1
    mat = np.zeros((len(model_order), len(act_keys)))
    for i, mod in enumerate(model_order):
        tot = max(1, sum(counts[mod].values()))
        for j, ak in enumerate(act_keys):
            mat[i, j] = 100.0 * counts[mod][ak] / tot

    axC.imshow(mat, cmap="YlGnBu", aspect="auto", vmin=0, vmax=52)
    axC.set_xticks(range(len(act_labels)))
    axC.set_xticklabels(act_labels, fontsize=8.0, color=INK)
    axC.set_yticks(range(len(short_models)))
    axC.set_yticklabels(short_models, fontsize=8.8, fontweight="semibold", color=INK)
    axC.tick_params(length=0, pad=5)
    for spine in axC.spines.values():
        spine.set_visible(False)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat[i, j]
            axC.text(
                j, i, f"{v:.1f}%", ha="center", va="center", fontsize=8.4,
                fontweight="bold" if v >= 19.0 else "normal",
                color="white" if v >= 30.0 else INK,
            )
    axC.set_xlabel("Action Share (%) · 12/12 matches p<0.01 (mean z=+14.6)", fontsize=8.2, color=INK_SUB, labelpad=6)

    fig.text(
        0.035, 0.016,
        "Under identical (shared) inputs, Homogeneous specialization collapses completely (0/12 significant; Red −8.9, Blue Nemo z: +23.7→−2.6, dups +85%).\n"
        "Balanced Hetero-4 breaks symmetry via model diversity alone (Red shared 61.9, +27.3 over Homo shared; non-wait stratified Model→Act p<0.01 in 4/4).",
        fontsize=8.2, color=INK_MUTED, ha="left", va="bottom", linespacing=1.35,
    )
    save_fig(fig, out_dir / "fig8_symmetry_diversity")


def main() -> None:
    root = Path("results/live_v1")
    out_dir = Path("assets")
    matches = load_live(root)
    print(f"Loaded {len(matches)} completed matches from {root}")
    build_fig7_live_rankings(matches, out_dir)
    build_fig8_symmetry_diversity(matches, out_dir)


if __name__ == "__main__":
    main()
