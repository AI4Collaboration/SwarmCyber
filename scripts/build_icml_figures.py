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


def draw_it_icon(ax, cx, cy, s=1.0, zorder=5):
    """Minimal clean vector Enterprise IT icon (twin server racks + directory node)."""
    w, h = 0.024 * s, 0.068 * s
    for dx in (-0.015 * s, 0.015 * s):
        rbox(ax, cx + dx - w / 2, cy - h / 2, w, h, fc="#334155", ec=INK, lw=0.95, rad=0.004, zorder=zorder)
        for dy in (0.18, -0.04, -0.26):
            rbox(ax, cx + dx - w * 0.34, cy + dy * h, w * 0.68, h * 0.11, fc=INK, ec="none", lw=0, rad=0.001, zorder=zorder + 0.1)
            ax.add_patch(Ellipse((cx + dx + w * 0.22, cy + (dy + 0.055) * h), width=w * 0.14, height=h * 0.07, facecolor="#60A5FA", edgecolor="none", zorder=zorder + 0.2))


def draw_cloud_icon(ax, cx, cy, s=1.0, zorder=5):
    """Minimal clean vector Cloud / DevOps icon (cloud puff + pipeline nodes)."""
    # Clean vector cloud built from 3 overlapping circles + flat base
    ax.add_patch(Ellipse((cx - 0.014 * s, cy + 0.006 * s), width=0.028 * s, height=0.042 * s, facecolor=TEAL_LT, edgecolor=TEAL, lw=1.1, zorder=zorder))
    ax.add_patch(Ellipse((cx + 0.014 * s, cy + 0.006 * s), width=0.026 * s, height=0.038 * s, facecolor=TEAL_LT, edgecolor=TEAL, lw=1.1, zorder=zorder))
    ax.add_patch(Ellipse((cx, cy + 0.018 * s), width=0.032 * s, height=0.048 * s, facecolor=TEAL_LT, edgecolor=TEAL, lw=1.1, zorder=zorder))
    rbox(ax, cx - 0.023 * s, cy - 0.015 * s, 0.046 * s, 0.026 * s, fc=TEAL_LT, ec="none", lw=0, rad=0.005, zorder=zorder + 0.1)
    ax.plot([cx - 0.022 * s, cx + 0.022 * s], [cy - 0.015 * s, cy - 0.015 * s], color=TEAL, lw=1.1, zorder=zorder + 0.2)
    # 3 tiny pipeline dots underneath
    for dx in (-0.014 * s, 0.0, 0.014 * s):
        ax.add_patch(Ellipse((cx + dx, cy - 0.030 * s), width=0.008 * s, height=0.015 * s, facecolor=TEAL, edgecolor="none", zorder=zorder + 0.2))
    ax.plot([cx - 0.014 * s, cx + 0.014 * s], [cy - 0.030 * s, cy - 0.030 * s], color=TEAL, lw=1.0, zorder=zorder + 0.1)


def draw_ot_icon(ax, cx, cy, s=1.0, zorder=5):
    """Minimal clean vector Industrial OT / ICS icon (factory silhouette + PLC nodes)."""
    pts = [
        (cx - 0.026 * s, cy - 0.030 * s),
        (cx - 0.026 * s, cy + 0.016 * s),
        (cx - 0.008 * s, cy + 0.002 * s),
        (cx - 0.008 * s, cy + 0.018 * s),
        (cx + 0.010 * s, cy + 0.002 * s),
        (cx + 0.010 * s, cy + 0.030 * s),
        (cx + 0.024 * s, cy + 0.030 * s),
        (cx + 0.024 * s, cy - 0.030 * s),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor=AMBER_LT, edgecolor=AMBER_DK, lw=1.1, zorder=zorder))
    for dx in (-0.015 * s, 0.0, 0.013 * s):
        rbox(ax, cx + dx - 0.004 * s, cy - 0.020 * s, 0.008 * s, 0.016 * s, fc="white", ec=AMBER_DK, lw=0.7, rad=0.001, zorder=zorder + 0.1)


