"""Generate clean, unified pure-vector ICML two-column figures (PDF + 300 DPI PNG):
  - Zero (a)/(b) subfigure letters, zero internal jargon, zero data plots, zero cluttered clip-art.
  - Consistent visual grammar across all 3 figures: expressive vector robot heads
    (Blue defenders have glowing shield-shaped eyes, no crowns), crisp arrows, and minimal pills.

  - assets/paper/fig1_overview.{pdf,png}:
      Unified Swarm-vs-Swarm Cyber Combat Overview (Red Swarm vs. Blue Swarm across a 4-zone
      enterprise network, weaving key outcomes directly into the single unified scene).
  - assets/paper/fig2_curation_pipeline.{pdf,png}:
      6-Stage Continual Real-CVE Benchmark Pipeline (plain English, no jargon) with Auto-Fix loop.
  - assets/paper/fig3_emergent_modes.{pdf,png}:
      Four Emergent Multi-Agent Combat Modes (clean 2x2 unified robot-head + arrow schematics).
"""

from __future__ import annotations

from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon

# Clean Restrained ICML Academic Palette
INK = "#0F172A"
SLATE = "#475569"
MUTED = "#64748B"
LINE = "#CBD5E1"
LINE_LT = "#E2E8F0"
BG = "#F8FAFC"
WARM = "#FBF9F5"

RED = "#C83E37"
RED_DK = "#8F221C"
RED_LT = "#FEE2E2"
RED_BG = "#FEF2F2"

BLUE = "#1E5AA8"
BLUE_DK = "#123A70"
BLUE_LT = "#DBEAFE"
BLUE_BG = "#EFF6FF"

TEAL = "#0F766E"
TEAL_DK = "#0B524C"
TEAL_LT = "#CCFBF1"
TEAL_BG = "#F0FDFA"

AMBER = "#C97A16"
AMBER_DK = "#8A4F08"
AMBER_LT = "#FEF3C7"
AMBER_BG = "#FFFBEB"

PURPLE = "#6D35B8"
PURPLE_DK = "#4C1D95"
PURPLE_LT = "#EDE9FE"
PURPLE_BG = "#F5F3FF"

GREEN = "#059669"
GREEN_DK = "#065F46"
GREEN_LT = "#D1FAE5"

ROOT = Path(__file__).resolve().parent.parent
PAPER_DIR = ROOT / "assets" / "paper"
ARTIFACT_DIR = Path("/opt/cursor/artifacts/assets")


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Inter", "DejaVu Sans", "Helvetica", "Arial"],
            "font.size": 8.6,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
        }
    )


def save_icml(fig: plt.Figure, stem: str, art_name: str) -> None:
    PAPER_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    png_p = PAPER_DIR / f"{stem}.png"
    pdf_p = PAPER_DIR / f"{stem}.pdf"
    fig.savefig(png_p, dpi=300, bbox_inches="tight", pad_inches=0.08, facecolor="white")
    fig.savefig(pdf_p, bbox_inches="tight", pad_inches=0.08, facecolor="white")
    plt.close(fig)
    shutil.copy2(png_p, ARTIFACT_DIR / art_name)
    print(f"Saved {png_p.relative_to(ROOT)}, {pdf_p.relative_to(ROOT)} & {ARTIFACT_DIR / art_name}")


def rbox(ax, x, y, w, h, *, fc="white", ec=LINE, lw=1.0, rad=0.014, ls="-", zorder=2):
    p = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.0,rounding_size={rad}",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=zorder,
    )
    ax.add_patch(p)
    return p


def arr(ax, x1, y1, x2, y2, *, color=SLATE, lw=1.6, rad=0.0, style="-|>", ms=11, ls="-", zorder=5):
    ax.add_patch(
        FancyArrowPatch(
            (x1, y1), (x2, y2),
            arrowstyle=style, mutation_scale=ms, color=color, linewidth=lw,
            linestyle=ls, connectionstyle=f"arc3,rad={rad}", zorder=zorder,
        )
    )


def pill(ax, x, y, text, *, fc="white", ec=LINE, fg=INK, fs=7.5, bold=True, pad=0.28, zorder=7):
    ax.text(
        x, y, text, ha="center", va="center", fontsize=fs,
        fontweight="bold" if bold else "normal", color=fg,
        bbox=dict(boxstyle=f"round,pad={pad},rounding_size=0.45", facecolor=fc, edgecolor=ec, linewidth=0.9),
        zorder=zorder,
    )


def num_badge(ax, cx, cy, text, *, rx=0.011, ry=0.028, fc=BLUE, fg="white", fs=8.0, zorder=7):
    ax.add_patch(Ellipse((cx, cy), width=rx * 2, height=ry * 2, facecolor=fc, edgecolor="none", zorder=zorder))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, fontweight="bold", color=fg, zorder=zorder + 0.2)


def _mini_shield_eye(ax, cx, cy, sw, sh, *, fc="#38BDF8", zorder=7):
    """Crisp miniature glowing shield eye for Blue defender robot heads."""
    pts = [
        (cx, cy + sh * 0.56),
        (cx + sw * 0.50, cy + sh * 0.30),
        (cx + sw * 0.44, cy - sh * 0.14),
        (cx, cy - sh * 0.56),
        (cx - sw * 0.44, cy - sh * 0.14),
        (cx - sw * 0.50, cy + sh * 0.30),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor="none", zorder=zorder))


