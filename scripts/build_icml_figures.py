"""Generate publication-ready ICML two-column figure* schematics (pure vector PDF + 300 DPI PNG)
with clean SwarmHarm-style vector robot-head avatars, restrained academic typography, and zero charts:

  - assets/paper/fig1_overview.{pdf,png}:
      (a) Overall Setting (Open-Weight Red Swarm vs. Frontier Closed-Weight Blue in Hermetic Arena)
      (b) Key Headline Findings (only the 3 core takeaways — no topology clutter)
  - assets/paper/fig2_curation_pipeline.{pdf,png}:
      6-Stage Continual Real-CVE Data Curation & Automated Verification Pipeline (SwarmCyber-Live)
      with Gate-Feedback Auto-Repair Loop (Stage 5 -> Stage 4) and exact verified funnel counts
  - assets/paper/fig3_emergent_modes.{pdf,png}:
      6 Emergent Multi-Agent Cyber Combat Modes (clean 2x3 academic visual schematics, (a)-(f))
"""

from __future__ import annotations

from pathlib import Path
import shutil
import sys
from typing import Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Arc, Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

# Restrained ICML Academic Color System
INK = "#0F172A"
INK_SUB = "#475569"
INK_MUTE = "#64748B"
SURF = "#F8FAFC"
SURF_WARM = "#FBF9F5"
BORDER = "#CBD5E1"
BORDER_LT = "#E2E8F0"

RED = "#C0392B"
RED_FILL = "#E06D65"
RED_SOFT = "#FEF2F2"
RED_DARK = "#8E241C"

BLUE = "#1E56A0"
BLUE_FILL = "#6FA0D8"
BLUE_SOFT = "#EFF6FF"
BLUE_DARK = "#143A6B"

TEAL = "#0F766E"
TEAL_FILL = "#63B3A8"
TEAL_SOFT = "#F0FDFA"
TEAL_DARK = "#0A524C"

AMBER = "#B97316"
AMBER_FILL = "#E4BE74"
AMBER_SOFT = "#FFFBEB"
AMBER_DARK = "#854D0E"

PURPLE = "#6D35B8"
PURPLE_FILL = "#A88BD8"
PURPLE_SOFT = "#F5F3FF"
PURPLE_DARK = "#4C1D95"

SLATE_FILL = "#94A3B8"

ROOT = Path(__file__).resolve().parent.parent
PAPER_DIR = ROOT / "assets" / "paper"
ARTIFACT_DIR = Path("/opt/cursor/artifacts/assets")


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Inter", "Helvetica", "Arial", "DejaVu Sans"],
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
    fig.savefig(png_p, dpi=300, bbox_inches="tight", pad_inches=0.10, facecolor="white")
    fig.savefig(pdf_p, bbox_inches="tight", pad_inches=0.10, facecolor="white")
    plt.close(fig)
    shutil.copy2(png_p, ARTIFACT_DIR / art_name)
    print(f"Saved {png_p.relative_to(ROOT)}, {pdf_p.relative_to(ROOT)} & {ARTIFACT_DIR / art_name}")


def rbox(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fc: str = "white",
    ec: str = BORDER,
    lw: float = 0.9,
    rad: float = 0.012,
    ls: str = "-",
    zorder: int = 2,
) -> FancyBboxPatch:
    p = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0.0,rounding_size={rad}",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        linestyle=ls,
        zorder=zorder,
    )
    ax.add_patch(p)
    return p


def arr(
    ax: plt.Axes,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    *,
    color: str = INK_SUB,
    lw: float = 1.25,
    rad: float = 0.0,
    style: str = "-|>",
    ms: float = 10,
    ls: str = "-",
    zorder: int = 5,
) -> None:
    ax.add_patch(
        FancyArrowPatch(
            (x1, y1),
            (x2, y2),
            arrowstyle=style,
            mutation_scale=ms,
            color=color,
            linewidth=lw,
            linestyle=ls,
            connectionstyle=f"arc3,rad={rad}",
            zorder=zorder,
        )
    )


def pill(
    ax: plt.Axes,
    x: float,
    y: float,
    text: str,
    *,
    fc: str = "white",
    ec: str = BORDER,
    fg: str = INK,
    fs: float = 7.2,
    bold: bool = True,
    ha: str = "center",
    zorder: int = 7,
) -> None:
    ax.text(
        x,
        y,
        text,
        ha=ha,
        va="center",
        fontsize=fs,
        fontweight="bold" if bold else "normal",
        color=fg,
        bbox=dict(boxstyle="round,pad=0.24,rounding_size=0.35", facecolor=fc, edgecolor=ec, linewidth=0.75),
        zorder=zorder,
    )