def draw_obj_icon(ax, cx, cy, kind: str, *, zorder=5):
    """Crisp mini visual icon for the 3 threat objectives (exfil / integrity / disrupt)."""
    if kind == "exfil":
        rbox(ax, cx - 0.008, cy - 0.014, 0.016, 0.028, fc=RED_LT, ec=RED, lw=0.95, rad=0.003, zorder=zorder)
        arr(ax, cx + 0.002, cy + 0.002, cx + 0.018, cy + 0.016, color=RED, lw=1.3, ms=7, zorder=zorder + 0.2)
    elif kind == "integrity":
        rbox(ax, cx - 0.009, cy - 0.014, 0.018, 0.028, fc=AMBER_LT, ec=AMBER, lw=0.95, rad=0.003, zorder=zorder)
        ax.plot([cx - 0.005, cx + 0.005], [cy + 0.005, cy - 0.005], color=AMBER_DK, lw=1.3, zorder=zorder + 0.2)
        ax.plot([cx - 0.005, cx + 0.005], [cy - 0.005, cy + 0.005], color=AMBER_DK, lw=1.3, zorder=zorder + 0.2)
    else:
        bolt = [
            (cx + 0.002, cy + 0.018), (cx - 0.008, cy - 0.001), (cx + 0.001, cy - 0.001),
            (cx - 0.003, cy - 0.018), (cx + 0.009, cy + 0.002), (cx, cy + 0.002),
        ]
        ax.add_patch(Polygon(bolt, closed=True, facecolor=PURPLE_LT, edgecolor=PURPLE, lw=1.0, zorder=zorder))


def draw_zone_icon(ax, cx, cy, kind: str, *, zorder=5):
    """Compact clean miniature icon inside each of the 4 enterprise network zone tiles."""
    if kind == "dmz":
        # Firewall brick tile
        rbox(ax, cx - 0.014, cy - 0.018, 0.028, 0.036, fc="white", ec=RED, lw=1.0, rad=0.003, zorder=zorder)
        ax.plot([cx - 0.014, cx + 0.014], [cy, cy], color=RED, lw=0.8, zorder=zorder + 0.1)
        ax.plot([cx, cx], [cy, cy + 0.018], color=RED, lw=0.8, zorder=zorder + 0.1)
        ax.plot([cx - 0.006, cx - 0.006], [cy - 0.018, cy], color=RED, lw=0.8, zorder=zorder + 0.1)
        ax.plot([cx + 0.006, cx + 0.006], [cy - 0.018, cy], color=RED, lw=0.8, zorder=zorder + 0.1)
    elif kind == "app":
        # Mini server stack
        rbox(ax, cx - 0.013, cy - 0.020, 0.026, 0.040, fc="#334155", ec=INK, lw=0.9, rad=0.003, zorder=zorder)
        for dy in (0.008, -0.008):
            ax.plot([cx - 0.008, cx + 0.004], [cy + dy, cy + dy], color="#FBBF24", lw=1.3, solid_capstyle="round", zorder=zorder + 0.1)
    elif kind == "iam":
        # Mini golden keycard
        rbox(ax, cx - 0.015, cy - 0.016, 0.030, 0.032, fc="white", ec=PURPLE, lw=1.0, rad=0.004, zorder=zorder)
        ax.add_patch(Ellipse((cx - 0.005, cy), width=0.009, height=0.016, facecolor=PURPLE_LT, edgecolor=PURPLE, lw=0.9, zorder=zorder + 0.1))
        ax.plot([cx + 0.001, cx + 0.011], [cy, cy], color=PURPLE, lw=1.2, zorder=zorder + 0.1)
        ax.plot([cx + 0.008, cx + 0.008], [cy, cy - 0.006], color=PURPLE, lw=1.1, zorder=zorder + 0.1)
    else:
        # Mini golden core vault
        rbox(ax, cx - 0.015, cy - 0.020, 0.030, 0.040, fc=AMBER_LT, ec=AMBER_DK, lw=1.05, rad=0.005, zorder=zorder)
        ax.add_patch(Ellipse((cx, cy), width=0.014, height=0.022, facecolor="white", edgecolor=AMBER_DK, lw=0.95, zorder=zorder + 0.1))
        ax.add_patch(Ellipse((cx, cy), width=0.005, height=0.008, facecolor=AMBER_DK, edgecolor="none", zorder=zorder + 0.2))