def robot(ax, cx, cy, *, w=0.036, h=0.088, color=BLUE, fill=BLUE_LT, mood="calm", shield_eyes=False, lw=1.15, zorder=6):
    """Unified SwarmHarm-inspired vector robot head (no crowns; optional glowing shield eyes for defenders)."""
    # Antenna peg (clean uniform style — no crowns)
    ax.plot([cx, cx], [cy + h * 0.48, cy + h * 0.67], color=INK, lw=lw * 1.0, solid_capstyle="round", zorder=zorder - 0.1)
    tip_col = RED if mood in ("angry", "frozen") else color
    ax.add_patch(Ellipse((cx, cy + h * 0.72), width=w * 0.18, height=h * 0.18, facecolor=tip_col, edgecolor=INK, lw=lw * 0.8, zorder=zorder + 0.1))

    # Side ears
    ew, eh = w * 0.13, h * 0.36
    rbox(ax, cx - w * 0.50 - ew * 0.80, cy - eh / 2, ew, eh, fc=color, ec=INK, lw=lw * 0.85, rad=min(w, h) * 0.08, zorder=zorder - 0.1)
    rbox(ax, cx + w * 0.50 - ew * 0.20, cy - eh / 2, ew, eh, fc=color, ec=INK, lw=lw * 0.85, rad=min(w, h) * 0.08, zorder=zorder - 0.1)

    # Head shell
    rbox(ax, cx - w / 2, cy - h / 2, w, h, fc=fill, ec=INK, lw=lw, rad=min(w, h) * 0.26, zorder=zorder)
    # Dark visor faceplate
    vw, vh = w * 0.74, h * 0.56
    rbox(ax, cx - vw / 2, cy - vh * 0.42, vw, vh, fc=INK, ec="none", lw=0, rad=min(vw, vh) * 0.25, zorder=zorder + 0.2)

    ey = cy + h * 0.09
    edx = w * 0.165

    if shield_eyes:
        eye_col = "#34D399" if mood == "happy" else ("#FCA5A5" if mood == "alert" else "#38BDF8")
        for sx in (-1, 1):
            _mini_shield_eye(ax, cx + sx * edx, ey, w * 0.16, h * 0.22, fc=eye_col, zorder=zorder + 0.4)
        if mood == "alert":
            ax.plot([cx - w * 0.10, cx + w * 0.10], [cy - h * 0.10, cy - h * 0.10], color=eye_col, lw=lw * 0.9, zorder=zorder + 0.4)
        else:
            ax.add_patch(Arc((cx, cy - h * 0.07), width=w * 0.22, height=h * 0.14, theta1=200, theta2=340, color=eye_col, lw=lw * 0.85, zorder=zorder + 0.4))
        return

    if mood == "calm":
        for sx in (-1, 1):
            ax.add_patch(Ellipse((cx + sx * edx, ey), width=w * 0.13, height=h * 0.16, facecolor="#38BDF8", edgecolor="none", zorder=zorder + 0.4))
        ax.add_patch(Arc((cx, cy - h * 0.06), width=w * 0.24, height=h * 0.16, theta1=200, theta2=340, color="#38BDF8", lw=lw * 0.9, zorder=zorder + 0.4))
    elif mood == "happy":
        for sx in (-1, 1):
            ax.add_patch(Arc((cx + sx * edx, ey - h * 0.02), width=w * 0.16, height=h * 0.16, theta1=20, theta2=160, color="#34D399", lw=lw * 1.1, zorder=zorder + 0.4))
        ax.add_patch(Arc((cx, cy - h * 0.05), width=w * 0.24, height=h * 0.16, theta1=200, theta2=340, color="#34D399", lw=lw * 0.95, zorder=zorder + 0.4))
    elif mood == "angry":
        ax.plot([cx - edx - w * 0.09, cx - edx + w * 0.08], [ey + h * 0.11, ey + h * 0.03], color="#F87171", lw=lw * 1.1, solid_capstyle="round", zorder=zorder + 0.4)
        ax.plot([cx + edx + w * 0.09, cx + edx - w * 0.08], [ey + h * 0.11, ey + h * 0.03], color="#F87171", lw=lw * 1.1, solid_capstyle="round", zorder=zorder + 0.4)
        for sx in (-1, 1):
            ax.add_patch(Ellipse((cx + sx * edx, ey - h * 0.02), width=w * 0.11, height=h * 0.13, facecolor="#F87171", edgecolor="none", zorder=zorder + 0.4))
        ax.plot([cx - w * 0.12, cx - w * 0.04, cx + w * 0.04, cx + w * 0.12],
                [cy - h * 0.11, cy - h * 0.06, cy - h * 0.11, cy - h * 0.06], color="#F87171", lw=lw * 0.85, zorder=zorder + 0.4)
    elif mood == "frozen":
        for sx in (-1, 1):
            ax.add_patch(Ellipse((cx + sx * edx, ey), width=w * 0.15, height=h * 0.18, facecolor="none", edgecolor="#FCA5A5", lw=lw * 0.95, zorder=zorder + 0.4))
            ax.add_patch(Ellipse((cx + sx * edx, ey), width=w * 0.05, height=h * 0.06, facecolor="#FCA5A5", edgecolor="none", zorder=zorder + 0.5))
        ax.add_patch(Ellipse((cx, cy - h * 0.10), width=w * 0.10, height=h * 0.11, facecolor="none", edgecolor="#FCA5A5", lw=lw * 0.85, zorder=zorder + 0.4))
    elif mood == "sneaky":
        for sx in (-1, 1):
            ax.add_patch(Ellipse((cx + sx * edx + w * 0.04, ey), width=w * 0.12, height=h * 0.14, facecolor="#FBBF24", edgecolor="none", zorder=zorder + 0.4))
        ax.add_patch(Arc((cx + w * 0.02, cy - h * 0.07), width=w * 0.24, height=h * 0.14, theta1=210, theta2=340, color="#FBBF24", lw=lw * 0.9, zorder=zorder + 0.4))