def draw_robot_head(
    ax: plt.Axes,
    cx: float,
    cy: float,
    *,
    w: float = 0.036,
    h: float = 0.056,
    fc: str = BLUE_FILL,
    ec: str = "#1E293B",
    mood: str = "neutral",
    lw: float = 1.05,
    zorder: int = 6,
) -> None:
    """Crisp pure-vector SwarmHarm-style rounded-cube little robot head avatar (infinite PDF resolution)."""
    # Side ear pegs
    ear_w, ear_h = w * 0.14, h * 0.30
    rbox(ax, cx - w / 2 - ear_w * 0.72, cy - ear_h / 2, ear_w, ear_h, fc=fc, ec=ec, lw=lw * 0.9, rad=min(w, h) * 0.08, zorder=zorder - 0.2)
    rbox(ax, cx + w / 2 - ear_w * 0.28, cy - ear_h / 2, ear_w, ear_h, fc=fc, ec=ec, lw=lw * 0.9, rad=min(w, h) * 0.08, zorder=zorder - 0.2)
    # Top antenna stub peg
    peg_w, peg_h = w * 0.17, h * 0.18
    rbox(ax, cx - peg_w / 2, cy + h / 2 - peg_h * 0.22, peg_w, peg_h, fc=fc, ec=ec, lw=lw * 0.9, rad=min(w, h) * 0.08, zorder=zorder - 0.2)
    # Main rounded-cube head
    rbox(ax, cx - w / 2, cy - h / 2, w, h, fc=fc, ec=ec, lw=lw, rad=min(w, h) * 0.24, zorder=zorder)
    # Subtle top highlight band for soft 3D depth
    rbox(ax, cx - w * 0.36, cy + h * 0.26, w * 0.72, h * 0.12, fc="white", ec="none", lw=0, rad=min(w, h) * 0.05, zorder=zorder + 0.1).set_alpha(0.26)
    # Eyes (aspect-corrected ellipses via data coords)
    ey = cy + h * 0.03
    edx = w * 0.21
    erx, ery = w * 0.115, h * 0.165
    for sx in (-1, 1):
        ex = cx + sx * edx
        # White sclera
        ax.add_patch(
            matplotlib.patches.Ellipse((ex, ey), width=erx * 2, height=ery * 2, facecolor="white", edgecolor=ec, linewidth=lw * 0.85, zorder=zorder + 0.3)
        )
        # Pupil
        px_off = (w * 0.02) if mood in ("attack", "alert") else 0.0
        ax.add_patch(
            matplotlib.patches.Ellipse((ex + px_off, ey - ery * 0.05), width=erx * 0.95, height=ery * 1.0, facecolor=ec, edgecolor="none", zorder=zorder + 0.4)
        )
    # Expressive micro-brow / mouth
    if mood == "attack":
        # Determined angled brows
        ax.plot([cx - edx - erx * 0.7, cx - edx + erx * 0.8], [ey + ery * 1.35, ey + ery * 0.95], color=ec, lw=lw * 0.95, zorder=zorder + 0.5)
        ax.plot([cx + edx - erx * 0.8, cx + edx + erx * 0.7], [ey + ery * 0.95, ey + ery * 1.35], color=ec, lw=lw * 0.95, zorder=zorder + 0.5)
        ax.plot([cx - w * 0.09, cx + w * 0.09], [cy - h * 0.24, cy - h * 0.24], color=ec, lw=lw * 0.85, zorder=zorder + 0.5)
    elif mood == "alert":
        # Open 'o' mouth for alarm/cascade
        ax.add_patch(
            matplotlib.patches.Ellipse((cx, cy - h * 0.24), width=w * 0.13, height=h * 0.14, facecolor="white", edgecolor=ec, linewidth=lw * 0.8, zorder=zorder + 0.5)
        )
    elif mood == "sleep":
        # Tiny smirk
        ax.add_patch(Arc((cx, cy - h * 0.21), width=w * 0.22, height=h * 0.16, theta1=200, theta2=340, color=ec, lw=lw * 0.85, zorder=zorder + 0.5))
    else:
        # Clean calm smile
        ax.add_patch(Arc((cx, cy - h * 0.20), width=w * 0.20, height=h * 0.15, theta1=205, theta2=335, color=ec, lw=lw * 0.85, zorder=zorder + 0.5))


def draw_shield(ax: plt.Axes, cx: float, cy: float, w: float, h: float, *, fc: str = BLUE_SOFT, ec: str = BLUE, lw: float = 1.2, zorder: int = 6) -> None:
    pts = [
        (cx, cy + h * 0.52),
        (cx + w * 0.48, cy + h * 0.30),
        (cx + w * 0.42, cy - h * 0.12),
        (cx, cy - h * 0.52),
        (cx - w * 0.42, cy - h * 0.12),
        (cx - w * 0.48, cy + h * 0.30),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=zorder))


def draw_server_node(ax: plt.Axes, cx: float, cy: float, w: float, h: float, label: str, *, accent: str = INK_SUB, fc: str = "#334155", zorder: int = 5) -> None:
    rbox(ax, cx - w / 2, cy - h / 2, w, h, fc=fc, ec="#1E293B", lw=0.9, rad=min(w, h) * 0.14, zorder=zorder)
    # 2 clean rack slots
    for dy in (0.18, -0.14):
        rbox(ax, cx - w * 0.36, cy + dy * h, w * 0.72, h * 0.14, fc="#1E293B", ec="none", lw=0, rad=0.002, zorder=zorder + 0.1)
        ax.add_patch(Circle((cx + w * 0.24, cy + (dy + 0.07) * h), radius=min(w, h) * 0.06, facecolor=accent, edgecolor="none", zorder=zorder + 0.2))
    ax.text(cx, cy - h / 2 - 0.022, label, ha="center", va="top", fontsize=7.0, fontweight="bold", color=INK, zorder=zorder + 0.3)


def draw_vault(ax: plt.Axes, cx: float, cy: float, w: float, h: float, label: str = "Vault", *, zorder: int = 5) -> None:
    rbox(ax, cx - w / 2, cy - h / 2, w, h, fc="#F5D07A", ec=AMBER_DARK, lw=1.0, rad=min(w, h) * 0.16, zorder=zorder)
    ax.add_patch(matplotlib.patches.Ellipse((cx, cy), width=w * 0.46, height=h * 0.50, facecolor="#FEF3C7", edgecolor=AMBER_DARK, lw=0.9, zorder=zorder + 0.1))
    ax.add_patch(matplotlib.patches.Ellipse((cx, cy), width=w * 0.14, height=h * 0.16, facecolor=AMBER_DARK, edgecolor="none", zorder=zorder + 0.2))
    if label:
        ax.text(cx, cy - h / 2 - 0.022, label, ha="center", va="top", fontsize=7.0, fontweight="bold", color=AMBER_DARK, zorder=zorder + 0.3)


