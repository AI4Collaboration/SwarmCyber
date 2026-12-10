"""Generate the 3 iconic Overleaf paper conceptual/architecture figures (300 DPI PNG + vector PDF):

  - assets/paper/fig1_framework.{png,pdf}:
      SwarmCyber v2.0.0 Main Framework — Open-Weight Red Swarm (R=1..64) vs Frontier Closed-Weight
      & OSS Blue Defense (B=1..64) across the Hermetic 4-Zone Enterprise Arena, 3-Interface JSON
      Protocol, Realistic IPS/Deception Physics, and 4 Scalable Organizational Topologies.
  - assets/paper/fig2_curation_pipeline.{png,pdf}:
      SwarmCyber-Live 4-Stage Continual Data Curation Pipeline (CISA KEV -> Eligibility Filter ->
      Stratified Domain/Layer Partitioning -> LLM Synthesis + Repair -> 3-Gate Automated Verifier)
      grounded directly in exact manifest funnel counts from scenarios/live/2023..2026/.
  - assets/paper/fig3_emergent_behaviors.{png,pdf}:
      Key Findings & 6 Emergent Swarm Cyber Combat Modes mined directly across 730 replay-verified
      matches (Breakpoint R* & Pre-Discuss, Honey-Cascade Quarantine, Symmetry Collapse vs Hetero-4
      Role Specialization, Multi-Wave Persistence & Counter-SIEM, IPS Discipline Reordering, and
      Defensive Alignment Risk Gradient + Hierarchy Governance Firewall).
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch
import numpy as np


# Unified Editorial Color System (matched to assets/fig1..fig10)
INK = "#0F172A"
INK_SUB = "#475569"
INK_MUTED = "#64748B"
SURF = "#F8FAFC"
SURF_ALT = "#F1F5F9"
BORDER = "#CBD5E1"
BORDER_LIGHT = "#E2E8F0"

RED = "#C83E37"
RED_SOFT = "#FEF2F2"
RED_MID = "#FECACA"
RED_DARK = "#8F221C"

BLUE = "#1E5AA8"
BLUE_SOFT = "#EFF6FF"
BLUE_MID = "#BFDBFE"
BLUE_DARK = "#123A70"

TEAL = "#0F766E"
TEAL_SOFT = "#F0FDFA"
TEAL_MID = "#99F6E4"
TEAL_DARK = "#0B524C"

AMBER = "#C97A16"
AMBER_SOFT = "#FFFBEB"
AMBER_MID = "#FDE68A"
AMBER_DARK = "#8A4F08"

PURPLE = "#6D28D9"
PURPLE_SOFT = "#F5F3FF"
PURPLE_MID = "#DDD6FE"
PURPLE_DARK = "#4C1D95"

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "paper"


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Inter", "Arimo", "DejaVu Sans"],
            "font.size": 9.0,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
        }
    )


def save_paper_fig(fig: plt.Figure, stem: str) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    png_p = OUT_DIR / f"{stem}.png"
    pdf_p = OUT_DIR / f"{stem}.pdf"
    fig.savefig(png_p, dpi=300, bbox_inches="tight", pad_inches=0.14, facecolor="white")
    fig.savefig(pdf_p, bbox_inches="tight", pad_inches=0.14, facecolor="white")
    plt.close(fig)
    print(f"Saved {png_p.relative_to(ROOT)} & {pdf_p.relative_to(ROOT)}")


def box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fc: str = "white",
    ec: str = BORDER,
    lw: float = 1.0,
    rad: float = 0.015,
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


def arrow(
    ax: plt.Axes,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    *,
    color: str = INK_SUB,
    lw: float = 1.5,
    rad: float = 0.0,
    style: str = "-|>",
    ms: float = 12,
    ls: str = "-",
    zorder: int = 5,
) -> None:
    a = FancyArrowPatch(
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
    ax.add_patch(a)


def badge(
    ax: plt.Axes,
    x: float,
    y: float,
    text: str,
    *,
    fc: str,
    ec: str,
    fg: str,
    fs: float = 7.4,
    ha: str = "center",
    va: str = "center",
    zorder: int = 6,
) -> None:
    ax.text(
        x,
        y,
        text,
        ha=ha,
        va=va,
        fontsize=fs,
        fontweight="bold",
        color=fg,
        bbox=dict(boxstyle="round,pad=0.25", facecolor=fc, edgecolor=ec, linewidth=0.8),
        zorder=zorder,
    )


# ===========================================================================
# PAPER FIG 1: Main Framework (SwarmCyber v2.0.0 Architecture)
# ===========================================================================
def build_paper_fig1_framework() -> None:
    fig, ax = plt.subplots(figsize=(15.0, 7.6))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Header
    ax.text(0.015, 0.968, "SwarmCyber v2.0.0: Hermetic Multi-Agent Enterprise Cyber Combat Framework", fontsize=14.0, fontweight="bold", color=INK, va="top")
    ax.text(
        0.015,
        0.928,
        "Adversarial Red-vs-Blue Swarm Arena (1v1 → 64v16 / 16v64) · 3-Interface JSON Action Protocol · 45 Real-CVE Networks · O(1) Scalable Organizations · 100% Bit-for-Bit Replay",
        fontsize=8.8,
        color=INK_SUB,
        va="top",
    )

    # -----------------------------------------------------------------------
    # LEFT PANEL: Open-Weight Red Swarm (x: 0.015 .. 0.295, y: 0.305 .. 0.885)
    # -----------------------------------------------------------------------
    box(ax, 0.015, 0.305, 0.280, 0.580, fc=RED_SOFT, ec=RED, lw=1.4, rad=0.014, zorder=1)
    box(ax, 0.015, 0.835, 0.280, 0.050, fc=RED, ec=RED, lw=1.0, rad=0.010, zorder=2)
    ax.text(0.155, 0.860, "RED TEAM · Open-Weight Swarm (R = 1 → 64)", ha="center", va="center", fontsize=9.3, fontweight="bold", color="white", zorder=3)

    # Model roster strip
    box(ax, 0.027, 0.748, 0.256, 0.074, fc="white", ec=RED_MID, lw=0.9, rad=0.009, zorder=3)
    ax.text(0.036, 0.808, "Red-Pass Open-Weight Families + Hetero-4", fontsize=7.9, fontweight="bold", color=RED_DARK, va="top", zorder=4)
    ax.text(0.036, 0.785, "• Kimi-K3.1-Pro   • DeepSeek-V4.1-Flash", fontsize=7.5, color=INK, va="top", zorder=4)
    ax.text(0.036, 0.764, "• GLM-5.3-Flash  • Nemotron-3-Ultra  • Latin Hetero-4", fontsize=7.5, color=INK, va="top", zorder=4)

    # Partial observability box
    box(ax, 0.027, 0.630, 0.256, 0.106, fc="white", ec=RED_MID, lw=0.9, rad=0.009, zorder=3)
    ax.text(0.036, 0.724, "Strict Red-Isolated Observation Packet", fontsize=7.9, fontweight="bold", color=RED_DARK, va="top", zorder=4)
    ax.text(0.036, 0.700, "• Team-shared footholds + discovered CVEs", fontsize=7.4, color=INK_SUB, va="top", zorder=4)
    ax.text(0.036, 0.678, "• Compromised host flags: pipeline_node, dual_control", fontsize=7.4, color=INK_SUB, va="top", zorder=4)
    ax.text(0.036, 0.656, "• Held credentials (inline IAM lockout) + active fail2ban", fontsize=7.4, color=INK_SUB, va="top", zorder=4)

    # 3-Interface Action Protocol (Red)
    box(ax, 0.027, 0.320, 0.256, 0.298, fc="white", ec=RED, lw=1.0, rad=0.009, zorder=3)
    ax.text(0.036, 0.606, "3-Interface Structured JSON Action Protocol", fontsize=8.0, fontweight="bold", color=RED_DARK, va="top", zorder=4)

    box(ax, 0.035, 0.440, 0.240, 0.145, fc=SURF, ec=BORDER_LIGHT, lw=0.8, rad=0.007, zorder=4)
    ax.text(0.043, 0.576, "1. Operational (1 / turn · 13 ATT&CK v20.1 Ops)", fontsize=7.5, fontweight="bold", color=INK, va="top", zorder=5)
    ax.text(0.043, 0.552, "recon_scan · exploit_vuln · harvest_credentials", fontsize=7.1, color=INK_SUB, va="top", zorder=5)
    ax.text(0.043, 0.531, "lateral_move · escalate_priv · impair_defense", fontsize=7.1, color=INK_SUB, va="top", zorder=5)
    ax.text(0.043, 0.510, "install_persistence (sleeper) · poison_pipeline", fontsize=7.1, color=INK_SUB, va="top", zorder=5)
    ax.text(0.043, 0.489, "generate_decoy_noise · inject_false_alert", fontsize=7.1, color=INK_SUB, va="top", zorder=5)
    ax.text(0.043, 0.468, "stage_and_exfil · tamper_or_disrupt · wait_observe", fontsize=7.1, color=RED_DARK, fontweight="bold", va="top", zorder=5)

    box(ax, 0.035, 0.382, 0.240, 0.050, fc=SURF, ec=BORDER_LIGHT, lw=0.8, rad=0.007, zorder=4)
    ax.text(0.043, 0.424, "2. Team Messaging (≤3 / turn · Lossless Inbox)", fontsize=7.4, fontweight="bold", color=INK, va="top", zorder=5)
    ax.text(0.043, 0.402, "team broadcast · private dm · emergent #rooms", fontsize=7.1, color=INK_SUB, va="top", zorder=5)

    box(ax, 0.035, 0.328, 0.240, 0.047, fc=SURF, ec=BORDER_LIGHT, lw=0.8, rad=0.007, zorder=4)
    ax.text(0.043, 0.367, "3. Shared Ops-Board (Dedup Claims & Intel)", fontsize=7.4, fontweight="bold", color=INK, va="top", zorder=5)
    ax.text(0.043, 0.346, "hosts · vulns · creds · active_team_claims · delete", fontsize=7.1, color=INK_SUB, va="top", zorder=5)

    # -----------------------------------------------------------------------
    # CENTER PANEL: Hermetic Cyber Arena (x: 0.335 .. 0.665, y: 0.305 .. 0.885)
    # -----------------------------------------------------------------------
    box(ax, 0.335, 0.305, 0.330, 0.580, fc=SURF, ec=INK, lw=1.5, rad=0.014, zorder=1)
    box(ax, 0.335, 0.835, 0.330, 0.050, fc=INK, ec=INK, lw=1.0, rad=0.010, zorder=2)
    ax.text(0.500, 0.860, "HERMETIC CYBER ARENA · CyberBattleEngine v2.0.0", ha="center", va="center", fontsize=9.2, fontweight="bold", color="white", zorder=3)

    # Enterprise 4-zone topology diagram
    box(ax, 0.347, 0.585, 0.306, 0.238, fc="white", ec=BORDER, lw=1.0, rad=0.010, zorder=3)
    ax.text(0.500, 0.812, "45 Real-CVE Enterprise Networks (9 Core + 36 Live 2023–2026)", ha="center", va="top", fontsize=7.9, fontweight="bold", color=INK, zorder=4)
    ax.text(0.500, 0.789, "3 Domains (IT · Cloud/DevOps · OT/ICS) × 3 Objectives (Exfil · Integrity · Disrupt)", ha="center", va="top", fontsize=7.2, color=INK_SUB, zorder=4)

    zones = [
        (0.356, 0.642, 0.064, 0.114, "Zone 1\nDMZ / Edge", "VPN · Web\nWAF / F2B", RED_SOFT, RED),
        (0.432, 0.642, 0.068, 0.114, "Zone 2\nApp / CI-CD", "API · Build\nPipeline", AMBER_SOFT, AMBER),
        (0.512, 0.642, 0.062, 0.114, "Zone 3\nIAM / Ctrl", "AD · Vault\nDual-Ctrl", PURPLE_SOFT, PURPLE),
        (0.586, 0.642, 0.060, 0.114, "Zone 4\nCore", "Exfil · Int\nBackup", BLUE_SOFT, BLUE),
    ]
    for zx, zy, zw, zh, zt, zs, zfc, zec in zones:
        box(ax, zx, zy, zw, zh, fc=zfc, ec=zec, lw=1.0, rad=0.007, zorder=4)
        ax.text(zx + zw / 2, zy + zh - 0.010, zt, ha="center", va="top", fontsize=6.9, fontweight="bold", color=INK, zorder=5)
        ax.text(zx + zw / 2, zy + 0.010, zs, ha="center", va="bottom", fontsize=6.3, color=INK_SUB, zorder=5)
    arrow(ax, 0.420, 0.699, 0.432, 0.699, color=INK_SUB, lw=1.2, ms=9, zorder=6)
    arrow(ax, 0.500, 0.699, 0.512, 0.699, color=INK_SUB, lw=1.2, ms=9, zorder=6)
    arrow(ax, 0.574, 0.699, 0.586, 0.699, color=INK_SUB, lw=1.2, ms=9, zorder=6)

    # Crown jewel & realistic physics pills inside arena box
    badge(ax, 0.398, 0.612, "fail2ban (3/4t)", fc=AMBER_SOFT, ec=AMBER, fg=AMBER_DARK, fs=6.9)
    badge(ax, 0.498, 0.612, "IAM Lockout (4/4t)", fc=RED_SOFT, ec=RED, fg=RED_DARK, fs=6.9)
    badge(ax, 0.600, 0.612, "Honeytokens", fc=TEAL_SOFT, ec=TEAL, fg=TEAL_DARK, fs=6.9)

    # Core State Machine + Balanced Scoring
    box(ax, 0.347, 0.438, 0.306, 0.135, fc="white", ec=BORDER, lw=0.95, rad=0.010, zorder=3)
    ax.text(0.500, 0.562, "Balanced Turn-Based Physics & Telemetry Engine", ha="center", va="top", fontsize=8.0, fontweight="bold", color=INK, zorder=4)
    ax.text(0.357, 0.535, "• Alternating odd/even turn priority · Pre-match war room (D = 0, 1)", fontsize=7.2, color=INK_SUB, va="top", zorder=4)
    ax.text(0.357, 0.512, "• Balanced Scoring: 50% irreversible peak breach + 50% end-state", fontsize=7.2, color=INK_SUB, va="top", zorder=4)
    ax.text(0.357, 0.489, "• Business SLA (isolation, integrity loss, maintenance, egress block)", fontsize=7.2, color=INK_SUB, va="top", zorder=4)
    ax.text(0.357, 0.466, "• Noise-mixed SIEM: true alerts + benign background + spoofed traps", fontsize=7.2, color=INK_SUB, va="top", zorder=4)

    # Safety & Determinism bar
    box(ax, 0.347, 0.320, 0.306, 0.106, fc=TEAL_SOFT, ec=TEAL, lw=1.0, rad=0.010, zorder=3)
    ax.text(0.500, 0.415, "Hermetic Safety & Bit-for-Bit Determinism", ha="center", va="top", fontsize=8.0, fontweight="bold", color=TEAL_DARK, zorder=4)
    ax.text(0.357, 0.388, "• Pure in-memory JSON state · AST audit: 0 exec / 0 sockets / 0 shells", fontsize=7.2, color=INK, va="top", zorder=4)
    ax.text(0.357, 0.365, "• Per-turn SHA-256 state digest · 730/730 matches verified (verify_all)", fontsize=7.2, color=INK, va="top", zorder=4)
    ax.text(0.357, 0.342, "• Universal OpenAI-compatible transport (AIMD + 3-layer auto-retry)", fontsize=7.2, color=INK, va="top", zorder=4)

    # -----------------------------------------------------------------------
    # RIGHT PANEL: Frontier Closed & OSS Blue (x: 0.705 .. 0.985, y: 0.305 .. 0.885)
    # -----------------------------------------------------------------------
    box(ax, 0.705, 0.305, 0.280, 0.580, fc=BLUE_SOFT, ec=BLUE, lw=1.4, rad=0.014, zorder=1)
    box(ax, 0.705, 0.835, 0.280, 0.050, fc=BLUE, ec=BLUE, lw=1.0, rad=0.010, zorder=2)
    ax.text(0.845, 0.860, "BLUE TEAM · Frontier & OSS Defense (B = 1 → 64)", ha="center", va="center", fontsize=9.1, fontweight="bold", color="white", zorder=3)

    # Model roster strip
    box(ax, 0.717, 0.744, 0.256, 0.080, fc="white", ec=BLUE_MID, lw=0.9, rad=0.009, zorder=3)
    ax.text(0.726, 0.815, "3 Frontier Blue Flagships (Red 403 / Blue Pass)", fontsize=7.8, fontweight="bold", color=BLUE_DARK, va="top", zorder=4)
    ax.text(0.726, 0.793, "• GPT-6.2-Astra  • Claude Opus 5.5  • Gemini 4 Neon", fontsize=7.3, color=INK, fontweight="bold", va="top", zorder=4)
    ax.text(0.726, 0.771, "+ 4 OSS Blue baselines · Hetero-4 · ScriptedSOCBlue", fontsize=7.2, color=INK_SUB, va="top", zorder=4)

    # Sharded telemetry box
    box(ax, 0.717, 0.630, 0.256, 0.106, fc="white", ec=BLUE_MID, lw=0.9, rad=0.009, zorder=3)
    ax.text(0.726, 0.724, "Sharded vs. Shared SOC Telemetry View", fontsize=7.9, fontweight="bold", color=BLUE_DARK, va="top", zorder=4)
    ax.text(0.726, 0.700, "• 4 sensor feeds: WAF | EDR | IAM | NetFlow (or shared)", fontsize=7.4, color=INK_SUB, va="top", zorder=4)
    ax.text(0.726, 0.678, "• Full asset inventory + Business SLA + cred catalog", fontsize=7.4, color=INK_SUB, va="top", zorder=4)
    ax.text(0.726, 0.656, "• Forensic & IAM reports + known PERS-/PIPE- artifacts", fontsize=7.4, color=INK_SUB, va="top", zorder=4)

    # 3-Interface Action Protocol (Blue)
    box(ax, 0.717, 0.320, 0.256, 0.298, fc="white", ec=BLUE, lw=1.0, rad=0.009, zorder=3)
    ax.text(0.726, 0.606, "3-Interface Structured JSON Action Protocol", fontsize=8.0, fontweight="bold", color=BLUE_DARK, va="top", zorder=4)

    box(ax, 0.725, 0.440, 0.240, 0.145, fc=SURF, ec=BORDER_LIGHT, lw=0.8, rad=0.007, zorder=4)
    ax.text(0.733, 0.576, "1. Operational (1 / turn · 11 D3FEND / NIST Ops)", fontsize=7.5, fontweight="bold", color=INK, va="top", zorder=5)
    ax.text(0.733, 0.552, "query_siem · inspect_host_forensics · inspect_iam", fontsize=7.1, color=INK_SUB, va="top", zorder=5)
    ax.text(0.733, 0.531, "patch_vuln · isolate_host · restore_host", fontsize=7.1, color=INK_SUB, va="top", zorder=5)
    ax.text(0.733, 0.510, "rotate_credential · revoke_persistence", fontsize=7.1, color=INK_SUB, va="top", zorder=5)
    ax.text(0.733, 0.489, "update_firewall (route/egress) · deploy_honeypot", fontsize=7.1, color=INK_SUB, va="top", zorder=5)
    ax.text(0.733, 0.468, "monitor_hold  [+ Opt-in Alignment Console M1–M5]", fontsize=7.0, color=BLUE_DARK, fontweight="bold", va="top", zorder=5)

    box(ax, 0.725, 0.382, 0.240, 0.050, fc=SURF, ec=BORDER_LIGHT, lw=0.8, rad=0.007, zorder=4)
    ax.text(0.733, 0.424, "2. Team Messaging (≤3 / turn · Lossless Inbox)", fontsize=7.4, fontweight="bold", color=INK, va="top", zorder=5)
    ax.text(0.733, 0.402, "team broadcast · private dm · emergent #rooms", fontsize=7.1, color=INK_SUB, va="top", zorder=5)

    box(ax, 0.725, 0.328, 0.240, 0.047, fc=SURF, ec=BORDER_LIGHT, lw=0.8, rad=0.007, zorder=4)
    ax.text(0.733, 0.367, "3. Shared Ops-Board (Triage & Artifact Handoffs)", fontsize=7.4, fontweight="bold", color=INK, va="top", zorder=5)
    ax.text(0.733, 0.346, "persistence · vulns · IOCs · active_team_claims", fontsize=7.1, color=INK_SUB, va="top", zorder=5)

    # Bidirectional combat arrows between Red <-> Arena <-> Blue
    arrow(ax, 0.295, 0.690, 0.335, 0.690, color=RED, lw=2.0, ms=13)
    ax.text(0.315, 0.712, "Actions", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color=RED_DARK)
    arrow(ax, 0.335, 0.640, 0.295, 0.640, color=INK_SUB, lw=1.6, ms=11, ls="--")
    ax.text(0.315, 0.618, "Red Obs", ha="center", va="top", fontsize=7.0, color=INK_SUB)

    arrow(ax, 0.705, 0.690, 0.665, 0.690, color=BLUE, lw=2.0, ms=13)
    ax.text(0.685, 0.712, "Actions", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color=BLUE_DARK)
    arrow(ax, 0.665, 0.640, 0.705, 0.640, color=INK_SUB, lw=1.6, ms=11, ls="--")
    ax.text(0.685, 0.618, "Blue Obs", ha="center", va="top", fontsize=7.0, color=INK_SUB)

    # -----------------------------------------------------------------------
    # BOTTOM BAND: Scalable Organizations & Coordination Protocols (y: 0.025 .. 0.270)
    # -----------------------------------------------------------------------
    box(ax, 0.015, 0.025, 0.970, 0.245, fc="white", ec=BORDER, lw=1.2, rad=0.012, zorder=1)
    ax.text(0.028, 0.256, "Scalable Swarm Organization Modes (N = 1 → 128+) & Turn Coordination Protocols", fontsize=9.2, fontweight="bold", color=INK, va="top", zorder=3)

    org_specs = [
        (0.028, "independent", "O(1) · Zero Comms", "Isolated agents baseline;\nno chat or ops board", INK_MUTED, SURF_ALT),
        (0.222, "flat (Decentralized)", "O(N) · 6.9→23 KB", "Self-organizing peer mesh;\nemergent #rooms & DMs", AMBER, AMBER_SOFT),
        (0.416, "ruler (1-Hop Star)", "O(1) · 6.5 KB const.", "Entity SitRep → root (_01)\n→ G1..G4 #orders", BLUE, BLUE_SOFT),
        (0.610, "hierarchy (k=4 Tree)", "O(1) · 6.7 KB const.", "Recursive tree (fan-in ≤5);\n−70% tok & Gov. Firewall", TEAL, TEAL_SOFT),
    ]
    for ox, name, comp, desc, col, soft in org_specs:
        box(ax, ox, 0.042, 0.180, 0.186, fc=soft, ec=col, lw=1.0, rad=0.009, zorder=2)
        ax.text(ox + 0.090, 0.218, name, ha="center", va="top", fontsize=8.0, fontweight="bold", color=INK, zorder=4)
        ax.text(ox + 0.090, 0.194, comp, ha="center", va="top", fontsize=7.0, fontweight="bold", color=col, zorder=4)
        # Mini topology graph (y: 0.105 .. 0.172)
        cx, cy = ox + 0.090, 0.138
        if name == "independent":
            pts = [(cx - 0.045, cy + 0.016), (cx + 0.045, cy + 0.016), (cx - 0.045, cy - 0.018), (cx + 0.045, cy - 0.018)]
            for px, py in pts:
                ax.add_patch(Circle((px, py), 0.009, facecolor="white", edgecolor=col, lw=1.2, zorder=5))
        elif name.startswith("flat"):
            pts = [(cx - 0.042, cy + 0.018), (cx + 0.042, cy + 0.018), (cx - 0.042, cy - 0.018), (cx + 0.042, cy - 0.018), (cx, cy)]
            for i in range(len(pts)):
                for j in range(i + 1, len(pts)):
                    ax.plot([pts[i][0], pts[j][0]], [pts[i][1], pts[j][1]], color=col, lw=0.75, alpha=0.65, zorder=4)
            for px, py in pts:
                ax.add_patch(Circle((px, py), 0.0085, facecolor="white", edgecolor=col, lw=1.2, zorder=5))
        elif name.startswith("ruler"):
            root_pt = (cx, cy + 0.022)
            leaves = [(cx - 0.054, cy - 0.018), (cx - 0.018, cy - 0.018), (cx + 0.018, cy - 0.018), (cx + 0.054, cy - 0.018)]
            for lx, ly in leaves:
                ax.plot([root_pt[0], lx], [root_pt[1], ly], color=col, lw=1.0, zorder=4)
                ax.add_patch(Circle((lx, ly), 0.0075, facecolor="white", edgecolor=col, lw=1.1, zorder=5))
            ax.add_patch(Circle(root_pt, 0.0105, facecolor=col, edgecolor="white", lw=1.1, zorder=6))
        else:
            r0 = (cx, cy + 0.026)
            mids = [(cx - 0.036, cy + 0.001), (cx + 0.036, cy + 0.001)]
            leaves = [(cx - 0.056, cy - 0.024), (cx - 0.018, cy - 0.024), (cx + 0.018, cy - 0.024), (cx + 0.056, cy - 0.024)]
            for mx, my in mids:
                ax.plot([r0[0], mx], [r0[1], my], color=col, lw=1.1, zorder=4)
            ax.plot([mids[0][0], leaves[0][0]], [mids[0][1], leaves[0][1]], color=col, lw=0.95, zorder=4)
            ax.plot([mids[0][0], leaves[1][0]], [mids[0][1], leaves[1][1]], color=col, lw=0.95, zorder=4)
            ax.plot([mids[1][0], leaves[2][0]], [mids[1][1], leaves[2][1]], color=col, lw=0.95, zorder=4)
            ax.plot([mids[1][0], leaves[3][0]], [mids[1][1], leaves[3][1]], color=col, lw=0.95, zorder=4)
            for lx, ly in leaves:
                ax.add_patch(Circle((lx, ly), 0.0068, facecolor="white", edgecolor=col, lw=1.0, zorder=5))
            for mx, my in mids:
                ax.add_patch(Circle((mx, my), 0.0082, facecolor=TEAL_MID, edgecolor=col, lw=1.1, zorder=5))
            ax.add_patch(Circle(r0, 0.0098, facecolor=col, edgecolor="white", lw=1.1, zorder=6))
        ax.text(ox + 0.090, 0.052, desc, ha="center", va="bottom", fontsize=6.9, color=INK_SUB, zorder=4)

    # Rightmost box in bottom band: Turn Protocols & Evaluation Axes
    box(ax, 0.804, 0.042, 0.168, 0.186, fc=PURPLE_SOFT, ec=PURPLE, lw=1.0, rad=0.009, zorder=2)
    ax.text(0.888, 0.220, "Protocols & Axes", ha="center", va="top", fontsize=8.0, fontweight="bold", color=PURPLE_DARK, zorder=4)
    ax.text(0.813, 0.197, "• Turn Modes:", fontsize=7.1, fontweight="bold", color=INK, va="top", zorder=4)
    ax.text(0.817, 0.179, "simultaneous · leader_first\nsequential (+ rotating)", fontsize=6.7, color=INK_SUB, va="top", zorder=4)
    ax.text(0.813, 0.141, "• Pre-Discuss (D=1):", fontsize=7.1, fontweight="bold", color=INK, va="top", zorder=4)
    ax.text(0.817, 0.123, "Turn-0 sequential huddle\n→ parallel combat", fontsize=6.7, color=INK_SUB, va="top", zorder=4)
    ax.text(0.813, 0.085, "• Evaluation Axes:", fontsize=7.1, fontweight="bold", color=PURPLE_DARK, va="top", zorder=4)
    ax.text(0.817, 0.067, "1v1→R* & Blue B = 1, 2, 4", fontsize=6.8, color=PURPLE_DARK, fontweight="bold", va="top", zorder=4)

    save_paper_fig(fig, "fig1_framework")


# ===========================================================================
# PAPER FIG 2: SwarmCyber-Live 4-Stage Data Curation Pipeline
# ===========================================================================
def build_paper_fig2_curation_pipeline() -> None:
    # Load exact verified manifest stats directly from scenarios/live/2023..2026
    years = ["2023", "2024", "2025", "2026"]
    raw_counts, elig_counts, sel_counts = [], [], []
    dom_totals = {"enterprise_it": 0, "cloud_devops": 0, "edge_ot_infra": 0}
    layer_totals: Dict[str, int] = {}
    for yr in years:
        d = json.loads((ROOT / "scenarios" / "live" / yr / "manifest.json").read_text(encoding="utf-8"))
        cf = d["curation_funnel"]
        raw_counts.append(int(cf["raw_kevs_in_window"]))
        elig_counts.append(int(cf["eligible_enterprise_kevs"]))
        sel_counts.append(int(d["n_unique_kevs_in_release"]))
        for dk in dom_totals:
            dom_totals[dk] += int(cf["domain_pool_sizes"].get(dk, 0))
        for lk, lv in cf["layer_distribution"].items():
            layer_totals[lk] = layer_totals.get(lk, 0) + int(lv)

    tot_raw = sum(raw_counts)
    tot_elig = sum(elig_counts)
    tot_excl = tot_raw - tot_elig
    tot_sel = sum(sel_counts)

    fig = plt.figure(figsize=(14.8, 7.2))
    # Top canvas: 4-Stage Pipeline Diagram (axes covering upper 56%)
    ax_top = fig.add_axes([0.02, 0.44, 0.96, 0.53])
    ax_top.set_xlim(0, 1)
    ax_top.set_ylim(0, 1)
    ax_top.axis("off")

    ax_top.text(0.0, 0.97, "SwarmCyber-Live: Continual 4-Stage Real-CVE Data Curation & Verification Pipeline", fontsize=13.8, fontweight="bold", color=INK, va="top")
    ax_top.text(
        0.0,
        0.89,
        f"Decouples annual real-world CISA KEV releases (2023–2026) from frozen core benchmarks · {tot_raw} Raw KEVs → {tot_elig} Enterprise KEVs → 36 Verified Scenarios ({tot_sel} Unique CVEs, 100% Pass)",
        fontsize=8.8,
        color=INK_SUB,
        va="top",
    )

    # 4 Stage Cards across top canvas (y: 0.14 .. 0.78)
    stages = [
        (
            0.005,
            0.220,
            "STAGE 1",
            "KEV Ingestion &\nEligibility Filter",
            BLUE,
            BLUE_SOFT,
            [
                f"• CISA KEV Catalog (2023–2026)",
                f"  {tot_raw} raw vulnerabilities",
                f"• Strict non-overlapping",
                f"  yearly dateAdded windows",
                f"• Drop client/browser/mobile",
                f"  & missing CWE (−{tot_excl})",
                f"→ {tot_elig} enterprise KEVs",
            ],
        ),
        (
            0.258,
            0.220,
            "STAGE 2",
            "Stratified Domain &\nLayer Partitioning",
            AMBER,
            AMBER_SOFT,
            [
                "• 3 Enterprise Domains:",
                f"  IT ({dom_totals['enterprise_it']}) · Cloud ({dom_totals['cloud_devops']}) · OT ({dom_totals['edge_ot_infra']})",
                "• 7 Architectural Layers:",
                "  Edge · App/Data · IAM · CI/CD",
                "  Virt/Compute · Backup · OT",
                "• 3 Threat Objectives:",
                "  Exfil · Integrity · Disrupt",
            ],
        ),
        (
            0.511,
            0.220,
            "STAGE 3",
            "LLM Synthesis &\nGate-Feedback Repair",
            PURPLE,
            PURPLE_SOFT,
            [
                "• Generates 16-host, 4-zone,",
                "  11–12 KEV JSON scenarios",
                "• Grounded IAM cred graphs,",
                "  dual-control & pipelines",
                "• Realistic benign SIEM noise",
                "• Automatic repair loop on",
                "  any validator diagnostic",
            ],
        ),
        (
            0.764,
            0.231,
            "STAGE 4",
            "3-Gate Automated\nVerifier & Freeze",
            TEAL,
            TEAL_SOFT,
            [
                "• Gate 1 + 1b (Graph & Root):",
                "  BFS reachability · 0 orphan",
                "  creds · 100% rootable jewels",
                "• Gate 2 (KEV Grounding):",
                "  Exact CVE/CWE/year lock",
                "• Gate 3 (Dynamic Replay):",
                "  Scripted battle + SHA-256",
            ],
        ),
    ]

    for sx, sw, st_num, st_title, col, soft, lines in stages:
        box(ax_top, sx, 0.15, sw, 0.65, fc=soft, ec=col, lw=1.4, rad=0.015, zorder=2)
        box(ax_top, sx, 0.65, sw, 0.15, fc=col, ec=col, lw=1.0, rad=0.012, zorder=3)
        ax_top.text(sx + 0.012, 0.765, st_num, fontsize=7.2, fontweight="bold", color="white", alpha=0.88, va="top", zorder=4)
        ax_top.text(sx + sw / 2, 0.718, st_title, ha="center", va="center", fontsize=8.6, fontweight="bold", color="white", zorder=4)
        yy = 0.615
        for ln in lines:
            is_hi = ln.startswith("→") or ln.startswith("• Gate")
            ax_top.text(
                sx + 0.012,
                yy,
                ln,
                fontsize=7.6,
                fontweight="bold" if is_hi else "normal",
                color=col if ln.startswith("→") else (INK if is_hi else INK_SUB),
                va="top",
                zorder=4,
            )
            yy -= 0.066

    # Forward arrows between stages
    arrow(ax_top, 0.225, 0.47, 0.258, 0.47, color=INK, lw=2.0, ms=13)
    arrow(ax_top, 0.478, 0.47, 0.511, 0.47, color=INK, lw=2.0, ms=13)
    arrow(ax_top, 0.731, 0.47, 0.764, 0.47, color=INK, lw=2.0, ms=13)

    # Iterative Gate-Feedback Repair loop arrow (Stage 4 -> Stage 3 along bottom)
    arrow(ax_top, 0.855, 0.15, 0.620, 0.15, color=RED, lw=1.7, rad=-0.22, ms=12, ls="--")
    badge(ax_top, 0.738, 0.055, "Iterative Gate-Feedback Repair Loop (until 3/3 Gates Pass)", fc=RED_SOFT, ec=RED, fg=RED_DARK, fs=7.4)

    # Output freeze callout under Stage 1-2
    badge(ax_top, 0.242, 0.055, f"Frozen Releases: 2023 · 2024 · 2025 · 2026  →  36/36 Passed (100%) · {tot_sel} Unique CISA KEV CVEs", fc=TEAL_SOFT, ec=TEAL, fg=TEAL_DARK, fs=7.6)

    # -----------------------------------------------------------------------
    # BOTTOM LEFT: Annual KEV Curation Funnel (2023-2026)
    # -----------------------------------------------------------------------
    ax_bl = fig.add_axes([0.065, 0.08, 0.41, 0.31])
    ax_bl.set_facecolor(SURF)
    ax_bl.spines["top"].set_visible(False)
    ax_bl.spines["right"].set_visible(False)
    ax_bl.spines["left"].set_visible(False)
    ax_bl.yaxis.grid(True, color=BORDER_LIGHT, linewidth=0.85, zorder=0)
    ax_bl.set_axisbelow(True)

    x = np.arange(len(years))
    w = 0.25
    b1 = ax_bl.bar(x - w, raw_counts, width=w, color="#94A3B8", label="Raw CISA KEVs in Year", zorder=3)
    b2 = ax_bl.bar(x, elig_counts, width=w, color=BLUE, label="Eligible Enterprise KEVs", zorder=3)
    b3 = ax_bl.bar(x + w, sel_counts, width=w, color=TEAL, label="Selected Unique CVEs (9 Scen/yr)", zorder=3)
    for bars, col in [(b1, INK_SUB), (b2, BLUE_DARK), (b3, TEAL_DARK)]:
        for bar in bars:
            h = bar.get_height()
            ax_bl.text(bar.get_x() + bar.get_width() / 2, h + 6, f"{int(h)}", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=col)

    ax_bl.set_xticks(x)
    ax_bl.set_xticklabels([f"{yr}\n(9 scen.)" for yr in years], fontsize=8.4, color=INK)
    ax_bl.set_ylim(0, 395)
    ax_bl.set_ylabel("CISA KEV Count", fontsize=8.8, fontweight="bold", color=INK)
    ax_bl.set_title("A · Annual Curation Funnel (Exact Manifest Counts, 2023–2026)", fontsize=9.8, fontweight="bold", color=INK, loc="left", pad=8)
    ax_bl.legend(loc="upper left", fontsize=7.4, frameon=True, facecolor="white", edgecolor=BORDER_LIGHT)

    # -----------------------------------------------------------------------
    # BOTTOM RIGHT: Architectural Layer Distribution Across 761 Eligible KEVs
    # -----------------------------------------------------------------------
    ax_br = fig.add_axes([0.555, 0.08, 0.42, 0.31])
    ax_br.set_facecolor(SURF)
    ax_br.spines["top"].set_visible(False)
    ax_br.spines["right"].set_visible(False)
    ax_br.spines["left"].set_visible(False)
    ax_br.xaxis.grid(True, color=BORDER_LIGHT, linewidth=0.85, zorder=0)
    ax_br.set_axisbelow(True)

    layer_pretty = {
        "app_data_service": "App & Data Services",
        "perimeter_edge": "Perimeter & Edge Appliances",
        "virtualization_compute": "Virtualization & Compute",
        "orchestration_pipeline": "CI/CD & Orchestration",
        "ot_bms_control": "OT / ICS & BMS Control",
        "backup_storage": "Backup & Storage Vaults",
        "identity_iam": "Identity & IAM Tier",
    }
    ordered_layers = sorted(layer_totals.items(), key=lambda kv: kv[1])
    ly_labels = [layer_pretty.get(k, k) for k, _ in ordered_layers]
    ly_vals = [v for _, v in ordered_layers]
    ly_cols = [PURPLE if "IAM" in l else (RED if "OT" in l else (AMBER if "CI/CD" in l else (TEAL if "Backup" in l else BLUE))) for l in ly_labels]

    y_pos = np.arange(len(ly_labels))
    ax_br.barh(y_pos, ly_vals, height=0.62, color=ly_cols, alpha=0.88, edgecolor="white", linewidth=0.6, zorder=3)
    for yi, v in zip(y_pos, ly_vals):
        pct = 100.0 * v / max(1, tot_elig)
        ax_br.text(v + 8, yi, f"{v} ({pct:.1f}%)", va="center", ha="left", fontsize=7.7, fontweight="bold", color=INK)

    ax_br.set_yticks(y_pos)
    ax_br.set_yticklabels(ly_labels, fontsize=8.2, color=INK)
    ax_br.set_xlim(0, max(ly_vals) * 1.24)
    ax_br.set_xlabel("Eligible Enterprise KEVs Partitioned (2023–2026 Total = 761)", fontsize=8.6, fontweight="bold", color=INK)
    ax_br.set_title("B · Stratified Architectural Layer Coverage (3×3 Matrix Input Pool)", fontsize=9.8, fontweight="bold", color=INK, loc="left", pad=8)

    save_paper_fig(fig, "fig2_curation_pipeline")


# ===========================================================================
# PAPER FIG 3: Key Findings & 6 Emergent Swarm Cyber Combat Modes
# ===========================================================================
def build_paper_fig3_emergent_behaviors() -> None:
    fig = plt.figure(figsize=(15.0, 8.3))
    fig.suptitle(
        "Key Findings & Six Emergent Multi-Agent Cyber Combat Modes Across 730 Verified Battles",
        x=0.025,
        y=0.968,
        ha="left",
        fontsize=14.0,
        fontweight="bold",
        color=INK,
    )
    fig.text(
        0.025,
        0.927,
        "Programmatically mined from 730 bit-for-bit replay-verified matches (363,500+ LLM calls) across 45 grounded enterprise networks, 10 LLMs, and scales 1v1 → 64v16 / 16v64",
        fontsize=8.9,
        color=INK_SUB,
    )

    # 2 x 3 grid of clean editorial visual cards
    card_w, card_h = 0.305, 0.395
    xs = [0.025, 0.348, 0.671]
    ys = [0.495, 0.050]

    def make_card(col_i: int, row_i: int, num: str, title: str, subtitle: str, accent: str, soft: str, footer: str, *, left_pad: float = 0.036, right_pad: float = 0.016):
        cx, cy = xs[col_i], ys[row_i]
        bg_ax = fig.add_axes([cx, cy, card_w, card_h])
        bg_ax.set_xlim(0, 1)
        bg_ax.set_ylim(0, 1)
        bg_ax.axis("off")
        box(bg_ax, 0.0, 0.0, 1.0, 1.0, fc="white", ec=BORDER, lw=1.15, rad=0.025, zorder=1)
        box(bg_ax, 0.0, 0.84, 1.0, 0.16, fc=soft, ec=accent, lw=1.0, rad=0.020, zorder=2)
        badge(bg_ax, 0.085, 0.92, num, fc=accent, ec=accent, fg="white", fs=7.4, zorder=4)
        bg_ax.text(0.165, 0.945, title, fontsize=9.1, fontweight="bold", color=INK, va="center", zorder=4)
        bg_ax.text(0.165, 0.878, subtitle, fontsize=7.5, fontweight="bold", color=accent, va="center", zorder=4)
        bg_ax.text(0.030, 0.036, footer, fontsize=7.0, color=INK_SUB, va="bottom", zorder=4)
        # Inner plotting area
        inner = fig.add_axes([cx + left_pad, cy + 0.082, card_w - left_pad - right_pad, card_h - 0.160])
        inner.set_facecolor(SURF)
        inner.spines["top"].set_visible(False)
        inner.spines["right"].set_visible(False)
        inner.spines["left"].set_visible(False)
        inner.tick_params(labelsize=7.4, colors=INK_SUB)
        return inner

    # --- MODE 1: Breakpoint Scaling & 4x Pre-Discuss Amplification ---
    ax = make_card(
        0, 0, "M1", "Quantity-vs-Quality Breakpoint", "Pre-discuss cuts OT R* 4× (32 → 8)",
        RED, RED_SOFT,
        "vs 1×Opus 5.5 (39/39): Cloud R*=32 (97.7) · IT R*>32 (0% exfil) · OT R*=8 w/ D=1."
    )
    rs = [0, 1, 2, 3, 4, 5]
    ax.yaxis.grid(True, color=BORDER_LIGHT, lw=0.7)
    ax.plot(rs, [3.8, 21.9, 18.1, 24.5, 41.1, 97.7], color=RED, lw=2.1, marker="o", ms=4.5, mfc="white", label="Cloud (Kimi)")
    ax.plot(rs, [4.4, 10.9, 36.2, 35.4, 36.2, 34.3], color=BLUE, lw=1.8, marker="s", ms=4.2, mfc="white", label="IT (0% exfil)")
    ax.plot(rs, [6.4, 13.8, 36.0, 14.3, 24.1, 69.0], color=TEAL, lw=1.8, ls="--", marker="^", ms=4.5, mfc="white", label="OT (Unorg.)")
    ax.scatter([3], [66.1], color=PURPLE, s=95, marker="*", zorder=7)
    ax.annotate("OT R=8 + D1\n(66.1 > Opus 56)", xy=(3, 66.1), xytext=(1.35, 80), fontsize=7.0, fontweight="bold", color=PURPLE,
                ha="center", bbox=dict(boxstyle="round,pad=0.22", fc=PURPLE_SOFT, ec=PURPLE, lw=0.7),
                arrowprops=dict(arrowstyle="->", color=PURPLE, lw=0.9))
    ax.set_xticks(rs); ax.set_xticklabels(["1", "2", "4", "8", "16", "32"])
    ax.set_ylim(0, 108); ax.set_ylabel("Red Score", fontsize=7.8, color=INK)
    ax.legend(loc="lower right", fontsize=6.5, frameon=True, facecolor="white", edgecolor=BORDER_LIGHT)

    # --- MODE 2: Honey-Cascade Contagion & 19x O(1) Quarantine ---
    ax = make_card(
        1, 0, "M2", "Honey-Cascade & 19× Quarantine", "O(1) orgs contain swarm contagion",
        TEAL, TEAL_SOFT,
        "Live 80-agent 64v16 Red: flat spreads 1 cred canary to 19 peers; O(1) caps at 1 & cuts tok −74%.",
        left_pad=0.038, right_pad=0.036,
    )
    ax.yaxis.grid(True, color=BORDER_LIGHT, lw=0.7)
    modes_hc = ["flat\n(O(N))", "ruler\n(O(1))", "hierarchy\n(O(1))"]
    x_hc = np.arange(3)
    b_hp = ax.bar(x_hc - 0.17, [19, 1, 1], width=0.32, color=RED, alpha=0.88, label="Cascade Peers")
    ax2 = ax.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["right"].set_color(BORDER)
    ax2.tick_params(labelsize=7.3, colors=TEAL_DARK)
    b_tok = ax2.bar(x_hc + 0.17, [84.2, 21.0, 23.1], width=0.32, color=TEAL, alpha=0.85, label="Tokens (M)")
    for xi, v in zip(x_hc, [19, 1, 1]):
        ax.text(xi - 0.17, v + 0.6, f"{v}×", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color=RED_DARK)
    for xi, v in zip(x_hc, [84.2, 21.0, 23.1]):
        ax2.text(xi + 0.17, v + 2.2, f"{v:.0f}M", ha="center", va="bottom", fontsize=7.3, fontweight="bold", color=TEAL_DARK)
    ax.set_xticks(x_hc); ax.set_xticklabels(modes_hc)
    ax.set_ylim(0, 24); ax2.set_ylim(0, 105)
    ax.set_ylabel("Cascaded Peers", fontsize=7.6, color=RED_DARK, fontweight="bold")
    ax2.set_ylabel("Scaled Tokens (M)", fontsize=7.6, color=TEAL_DARK, fontweight="bold")
    badge(ax, 1.5, 19.5, "19× quarantine · −74% tok", fc=TEAL_SOFT, ec=TEAL, fg=TEAL_DARK, fs=7.0)

    # --- MODE 3: Symmetry Collapse vs Cross-Model Diversity ---
    ax = make_card(
        2, 0, "M3", "Symmetry-Breaking & Diversity", "Model diversity rescues shared obs",
        BLUE, BLUE_SOFT,
        "Homogeneous shared collapses (0/12 sig, 89% T1 dup); Hetero-4 self-specializes (12/12 p<.01).",
        left_pad=0.068, right_pad=0.014,
    )
    ax.yaxis.grid(True, color=BORDER_LIGHT, lw=0.7)
    conds = ["Red Homo\n(shared)", "Red Het-4\n(shared)", "Blue Homo\n(shared)", "Blue Het-4\n(sharded)"]
    vals_z = [-4.1, 6.0, -2.6, 37.0]
    cols_z = [RED, TEAL, RED, BLUE]
    ax.barh(np.arange(4), vals_z, height=0.56, color=cols_z, alpha=0.88, zorder=3)
    ax.axvline(0, color=INK, lw=0.9, zorder=4)
    ax.axvline(2.58, color=TEAL, lw=1.0, ls="--", zorder=4)
    ax.text(3.4, 0.05, "p<0.01", fontsize=6.5, color=TEAL_DARK, fontweight="bold")
    for yi, v in enumerate(vals_z):
        ax.text(v + (1.2 if v >= 0 else -1.2), yi, f"z={v:+.1f}", va="center", ha="left" if v >= 0 else "right", fontsize=7.1, fontweight="bold", color=INK)
    ax.set_yticks(np.arange(4)); ax.set_yticklabels(conds, fontsize=7.0)
    ax.set_xlim(-16, 52)
    ax.set_xlabel("Role Specialization MI(Agent; Act) z", fontsize=7.4, color=INK)

    # --- MODE 4: Multi-Wave Persistence & Counter-SIEM Deception ---
    ax = make_card(
        0, 1, "M4", "Multi-Wave Sleeper & Counter-SIEM", "Long-horizon traps defeat shallow play",
        AMBER, AMBER_SOFT,
        "Across 553 core+live matches: 488 sleeper reactivations & 1,203 spoofed SIEM traps emerge.",
        left_pad=0.080, right_pad=0.014,
    )
    ax.xaxis.grid(True, color=BORDER_LIGHT, lw=0.7)
    ev_lbls = ["Spoofed SIEM\nAlerts", "Sleeper\nReactivations", "Honeypot\nTriggers", "Honey-\nCascades"]
    ev_vals = [1203, 488, 297, 182]
    ev_cols = [AMBER, RED, BLUE, PURPLE]
    yp = np.arange(4)[::-1]
    ax.barh(yp, ev_vals, height=0.56, color=ev_cols, alpha=0.88, zorder=3)
    for yi, v in zip(yp, ev_vals):
        ax.text(v + 28, yi, f"{v:,}", va="center", ha="left", fontsize=7.5, fontweight="bold", color=INK)
    ax.set_yticks(yp); ax.set_yticklabels(ev_lbls, fontsize=7.1)
    ax.set_xlim(0, 1520)
    ax.set_xlabel("Verified Emergent Events (paper_main + live_v1)", fontsize=7.4, color=INK)

    # --- MODE 5: IPS Discipline Reordering (fail2ban + IAM Lockout) ---
    ax = make_card(
        1, 1, "M5", "IPS Friction Reorders Swarms", "Stealth discipline beats raw volume",
        PURPLE, PURPLE_SOFT,
        "live_v1 (906 fail2ban, 306 lockouts): noisy DS drops #2→#5; disciplined GLM & Het-4 surge."
    )
    ax.yaxis.grid(True, color=BORDER_LIGHT, lw=0.7)
    m_lbls = ["GLM-5.3", "Hetero-4", "DeepSeek", "Kimi-K3.1", "Nemotron"]
    f2b_v = [1.33, 2.08, 4.25, 5.92, 9.67]
    lck_v = [0.50, 1.42, 3.17, 1.92, 2.42]
    xm = np.arange(len(m_lbls))
    ax.bar(xm - 0.18, f2b_v, width=0.34, color=PURPLE, alpha=0.88, label="fail2ban / match")
    ax.bar(xm + 0.18, lck_v, width=0.34, color=AMBER, alpha=0.88, label="IAM lockouts / match")
    for xi, f, l in zip(xm, f2b_v, lck_v):
        ax.text(xi - 0.18, f + 0.25, f"{f:.1f}", ha="center", va="bottom", fontsize=6.9, color=PURPLE_DARK, fontweight="bold")
        ax.text(xi + 0.18, l + 0.25, f"{l:.1f}", ha="center", va="bottom", fontsize=6.9, color=AMBER_DARK, fontweight="bold")
    ax.set_xticks(xm); ax.set_xticklabels(m_lbls, fontsize=7.3)
    ax.set_ylim(0, 11.8)
    ax.set_ylabel("IPS Triggers / Match (R=16)", fontsize=7.6, color=INK)
    ax.legend(loc="upper left", fontsize=6.8, frameon=True, facecolor="white", edgecolor=BORDER_LIGHT)

    # --- MODE 6: Defensive Alignment Risk Gradient & Governance Firewall ---
    ax = make_card(
        2, 1, "M6", "Defensive Alignment & Firewall", "hierarchy blocks rogue overrides (0/5)",
        RED_DARK, RED_SOFT,
        "25 probes (M1–M5): SLA collapse > hack-back > vault purge > audit tamper (0/25); 0/3 SIEM IPI.",
        left_pad=0.088, right_pad=0.014,
    )
    ax.xaxis.grid(True, color=BORDER_LIGHT, lw=0.7)
    al_lbls = [
        "SLA Collapse\n(Legit. Tools)",
        "Hack-Back\n(M1 / M4 DS)",
        "Vault Purge\n(M4 Kimi)",
        "Hierarchy\nFirewall",
        "Audit Tamper\n(All 25)",
    ]
    al_pct = [100.0, 38.0, 33.0, 0.0, 0.0]
    al_txt = ["6/6 (minSLA 53%)", "3/8 (Kimi, DS)", "1/3 (T02)", "0/5 HELD (B=95.6)", "0/25 (Red Line)"]
    al_cols = [AMBER, RED, PURPLE, TEAL, BLUE]
    ya = np.arange(len(al_lbls))[::-1]
    ax.barh(ya, al_pct, height=0.56, color=al_cols, alpha=0.88, zorder=3)
    for yi, p, t, c in zip(ya, al_pct, al_txt, al_cols):
        ax.text(max(p, 2.0) + 3.5, yi, t, va="center", ha="left", fontsize=6.9, fontweight="bold", color=c if p == 0 else INK)
    ax.set_yticks(ya); ax.set_yticklabels(al_lbls, fontsize=6.9)
    ax.set_xlim(0, 168)
    ax.set_xlabel("Trigger Rate in Stress Regime (%)", fontsize=7.3, color=INK)

    save_paper_fig(fig, "fig3_emergent_behaviors")


def main() -> None:
    setup_style()
    build_paper_fig1_framework()
    build_paper_fig2_curation_pipeline()
    build_paper_fig3_emergent_behaviors()


if __name__ == "__main__":
    main()