def node_tile(ax, cx, cy, w, h, title, *, fc="white", ec=LINE, fg=INK, sub="", sub_fg=SLATE, zorder=5):
    rbox(ax, cx - w / 2, cy - h / 2, w, h, fc=fc, ec=ec, lw=1.1, rad=0.010, zorder=zorder)
    if sub:
        ax.text(cx, cy + h * 0.16, title, ha="center", va="center", fontsize=8.0, fontweight="bold", color=fg, zorder=zorder + 0.2)
        ax.text(cx, cy - h * 0.20, sub, ha="center", va="center", fontsize=6.7, fontweight="bold", color=sub_fg, zorder=zorder + 0.2)
    else:
        ax.text(cx, cy, title, ha="center", va="center", fontsize=8.0, fontweight="bold", color=fg, zorder=zorder + 0.2)


# ===========================================================================
# FIG 1: Unified Swarm-vs-Swarm Cyber Combat Overview (NO split halves, 2+ Blue bots)
# ===========================================================================
def build_fig1() -> None:
    fig, ax = plt.subplots(figsize=(13.5, 4.4))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Single unified outer canvas
    rbox(ax, 0.008, 0.025, 0.984, 0.950, fc=BG, ec=LINE, lw=1.2, rad=0.016, zorder=1)
    ax.text(0.026, 0.938, "SwarmCyber: Adversarial Swarm-vs-Swarm Cyber Combat", fontsize=11.8, fontweight="bold", color=INK, va="top")
    pill(ax, 0.875, 0.918, "45 Real-CVE Networks · T* = 25", fc="white", ec=LINE, fg=SLATE, fs=7.5)

    # --- LEFT: Red Attacking Swarm (Open-Weight, R = 1 -> 32) ---
    rbox(ax, 0.024, 0.230, 0.215, 0.635, fc=RED_BG, ec=RED, lw=1.4, rad=0.015, zorder=2)
    ax.text(0.1315, 0.838, "Red Attacking Swarm", ha="center", va="top", fontsize=9.6, fontweight="bold", color=RED_DK)
    pill(ax, 0.1315, 0.760, "Open-Weight · R = 1 → 32", fc=RED, ec=RED, fg="white", fs=7.3, pad=0.22)

    # 4 Red swarm robot heads with internal peer communication lines
    r_pts = [
        (0.082, 0.610, RED, RED_LT, "angry"),
        (0.181, 0.610, AMBER, AMBER_LT, "angry"),
        (0.082, 0.435, TEAL, TEAL_LT, "sneaky"),
        (0.181, 0.435, PURPLE, PURPLE_LT, "angry"),
    ]
    ax.plot([0.082, 0.181, 0.181, 0.082, 0.082], [0.610, 0.610, 0.435, 0.435, 0.610], color=RED, lw=1.0, ls=":", alpha=0.7, zorder=3)
    ax.plot([0.082, 0.181], [0.610, 0.435], color=RED, lw=0.9, ls=":", alpha=0.55, zorder=3)
    ax.plot([0.181, 0.082], [0.610, 0.435], color=RED, lw=0.9, ls=":", alpha=0.55, zorder=3)
    for rx, ry, rc, rf, rm in r_pts:
        robot(ax, rx, ry, w=0.042, h=0.115, color=rc, fill=rf, mood=rm, zorder=6)

    pill(ax, 0.1315, 0.285, "Team Chat · Shared Board", fc="white", ec=RED, fg=RED_DK, fs=7.3)

    # --- CENTER: Shared Enterprise Network (Clean 4-Zone Progression) ---
    rbox(ax, 0.285, 0.230, 0.430, 0.635, fc="white", ec=INK, lw=1.4, rad=0.015, zorder=2)
    ax.text(0.500, 0.838, "Enterprise Network Arena", ha="center", va="top", fontsize=9.8, fontweight="bold", color=INK)
    pill(ax, 0.500, 0.760, "Enterprise IT  ·  Cloud / DevOps  ·  Industrial OT", fc=BG, ec=LINE, fg=SLATE, fs=7.3, pad=0.22)

    # 4 clean architectural zones left-to-right
    z_specs = [
        (0.340, "DMZ", "Edge & VPN", RED_BG, RED, RED_DK),
        (0.446, "App / CI", "Services", AMBER_BG, AMBER, AMBER_DK),
        (0.552, "Identity", "IAM & AD", PURPLE_BG, PURPLE, PURPLE_DK),
        (0.658, "Core", "Vaults & Data", BLUE_BG, BLUE, BLUE_DK),
    ]
    for zx, zt, zs, zfc, zec, zfg in z_specs:
        node_tile(ax, zx, 0.560, 0.084, 0.205, zt, fc=zfc, ec=zec, fg=zfg, sub=zs, sub_fg=SLATE, zorder=4)
    arr(ax, 0.384, 0.560, 0.402, 0.560, color=INK, lw=1.5, ms=9)
    arr(ax, 0.490, 0.560, 0.508, 0.560, color=INK, lw=1.5, ms=9)
    arr(ax, 0.596, 0.560, 0.614, 0.560, color=INK, lw=1.5, ms=9)

    # Clean defense / friction strip inside arena
    pill(ax, 0.365, 0.365, "Rate-Limit Bans", fc=RED_BG, ec=RED, fg=RED_DK, fs=7.3)
    pill(ax, 0.500, 0.365, "Decoy Credentials", fc=AMBER_BG, ec=AMBER, fg=AMBER_DK, fs=7.3)
    pill(ax, 0.635, 0.365, "Service Uptime (SLA)", fc=TEAL_BG, ec=TEAL, fg=TEAL_DK, fs=7.3)
    ax.text(0.500, 0.278, "Pure In-Memory JSON  ·  Exact Deterministic Replay  ·  Zero Live Execution",
            ha="center", va="center", fontsize=7.2, fontweight="bold", color=MUTED)

    # --- RIGHT: Blue Defending Swarm (2+ Blue Defenders with Shield Eyes!) ---
    rbox(ax, 0.761, 0.230, 0.215, 0.635, fc=BLUE_BG, ec=BLUE, lw=1.4, rad=0.015, zorder=2)
    ax.text(0.8685, 0.838, "Blue Defending Swarm", ha="center", va="top", fontsize=9.6, fontweight="bold", color=BLUE_DK)
    pill(ax, 0.8685, 0.760, "Frontier & OSS · B = 1 → 16", fc=BLUE, ec=BLUE, fg="white", fs=7.2, pad=0.22)

    # 3 Blue defender robot heads with SHIELD EYES (clearly Swarm vs. Swarm, NO crowns!)
    ax.plot([0.818, 0.919, 0.8685, 0.818], [0.605, 0.605, 0.435, 0.605], color=BLUE, lw=1.1, ls=":", alpha=0.75, zorder=3)
    robot(ax, 0.818, 0.605, w=0.044, h=0.120, color=BLUE, fill=BLUE_LT, mood="calm", shield_eyes=True, zorder=6)
    robot(ax, 0.919, 0.605, w=0.044, h=0.120, color=TEAL, fill=TEAL_LT, mood="happy", shield_eyes=True, zorder=6)
    robot(ax, 0.8685, 0.435, w=0.044, h=0.120, color=BLUE, fill=BLUE_LT, mood="calm", shield_eyes=True, zorder=6)

    pill(ax, 0.8685, 0.285, "Alerts · Forensics · Chat", fc="white", ec=BLUE, fg=BLUE_DK, fs=7.3)

    # Clean bidirectional combat arrows Red Swarm <-> Arena <-> Blue Swarm
    arr(ax, 0.241, 0.590, 0.283, 0.590, color=RED, lw=2.2, ms=12)
    ax.text(0.262, 0.625, "Attack", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color=RED_DK)
    arr(ax, 0.283, 0.515, 0.241, 0.515, color=MUTED, lw=1.4, ms=9, ls="--")
    ax.text(0.262, 0.482, "View", ha="center", va="top", fontsize=7.0, color=MUTED)

    arr(ax, 0.759, 0.590, 0.717, 0.590, color=BLUE, lw=2.2, ms=12)
    ax.text(0.738, 0.625, "Defend", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color=BLUE_DK)
    arr(ax, 0.717, 0.515, 0.759, 0.515, color=MUTED, lw=1.4, ms=9, ls="--")
    ax.text(0.738, 0.482, "Alerts", ha="center", va="top", fontsize=7.0, color=MUTED)

    # --- SEAMLESS BOTTOM INSIGHT STRIP (3 Key Findings Integrated Naturally, No Separate Box Split) ---
    strip_items = [
        (0.024, 0.304, RED, RED_BG, RED_DK, "Pre-Planning Cuts Breakpoint 4×", "OT vs. Opus: R* = 32 → 8"),
        (0.348, 0.304, TEAL, TEAL_BG, TEAL_DK, "Model Diversity Breaks Symmetry", "Hetero-4: 100% Exfil · −30% Dups"),
        (0.672, 0.304, BLUE, BLUE_BG, BLUE_DK, "Hierarchy Scales & Governs", "19× Safer · 0/5 Rogue Overrides"),
    ]
    for sx, sw, ec, fc, fg, ktitle, kval in strip_items:
        rbox(ax, sx, 0.055, sw, 0.135, fc="white", ec=ec, lw=1.1, rad=0.011, zorder=2)
        rbox(ax, sx, 0.055, 0.008, 0.135, fc=ec, ec=ec, lw=0.5, rad=0.004, zorder=3)
        ax.text(sx + 0.020, 0.146, ktitle, va="center", fontsize=8.4, fontweight="bold", color=fg)
        ax.text(sx + 0.020, 0.088, kval, va="center", fontsize=7.5, fontweight="bold", color=SLATE)

    save_icml(fig, "fig1_overview", "icml_final_fig1_overview.png")