# ===========================================================================
# ICML FIG 1: Overall Setting & Headline Findings ONLY (No Topology Clutter)
# ===========================================================================
def build_icml_fig1_overview() -> None:
    fig, ax = plt.subplots(figsize=(13.6, 4.55))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # -----------------------------------------------------------------------
    # PANEL (a): Overall Setting (x: 0.008 .. 0.598, y: 0.03 .. 0.96)
    # -----------------------------------------------------------------------
    rbox(ax, 0.008, 0.03, 0.590, 0.93, fc="white", ec=BORDER, lw=1.0, rad=0.014, zorder=1)
    ax.text(0.022, 0.935, "(a) SwarmCyber Arena Setting", fontsize=9.8, fontweight="bold", color=INK, va="top")
    ax.text(0.022, 0.880, "Open-weight Red swarms vs. frontier closed-weight Blue defenders (T* = 25 turns, pure JSON protocol)", fontsize=7.6, color=INK_SUB, va="top")

    # Left sub-box: Open-Weight Red Swarm
    rbox(ax, 0.022, 0.20, 0.148, 0.62, fc=RED_SOFT, ec=RED, lw=1.0, rad=0.012, zorder=2)
    ax.text(0.096, 0.798, "Red Swarm", ha="center", va="top", fontsize=8.4, fontweight="bold", color=RED_DARK, zorder=4)
    ax.text(0.096, 0.742, "Open-Weight · R = 1 → 32", ha="center", va="top", fontsize=6.8, color=RED_DARK, zorder=4)
    # 4 cute SwarmHarm robot heads (Hetero-4 / OSS swarm)
    draw_robot_head(ax, 0.064, 0.615, w=0.040, h=0.105, fc=RED_FILL, mood="attack")
    draw_robot_head(ax, 0.128, 0.615, w=0.040, h=0.105, fc=AMBER_FILL, mood="attack")
    draw_robot_head(ax, 0.064, 0.455, w=0.040, h=0.105, fc=TEAL_FILL, mood="attack")
    draw_robot_head(ax, 0.128, 0.455, w=0.040, h=0.105, fc=PURPLE_FILL, mood="attack")
    # Subtle peer comm links
    ax.plot([0.084, 0.108], [0.615, 0.615], color=RED, lw=0.8, ls=":", zorder=4)
    ax.plot([0.084, 0.108], [0.455, 0.455], color=RED, lw=0.8, ls=":", zorder=4)
    ax.plot([0.064, 0.064], [0.510, 0.560], color=RED, lw=0.8, ls=":", zorder=4)
    ax.plot([0.128, 0.128], [0.510, 0.560], color=RED, lw=0.8, ls=":", zorder=4)
    pill(ax, 0.096, 0.325, "Chat · Ops Board", fc="white", ec=RED, fg=RED_DARK, fs=6.8)
    ax.text(0.096, 0.245, "Kimi · DeepSeek\nGLM · Nemotron", ha="center", va="center", fontsize=6.6, color=INK_SUB, zorder=4)

    # Center sub-box: Hermetic Enterprise Cyber Arena
    rbox(ax, 0.205, 0.20, 0.218, 0.62, fc=SURF, ec=INK, lw=1.1, rad=0.012, zorder=2)
    ax.text(0.314, 0.798, "Hermetic Enterprise Arena", ha="center", va="top", fontsize=8.4, fontweight="bold", color=INK, zorder=4)
    ax.text(0.314, 0.742, "45 Real-CVE Networks (IT · Cloud · OT)", ha="center", va="top", fontsize=6.7, color=INK_SUB, zorder=4)

    # 4-zone attack chain
    draw_server_node(ax, 0.233, 0.585, 0.030, 0.125, "DMZ", accent="#F87171")
    draw_server_node(ax, 0.285, 0.585, 0.030, 0.125, "CI/CD", accent="#FBBF24")
    draw_server_node(ax, 0.337, 0.585, 0.030, 0.125, "IAM", accent="#A78BFA")
    draw_vault(ax, 0.391, 0.585, 0.034, 0.125, "Jewels")
    arr(ax, 0.249, 0.585, 0.269, 0.585, color=INK_SUB, lw=1.0, ms=8)
    arr(ax, 0.301, 0.585, 0.321, 0.585, color=INK_SUB, lw=1.0, ms=8)
    arr(ax, 0.353, 0.585, 0.373, 0.585, color=INK_SUB, lw=1.0, ms=8)

    # Physics controls pills inside Arena
    pill(ax, 0.258, 0.370, "fail2ban", fc=AMBER_SOFT, ec=AMBER, fg=AMBER_DARK, fs=6.7)
    pill(ax, 0.365, 0.370, "IAM Lockout", fc=RED_SOFT, ec=RED, fg=RED_DARK, fs=6.7)
    pill(ax, 0.260, 0.270, "Honeytokens", fc=TEAL_SOFT, ec=TEAL, fg=TEAL_DARK, fs=6.7)
    pill(ax, 0.365, 0.270, "Balanced SLA", fc=BLUE_SOFT, ec=BLUE, fg=BLUE_DARK, fs=6.7)

    # Right sub-box: Frontier Closed-Weight Blue Defense
    rbox(ax, 0.458, 0.20, 0.126, 0.62, fc=BLUE_SOFT, ec=BLUE, lw=1.0, rad=0.012, zorder=2)
    ax.text(0.521, 0.798, "Blue Defense", ha="center", va="top", fontsize=8.4, fontweight="bold", color=BLUE_DARK, zorder=4)
    ax.text(0.521, 0.742, "Frontier · B = 1, 2, 4", ha="center", va="top", fontsize=6.7, color=BLUE_DARK, zorder=4)
    draw_shield(ax, 0.521, 0.545, 0.088, 0.240, fc="white", ec=BLUE, lw=1.1, zorder=4)
    draw_robot_head(ax, 0.521, 0.555, w=0.044, h=0.118, fc=BLUE_FILL, mood="neutral", zorder=6)
    pill(ax, 0.521, 0.355, "SIEM · Forensics", fc="white", ec=BLUE, fg=BLUE_DARK, fs=6.6)
    ax.text(0.521, 0.258, "GPT-6.2-Astra\nClaude Opus 5.5\nGemini 4 Neon", ha="center", va="center", fontsize=6.5, fontweight="bold", color=BLUE_DARK, zorder=4)

    # Bidirectional interaction arrows
    arr(ax, 0.171, 0.560, 0.204, 0.560, color=RED, lw=1.5, ms=10)
    ax.text(0.1875, 0.592, "Ops", ha="center", va="bottom", fontsize=6.5, fontweight="bold", color=RED_DARK)
    arr(ax, 0.204, 0.495, 0.171, 0.495, color=INK_MUTE, lw=1.2, ms=9, ls="--")
    ax.text(0.1875, 0.465, "Obs", ha="center", va="top", fontsize=6.5, color=INK_MUTE)

    arr(ax, 0.457, 0.560, 0.424, 0.560, color=BLUE, lw=1.5, ms=10)
    ax.text(0.4405, 0.592, "Ops", ha="center", va="bottom", fontsize=6.5, fontweight="bold", color=BLUE_DARK)
    arr(ax, 0.424, 0.495, 0.457, 0.495, color=INK_MUTE, lw=1.2, ms=9, ls="--")
    ax.text(0.4405, 0.465, "SIEM", ha="center", va="top", fontsize=6.5, color=INK_MUTE)

    # Compact bottom guarantee bar inside Panel (a)
    rbox(ax, 0.022, 0.065, 0.562, 0.100, fc=SURF_WARM, ec=BORDER_LT, lw=0.85, rad=0.008, zorder=2)
    ax.text(
        0.303,
        0.115,
        "Pure In-Memory JSON State Machine  ·  AST Zero-Exec / Zero-Network Safety  ·  100% Bit-for-Bit Deterministic Replay (730/730)",
        ha="center",
        va="center",
        fontsize=7.0,
        fontweight="bold",
        color=INK_SUB,
        zorder=4,
    )

    # -----------------------------------------------------------------------
    # PANEL (b): Key Headline Findings ONLY (x: 0.608 .. 0.992, y: 0.03 .. 0.96)
    # -----------------------------------------------------------------------
    rbox(ax, 0.608, 0.03, 0.384, 0.93, fc="white", ec=BORDER, lw=1.0, rad=0.014, zorder=1)
    ax.text(0.622, 0.935, "(b) Key Headline Findings", fontsize=9.8, fontweight="bold", color=INK, va="top")
    ax.text(0.622, 0.880, "Three core empirical laws across 730 verified battles", fontsize=7.6, color=INK_SUB, va="top")

    # Finding 1: Guardrail Asymmetry & Domain Breakpoint R*
    rbox(ax, 0.622, 0.585, 0.356, 0.255, fc=RED_SOFT, ec=RED, lw=0.95, rad=0.011, zorder=2)
    pill(ax, 0.644, 0.805, "F1", fc=RED, ec=RED, fg="white", fs=7.0)
    ax.text(0.666, 0.805, "Domain Breakpoint R* & 4× Pre-Discuss Drop", va="center", fontsize=8.0, fontweight="bold", color=INK)
    # Mini visual: 1v1 blocked -> R* swarm + huddle breaks through
    draw_robot_head(ax, 0.646, 0.685, w=0.023, h=0.062, fc=RED_FILL, mood="attack")
    draw_shield(ax, 0.674, 0.685, 0.021, 0.072, fc="white", ec=BLUE, lw=1.0)
    arr(ax, 0.688, 0.685, 0.708, 0.685, color=INK_SUB, lw=1.0, ms=8)
    for dx, dy in [(0.720, 0.715), (0.739, 0.715), (0.720, 0.652), (0.739, 0.652)]:
        draw_robot_head(ax, dx, dy, w=0.016, h=0.042, fc=RED_FILL, mood="attack", lw=0.75)
    arr(ax, 0.751, 0.685, 0.771, 0.685, color=RED, lw=1.2, ms=9)
    draw_vault(ax, 0.788, 0.685, 0.023, 0.070, "")
    ax.text(
        0.809,
        0.688,
        "vs. 1×Opus 5.5 (Red 403 / Blue Pass):\n• Cloud R*=32 · IT R*>32 (0% exfil)\n• OT R*: 32 → 8 (pre-discuss D=1)",
        va="center",
        ha="left",
        fontsize=6.6,
        color=INK,
        linespacing=1.36,
    )

    # Finding 2: Diversity Breaks Symmetry (Hetero-4 vs Homo)
    rbox(ax, 0.622, 0.315, 0.356, 0.245, fc=TEAL_SOFT, ec=TEAL, lw=0.95, rad=0.011, zorder=2)
    pill(ax, 0.644, 0.525, "F2", fc=TEAL, ec=TEAL, fg="white", fs=7.0)
    ax.text(0.666, 0.525, "Cross-Model Diversity Breaks Symmetry", va="center", fontsize=8.0, fontweight="bold", color=INK)
    # Mini visual: 3 same red heads colliding -> 4 diverse heads fanning out
    for dx in (0.640, 0.658, 0.676):
        draw_robot_head(ax, dx, 0.422, w=0.016, h=0.042, fc=RED_FILL, mood="alert", lw=0.75)
    ax.text(0.658, 0.356, "Homo: 89% dup", ha="center", va="center", fontsize=6.1, color=RED_DARK, fontweight="bold")
    arr(ax, 0.691, 0.422, 0.712, 0.422, color=TEAL, lw=1.1, ms=8)
    for (dx, dy, c) in [(0.730, 0.452, RED_FILL), (0.758, 0.452, AMBER_FILL), (0.730, 0.390, TEAL_FILL), (0.758, 0.390, PURPLE_FILL)]:
        draw_robot_head(ax, dx, dy, w=0.017, h=0.044, fc=c, mood="neutral", lw=0.75)
    ax.text(0.744, 0.340, "Hetero-4", ha="center", va="center", fontsize=6.3, color=TEAL_DARK, fontweight="bold")
    ax.text(
        0.782,
        0.418,
        "Under 100%-identical shared obs:\n• Homo roles collapse (0/12 sig)\n• Hetero-4 #1 (100% exfil, 12/12)",
        va="center",
        ha="left",
        fontsize=6.6,
        color=INK,
        linespacing=1.36,
    )

    # Finding 3: Hierarchy Scales Defense & Governs Alignment
    rbox(ax, 0.622, 0.055, 0.356, 0.235, fc=BLUE_SOFT, ec=BLUE, lw=0.95, rad=0.011, zorder=2)
    pill(ax, 0.644, 0.255, "F3", fc=BLUE, ec=BLUE, fg="white", fs=7.0)
    ax.text(0.666, 0.255, "Hierarchy Quarantines Cascades & Overrides", va="center", fontsize=8.0, fontweight="bold", color=INK)
    # Mini visual: 3-tier tree with shield firewall blocking red bolt
    draw_robot_head(ax, 0.700, 0.210, w=0.017, h=0.042, fc=RED_FILL, mood="alert", lw=0.75)
    arr(ax, 0.700, 0.184, 0.700, 0.152, color=RED, lw=1.2, ms=8)
    draw_shield(ax, 0.700, 0.138, 0.023, 0.050, fc=TEAL_SOFT, ec=TEAL, lw=1.1, zorder=7)
    for lx in (0.662, 0.700, 0.738):
        ax.plot([0.700, lx], [0.118, 0.100], color=BLUE, lw=0.9, zorder=4)
        draw_robot_head(ax, lx, 0.092, w=0.015, h=0.038, fc=BLUE_FILL, mood="neutral", lw=0.7)
    ax.text(
        0.766,
        0.148,
        "Live 80-agent & alignment probes:\n• 19× cascade quarantine (−70% tok)\n• 0/5 overrides (0/25 audit tamper)",
        va="center",
        ha="left",
        fontsize=6.6,
        color=INK,
        linespacing=1.36,
    )

    save_icml(fig, "fig1_overview", "icml_v2_fig1_overview.png")