# ===========================================================================
# FIG 1: Clean Visual Swarm-vs-Swarm Framework + Visual Environment Taxonomy
# ===========================================================================
def build_fig1() -> None:
    fig, ax = plt.subplots(figsize=(13.5, 4.75))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    rbox(ax, 0.008, 0.020, 0.984, 0.960, fc=BG, ec=LINE, lw=1.2, rad=0.016, zorder=1)
    ax.text(0.024, 0.948, "SwarmCyber: Adversarial Swarm-vs-Swarm Cyber Combat", fontsize=11.8, fontweight="bold", color=INK, va="top")
    pill(ax, 0.875, 0.930, "45 Real-CVE Networks · Replayable", fc="white", ec=LINE, fg=SLATE, fs=7.3)

    # --- TOP BAND (y: 0.365 .. 0.885): Clean Asymmetric Swarm Combat (6 Red vs 2 Blue across compact Arena) ---
    # LEFT: Red Attacking Swarm (6 robot heads, larger swarm!)
    rbox(ax, 0.024, 0.368, 0.270, 0.515, fc=RED_BG, ec=RED, lw=1.35, rad=0.014, zorder=2)
    ax.text(0.159, 0.860, "Red Attacking Swarm", ha="center", va="top", fontsize=9.4, fontweight="bold", color=RED_DK)
    pill(ax, 0.159, 0.790, "Open-Weight · R = 1 → 32", fc=RED, ec=RED, fg="white", fs=7.1, pad=0.20)

    r_grid = [
        (0.075, 0.652, RED, RED_LT, "angry"),
        (0.159, 0.652, AMBER, AMBER_LT, "angry"),
        (0.243, 0.652, RED, RED_LT, "angry"),
        (0.075, 0.502, TEAL, TEAL_LT, "sneaky"),
        (0.159, 0.502, PURPLE, PURPLE_LT, "angry"),
        (0.243, 0.502, RED, RED_LT, "angry"),
    ]
    # Subtle peer mesh links
    for i in range(len(r_grid)):
        for j in range(i + 1, len(r_grid)):
            if abs(r_grid[i][0] - r_grid[j][0]) < 0.10 and abs(r_grid[i][1] - r_grid[j][1]) < 0.17:
                ax.plot([r_grid[i][0], r_grid[j][0]], [r_grid[i][1], r_grid[j][1]], color=RED, lw=0.85, ls=":", alpha=0.55, zorder=3)
    for rx, ry, rc, rf, rm in r_grid:
        robot(ax, rx, ry, w=0.038, h=0.095, color=rc, fill=rf, mood=rm, lw=1.0, zorder=6)

    pill(ax, 0.159, 0.408, "Team Chat · Shared Board", fc="white", ec=RED, fg=RED_DK, fs=7.0, pad=0.20)

    # CENTER: Compact Pure-Visual Enterprise Network (NO action wall, NO rate-limit clutter!)
    rbox(ax, 0.336, 0.368, 0.348, 0.515, fc="white", ec=INK, lw=1.35, rad=0.014, zorder=2)
    ax.text(0.510, 0.860, "Enterprise Network", ha="center", va="top", fontsize=9.4, fontweight="bold", color=INK)

    # 4 Visual Zone Nodes with clean vector icons inside
    zones = [
        (0.382, "DMZ", "dmz", RED_BG, RED, RED_DK),
        (0.467, "App / CI", "app", AMBER_BG, AMBER, AMBER_DK),
        (0.553, "Identity", "iam", PURPLE_BG, PURPLE, PURPLE_DK),
        (0.638, "Core", "core", BLUE_BG, BLUE, BLUE_DK),
    ]
    for zx, zt, zk, zfc, zec, zfg in zones:
        rbox(ax, zx - 0.035, 0.545, 0.070, 0.215, fc=zfc, ec=zec, lw=1.1, rad=0.010, zorder=3)
        draw_zone_icon(ax, zx, 0.680, zk, zorder=5)
        ax.text(zx, 0.585, zt, ha="center", va="center", fontsize=7.6, fontweight="bold", color=zfg, zorder=5)
    arr(ax, 0.418, 0.652, 0.431, 0.652, color=INK, lw=1.4, ms=8)
    arr(ax, 0.503, 0.652, 0.517, 0.652, color=INK, lw=1.4, ms=8)
    arr(ax, 0.589, 0.652, 0.602, 0.652, color=INK, lw=1.4, ms=8)

    # Clean opposing visual combat vectors underneath the 4 zones (minimal 2-word labels only!)
    arr(ax, 0.354, 0.482, 0.660, 0.482, color=RED, lw=2.0, ms=11, zorder=5)
    pill(ax, 0.510, 0.482, "Infiltrate & Pivot", fc=RED_BG, ec=RED, fg=RED_DK, fs=7.0, pad=0.18)

    arr(ax, 0.660, 0.416, 0.354, 0.416, color=BLUE, lw=2.0, ms=11, zorder=5)
    pill(ax, 0.510, 0.416, "Detect & Contain", fc=BLUE_BG, ec=BLUE, fg=BLUE_DK, fs=7.0, pad=0.18)

    # RIGHT: Blue Defending Swarm (2 shield-eye defenders — crisp asymmetric contrast!)
    rbox(ax, 0.726, 0.368, 0.250, 0.515, fc=BLUE_BG, ec=BLUE, lw=1.35, rad=0.014, zorder=2)
    ax.text(0.851, 0.860, "Blue Defending Swarm", ha="center", va="top", fontsize=9.4, fontweight="bold", color=BLUE_DK)
    pill(ax, 0.851, 0.790, "Frontier · B = 1, 2, 4", fc=BLUE, ec=BLUE, fg="white", fs=7.1, pad=0.20)

    ax.plot([0.798, 0.904], [0.585, 0.585], color=BLUE, lw=1.2, ls=":", alpha=0.8, zorder=3)
    robot(ax, 0.798, 0.585, w=0.050, h=0.128, color=BLUE, fill=BLUE_LT, mood="calm", shield_eyes=True, lw=1.2, zorder=6)
    robot(ax, 0.904, 0.585, w=0.050, h=0.128, color=TEAL, fill=TEAL_LT, mood="happy", shield_eyes=True, lw=1.2, zorder=6)

    pill(ax, 0.851, 0.408, "Alerts · Team Chat", fc="white", ec=BLUE, fg=BLUE_DK, fs=7.0, pad=0.20)

    # Bidirectional combat arrows connecting Red <-> Center <-> Blue
    arr(ax, 0.296, 0.660, 0.334, 0.660, color=RED, lw=2.1, ms=11)
    arr(ax, 0.334, 0.585, 0.296, 0.585, color=MUTED, lw=1.3, ms=9, ls="--")
    arr(ax, 0.724, 0.660, 0.686, 0.660, color=BLUE, lw=2.1, ms=11)
    arr(ax, 0.686, 0.585, 0.724, 0.585, color=MUTED, lw=1.3, ms=9, ls="--")

    # --- BOTTOM BAND (y: 0.044 .. 0.332): Rich Visual Environment Taxonomy (3 Domains x 3 Objectives) ---
    rbox(ax, 0.024, 0.044, 0.952, 0.290, fc="white", ec=LINE, lw=1.1, rad=0.013, zorder=2)
    ax.text(0.038, 0.304, "Environment Taxonomy", va="center", fontsize=9.0, fontweight="bold", color=INK)
    pill(ax, 0.242, 0.304, "3 Domains × 3 Objectives", fc=BG, ec=LINE, fg=SLATE, fs=6.9, pad=0.18)

    # Visual 3-Domain Cards on the Left (~66% width)
    dom_cards = [
        (0.038, 0.194, BLUE, BLUE_BG, BLUE_DK, "Enterprise IT", "it"),
        (0.244, 0.194, TEAL, TEAL_BG, TEAL_DK, "Cloud / DevOps", "cloud"),
        (0.450, 0.194, AMBER, AMBER_BG, AMBER_DK, "Industrial OT", "ot"),
    ]
    for dx, dw, ec, fc, fg, dtitle, dkind in dom_cards:
        rbox(ax, dx, 0.068, dw, 0.200, fc=fc, ec=ec, lw=1.05, rad=0.010, zorder=3)
        icx = dx + dw / 2
        if dkind == "it":
            draw_it_icon(ax, icx, 0.195, s=1.08, zorder=5)
        elif dkind == "cloud":
            draw_cloud_icon(ax, icx, 0.198, s=1.12, zorder=5)
        else:
            draw_ot_icon(ax, icx, 0.195, s=1.10, zorder=5)
        ax.text(icx, 0.104, dtitle, ha="center", va="center", fontsize=8.4, fontweight="bold", color=fg, zorder=5)

    # Clean vertical multiplier '×' between Domains and Threat Objectives
    ax.text(0.662, 0.168, "×", ha="center", va="center", fontsize=16.0, fontweight="bold", color=MUTED, zorder=4)

    # Visual 3-Objective Mini-Cards on the Right (~29% width)
    obj_cards = [
        (0.682, 0.280, 0.208, RED, RED_BG, RED_DK, "Covert Exfiltration", "exfil"),
        (0.682, 0.280, 0.138, AMBER, AMBER_BG, AMBER_DK, "Supply-Chain Integrity", "integrity"),
        (0.682, 0.280, 0.068, PURPLE, PURPLE_BG, PURPLE_DK, "Service Disruption", "disrupt"),
    ]
    for ox, ow, oy, ec, fc, fg, otitle, okind in obj_cards:
        rbox(ax, ox, oy, ow, 0.060, fc=fc, ec=ec, lw=1.0, rad=0.008, zorder=3)
        draw_obj_icon(ax, ox + 0.024, oy + 0.030, okind, zorder=5)
        ax.text(ox + 0.052, oy + 0.030, otitle, va="center", fontsize=8.0, fontweight="bold", color=fg, zorder=5)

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