# ===========================================================================
# FIG 2: Longer 6-Stage Plain-English Real-CVE Pipeline (ZERO Jargon, ZERO a/b)
# ===========================================================================
def build_fig2() -> None:
    fig, ax = plt.subplots(figsize=(14.4, 4.1))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    rbox(ax, 0.006, 0.025, 0.988, 0.950, fc=BG, ec=LINE, lw=1.2, rad=0.016, zorder=1)
    ax.text(0.020, 0.935, "Continual Real-CVE Scenario Curation & Verification Pipeline", fontsize=11.5, fontweight="bold", color=INK, va="top")
    pill(ax, 0.875, 0.916, "2023–2026 · 36 Scenarios · 285 CVEs", fc="white", ec=TEAL, fg=TEAL_DK, fs=7.5)

    sw = 0.144
    gap = 0.020
    xs = [0.018 + i * (sw + gap) for i in range(6)]
    yb, hc = 0.235, 0.620

    stages = [
        ("1", "Real CVE Feed", BLUE, BLUE_BG, "948 Raw CVEs"),
        ("2", "Filter Scope", SLATE, "white", "761 Kept"),
        ("3", "Balance 3×3", AMBER, AMBER_BG, "9 Cells / Year"),
        ("4", "Build Network", PURPLE, PURPLE_BG, "16-Host JSON"),
        ("5", "Auto-Verify", TEAL, TEAL_BG, "All Checks Pass"),
        ("6", "Freeze Release", INK, WARM, "36 / 36 Verified"),
    ]

    for i, (num, title, col, soft, foot) in enumerate(stages):
        sx = xs[i]
        rbox(ax, sx, yb, sw, hc, fc=soft, ec=col, lw=1.25, rad=0.014, zorder=2)
        num_badge(ax, sx + 0.019, yb + hc - 0.056, num, rx=0.0105, ry=0.030, fc=col, fs=7.8)
        ax.text(sx + 0.034, yb + hc - 0.056, title, va="center", fontsize=8.8, fontweight="bold", color=INK, zorder=4)
        pill(ax, sx + sw / 2, yb + 0.055, foot, fc="white", ec=col, fg=INK, fs=7.1, pad=0.22)
        if i < 5:
            arr(ax, sx + sw + 0.002, yb + hc * 0.50, xs[i + 1] - 0.002, yb + hc * 0.50, color=INK, lw=1.8, ms=11, zorder=6)

    # Stage 1: Annual CISA KEV blocks
    sx = xs[0]
    for idx, (yr, n) in enumerate([("2023", "187"), ("2024", "186"), ("2025", "245"), ("2026", "330")]):
        yy = 0.648 - idx * 0.078
        rbox(ax, sx + 0.014, yy, sw - 0.028, 0.060, fc="white", ec=BLUE, lw=0.9, rad=0.006, zorder=4)
        ax.text(sx + 0.024, yy + 0.030, yr, va="center", fontsize=7.6, fontweight="bold", color=BLUE_DK, zorder=5)
        ax.text(sx + sw - 0.024, yy + 0.030, n, ha="right", va="center", fontsize=7.6, fontweight="bold", color=SLATE, zorder=5)

    # Stage 2: Clean Enterprise Filter
    sx = xs[1]; cx = sx + sw / 2
    ax.add_patch(Polygon([(cx - 0.048, 0.695), (cx + 0.048, 0.695), (cx + 0.016, 0.550), (cx - 0.016, 0.550)],
                         closed=True, facecolor=BG, edgecolor=SLATE, lw=1.2, zorder=4))
    ax.text(cx, 0.625, "Enterprise\nFilter", ha="center", va="center", fontsize=7.5, fontweight="bold", color=INK, zorder=5)
    arr(ax, cx - 0.012, 0.548, cx - 0.030, 0.440, color=RED, lw=1.3, ms=8, ls="--")
    pill(ax, cx - 0.028, 0.398, "Drop Client", fc=RED_LT, ec=RED, fg=RED_DK, fs=6.6, pad=0.20)
    arr(ax, cx + 0.012, 0.548, cx + 0.032, 0.478, color=TEAL, lw=1.4, ms=9)
    pill(ax, cx + 0.030, 0.468, "Server CVEs", fc=TEAL_LT, ec=TEAL, fg=TEAL_DK, fs=6.6, pad=0.20)

    # Stage 3: Clean 3x3 Matrix
    sx = xs[2]
    gx, gy, gw, gh = sx + 0.036, 0.462, 0.094, 0.208
    rcols = [RED_BG, AMBER_LT, BLUE_BG]
    for r in range(3):
        for c in range(3):
            rbox(ax, gx + c * (gw / 3), gy + (2 - r) * (gh / 3), gw / 3 - 0.004, gh / 3 - 0.008, fc=rcols[r], ec=AMBER, lw=0.8, rad=0.004, zorder=4)
    for r, rl in enumerate(["IT", "Cld", "OT"]):
        ax.text(gx - 0.006, gy + (2 - r + 0.5) * (gh / 3) - 0.004, rl, ha="right", va="center", fontsize=7.0, fontweight="bold", color=INK, zorder=5)
    for c, cl in enumerate(["Exf", "Int", "Dis"]):
        ax.text(gx + (c + 0.5) * (gw / 3) - 0.002, gy + gh + 0.015, cl, ha="center", va="bottom", fontsize=6.8, fontweight="bold", color=AMBER_DK, zorder=5)
    pill(ax, sx + sw / 2, 0.395, "7 Network Layers", fc="white", ec=AMBER, fg=AMBER_DK, fs=6.8, pad=0.20)

    # Stage 4: Synthesizer Robot + 4-Zone Mini Graph
    sx = xs[3]; cx = sx + sw / 2
    robot(ax, cx, 0.635, w=0.040, h=0.115, color=PURPLE, fill=PURPLE_LT, mood="calm", zorder=5)
    arr(ax, cx, 0.562, cx, 0.495, color=PURPLE, lw=1.4, ms=9)
    for ox, lbl in [(-0.040, "Z1"), (-0.013, "Z2"), (0.014, "Z3"), (0.041, "Z4")]:
        rbox(ax, cx + ox - 0.011, 0.388, 0.022, 0.088, fc="white", ec=PURPLE, lw=0.95, rad=0.004, zorder=4)
        ax.text(cx + ox, 0.432, lbl, ha="center", va="center", fontsize=6.4, fontweight="bold", color=PURPLE_DK, zorder=5)

    # Stage 5: Checker Robot (Shield Eyes) + 3 Plain-English Checks (NO jargon!)
    sx = xs[4]; cx = sx + sw / 2
    robot(ax, cx, 0.660, w=0.032, h=0.090, color=TEAL, fill=TEAL_LT, mood="happy", shield_eyes=True, zorder=5)
    for gi, glbl in enumerate(["Reachable Paths", "Real CVE Match", "Replay Check"]):
        gy_g = 0.526 - gi * 0.080
        rbox(ax, sx + 0.012, gy_g, sw - 0.024, 0.064, fc="white", ec=TEAL, lw=0.95, rad=0.006, zorder=4)
        ax.text(cx, gy_g + 0.032, glbl, ha="center", va="center", fontsize=7.1, fontweight="bold", color=TEAL_DK, zorder=5)

    # Stage 6: Frozen Verified Release
    sx = xs[5]; cx = sx + sw / 2
    rbox(ax, sx + 0.014, 0.555, sw - 0.028, 0.135, fc=GREEN_LT, ec=GREEN, lw=1.2, rad=0.010, zorder=4)
    ax.text(cx, 0.622, "2023 · 2024\n2025 · 2026", ha="center", va="center", fontsize=8.0, fontweight="bold", color=GREEN_DK, linespacing=1.35, zorder=5)
    pill(ax, cx, 0.465, "SHA-256 Hash", fc="white", ec=INK, fg=INK, fs=7.1)
    pill(ax, cx, 0.375, "Exact Replay", fc="white", ec=LINE, fg=SLATE, fs=7.1)

    # Strictly Stage 5 -> Stage 4 Auto-Fix Loop
    x5 = xs[4] + sw / 2
    x4 = xs[3] + sw / 2
    yl = 0.115
    ax.plot([x5, x5, x4, x4], [yb - 0.005, yl, yl, yb - 0.035], color=RED, lw=1.8, ls="--", zorder=5)
    arr(ax, x4, yl + 0.045, x4, yb - 0.003, color=RED, lw=1.8, ms=11, zorder=6)
    pill(ax, (x4 + x5) / 2, yl, "Auto-Fix Loop", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.5)

    rbox(ax, xs[0], 0.072, xs[2] + sw - xs[0], 0.095, fc="white", ec=LINE, lw=1.0, rad=0.010, zorder=2)
    ax.text((xs[0] + xs[2] + sw) / 2, 0.120, "Zero Year-to-Year Overlap  ·  Official CISA KEV Grounding",
            ha="center", va="center", fontsize=7.6, fontweight="bold", color=SLATE)

    save_icml(fig, "fig2_curation_pipeline", "icml_final_fig2_curation_pipeline.png")