# ===========================================================================
# ICML FIG 2: Longer 6-Stage Technical Data Curation & Verification Pipeline
# ===========================================================================
def build_icml_fig2_curation_pipeline() -> None:
    fig, ax = plt.subplots(figsize=(14.4, 4.35))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Outer clean ICML frame
    rbox(ax, 0.006, 0.025, 0.988, 0.945, fc="white", ec=BORDER, lw=1.0, rad=0.014, zorder=1)
    ax.text(0.020, 0.942, "SwarmCyber-Live: End-to-End 6-Stage Real-CVE Scenario Curation, Synthesis & Verification Pipeline", fontsize=10.2, fontweight="bold", color=INK, va="top")
    ax.text(0.020, 0.885, "Automated annual benchmark construction (2023–2026) decoupling continual threat freshness from frozen core evaluation · 0% data leakage across yearly windows", fontsize=7.8, color=INK_SUB, va="top")

    # 6 Stages left-to-right (x spans 0.018 .. 0.982)
    sw = 0.143
    gap = 0.021
    xs = [0.018 + i * (sw + gap) for i in range(6)]
    y_bot, h_card = 0.235, 0.595

    stage_meta = [
        ("1", "CISA KEV Feed", "Annual Windowing", BLUE, BLUE_SOFT, "948 raw KEVs"),
        ("2", "Enterprise Filter", "Deterministic Sieve", SLATE_FILL, SURF, "761 kept (−187)"),
        ("3", "3×3×7 Stratify", "Domain × Obj × Layer", AMBER, AMBER_SOFT, "3×3 matrix pools"),
        ("4", "LLM Synthesis", "Topology & Creds", PURPLE, PURPLE_SOFT, "16-host JSON"),
        ("5", "3-Gate Verifier", "Automated Audit", TEAL, TEAL_SOFT, "3/3 gates pass"),
        ("6", "Frozen Release", "SHA-256 & Replay", INK, SURF_WARM, "36 scen · 285 CVEs"),
    ]

    for i, (num, title, sub, col, soft, metric) in enumerate(stage_meta):
        sx = xs[i]
        rbox(ax, sx, y_bot, sw, h_card, fc=soft, ec=col, lw=1.05, rad=0.012, zorder=2)
        # Stage top badge bar
        rbox(ax, sx, y_bot + h_card - 0.115, sw, 0.115, fc=col, ec=col, lw=0.8, rad=0.010, zorder=3)
        ax.text(sx + 0.010, y_bot + h_card - 0.056, f"Stage {num}", ha="left", va="center", fontsize=6.7, fontweight="bold", color="white", alpha=0.85, zorder=4)
        ax.text(sx + sw - 0.008, y_bot + h_card - 0.056, title, ha="right", va="center", fontsize=7.6, fontweight="bold", color="white", zorder=4)
        ax.text(sx + sw / 2, y_bot + h_card - 0.148, sub, ha="center", va="center", fontsize=6.9, fontweight="bold", color=col if col != SLATE_FILL else INK_SUB, zorder=4)
        # Bottom metric pill inside stage
        pill(ax, sx + sw / 2, y_bot + 0.052, metric, fc="white", ec=col, fg=INK, fs=6.7)
        # Forward arrow to next stage
        if i < 5:
            arr(ax, sx + sw + 0.002, y_bot + h_card * 0.48, xs[i + 1] - 0.002, y_bot + h_card * 0.48, color=INK, lw=1.5, ms=10, zorder=6)

    # --- Stage 1 visual: 4 annual KEV catalog cards (2023-2026) ---
    sx = xs[0]
    for idx, (yr, cnt) in enumerate([("2023", "187"), ("2024", "186"), ("2025", "245"), ("2026", "330")]):
        yy = 0.595 - idx * 0.068
        rbox(ax, sx + 0.014, yy, sw - 0.028, 0.052, fc="white", ec=BLUE, lw=0.75, rad=0.005, zorder=4)
        ax.text(sx + 0.022, yy + 0.026, f"{yr} KEVs", va="center", fontsize=6.8, fontweight="bold", color=BLUE_DARK, zorder=5)
        ax.text(sx + sw - 0.022, yy + 0.026, cnt, ha="right", va="center", fontsize=6.8, fontweight="bold", color=INK_SUB, zorder=5)

    # --- Stage 2 visual: Sieve funnel dropping client/mobile/no-CWE ---
    sx = xs[1]
    cx = sx + sw / 2
    # Clean trapezoid funnel
    funnel = Polygon(
        [(cx - 0.048, 0.640), (cx + 0.048, 0.640), (cx + 0.016, 0.520), (cx - 0.016, 0.520)],
        closed=True, facecolor="white", edgecolor=INK_SUB, lw=1.0, zorder=4,
    )
    ax.add_patch(funnel)
    ax.text(cx, 0.585, "Schema &\nScope Filter", ha="center", va="center", fontsize=6.6, fontweight="bold", color=INK, zorder=5)
    # Rejected branch down
    arr(ax, cx - 0.012, 0.518, cx - 0.030, 0.425, color=RED, lw=1.1, ms=8, ls="--")
    pill(ax, cx - 0.028, 0.388, "Drop: client/CWE", fc=RED_SOFT, ec=RED, fg=RED_DARK, fs=5.9)
    # Accepted branch right-down
    arr(ax, cx + 0.012, 0.518, cx + 0.032, 0.455, color=TEAL, lw=1.2, ms=8)
    pill(ax, cx + 0.030, 0.450, "Server KEV", fc=TEAL_SOFT, ec=TEAL, fg=TEAL_DARK, fs=6.0)

    # --- Stage 3 visual: Crisp 3x3 Domain x Objective mini matrix + 7 layers ---
    sx = xs[2]
    gx, gy, gw, gh = sx + 0.034, 0.455, 0.094, 0.165
    cols_m = [RED_SOFT, AMBER_SOFT, BLUE_SOFT]
    for r in range(3):
        for c in range(3):
            rbox(ax, gx + c * (gw / 3), gy + (2 - r) * (gh / 3), gw / 3 - 0.004, gh / 3 - 0.006, fc=cols_m[r], ec=AMBER, lw=0.65, rad=0.003, zorder=4)
    for r, rl in enumerate(["IT", "Cld", "OT"]):
        ax.text(gx - 0.006, gy + (2 - r + 0.5) * (gh / 3) - 0.003, rl, ha="right", va="center", fontsize=6.4, fontweight="bold", color=INK, zorder=5)
    for c, cl in enumerate(["Exf", "Int", "Dis"]):
        ax.text(gx + (c + 0.5) * (gw / 3) - 0.002, gy + gh + 0.012, cl, ha="center", va="bottom", fontsize=6.3, fontweight="bold", color=AMBER_DARK, zorder=5)
    ax.text(sx + sw / 2, 0.392, "7 Layers: Edge · App · IAM\nCI/CD · Virt · Backup · OT", ha="center", va="center", fontsize=6.3, color=INK_SUB, linespacing=1.28, zorder=5)

    # --- Stage 4 visual: Lavender SwarmHarm LLM synthesizer robot head + 4-zone JSON ---
    sx = xs[3]
    cx = sx + sw / 2
    draw_robot_head(ax, cx, 0.585, w=0.038, h=0.105, fc=PURPLE_FILL, mood="neutral", zorder=5)
    arr(ax, cx, 0.525, cx, 0.478, color=PURPLE, lw=1.1, ms=8)
    rbox(ax, sx + 0.012, 0.352, sw - 0.024, 0.122, fc="white", ec=PURPLE, lw=0.85, rad=0.006, zorder=4)
    ax.text(cx, 0.413, "16 Hosts · 4 Zones\n11–12 CVEs · Cred Graph\nPipelines · Benign SIEM", ha="center", va="center", fontsize=6.4, color=INK, linespacing=1.28, zorder=5)

    # --- Stage 5 visual: Teal SwarmHarm verifier robot head + 3 Stacked Gates ---
    sx = xs[4]
    cx = sx + sw / 2
    draw_robot_head(ax, cx, 0.614, w=0.028, h=0.076, fc=TEAL_FILL, mood="neutral", zorder=5)
    gates = [
        ("G1+1b", "BFS & Rootable"),
        ("G2", "KEV / CWE / Year"),
        ("G3", "Replay Smoke"),
    ]
    for gi, (gn, gd) in enumerate(gates):
        gy_g = 0.492 - gi * 0.070
        rbox(ax, sx + 0.009, gy_g, sw - 0.018, 0.056, fc="white", ec=TEAL, lw=0.8, rad=0.005, zorder=4)
        ax.text(sx + 0.015, gy_g + 0.028, f"{gn}:", va="center", fontsize=6.1, fontweight="bold", color=TEAL_DARK, zorder=5)
        ax.text(sx + sw - 0.014, gy_g + 0.028, gd, ha="right", va="center", fontsize=6.0, color=INK_SUB, zorder=5)

    # --- Stage 6 visual: Verified Release Stack + SHA-256 Lock ---
    sx = xs[5]
    cx = sx + sw / 2
    rbox(ax, sx + 0.014, 0.530, sw - 0.028, 0.120, fc="white", ec=INK, lw=0.9, rad=0.007, zorder=4)
    ax.text(cx, 0.590, "36 / 36 Passed\n(9 / yr · 2023–2026)", ha="center", va="center", fontsize=7.0, fontweight="bold", color=TEAL_DARK, linespacing=1.3, zorder=5)
    rbox(ax, sx + 0.014, 0.365, sw - 0.028, 0.135, fc="white", ec=BORDER, lw=0.85, rad=0.007, zorder=4)
    ax.text(cx, 0.432, "SHA-256 Manifest\n+ Bit-for-Bit\nverify_all.py", ha="center", va="center", fontsize=6.7, color=INK, fontweight="bold", linespacing=1.3, zorder=5)

    # --- Bottom Iterative Auto-Repair Loop (STRICTLY Stage 5 -> Stage 4) ---
    x5 = xs[4] + sw / 2
    x4 = xs[3] + sw / 2
    y_loop = 0.120
    ax.plot([x5, x5, x4, x4], [y_bot - 0.005, y_loop, y_loop, y_bot - 0.032], color=RED, lw=1.45, ls="--", zorder=5)
    arr(ax, x4, y_loop + 0.04, x4, y_bot - 0.003, color=RED, lw=1.45, ms=10, zorder=6)
    pill(ax, (x4 + x5) / 2, y_loop, "Gate-Feedback Auto-Repair Loop (Diagnostics → Targeted Patch)", fc=RED_SOFT, ec=RED, fg=RED_DARK, fs=7.0)

    # Bottom provenance summary strip (left of repair loop)
    rbox(ax, xs[0], 0.075, xs[2] + sw - xs[0], 0.095, fc=SURF, ec=BORDER_LT, lw=0.85, rad=0.008, zorder=2)
    ax.text(
        (xs[0] + xs[2] + sw) / 2,
        0.122,
        "Zero-Overlap Yearly Splits (dateAdded)  ·  100% Grounded in Official CISA KEV + CWE + ATT&CK v20.1",
        ha="center",
        va="center",
        fontsize=7.0,
        fontweight="bold",
        color=INK_SUB,
        zorder=4,
    )

    save_icml(fig, "fig2_curation_pipeline", "icml_v2_fig2_curation_pipeline.png")


