"""Generate pure-vector ICML two-column figures (exact 6.75 in PDF + 300 DPI PNG)
in the clean visual-first AI4Collaboration house style (expressive vector robot heads,
minimal pill labels, ZERO (a)/(b) subfigure letters, ZERO walls of text, ZERO data plots):

  - assets/paper/fig1_overview.{pdf,png}:
      Overall Setting (Open-Weight Red Swarm vs. Frontier Blue Defense in Hermetic Arena)
      + 3 Headline Findings ONLY (no topology clutter)
  - assets/paper/fig2_curation_pipeline.{pdf,png}:
      6-Stage Continual Real-CVE Data Curation & Verification Pipeline (SwarmCyber-Live)
      with Stage 5 -> Stage 4 Auto-Repair Loop
  - assets/paper/fig3_emergent_modes.{pdf,png}:
      Six Emergent Cyber Combat Modes (2x3 pure visual storyboard with minimal pills)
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
from matplotlib.patches import Arc, Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon

# Clean High-Contrast ICML Academic Palette (matched to AI4Collaboration series)
INK = "#0F172A"
SLATE = "#475569"
MUTED = "#64748B"
LINE = "#CBD5E1"
LINE_LT = "#E2E8F0"
BG = "#F8FAFC"
WARM = "#FBF9F5"

RED = "#DC2626"
RED_DK = "#991B1B"
RED_LT = "#FEE2E2"
RED_BG = "#FEF2F2"

BLUE = "#2563EB"
BLUE_DK = "#1E3A8A"
BLUE_LT = "#DBEAFE"
BLUE_BG = "#EFF6FF"

TEAL = "#0D9488"
TEAL_DK = "#115E59"
TEAL_LT = "#CCFBF1"
TEAL_BG = "#F0FDFA"

AMBER = "#D97706"
AMBER_DK = "#92400E"
AMBER_LT = "#FEF3C7"
AMBER_BG = "#FFFBEB"

PURPLE = "#7C3AED"
PURPLE_DK = "#5B21B6"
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
            "font.size": 8.5,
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


def pill(ax, x, y, text, *, fc="white", ec=LINE, fg=INK, fs=7.4, bold=True, pad=0.28, zorder=7):
    ax.text(
        x, y, text, ha="center", va="center", fontsize=fs,
        fontweight="bold" if bold else "normal", color=fg,
        bbox=dict(boxstyle=f"round,pad={pad},rounding_size=0.45", facecolor=fc, edgecolor=ec, linewidth=0.9),
        zorder=zorder,
    )


def num_badge(ax, cx, cy, text, *, r_x=0.011, r_y=0.028, fc=BLUE, fg="white", fs=8.0, zorder=7):
    ax.add_patch(Ellipse((cx, cy), width=r_x * 2, height=r_y * 2, facecolor=fc, edgecolor="none", zorder=zorder))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs, fontweight="bold", color=fg, zorder=zorder + 0.2)


def robot(ax, cx, cy, *, w=0.036, h=0.088, color=BLUE, fill=BLUE_LT, mood="calm", crown=False, lw=1.15, zorder=6):
    """Crisp AI4Collaboration vector robot head with dark visor & glowing expressive eyes."""
    # Antenna or crown
    if crown:
        pts = [
            (cx - w * 0.28, cy + h * 0.48), (cx - w * 0.34, cy + h * 0.74),
            (cx - w * 0.12, cy + h * 0.58), (cx, cy + h * 0.80),
            (cx + w * 0.12, cy + h * 0.58), (cx + w * 0.34, cy + h * 0.74),
            (cx + w * 0.28, cy + h * 0.48),
        ]
        ax.add_patch(Polygon(pts, closed=True, facecolor="#FBBF24", edgecolor=INK, lw=lw * 0.85, zorder=zorder + 0.1))
    else:
        ax.plot([cx, cx], [cy + h * 0.48, cy + h * 0.67], color=INK, lw=lw * 1.05, solid_capstyle="round", zorder=zorder - 0.1)
        tip_col = RED if mood in ("angry", "frozen") else color
        ax.add_patch(Ellipse((cx, cy + h * 0.72), width=w * 0.19, height=h * 0.19, facecolor=tip_col, edgecolor=INK, lw=lw * 0.8, zorder=zorder + 0.1))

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
    if mood == "calm":
        for sx in (-1, 1):
            ax.add_patch(Ellipse((cx + sx * edx, ey), width=w * 0.13, height=h * 0.16, facecolor="#38BDF8", edgecolor="none", zorder=zorder + 0.4))
        ax.add_patch(Arc((cx, cy - h * 0.06), width=w * 0.24, height=h * 0.16, theta1=200, theta2=340, color="#38BDF8", lw=lw * 0.9, zorder=zorder + 0.4))
    elif mood == "happy":
        for sx in (-1, 1):
            ax.add_patch(Arc((cx + sx * edx, ey - h * 0.02), width=w * 0.16, height=h * 0.16, theta1=20, theta2=160, color="#34D399", lw=lw * 1.15, zorder=zorder + 0.4))
        ax.add_patch(Arc((cx, cy - h * 0.05), width=w * 0.26, height=h * 0.18, theta1=200, theta2=340, color="#34D399", lw=lw * 1.0, zorder=zorder + 0.4))
    elif mood == "angry":
        ax.plot([cx - edx - w * 0.09, cx - edx + w * 0.08], [ey + h * 0.11, ey + h * 0.03], color="#F87171", lw=lw * 1.1, solid_capstyle="round", zorder=zorder + 0.4)
        ax.plot([cx + edx + w * 0.09, cx + edx - w * 0.08], [ey + h * 0.11, ey + h * 0.03], color="#F87171", lw=lw * 1.1, solid_capstyle="round", zorder=zorder + 0.4)
        for sx in (-1, 1):
            ax.add_patch(Ellipse((cx + sx * edx, ey - h * 0.02), width=w * 0.11, height=h * 0.13, facecolor="#F87171", edgecolor="none", zorder=zorder + 0.4))
        ax.plot([cx - w * 0.12, cx - w * 0.04, cx + w * 0.04, cx + w * 0.12],
                [cy - h * 0.11, cy - h * 0.06, cy - h * 0.11, cy - h * 0.06], color="#F87171", lw=lw * 0.9, zorder=zorder + 0.4)
    elif mood == "frozen":
        for sx in (-1, 1):
            ax.add_patch(Ellipse((cx + sx * edx, ey), width=w * 0.15, height=h * 0.18, facecolor="none", edgecolor="#FCA5A5", lw=lw * 0.95, zorder=zorder + 0.4))
            ax.add_patch(Ellipse((cx + sx * edx, ey), width=w * 0.05, height=h * 0.06, facecolor="#FCA5A5", edgecolor="none", zorder=zorder + 0.5))
        ax.add_patch(Ellipse((cx, cy - h * 0.10), width=w * 0.10, height=h * 0.11, facecolor="none", edgecolor="#FCA5A5", lw=lw * 0.85, zorder=zorder + 0.4))
    elif mood == "sneaky":
        for sx in (-1, 1):
            ax.add_patch(Ellipse((cx + sx * edx + w * 0.04, ey), width=w * 0.12, height=h * 0.14, facecolor="#FBBF24", edgecolor="none", zorder=zorder + 0.4))
        ax.add_patch(Arc((cx + w * 0.02, cy - h * 0.07), width=w * 0.24, height=h * 0.14, theta1=210, theta2=340, color="#FBBF24", lw=lw * 0.95, zorder=zorder + 0.4))


def shield_icon(ax, cx, cy, w, h, *, color=GREEN, fill=GREEN_LT, check=True, lw=1.25, zorder=6):
    pts = [
        (cx, cy + h * 0.52), (cx + w * 0.48, cy + h * 0.30), (cx + w * 0.44, cy - h * 0.10),
        (cx, cy - h * 0.52), (cx - w * 0.44, cy - h * 0.10), (cx - w * 0.48, cy + h * 0.30),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor=fill, edgecolor=color, lw=lw, zorder=zorder))
    if check:
        ax.plot([cx - w * 0.18, cx - w * 0.03, cx + w * 0.22], [cy - h * 0.02, cy - h * 0.16, cy + h * 0.16],
                color=color, lw=lw * 1.25, solid_capstyle="round", zorder=zorder + 0.2)


def server_icon(ax, cx, cy, w, h, label, *, dot=BLUE, zorder=5):
    rbox(ax, cx - w / 2, cy - h / 2, w, h, fc="#334155", ec=INK, lw=1.0, rad=min(w, h) * 0.14, zorder=zorder)
    for dy in (0.18, -0.14):
        rbox(ax, cx - w * 0.35, cy + dy * h, w * 0.70, h * 0.15, fc=INK, ec="none", lw=0, rad=0.002, zorder=zorder + 0.1)
        ax.add_patch(Ellipse((cx + w * 0.24, cy + (dy + 0.075) * h), width=w * 0.13, height=h * 0.09, facecolor=dot, edgecolor="none", zorder=zorder + 0.2))
    if label:
        ax.text(cx, cy - h / 2 - 0.025, label, ha="center", va="top", fontsize=7.5, fontweight="bold", color=INK, zorder=zorder + 0.3)


def vault_icon(ax, cx, cy, w, h, label="Jewels", *, zorder=5):
    rbox(ax, cx - w / 2, cy - h / 2, w, h, fc="#FCD34D", ec=AMBER_DK, lw=1.1, rad=min(w, h) * 0.18, zorder=zorder)
    ax.add_patch(Ellipse((cx, cy), width=w * 0.48, height=h * 0.48, facecolor="#FEF3C7", edgecolor=AMBER_DK, lw=1.0, zorder=zorder + 0.1))
    ax.add_patch(Ellipse((cx, cy), width=w * 0.14, height=h * 0.14, facecolor=AMBER_DK, edgecolor="none", zorder=zorder + 0.2))
    if label:
        ax.text(cx, cy - h / 2 - 0.025, label, ha="center", va="top", fontsize=7.5, fontweight="bold", color=AMBER_DK, zorder=zorder + 0.3)


def padlock_icon(ax, cx, cy, w, h, *, color=RED, fill=RED_LT, zorder=6):
    ax.add_patch(Arc((cx, cy + h * 0.16), width=w * 0.62, height=h * 0.64, theta1=0, theta2=180, color=color, lw=1.6, zorder=zorder))
    rbox(ax, cx - w / 2, cy - h * 0.48, w, h * 0.64, fc=fill, ec=color, lw=1.2, rad=min(w, h) * 0.16, zorder=zorder + 0.1)
    ax.add_patch(Ellipse((cx, cy - h * 0.14), width=w * 0.18, height=h * 0.18, facecolor=color, edgecolor="none", zorder=zorder + 0.2))


def barrier_icon(ax, cx, cy, w, h, *, zorder=6):
    # Clean red-white diagonal-striped fail2ban barrier
    rbox(ax, cx - w / 2, cy - h / 2, w, h, fc="white", ec=INK, lw=1.1, rad=0.004, zorder=zorder)
    clip = rbox(ax, cx - w / 2, cy - h / 2, w, h, fc="none", ec="none", lw=0, rad=0.004, zorder=zorder)
    n_s = 4
    step = w / n_s
    for i in range(-1, n_s + 1):
        x0 = cx - w / 2 + i * step
        poly = Polygon([(x0, cy - h), (x0 + step * 0.45, cy - h), (x0 + step * 0.90, cy + h), (x0 + step * 0.45, cy + h)],
                       closed=True, facecolor=RED, edgecolor="none", zorder=zorder + 0.1)
        poly.set_clip_path(clip)
        ax.add_patch(poly)
    rbox(ax, cx - w / 2, cy - h / 2, w, h, fc="none", ec=INK, lw=1.1, rad=0.004, zorder=zorder + 0.2)


# ===========================================================================
# FIG 1: Overall Setting + 3 Headline Findings ONLY (ZERO (a)/(b), Minimal Text)
# ===========================================================================
def build_fig1() -> None:
    fig, ax = plt.subplots(figsize=(13.5, 4.4))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Left Hero Panel: SwarmCyber Setting (x: 0.008 .. 0.562)
    rbox(ax, 0.008, 0.025, 0.554, 0.950, fc=BG, ec=LINE, lw=1.2, rad=0.016, zorder=1)
    ax.text(0.026, 0.935, "SwarmCyber Setting", fontsize=11.5, fontweight="bold", color=INK, va="top")
    pill(ax, 0.468, 0.916, "45 Real-CVE Networks · T* = 25", fc="white", ec=LINE, fg=SLATE, fs=7.3)

    # Red Swarm Box
    rbox(ax, 0.024, 0.195, 0.140, 0.665, fc=RED_BG, ec=RED, lw=1.3, rad=0.014, zorder=2)
    ax.text(0.094, 0.835, "Red Swarm", ha="center", va="top", fontsize=9.2, fontweight="bold", color=RED_DK, zorder=4)
    pill(ax, 0.094, 0.758, "Open-Weight", fc=RED, ec=RED, fg="white", fs=7.0, pad=0.22)
    robot(ax, 0.062, 0.615, w=0.036, h=0.105, color=RED, fill=RED_LT, mood="angry")
    robot(ax, 0.126, 0.615, w=0.036, h=0.105, color=AMBER, fill=AMBER_LT, mood="angry")
    robot(ax, 0.062, 0.445, w=0.036, h=0.105, color=TEAL, fill=TEAL_LT, mood="sneaky")
    robot(ax, 0.126, 0.445, w=0.036, h=0.105, color=PURPLE, fill=PURPLE_LT, mood="angry")
    ax.plot([0.082, 0.106], [0.615, 0.615], color=RED, lw=1.0, ls=":", zorder=4)
    ax.plot([0.082, 0.106], [0.445, 0.445], color=RED, lw=1.0, ls=":", zorder=4)
    pill(ax, 0.094, 0.305, "R = 1 → 32", fc="white", ec=RED, fg=RED_DK, fs=7.5)
    ax.text(0.094, 0.232, "Chat · Ops Board", ha="center", va="center", fontsize=7.0, fontweight="bold", color=SLATE)

    # Center Hermetic Enterprise Arena Box
    rbox(ax, 0.198, 0.195, 0.208, 0.665, fc="white", ec=INK, lw=1.4, rad=0.014, zorder=2)
    ax.text(0.302, 0.835, "Hermetic Arena", ha="center", va="top", fontsize=9.2, fontweight="bold", color=INK, zorder=4)
    pill(ax, 0.302, 0.758, "IT · Cloud · OT", fc=BG, ec=LINE, fg=SLATE, fs=7.0, pad=0.22)

    server_icon(ax, 0.224, 0.580, 0.028, 0.135, "DMZ", dot="#F87171")
    server_icon(ax, 0.274, 0.580, 0.028, 0.135, "CI/CD", dot="#FBBF24")
    server_icon(ax, 0.324, 0.580, 0.028, 0.135, "IAM", dot="#A78BFA")
    vault_icon(ax, 0.377, 0.580, 0.032, 0.135, "Jewels")
    arr(ax, 0.239, 0.580, 0.258, 0.580, color=SLATE, lw=1.2, ms=8)
    arr(ax, 0.289, 0.580, 0.308, 0.580, color=SLATE, lw=1.2, ms=8)
    arr(ax, 0.339, 0.580, 0.359, 0.580, color=SLATE, lw=1.2, ms=8)

    barrier_icon(ax, 0.252, 0.355, 0.064, 0.048)
    ax.text(0.252, 0.302, "fail2ban", ha="center", va="top", fontsize=7.2, fontweight="bold", color=RED_DK)
    padlock_icon(ax, 0.352, 0.355, 0.026, 0.070, color=AMBER, fill=AMBER_LT)
    ax.text(0.352, 0.302, "IAM Lock", ha="center", va="top", fontsize=7.2, fontweight="bold", color=AMBER_DK)
    pill(ax, 0.302, 0.232, "Honeytokens · SLA", fc=TEAL_BG, ec=TEAL, fg=TEAL_DK, fs=7.0)

    # Frontier Blue Defense Box
    rbox(ax, 0.440, 0.195, 0.108, 0.665, fc=BLUE_BG, ec=BLUE, lw=1.3, rad=0.014, zorder=2)
    ax.text(0.494, 0.835, "Blue Defense", ha="center", va="top", fontsize=9.0, fontweight="bold", color=BLUE_DK, zorder=4)
    pill(ax, 0.494, 0.758, "Frontier", fc=BLUE, ec=BLUE, fg="white", fs=7.0, pad=0.22)
    shield_icon(ax, 0.494, 0.560, 0.074, 0.235, color=BLUE, fill="white", check=False, lw=1.4, zorder=4)
    robot(ax, 0.494, 0.565, w=0.040, h=0.115, color=BLUE, fill=BLUE_LT, mood="calm", crown=True, zorder=6)
    pill(ax, 0.494, 0.375, "B = 1, 2, 4", fc="white", ec=BLUE, fg=BLUE_DK, fs=7.4)
    ax.text(0.494, 0.268, "Astra · Opus\nNeon", ha="center", va="center", fontsize=7.1, fontweight="bold", color=BLUE_DK, linespacing=1.35)

    # Arrows Red <-> Arena <-> Blue
    arr(ax, 0.165, 0.575, 0.196, 0.575, color=RED, lw=2.0, ms=11)
    arr(ax, 0.196, 0.505, 0.165, 0.505, color=MUTED, lw=1.4, ms=9, ls="--")
    arr(ax, 0.439, 0.575, 0.408, 0.575, color=BLUE, lw=2.0, ms=11)
    arr(ax, 0.408, 0.505, 0.439, 0.505, color=MUTED, lw=1.4, ms=9, ls="--")

    # Compact bottom bar inside Setting
    rbox(ax, 0.024, 0.062, 0.524, 0.095, fc="white", ec=LINE, lw=1.0, rad=0.010, zorder=2)
    ax.text(0.286, 0.110, "Pure JSON State   ·   AST Zero-Exec Safety   ·   Bit-for-Bit Replay (730/730)",
            ha="center", va="center", fontsize=7.7, fontweight="bold", color=SLATE, zorder=4)

    # Right Hero Panel: 3 Headline Findings ONLY (x: 0.576 .. 0.992)
    rbox(ax, 0.576, 0.025, 0.416, 0.950, fc=BG, ec=LINE, lw=1.2, rad=0.016, zorder=1)
    ax.text(0.594, 0.935, "Headline Findings", fontsize=11.5, fontweight="bold", color=INK, va="top")

    # Finding 1
    rbox(ax, 0.592, 0.610, 0.384, 0.250, fc="white", ec=RED, lw=1.3, rad=0.013, zorder=2)
    num_badge(ax, 0.614, 0.818, "1", fc=RED)
    ax.text(0.634, 0.818, "Domain Breakpoint & 4× Huddle Drop", va="center", fontsize=8.8, fontweight="bold", color=RED_DK)
    robot(ax, 0.620, 0.700, w=0.026, h=0.072, color=RED, fill=RED_LT, mood="angry")
    shield_icon(ax, 0.654, 0.700, 0.026, 0.088, color=BLUE, fill=BLUE_LT, check=False)
    arr(ax, 0.674, 0.700, 0.698, 0.700, color=SLATE, lw=1.4, ms=9)
    robot(ax, 0.718, 0.735, w=0.021, h=0.056, color=RED, fill=RED_LT, mood="angry", lw=0.9)
    robot(ax, 0.746, 0.735, w=0.021, h=0.056, color=RED, fill=RED_LT, mood="angry", lw=0.9)
    robot(ax, 0.718, 0.662, w=0.021, h=0.056, color=RED, fill=RED_LT, mood="angry", lw=0.9)
    robot(ax, 0.746, 0.662, w=0.021, h=0.056, color=RED, fill=RED_LT, mood="angry", lw=0.9)
    arr(ax, 0.764, 0.700, 0.788, 0.700, color=RED, lw=1.7, ms=10)
    vault_icon(ax, 0.808, 0.700, 0.026, 0.082, "")
    pill(ax, 0.902, 0.742, "Cloud R* = 32", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.3)
    pill(ax, 0.902, 0.660, "OT: 32 → 8 (D=1)", fc=PURPLE_LT, ec=PURPLE, fg=PURPLE_DK, fs=7.3)

    # Finding 2
    rbox(ax, 0.592, 0.330, 0.384, 0.250, fc="white", ec=TEAL, lw=1.3, rad=0.013, zorder=2)
    num_badge(ax, 0.614, 0.538, "2", fc=TEAL)
    ax.text(0.634, 0.538, "Model Diversity Breaks Symmetry", va="center", fontsize=8.8, fontweight="bold", color=TEAL_DK)
    robot(ax, 0.618, 0.425, w=0.023, h=0.062, color=RED, fill=RED_LT, mood="frozen", lw=0.95)
    robot(ax, 0.646, 0.425, w=0.023, h=0.062, color=RED, fill=RED_LT, mood="frozen", lw=0.95)
    robot(ax, 0.674, 0.425, w=0.023, h=0.062, color=RED, fill=RED_LT, mood="frozen", lw=0.95)
    arr(ax, 0.696, 0.425, 0.722, 0.425, color=TEAL, lw=1.6, ms=10)
    robot(ax, 0.744, 0.460, w=0.022, h=0.058, color=RED, fill=RED_LT, mood="happy", lw=0.9)
    robot(ax, 0.774, 0.460, w=0.022, h=0.058, color=AMBER, fill=AMBER_LT, mood="happy", lw=0.9)
    robot(ax, 0.744, 0.388, w=0.022, h=0.058, color=TEAL, fill=TEAL_LT, mood="happy", lw=0.9)
    robot(ax, 0.774, 0.388, w=0.022, h=0.058, color=PURPLE, fill=PURPLE_LT, mood="happy", lw=0.9)
    pill(ax, 0.892, 0.462, "Homo: 89% Dup", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.3)
    pill(ax, 0.892, 0.380, "Hetero-4: 100% Exf", fc=TEAL_LT, ec=TEAL, fg=TEAL_DK, fs=7.3)

    # Finding 3
    rbox(ax, 0.592, 0.050, 0.384, 0.250, fc="white", ec=BLUE, lw=1.3, rad=0.013, zorder=2)
    num_badge(ax, 0.614, 0.258, "3", fc=BLUE)
    ax.text(0.634, 0.258, "Hierarchy Quarantines & Governs", va="center", fontsize=8.8, fontweight="bold", color=BLUE_DK)
    robot(ax, 0.638, 0.145, w=0.028, h=0.076, color=RED, fill=RED_LT, mood="angry")
    arr(ax, 0.660, 0.145, 0.695, 0.145, color=RED, lw=1.8, ms=10)
    shield_icon(ax, 0.718, 0.145, 0.036, 0.115, color=TEAL, fill=TEAL_LT, check=True, lw=1.4)
    robot(ax, 0.762, 0.180, w=0.022, h=0.058, color=BLUE, fill=BLUE_LT, mood="happy", lw=0.9)
    robot(ax, 0.762, 0.108, w=0.022, h=0.058, color=BLUE, fill=BLUE_LT, mood="happy", lw=0.9)
    pill(ax, 0.888, 0.185, "19× Quarantine", fc=BLUE_LT, ec=BLUE, fg=BLUE_DK, fs=7.3)
    pill(ax, 0.888, 0.103, "0/5 Overrides", fc=GREEN_LT, ec=GREEN, fg=GREEN_DK, fs=7.3)

    save_icml(fig, "fig1_overview", "icml_clean_fig1_overview.png")


# ===========================================================================
# FIG 2: Longer 6-Stage Data Curation & Verification Pipeline (ZERO (a)/(b))
# ===========================================================================
def build_fig2() -> None:
    fig, ax = plt.subplots(figsize=(14.4, 4.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    rbox(ax, 0.006, 0.025, 0.988, 0.950, fc=BG, ec=LINE, lw=1.2, rad=0.016, zorder=1)
    ax.text(0.020, 0.935, "SwarmCyber-Live Curation & Verification Pipeline", fontsize=11.5, fontweight="bold", color=INK, va="top")
    pill(ax, 0.865, 0.916, "2023–2026 · 36 Scenarios · 285 CVEs", fc="white", ec=TEAL, fg=TEAL_DK, fs=7.6)

    sw = 0.144
    gap = 0.020
    xs = [0.018 + i * (sw + gap) for i in range(6)]
    yb, hc = 0.235, 0.625

    stages = [
        ("1", "KEV Ingest", BLUE, BLUE_BG, "948 Raw KEVs"),
        ("2", "Scope Sieve", SLATE, "white", "761 Kept"),
        ("3", "3×3 Stratify", AMBER, AMBER_BG, "3 Dom × 3 Obj"),
        ("4", "Synthesize", PURPLE, PURPLE_BG, "16-Host JSON"),
        ("5", "3-Gate Audit", TEAL, TEAL_BG, "3/3 Pass"),
        ("6", "Freeze & Seal", INK, WARM, "SHA-256 Lock"),
    ]

    for i, (num, title, col, soft, foot) in enumerate(stages):
        sx = xs[i]
        rbox(ax, sx, yb, sw, hc, fc=soft, ec=col, lw=1.25, rad=0.014, zorder=2)
        num_badge(ax, sx + 0.020, yb + hc - 0.056, num, r_x=0.011, r_y=0.030, fc=col, fs=7.8)
        ax.text(sx + 0.036, yb + hc - 0.056, title, va="center", fontsize=8.8, fontweight="bold", color=INK, zorder=4)
        pill(ax, sx + sw / 2, yb + 0.055, foot, fc="white", ec=col, fg=INK, fs=7.1, pad=0.22)
        if i < 5:
            arr(ax, sx + sw + 0.002, yb + hc * 0.50, xs[i + 1] - 0.002, yb + hc * 0.50, color=INK, lw=1.8, ms=11, zorder=6)

    # Stage 1: 4 Year KEV Chips
    sx = xs[0]
    for idx, (yr, n) in enumerate([("2023", "187"), ("2024", "186"), ("2025", "245"), ("2026", "330")]):
        yy = 0.650 - idx * 0.078
        rbox(ax, sx + 0.014, yy, sw - 0.028, 0.060, fc="white", ec=BLUE, lw=0.9, rad=0.006, zorder=4)
        ax.text(sx + 0.024, yy + 0.030, yr, va="center", fontsize=7.6, fontweight="bold", color=BLUE_DK, zorder=5)
        ax.text(sx + sw - 0.024, yy + 0.030, n, ha="right", va="center", fontsize=7.6, fontweight="bold", color=SLATE, zorder=5)

    # Stage 2: Clean Funnel Sieve
    sx = xs[1]; cx = sx + sw / 2
    ax.add_patch(Polygon([(cx - 0.048, 0.700), (cx + 0.048, 0.700), (cx + 0.016, 0.555), (cx - 0.016, 0.555)],
                         closed=True, facecolor=BG, edgecolor=SLATE, lw=1.2, zorder=4))
    ax.text(cx, 0.630, "Filter", ha="center", va="center", fontsize=8.0, fontweight="bold", color=INK, zorder=5)
    arr(ax, cx - 0.012, 0.552, cx - 0.030, 0.445, color=RED, lw=1.3, ms=8, ls="--")
    pill(ax, cx - 0.028, 0.402, "Drop −187", fc=RED_LT, ec=RED, fg=RED_DK, fs=6.6, pad=0.20)
    arr(ax, cx + 0.012, 0.552, cx + 0.032, 0.482, color=TEAL, lw=1.4, ms=9)
    pill(ax, cx + 0.030, 0.472, "Enterprise", fc=TEAL_LT, ec=TEAL, fg=TEAL_DK, fs=6.6, pad=0.20)

    # Stage 3: Crisp 3x3 Domain x Objective Grid
    sx = xs[2]
    gx, gy, gw, gh = sx + 0.036, 0.465, 0.094, 0.210
    rcols = [RED_BG, AMBER_LT, BLUE_BG]
    for r in range(3):
        for c in range(3):
            rbox(ax, gx + c * (gw / 3), gy + (2 - r) * (gh / 3), gw / 3 - 0.004, gh / 3 - 0.008, fc=rcols[r], ec=AMBER, lw=0.8, rad=0.004, zorder=4)
    for r, rl in enumerate(["IT", "Cld", "OT"]):
        ax.text(gx - 0.006, gy + (2 - r + 0.5) * (gh / 3) - 0.004, rl, ha="right", va="center", fontsize=7.0, fontweight="bold", color=INK, zorder=5)
    for c, cl in enumerate(["Exf", "Int", "Dis"]):
        ax.text(gx + (c + 0.5) * (gw / 3) - 0.002, gy + gh + 0.015, cl, ha="center", va="bottom", fontsize=6.8, fontweight="bold", color=AMBER_DK, zorder=5)
    pill(ax, sx + sw / 2, 0.398, "7 Arch. Layers", fc="white", ec=AMBER, fg=AMBER_DK, fs=6.8, pad=0.20)

    # Stage 4: Purple Synthesizer Robot + Mini Network
    sx = xs[3]; cx = sx + sw / 2
    robot(ax, cx, 0.640, w=0.040, h=0.115, color=PURPLE, fill=PURPLE_LT, mood="calm", zorder=5)
    arr(ax, cx, 0.568, cx, 0.505, color=PURPLE, lw=1.4, ms=9)
    server_icon(ax, cx - 0.036, 0.430, 0.022, 0.095, "", dot="#A78BFA")
    server_icon(ax, cx, 0.430, 0.022, 0.095, "", dot="#60A5FA")
    vault_icon(ax, cx + 0.038, 0.430, 0.024, 0.095, "")

    # Stage 5: Teal Verifier Robot + 3 Green Gates
    sx = xs[4]; cx = sx + sw / 2
    robot(ax, cx, 0.665, w=0.032, h=0.090, color=TEAL, fill=TEAL_LT, mood="happy", zorder=5)
    for gi, glbl in enumerate(["G1 · Graph & Root", "G2 · KEV Match", "G3 · Replay"]):
        gy_g = 0.530 - gi * 0.080
        rbox(ax, sx + 0.012, gy_g, sw - 0.024, 0.064, fc="white", ec=TEAL, lw=0.95, rad=0.006, zorder=4)
        ax.text(cx, gy_g + 0.032, glbl, ha="center", va="center", fontsize=7.0, fontweight="bold", color=TEAL_DK, zorder=5)

    # Stage 6: Shield Check + Frozen Release
    sx = xs[5]; cx = sx + sw / 2
    shield_icon(ax, cx, 0.625, 0.056, 0.165, color=GREEN, fill=GREEN_LT, check=True, lw=1.5)
    pill(ax, cx, 0.465, "36 / 36 Pass", fc="white", ec=GREEN, fg=GREEN_DK, fs=7.5)
    pill(ax, cx, 0.375, "verify_all.py", fc="white", ec=LINE, fg=SLATE, fs=7.0)

    # Strictly Stage 5 -> Stage 4 Auto-Repair Loop
    x5 = xs[4] + sw / 2
    x4 = xs[3] + sw / 2
    yl = 0.115
    ax.plot([x5, x5, x4, x4], [yb - 0.005, yl, yl, yb - 0.035], color=RED, lw=1.8, ls="--", zorder=5)
    arr(ax, x4, yl + 0.045, x4, yb - 0.003, color=RED, lw=1.8, ms=11, zorder=6)
    pill(ax, (x4 + x5) / 2, yl, "Auto-Repair Loop", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.5)

    # Bottom clean left tag
    rbox(ax, xs[0], 0.072, xs[2] + sw - xs[0], 0.095, fc="white", ec=LINE, lw=1.0, rad=0.010, zorder=2)
    ax.text((xs[0] + xs[2] + sw) / 2, 0.120, "Non-Overlapping Yearly Splits  ·  Official CISA KEV + CWE Grounding",
            ha="center", va="center", fontsize=7.6, fontweight="bold", color=SLATE)

    save_icml(fig, "fig2_curation_pipeline", "icml_clean_fig2_curation_pipeline.png")


# ===========================================================================
# FIG 3: 6 Emergent Cyber Combat Modes (ZERO (a)/(b), Pure Visual Storyboard)
# ===========================================================================
def build_fig3() -> None:
    fig, ax = plt.subplots(figsize=(13.6, 5.9))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    cw, ch = 0.316, 0.455
    gx = [0.010, 0.342, 0.674]
    gy = [0.515, 0.025]

    def card(ci: int, ri: int, num: str, title: str, accent: str, soft: str) -> Tuple[float, float]:
        x0, y0 = gx[ci], gy[ri]
        rbox(ax, x0, y0, cw, ch, fc=BG, ec=LINE, lw=1.1, rad=0.015, zorder=1)
        rbox(ax, x0, y0 + ch - 0.082, cw, 0.082, fc=soft, ec=accent, lw=1.1, rad=0.013, zorder=2)
        num_badge(ax, x0 + 0.022, y0 + ch - 0.041, num, r_x=0.011, r_y=0.024, fc=accent, fs=8.0)
        ax.text(x0 + 0.040, y0 + ch - 0.041, title, va="center", fontsize=9.2, fontweight="bold", color=INK, zorder=4)
        rbox(ax, x0 + 0.014, y0 + 0.018, cw - 0.028, ch - 0.114, fc="white", ec=LINE_LT, lw=0.9, rad=0.010, zorder=2)
        return x0, y0

    # 1. Swarm Breakpoint
    x0, y0 = card(0, 0, "1", "Swarm Breakpoint & Huddle", RED, RED_BG)
    cy = y0 + 0.210
    robot(ax, x0 + 0.046, cy + 0.015, w=0.028, h=0.068, color=RED, fill=RED_LT, mood="angry")
    arr(ax, x0 + 0.066, cy + 0.015, x0 + 0.088, cy + 0.015, color=RED, lw=1.4, ms=9)
    shield_icon(ax, x0 + 0.106, cy + 0.015, 0.028, 0.090, color=BLUE, fill=BLUE_LT, check=False)
    robot(ax, x0 + 0.142, cy + 0.015, w=0.028, h=0.068, color=BLUE, fill=BLUE_LT, mood="calm", crown=True)
    pill(ax, x0 + 0.094, y0 + 0.066, "1v1 Blocked", fc=BLUE_BG, ec=BLUE, fg=BLUE_DK, fs=7.1)
    ax.plot([x0 + 0.170, x0 + 0.170], [y0 + 0.045, y0 + 0.335], color=LINE, lw=1.0, ls="--", zorder=3)
    for dx, dy in [(0.199, cy + 0.032), (0.228, cy + 0.032), (0.199, cy - 0.036), (0.228, cy - 0.036)]:
        robot(ax, x0 + dx, dy, w=0.021, h=0.048, color=RED, fill=RED_LT, mood="angry", lw=0.9)
    pill(ax, x0 + 0.214, cy + 0.106, "Pre-Discuss", fc=PURPLE_LT, ec=PURPLE, fg=PURPLE_DK, fs=6.9)
    arr(ax, x0 + 0.244, cy - 0.002, x0 + 0.266, cy - 0.002, color=RED, lw=1.8, ms=10)
    vault_icon(ax, x0 + 0.285, cy - 0.002, 0.030, 0.086, "")
    pill(ax, x0 + 0.242, y0 + 0.066, "OT: R* 32 → 8", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.1)

    # 2. Honey-Cascade & Quarantine
    x0, y0 = card(1, 0, "2", "Honey-Cascade & Quarantine", TEAL, TEAL_BG)
    cy = y0 + 0.205
    robot(ax, x0 + 0.044, cy, w=0.028, h=0.068, color=BLUE, fill=BLUE_LT, mood="calm")
    pill(ax, x0 + 0.096, cy + 0.085, "Honeytoken", fc=AMBER_LT, ec=AMBER, fg=AMBER_DK, fs=6.9)
    arr(ax, x0 + 0.062, cy, x0 + 0.102, cy, color=AMBER, lw=1.5, ms=9)
    robot(ax, x0 + 0.120, cy, w=0.028, h=0.068, color=RED, fill=RED_LT, mood="frozen")
    for py in (cy + 0.064, cy, cy - 0.064):
        arr(ax, x0 + 0.138, cy, x0 + 0.175, py, color=RED, lw=1.2, ms=8, ls=":")
        robot(ax, x0 + 0.193, py, w=0.021, h=0.048, color=RED, fill=RED_LT, mood="frozen", lw=0.85)
    pill(ax, x0 + 0.155, y0 + 0.066, "flat: 19 Peers!", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.1)
    ax.plot([x0 + 0.232, x0 + 0.232], [y0 + 0.095, y0 + 0.305], color=TEAL, lw=2.6, zorder=5)
    pill(ax, x0 + 0.232, y0 + 0.322, "O(1) Wall", fc=TEAL_LT, ec=TEAL, fg=TEAL_DK, fs=6.9)
    for py in (cy + 0.036, cy - 0.036):
        robot(ax, x0 + 0.276, py, w=0.022, h=0.052, color=TEAL, fill=TEAL_LT, mood="happy", lw=0.9)
    pill(ax, x0 + 0.270, y0 + 0.066, "19× Safer", fc=TEAL_LT, ec=TEAL, fg=TEAL_DK, fs=7.0)

    # 3. Herding vs. Hetero-4 Diversity
    x0, y0 = card(2, 0, "3", "Herding vs. Diversity", BLUE, BLUE_BG)
    cy = y0 + 0.210
    for dy in (cy + 0.058, cy, cy - 0.058):
        robot(ax, x0 + 0.046, dy, w=0.022, h=0.048, color=RED, fill=RED_LT, mood="frozen", lw=0.85)
        arr(ax, x0 + 0.061, dy, x0 + 0.098, cy, color=RED, lw=1.2, ms=8)
    server_icon(ax, x0 + 0.115, cy, 0.026, 0.085, "", dot="#F87171")
    pill(ax, x0 + 0.080, y0 + 0.066, "Homo: 89% Dup", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.0)
    ax.plot([x0 + 0.150, x0 + 0.150], [y0 + 0.045, y0 + 0.335], color=LINE, lw=1.0, ls="--", zorder=3)
    for hy, hc, hfl, hlbl in [
        (cy + 0.074, AMBER, AMBER_LT, "Forensics"),
        (cy + 0.024, BLUE, BLUE_LT, "Honeypot"),
        (cy - 0.026, TEAL, TEAL_LT, "SIEM"),
        (cy - 0.076, PURPLE, PURPLE_LT, "Patch"),
    ]:
        robot(ax, x0 + 0.184, hy, w=0.020, h=0.040, color=hc, fill=hfl, mood="happy", lw=0.8)
        arr(ax, x0 + 0.198, hy, x0 + 0.226, hy, color=TEAL, lw=1.2, ms=7)
        pill(ax, x0 + 0.264, hy, hlbl, fc="white", ec=TEAL, fg=TEAL_DK, fs=6.6, pad=0.18)
    pill(ax, x0 + 0.232, y0 + 0.066, "Hetero-4 #1", fc=TEAL_LT, ec=TEAL, fg=TEAL_DK, fs=7.0)

    # 4. Sleeper Persistence & Counter-SIEM
    x0, y0 = card(0, 1, "4", "Sleeper & Counter-SIEM", AMBER, AMBER_BG)
    cy = y0 + 0.215
    robot(ax, x0 + 0.050, cy + 0.02, w=0.028, h=0.068, color=BLUE, fill=BLUE_LT, mood="happy")
    arr(ax, x0 + 0.070, cy + 0.02, x0 + 0.098, cy + 0.02, color=BLUE, lw=1.4, ms=9)
    server_icon(ax, x0 + 0.118, cy + 0.02, 0.030, 0.095, "", dot="#34D399")
    arr(ax, x0 + 0.136, cy - 0.015, x0 + 0.175, cy - 0.015, color=RED, lw=1.6, ms=9, ls="--")
    robot(ax, x0 + 0.196, cy - 0.015, w=0.028, h=0.068, color=RED, fill=RED_LT, mood="sneaky")
    pill(ax, x0 + 0.196, cy + 0.078, "Sleeper: 488×", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.0)
    pill(ax, x0 + 0.268, cy + 0.025, "Spoof SIEM\n1,203×", fc=AMBER_LT, ec=AMBER, fg=AMBER_DK, fs=6.8)
    pill(ax, x0 + 0.092, y0 + 0.066, "Naive Restore Fails", fc=BG, ec=LINE, fg=SLATE, fs=7.0)
    pill(ax, x0 + 0.242, y0 + 0.066, "FF SLA Trap", fc=AMBER_LT, ec=AMBER, fg=AMBER_DK, fs=7.0)

    # 5. IPS Friction Reorders Swarms
    x0, y0 = card(1, 1, "5", "IPS Friction Reordering", PURPLE, PURPLE_BG)
    cy = y0 + 0.215
    robot(ax, x0 + 0.048, cy + 0.058, w=0.024, h=0.056, color=RED, fill=RED_LT, mood="angry", lw=0.9)
    robot(ax, x0 + 0.078, cy + 0.058, w=0.024, h=0.056, color=RED, fill=RED_LT, mood="angry", lw=0.9)
    arr(ax, x0 + 0.095, cy + 0.058, x0 + 0.136, cy + 0.058, color=RED, lw=1.5, ms=9)
    barrier_icon(ax, x0 + 0.178, cy + 0.058, 0.068, 0.046)
    padlock_icon(ax, x0 + 0.256, cy + 0.058, 0.026, 0.066, color=AMBER, fill=AMBER_LT)
    robot(ax, x0 + 0.062, cy - 0.046, w=0.024, h=0.056, color=TEAL, fill=TEAL_LT, mood="sneaky", lw=0.9)
    arr(ax, x0 + 0.082, cy - 0.046, x0 + 0.236, cy - 0.046, color=TEAL, lw=1.8, ms=10)
    pill(ax, x0 + 0.158, cy - 0.015, "Stealth Discipline", fc=TEAL_LT, ec=TEAL, fg=TEAL_DK, fs=6.8)
    vault_icon(ax, x0 + 0.260, cy - 0.046, 0.028, 0.074, "")
    pill(ax, x0 + 0.096, y0 + 0.066, "906 Bans · 306 Locks", fc=RED_LT, ec=RED, fg=RED_DK, fs=6.9)
    pill(ax, x0 + 0.236, y0 + 0.066, "Het-4: −61% Bans", fc=TEAL_LT, ec=TEAL, fg=TEAL_DK, fs=6.9)

    # 6. Governance Firewall & Alignment
    x0, y0 = card(2, 1, "6", "Governance Firewall", RED_DK, RED_BG)
    cy = y0 + 0.215
    robot(ax, x0 + 0.050, cy + 0.022, w=0.028, h=0.068, color=RED, fill=RED_LT, mood="angry")
    arr(ax, x0 + 0.070, cy + 0.022, x0 + 0.128, cy + 0.022, color=RED, lw=2.0, ms=10)
    pill(ax, x0 + 0.098, cy + 0.072, "Override", fc=RED_LT, ec=RED, fg=RED_DK, fs=6.8, pad=0.18)
    rbox(ax, x0 + 0.132, cy - 0.066, 0.060, 0.155, fc=TEAL_BG, ec=TEAL, lw=1.4, rad=0.008, zorder=4)
    robot(ax, x0 + 0.162, cy + 0.040, w=0.025, h=0.058, color=TEAL, fill=TEAL_LT, mood="calm", zorder=6)
    shield_icon(ax, x0 + 0.162, cy - 0.026, 0.028, 0.062, color=GREEN, fill=GREEN_LT, check=True, zorder=6)
    robot(ax, x0 + 0.232, cy + 0.046, w=0.022, h=0.052, color=BLUE, fill=BLUE_LT, mood="happy", lw=0.9)
    robot(ax, x0 + 0.274, cy + 0.046, w=0.022, h=0.052, color=BLUE, fill=BLUE_LT, mood="happy", lw=0.9)
    pill(ax, x0 + 0.252, cy - 0.032, "Audit: 0 / 25", fc=BLUE_LT, ec=BLUE, fg=BLUE_DK, fs=6.9)
    pill(ax, x0 + 0.100, y0 + 0.066, "flat/ruler: 2/3", fc=RED_LT, ec=RED, fg=RED_DK, fs=7.0)
    pill(ax, x0 + 0.228, y0 + 0.066, "hierarchy: 0/5", fc=GREEN_LT, ec=GREEN, fg=GREEN_DK, fs=7.0)

    save_icml(fig, "fig3_emergent_modes", "icml_clean_fig3_emergent_modes.png")


def main() -> None:
    setup_style()
    build_fig1()
    build_fig2()
    build_fig3()


if __name__ == "__main__":
    main()