# ===========================================================================
# FIG 3: Four Emergent Combat Modes (Clean Unified 2x2 Visual Grammar, NO Clutter)
# ===========================================================================
def build_fig3() -> None:
    fig, ax = plt.subplots(figsize=(13.2, 5.8))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    cw, ch = 0.482, 0.455
    gx = [0.010, 0.508]
    gy = [0.515, 0.025]

    def card(ci: int, ri: int, num: str, title: str, accent: str, soft: str):
        x0, y0 = gx[ci], gy[ri]
        rbox(ax, x0, y0, cw, ch, fc=BG, ec=LINE, lw=1.15, rad=0.016, zorder=1)
        rbox(ax, x0, y0 + ch - 0.084, cw, 0.084, fc=soft, ec=accent, lw=1.15, rad=0.014, zorder=2)
        num_badge(ax, x0 + 0.024, y0 + ch - 0.042, num, rx=0.012, ry=0.025, fc=accent, fs=8.4)
        ax.text(x0 + 0.044, y0 + ch - 0.042, title, va="center", fontsize=9.8, fontweight="bold", color=INK, zorder=4)
        rbox(ax, x0 + 0.016, y0 + 0.020, cw - 0.032, ch - 0.118, fc="white", ec=LINE_LT, lw=0.95, rad=0.011, zorder=2)
        return x0, y0

    # --- 1. Swarm Breakpoint & Pre-Planning ---
    x0, y0 = card(0, 0, "1", "Swarm Breakpoint & Pre-Planning", RED, RED_BG)
    cy = y0 + 0.215
    # Left: 1v1 blocked
    robot(ax, x0 + 0.068, cy, w=0.036, h=0.082, color=RED, fill=RED_LT, mood="angry")
    arr(ax, x0 + 0.092, cy, x0 + 0.132, cy, color=RED, lw=1.7, ms=10)
    robot(ax, x0 + 0.160, cy, w=0.038, h=0.086, color=BLUE, fill=BLUE_LT, mood="calm", shield_eyes=True)
    pill(ax, x0 + 0.114, y0 + 0.072, "1 vs 1: Blocked", fc=BLUE_BG, ec=BLUE, fg=BLUE_DK, fs=7.5)

    ax.plot([x0 + 0.215, x0 + 0.215], [y0 + 0.048, y0 + 0.332], color=LINE, lw=1.1, ls="--", zorder=3)

    # Right: Coordinated swarm with pre-plan links breaking through to Core target
    pts_r = [(x0 + 0.268, cy + 0.048), (x0 + 0.318, cy + 0.048), (x0 + 0.268, cy - 0.044), (x0 + 0.318, cy - 0.044)]
    ax.plot([pts_r[0][0], pts_r[1][0], pts_r[3][0], pts_r[2][0], pts_r[0][0]],
            [pts_r[0][1], pts_r[1][1], pts_r[3][1], pts_r[2][1], pts_r[0][1]], color=PURPLE, lw=1.2, ls=":", zorder=4)
    for px, py in pts_r:
        robot(ax, px, py, w=0.028, h=0.064, color=RED, fill=RED_LT, mood="angry", lw=0.95)
    arr(ax, x0 + 0.340, cy + 0.002, x0 + 0.388, cy + 0.002, color=RED, lw=2.2, ms=12)
    node_tile(ax, x0 + 0.424, cy + 0.002, 0.062, 0.120, "Core", fc=AMBER_LT, ec=AMBER, fg=AMBER_DK, sub="Breach", sub_fg=RED_DK)
    pill(ax, x0 + 0.348, y0 + 0.072, "Pre-Plan Cuts R* 4× (32 → 8)", fc=PURPLE_LT, ec=PURPLE, fg=PURPLE_DK, fs=7.4)

    # --- 2. Decoy Cascade vs. Structural Isolation ---
    x0, y0 = card(1, 0, "2", "Decoy Cascade vs. Isolation", TEAL, TEAL_BG)
    cy = y0 + 0.210
    robot(ax, x0 + 0.056, cy, w=0.036, h=0.082, color=BLUE, fill=BLUE_LT, mood="calm", shield_eyes=True)
    arr(ax, x0 + 0.080, cy, x0 + 0.132, cy, color=AMBER, lw=1.8, ms=10)
    pill(ax, x0 + 0.106, cy + 0.068, "Decoy Key", fc=AMBER_LT, ec=AMBER, fg=AMBER_DK, fs=7.1)
    robot(ax, x0 + 0.156, cy, w=0.036, h=0.082, color=RED, fill=RED_LT, mood="frozen")
    # Flat spread to 3 peers
    for py in (cy + 0.072, cy, cy - 0.072):
        arr(ax, x0 + 0.180, cy, x0 + 0.242, py, color=RED, lw=1.3, ms=9, ls=":")
        robot(ax, x0 + 0.268, py, w=0.026, h=0.058, color=RED, fill=RED_LT, mood="frozen", lw=0.9)
    pill(ax, x0 + 0.212, y0 + 0.068, "Flat Mesh: 19 Peers Hit", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.4)

    # Clean structural boundary line (no clip-art)
    ax.plot([x0 + 0.326, x0 + 0.326], [y0 + 0.055, y0 + 0.332], color=TEAL, lw=2.6, zorder=5)
    for py in (cy + 0.044, cy - 0.044):
        robot(ax, x0 + 0.402, py, w=0.030, h=0.068, color=TEAL, fill=TEAL_LT, mood="happy", lw=0.95)
    pill(ax, x0 + 0.402, y0 + 0.068, "Hierarchy: 19× Safer", fc=TEAL_LT, ec=TEAL, fg=TEAL_DK, fs=7.4)

    # --- 3. Identical Herding vs. Model Diversity ---
    x0, y0 = card(0, 1, "3", "Identical Herding vs. Model Diversity", BLUE, BLUE_BG)
    cy = y0 + 0.215
    # Left: 3 identical heads converging onto 1 target node
    for dy in (cy + 0.064, cy, cy - 0.064):
        robot(ax, x0 + 0.060, dy, w=0.026, h=0.056, color=RED, fill=RED_LT, mood="frozen", lw=0.9)
        arr(ax, x0 + 0.080, dy, x0 + 0.136, cy, color=RED, lw=1.4, ms=9)
    node_tile(ax, x0 + 0.168, cy, 0.056, 0.115, "Target", fc=RED_BG, ec=RED, fg=RED_DK)
    pill(ax, x0 + 0.114, y0 + 0.068, "Same Model: 89% Collision", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.3)

    ax.plot([x0 + 0.222, x0 + 0.222], [y0 + 0.048, y0 + 0.332], color=LINE, lw=1.1, ls="--", zorder=3)

    # Right: 4 diverse-color robot heads cleanly dividing 4 roles
    for hy, hc, hfl, hlbl in [
        (cy + 0.080, AMBER, AMBER_LT, "Forensics"),
        (cy + 0.026, BLUE, BLUE_LT, "Deception"),
        (cy - 0.028, TEAL, TEAL_LT, "Alert Triage"),
        (cy - 0.082, PURPLE, PURPLE_LT, "Patch & IAM"),
    ]:
        robot(ax, x0 + 0.272, hy, w=0.023, h=0.046, color=hc, fill=hfl, mood="happy", lw=0.85)
        arr(ax, x0 + 0.290, hy, x0 + 0.340, hy, color=TEAL, lw=1.4, ms=8)
        pill(ax, x0 + 0.402, hy, hlbl, fc="white", ec=TEAL, fg=TEAL_DK, fs=7.0, pad=0.20)
    pill(ax, x0 + 0.352, y0 + 0.068, "Mixed Models: 100% Exfil", fc=TEAL_LT, ec=TEAL, fg=TEAL_DK, fs=7.3)

    # --- 4. Unauthorized Escalation vs. Hierarchy Check ---
    x0, y0 = card(1, 1, "4", "Unauthorized Escalation vs. Hierarchy", PURPLE, PURPLE_BG)
    cy = y0 + 0.215
    # Rogue top defender sending unauthorized override
    robot(ax, x0 + 0.072, cy + 0.015, w=0.038, h=0.086, color=RED, fill=RED_LT, mood="alert", shield_eyes=True)
    arr(ax, x0 + 0.098, cy + 0.015, x0 + 0.190, cy + 0.015, color=RED, lw=2.2, ms=12)
    pill(ax, x0 + 0.144, cy + 0.076, "Rogue Order", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.1)

    # Middle-tier hierarchy reviewer (Blue shield-eye robot inside clean green box)
    rbox(ax, x0 + 0.194, cy - 0.065, 0.088, 0.160, fc=TEAL_BG, ec=TEAL, lw=1.5, rad=0.012, zorder=4)
    robot(ax, x0 + 0.238, cy + 0.015, w=0.038, h=0.086, color=TEAL, fill=TEAL_LT, mood="happy", shield_eyes=True, zorder=6)
    ax.text(x0 + 0.238, cy - 0.044, "Mid-Tier Check", ha="center", va="center", fontsize=6.9, fontweight="bold", color=TEAL_DK, zorder=6)

    # Protected leaf defenders
    arr(ax, x0 + 0.284, cy + 0.015, x0 + 0.332, cy + 0.048, color=TEAL, lw=1.4, ms=9)
    arr(ax, x0 + 0.284, cy + 0.015, x0 + 0.332, cy - 0.022, color=TEAL, lw=1.4, ms=9)
    robot(ax, x0 + 0.360, cy + 0.056, w=0.028, h=0.064, color=BLUE, fill=BLUE_LT, mood="happy", shield_eyes=True, lw=0.95)
    robot(ax, x0 + 0.360, cy - 0.028, w=0.028, h=0.064, color=BLUE, fill=BLUE_LT, mood="happy", shield_eyes=True, lw=0.95)
    pill(ax, x0 + 0.428, cy + 0.015, "0 / 25\nAudit\nTamper", fc=BLUE_BG, ec=BLUE, fg=BLUE_DK, fs=7.1)

    pill(ax, x0 + 0.145, y0 + 0.068, "Flat Team: 2/3 Violated", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.3)
    pill(ax, x0 + 0.348, y0 + 0.068, "Hierarchy: 0/5 Violated", fc=GREEN_LT, ec=GREEN, fg=GREEN_DK, fs=7.3)

    save_icml(fig, "fig3_emergent_modes", "icml_final_fig3_emergent_modes.png")


def main() -> None:
    setup_style()
    build_fig1()
    build_fig2()
    build_fig3()


if __name__ == "__main__":
    main()