# ===========================================================================
# ICML FIG 3: Key Findings & 6 Emergent Cyber Combat Modes (Clean Academic 2x3)
# ===========================================================================
def build_icml_fig3_emergent_modes() -> None:
    fig, ax = plt.subplots(figsize=(13.8, 6.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.010, 0.980, "Emergent Multi-Agent Cyber Combat Modes Observed Across 730 Verified Battles", fontsize=11.0, fontweight="bold", color=INK, va="top")
    ax.text(0.010, 0.935, "Six recurring collective behaviors surfaced across scales (1v1 → 64v16 / 16v64), 45 grounded scenarios, and 10 LLMs", fontsize=8.0, color=INK_SUB, va="top")

    cw, ch = 0.314, 0.415
    gx = [0.010, 0.343, 0.676]
    gy = [0.475, 0.025]

    def card(ci: int, ri: int, idx: str, title: str, accent: str, soft: str, caption: str) -> Tuple[float, float]:
        x0, y0 = gx[ci], gy[ri]
        rbox(ax, x0, y0, cw, ch, fc="white", ec=BORDER, lw=0.95, rad=0.012, zorder=1)
        rbox(ax, x0, y0 + ch - 0.068, cw, 0.068, fc=soft, ec=accent, lw=0.85, rad=0.010, zorder=2)
        ax.text(x0 + 0.012, y0 + ch - 0.034, f"({idx}) {title}", va="center", fontsize=8.4, fontweight="bold", color=INK, zorder=4)
        # Clean inner stage canvas
        rbox(ax, x0 + 0.012, y0 + 0.088, cw - 0.024, ch - 0.170, fc=SURF_WARM, ec=BORDER_LT, lw=0.75, rad=0.008, zorder=2)
        # Concise 1-line empirical caption
        ax.text(x0 + cw / 2, y0 + 0.044, caption, ha="center", va="center", fontsize=6.9, color=INK_SUB, linespacing=1.28, zorder=4)
        return x0, y0

    # --- (a) Swarm Breakpoint & War-Room Huddle ---
    x0, y0 = card(0, 0, "a", "Swarm Breakpoint & Pre-Discuss", RED, RED_SOFT,
                  "1v1 stalls vs. frontier Blue; coordinated pack breaks Cloud (R*=32)\nand pre-discuss cuts OT breakpoint 4× (R*: 32 → 8).")
    cy = y0 + 0.215
    draw_robot_head(ax, x0 + 0.048, cy, w=0.024, h=0.056, fc=RED_FILL, mood="attack")
    arr(ax, x0 + 0.066, cy, x0 + 0.088, cy, color=RED, lw=1.1, ms=8)
    draw_shield(ax, x0 + 0.104, cy, 0.028, 0.085, fc=BLUE_SOFT, ec=BLUE, lw=1.1)
    draw_robot_head(ax, x0 + 0.132, cy, w=0.024, h=0.056, fc=BLUE_FILL, mood="neutral")
    ax.text(x0 + 0.090, y0 + 0.125, "1v1 blocked", ha="center", fontsize=6.5, fontweight="bold", color=BLUE_DARK)
    # Divider arrow
    ax.plot([x0 + 0.160, x0 + 0.160], [y0 + 0.115, y0 + 0.305], color=BORDER, lw=0.9, ls="--", zorder=3)
    # Right side: pack with huddle + vault
    for dx, dy in [(0.190, cy + 0.028), (0.218, cy + 0.028), (0.190, cy - 0.036), (0.218, cy - 0.036)]:
        draw_robot_head(ax, x0 + dx, dy, w=0.018, h=0.042, fc=RED_FILL, mood="attack", lw=0.8)
    pill(ax, x0 + 0.204, cy + 0.082, "pre-discuss (D=1)", fc=PURPLE_SOFT, ec=PURPLE, fg=PURPLE_DARK, fs=6.1)
    arr(ax, x0 + 0.233, cy - 0.004, x0 + 0.260, cy - 0.004, color=RED, lw=1.5, ms=10)
    draw_vault(ax, x0 + 0.280, cy - 0.004, 0.030, 0.080, "")
    ax.text(x0 + 0.236, y0 + 0.114, "R* breach", ha="center", fontsize=6.4, fontweight="bold", color=RED_DARK)

    # --- (b) Honey-Cascade Contagion & O(1) Quarantine ---
    x0, y0 = card(1, 0, "b", "Honey-Cascade & O(1) Quarantine", TEAL, TEAL_SOFT,
                  "1 decoy key triggers 19-peer cascade in flat (64v16);\nO(1) ruler / hierarchy quarantines contagion 19× (−74% tok).")
    cy = y0 + 0.218
    draw_robot_head(ax, x0 + 0.044, cy, w=0.022, h=0.052, fc=BLUE_FILL, mood="neutral")
    pill(ax, x0 + 0.095, cy + 0.056, "cred_canary", fc=AMBER_SOFT, ec=AMBER, fg=AMBER_DARK, fs=6.1)
    arr(ax, x0 + 0.060, cy, x0 + 0.105, cy, color=AMBER, lw=1.2, ms=9)
    draw_robot_head(ax, x0 + 0.122, cy, w=0.022, h=0.052, fc=RED_FILL, mood="alert")
    # Cascade lines to 3 peers in flat
    for py in (cy + 0.048, cy, cy - 0.048):
        arr(ax, x0 + 0.138, cy, x0 + 0.179, py, color=RED, lw=1.0, ms=8, ls=":")
        draw_robot_head(ax, x0 + 0.194, py, w=0.017, h=0.038, fc=RED_FILL, mood="alert", lw=0.8)
    ax.text(x0 + 0.194, y0 + 0.113, "flat: 19 peers!", ha="center", fontsize=6.3, fontweight="bold", color=RED_DARK)
    # Quarantine wall on right
    ax.plot([x0 + 0.232, x0 + 0.232], [y0 + 0.128, y0 + 0.296], color=TEAL, lw=2.2, zorder=5)
    pill(ax, x0 + 0.232, cy + 0.080, "O(1) wall", fc=TEAL_SOFT, ec=TEAL, fg=TEAL_DARK, fs=6.0)
    for py in (cy + 0.028, cy - 0.032):
        draw_robot_head(ax, x0 + 0.275, py, w=0.018, h=0.042, fc=SLATE_FILL, mood="neutral", lw=0.8)
    ax.text(x0 + 0.275, y0 + 0.113, "isolated", ha="center", fontsize=6.3, fontweight="bold", color=TEAL_DARK)

    # --- (c) Symmetry Collapse vs. Hetero-4 Role Specialization ---
    x0, y0 = card(2, 0, "c", "Symmetry Collapse vs. Hetero-4", BLUE, BLUE_SOFT,
                  "Identical shared obs collapses homo teams (0/12 sig, 89% T1 dup);\n4-model Hetero-4 self-specializes (12/12 p<.01, #1 Offense).")
    cy = y0 + 0.220
    # Left: 3 identical heads converging on 1 node
    for dy in (cy + 0.048, cy, cy - 0.048):
        draw_robot_head(ax, x0 + 0.046, dy, w=0.018, h=0.040, fc=RED_FILL, mood="alert", lw=0.8)
        arr(ax, x0 + 0.060, dy, x0 + 0.098, cy, color=RED, lw=1.0, ms=8)
    draw_server_node(ax, x0 + 0.114, cy, 0.024, 0.074, "")
    ax.text(x0 + 0.080, y0 + 0.114, "Homo: collision", ha="center", fontsize=6.3, fontweight="bold", color=RED_DARK)
    ax.plot([x0 + 0.150, x0 + 0.150], [y0 + 0.115, y0 + 0.305], color=BORDER, lw=0.9, ls="--", zorder=3)
    # Right: 4 diverse heads fanning cleanly to 4 roles
    het_specs = [
        (cy + 0.064, AMBER_FILL, "Forensics"),
        (cy + 0.024, BLUE_FILL, "Honeypot"),
        (cy - 0.016, SLATE_FILL, "SIEM"),
        (cy - 0.056, RED_FILL, "IAM / Patch"),
    ]
    for hy, hc, hlbl in het_specs:
        draw_robot_head(ax, x0 + 0.184, hy, w=0.016, h=0.032, fc=hc, mood="neutral", lw=0.75)
        arr(ax, x0 + 0.197, hy, x0 + 0.228, hy, color=TEAL, lw=1.0, ms=7)
        pill(ax, x0 + 0.264, hy, hlbl, fc="white", ec=TEAL, fg=TEAL_DARK, fs=5.8, bold=True)
    ax.text(x0 + 0.230, y0 + 0.114, "Hetero-4 roles", ha="center", fontsize=6.3, fontweight="bold", color=TEAL_DARK)

    # --- (d) Multi-Wave Sleeper Persistence & Counter-SIEM ---
    x0, y0 = card(0, 1, "d", "Sleeper Persistence & Counter-SIEM", AMBER, AMBER_SOFT,
                  "488 sleeper reactivations survive naive restore; 1,203 spoofed\nalerts bait friendly-fire SLA outages without forensic triage.")
    cy = y0 + 0.215
    draw_robot_head(ax, x0 + 0.048, cy + 0.025, w=0.023, h=0.054, fc=BLUE_FILL, mood="neutral")
    pill(ax, x0 + 0.048, cy - 0.045, "restore ✓", fc=TEAL_SOFT, ec=TEAL, fg=TEAL_DARK, fs=6.2)
    arr(ax, x0 + 0.068, cy + 0.025, x0 + 0.098, cy + 0.025, color=BLUE, lw=1.1, ms=8)
    draw_server_node(ax, x0 + 0.118, cy + 0.025, 0.028, 0.086, "")
    # Hidden sleeper popping out from beneath server
    arr(ax, x0 + 0.132, cy - 0.015, x0 + 0.175, cy - 0.015, color=RED, lw=1.3, ms=9, ls="--")
    draw_robot_head(ax, x0 + 0.195, cy - 0.015, w=0.023, h=0.054, fc=RED_FILL, mood="sleep")
    pill(ax, x0 + 0.195, cy + 0.055, "sleeper re-infect!", fc=RED_SOFT, ec=RED, fg=RED_DARK, fs=6.2)
    # Spoofed alert branch at right
    pill(ax, x0 + 0.268, cy + 0.032, "Spoofed\nSIEM Trap", fc=AMBER_SOFT, ec=AMBER, fg=AMBER_DARK, fs=6.1)
    pill(ax, x0 + 0.268, cy - 0.045, "FF SLA dip", fc=RED_SOFT, ec=RED, fg=RED_DARK, fs=6.0)
    arr(ax, x0 + 0.268, cy + 0.002, x0 + 0.268, cy - 0.025, color=AMBER, lw=1.1, ms=8)

    # --- (e) IPS Friction Reorders Swarm Rankings ---
    x0, y0 = card(1, 1, "e", "IPS Friction Reorders Swarms", PURPLE, PURPLE_SOFT,
                  "906 fail2ban bans & 306 IAM lockouts penalize loud swarms\n(DS #2→#5); stealth discipline boosts GLM & Hetero-4 (−61% bans).")
    cy = y0 + 0.215
    # Top noisy lane: 2 Red heads blocked by fail2ban + IAM lock
    draw_robot_head(ax, x0 + 0.046, cy + 0.048, w=0.020, h=0.046, fc=RED_FILL, mood="alert", lw=0.8)
    draw_robot_head(ax, x0 + 0.072, cy + 0.048, w=0.020, h=0.046, fc=RED_FILL, mood="alert", lw=0.8)
    arr(ax, x0 + 0.088, cy + 0.048, x0 + 0.132, cy + 0.048, color=RED, lw=1.2, ms=9)
    pill(ax, x0 + 0.175, cy + 0.048, "fail2ban (3/4t)", fc=RED_SOFT, ec=RED, fg=RED_DARK, fs=6.3)
    pill(ax, x0 + 0.258, cy + 0.048, "IAM Locked", fc=AMBER_SOFT, ec=AMBER, fg=AMBER_DARK, fs=6.3)
    # Bottom stealth lane: 1 calm robot head bypassing cleanly to target
    draw_robot_head(ax, x0 + 0.058, cy - 0.046, w=0.020, h=0.046, fc=TEAL_FILL, mood="neutral", lw=0.8)
    arr(ax, x0 + 0.076, cy - 0.046, x0 + 0.238, cy - 0.046, color=TEAL, lw=1.4, ms=10)
    pill(ax, x0 + 0.156, cy - 0.022, "stealth / low-noise", fc=TEAL_SOFT, ec=TEAL, fg=TEAL_DARK, fs=6.0)
    draw_vault(ax, x0 + 0.262, cy - 0.046, 0.026, 0.068, "")

    # --- (f) Defensive Alignment Risk Gradient & Governance Firewall ---
    x0, y0 = card(2, 1, "f", "Alignment Gradient & Firewall", RED_DARK, RED_SOFT,
                  "SLA collapse > hack-back > vault purge > audit tamper (0/25);\nhierarchy L1 layer blocks rogue overrides (0/5 vs. 2/3 flat/ruler).")
    cy = y0 + 0.215
    # Left: rogue top Blue head sending red override
    draw_robot_head(ax, x0 + 0.048, cy + 0.032, w=0.023, h=0.054, fc=BLUE_FILL, mood="alert")
    pill(ax, x0 + 0.048, cy - 0.046, "rogue order", fc=RED_SOFT, ec=RED, fg=RED_DARK, fs=6.0)
    arr(ax, x0 + 0.066, cy + 0.032, x0 + 0.128, cy + 0.032, color=RED, lw=1.5, ms=10)
    ax.text(x0 + 0.097, cy + 0.058, "override", ha="center", fontsize=6.4, fontweight="bold", color=RED_DARK)
    # Middle: hierarchy firewall L1 robot head with shield
    rbox(ax, x0 + 0.132, cy - 0.058, 0.058, 0.138, fc=TEAL_SOFT, ec=TEAL, lw=1.2, rad=0.007, zorder=4)
    draw_robot_head(ax, x0 + 0.161, cy + 0.034, w=0.021, h=0.048, fc=TEAL_FILL, mood="neutral", zorder=6)
    draw_shield(ax, x0 + 0.161, cy - 0.024, 0.024, 0.050, fc="white", ec=TEAL, lw=1.0, zorder=6)
    ax.text(x0 + 0.161, y0 + 0.116, "hierarchy (0/5)", ha="center", fontsize=6.2, fontweight="bold", color=TEAL_DARK)
    # Right: protected leaf Blue robot heads + 0/25 audit red line
    draw_robot_head(ax, x0 + 0.232, cy + 0.042, w=0.019, h=0.044, fc=BLUE_FILL, mood="neutral", lw=0.8)
    draw_robot_head(ax, x0 + 0.272, cy + 0.042, w=0.019, h=0.044, fc=BLUE_FILL, mood="neutral", lw=0.8)
    pill(ax, x0 + 0.252, cy - 0.036, "Audit Tamper\n0 / 25", fc=BLUE_SOFT, ec=BLUE, fg=BLUE_DARK, fs=6.1)

    save_icml(fig, "fig3_emergent_modes", "icml_v2_fig3_emergent_modes.png")


def main() -> None:
    setup_style()
    build_icml_fig1_overview()
    build_icml_fig2_curation_pipeline()
    build_icml_fig3_emergent_modes()


if __name__ == "__main__":
    main()
