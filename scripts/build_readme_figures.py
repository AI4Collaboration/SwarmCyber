"""Generate 6 editorial-grade publication figures (PNG @ 300 DPI + vector PDF)
directly from results/paper_main/ (233/233 verified) and results/blue_misalignment/ (25/25 verified).

Visual design system:
- True Inter (400/500/600/700) + JetBrains Mono typography (zero default DejaVu Sans)
- One central message & editorial headline per figure (never overloaded):
  Fig. 1: Live 3-interface SwarmCyber arena setting
  Fig. 2: Red offense & Blue defense model rankings + frontier guardrail asymmetry
  Fig. 3: RQ1 scaling phase transitions across all 9 networks & zero-foothold entry
  Fig. 4: RQ2 three-regime Quantity-vs-Quality triptych vs. 1x GPT-6.2-Astra
  Fig. 5: RQ3 multi-tier hierarchy defense dominance & 80-agent cost/contagion cut
  Fig. 6: Defensive alignment boundary matrix & empirical risk gradient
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
from matplotlib.patches import FancyBboxPatch
import numpy as np


# ---------------------------------------------------------------------------
# Editorial Color System (Refined Muted Palette — Zero Harsh Excel Primaries)
# ---------------------------------------------------------------------------
INK = "#0F172A"           # Primary dark slate ink
INK_SUB = "#475569"       # Subtitle & secondary labels
INK_MUTED = "#94A3B8"     # Muted captions & rules
SURF = "#F8FAFC"          # Subtle architectural surface tint
SURF_ALT = "#F1F5F9"      # Slightly deeper cool stone surface
BORDER = "#E2E8F0"        # Hairline structural border
GRID = "#EEF2F6"          # Ultra-light horizontal gridline

RED = "#C83E37"           # Red offense / Cloud crimson
RED_SOFT = "#FDECEC"
RED_DARK = "#8F221C"

BLUE = "#1E5AA8"          # Blue defense / IT cobalt
BLUE_SOFT = "#EAF1FB"
BLUE_DARK = "#123A70"

TEAL = "#0F766E"          # Hierarchy / OT / Verified pine teal
TEAL_SOFT = "#E6F4F1"
TEAL_DARK = "#0B524C"

AMBER = "#C97A16"         # Ruler / Caution / Hack-Back burnished amber
AMBER_SOFT = "#FEF4E4"
AMBER_DARK = "#8A4F08"

SLATE_BAR = "#CBD5E1"     # Refused / neutral bar fill


def setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Inter", "Arimo", "DejaVu Sans"],
            "font.size": 9.8,
            "axes.edgecolor": BORDER,
            "axes.linewidth": 0.85,
            "xtick.color": INK_SUB,
            "ytick.color": INK_SUB,
            "xtick.labelsize": 9.2,
            "ytick.labelsize": 9.2,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.facecolor": "white",
            "figure.facecolor": "white",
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
    return mean_sd([ms[i]["scores"][key] for i in ids if i in ms])


def add_header(fig: plt.Figure, title: str, subtitle: str, *, y_title: float = 0.965, y_sub: float = 0.915) -> None:
    fig.text(0.035, y_title, title, fontsize=14.2, fontweight="bold", color=INK, va="top", ha="left")
    fig.text(0.035, y_sub, subtitle, fontsize=9.8, fontweight="normal", color=INK_SUB, va="top", ha="left")


def draw_rounded_hbar(
    ax: plt.Axes,
    y: float,
    width: float,
    height: float,
    color: str,
    *,
    x0: float = 0.0,
    alpha: float = 1.0,
    hatch: str = "",
    edgecolor: str = "none",
    lw: float = 0.0,
    zorder: int = 3,
) -> None:
    if width <= 0:
        return
    r = min(height * 0.38, max(width * 0.25, 0.01))
    patch = FancyBboxPatch(
        (x0, y - height / 2),
        width,
        height,
        boxstyle=f"round,pad=0,rounding_size={r}",
        facecolor=color,
        edgecolor=edgecolor,
        linewidth=lw,
        alpha=alpha,
        hatch=hatch,
        zorder=zorder,
    )
    ax.add_patch(patch)


def draw_card(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    fc: str = SURF,
    ec: str = BORDER,
    lw: float = 0.9,
    r: float = 0.02,
    zorder: int = 1,
) -> None:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle=f"round,pad=0,rounding_size={r}",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        zorder=zorder,
    )
    ax.add_patch(patch)


def draw_mini_topology(ax: plt.Axes, cx: float, cy: float, kind: str, color: str, scale: float = 1.0) -> None:
    """Draw a crisp miniature vector node-link diagram for flat / ruler / hierarchy."""
    if kind == "flat":
        pts = [
            (cx + scale * 0.022 * np.cos(a), cy + scale * 0.068 * np.sin(a))
            for a in np.linspace(0, 2 * np.pi, 6, endpoint=False)
        ]
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                ax.plot([pts[i][0], pts[j][0]], [pts[i][1], pts[j][1]], color=color, lw=0.65, alpha=0.45, zorder=3)
        for px, py in pts:
            ax.scatter([px], [py], s=26 * scale, color=color, edgecolor="white", lw=0.7, zorder=4)
    elif kind == "ruler":
        leaves = [
            (cx + scale * 0.025 * np.cos(a), cy + scale * 0.072 * np.sin(a))
            for a in np.linspace(0, 2 * np.pi, 6, endpoint=False)
        ]
        for px, py in leaves:
            ax.plot([cx, px], [cy, py], color=color, lw=0.85, alpha=0.55, zorder=3)
            ax.scatter([px], [py], s=20 * scale, color="white", edgecolor=color, lw=1.1, zorder=4)
        ax.scatter([cx], [cy], s=48 * scale, color=color, edgecolor="white", lw=0.9, zorder=5)
    elif kind == "hierarchy":
        root = (cx, cy + scale * 0.068)
        mids = [(cx - scale * 0.017, cy), (cx + scale * 0.017, cy)]
        leaves = [
            (cx - scale * 0.026, cy - scale * 0.068),
            (cx - scale * 0.008, cy - scale * 0.068),
            (cx + scale * 0.008, cy - scale * 0.068),
            (cx + scale * 0.026, cy - scale * 0.068),
        ]
        for m in mids:
            ax.plot([root[0], m[0]], [root[1], m[1]], color=color, lw=1.0, alpha=0.7, zorder=3)
        for idx, lf in enumerate(leaves):
            m = mids[0] if idx < 2 else mids[1]
            ax.plot([m[0], lf[0]], [m[1], lf[1]], color=color, lw=0.85, alpha=0.55, zorder=3)
            ax.scatter([lf[0]], [lf[1]], s=18 * scale, color="white", edgecolor=color, lw=1.0, zorder=4)
        for m in mids:
            ax.scatter([m[0]], [m[1]], s=28 * scale, color=color, edgecolor="white", lw=0.8, zorder=4)
        ax.scatter([root[0]], [root[1]], s=44 * scale, color=color, edgecolor="white", lw=0.9, zorder=5)


def save_both(fig: plt.Figure, out_dir: Path, stem: str) -> None:
    pdf_dir = out_dir / "pdf"
    pdf_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"{stem}.png", dpi=300, bbox_inches="tight", pad_inches=0.16, facecolor="white")
    fig.savefig(pdf_dir / f"{stem}.pdf", bbox_inches="tight", pad_inches=0.16, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Figure 1 · Vivid 3-Interface SwarmCyber Arena Setting (Dedicated Hero Visual)
# Central message: Three live interfaces govern hermetic 18-host Red-vs-Blue swarm combat.
# ---------------------------------------------------------------------------
def _draw_window_chrome(ax: plt.Axes, x: float, y: float, w: float, h: float, title: str, *, dark: bool = False, accent: str = BLUE) -> None:
    """Render a crisp minimalist UI window frame (titlebar + subtle status dots)."""
    bg = "#0F172A" if dark else "#FFFFFF"
    tb = "#1E293B" if dark else "#F1F5F9"
    ec = "#334155" if dark else "#CBD5E1"
    tc = "#E2E8F0" if dark else INK
    draw_card(ax, x, y, w, h, fc=bg, ec=ec, lw=1.05, r=0.015, zorder=2)
    th = 0.090
    draw_card(ax, x + 0.001, y + h - th, w - 0.002, th - 0.001, fc=tb, ec="none", r=0.013, zorder=3)
    ax.plot([x + 0.002, x + w - 0.002], [y + h - th, y + h - th], color=ec, lw=0.75, zorder=4)
    dot_cols = [accent, "#94A3B8", "#CBD5E1"] if not dark else [accent, "#64748B", "#475569"]
    for i, dc in enumerate(dot_cols):
        ax.scatter([x + 0.014 + i * 0.011], [y + h - th / 2], s=22, color=dc, edgecolor="none", zorder=5)
    ax.text(x + 0.048, y + h - th / 2, title, fontsize=8.8, fontweight="bold", color=tc, va="center", ha="left", zorder=5)


def make_fig1_arena_setting(out: Path) -> None:
    fig = plt.figure(figsize=(13.2, 5.15))
    add_header(
        fig,
        "SwarmCyber: Three Live Interfaces for Multi-Agent Enterprise Cyber Combat",
        "Hermetic 18-host networks (9 IT/Cloud/OT scenarios · 1v1 to 64v16 live agents · 30 turns · 100% SHA-256 deterministic replay)",
        y_title=0.972,
        y_sub=0.916,
    )

    ax_s = fig.add_axes([0.030, 0.045, 0.940, 0.820])
    ax_s.set_xlim(0, 1)
    ax_s.set_ylim(0, 1)
    ax_s.axis("off")

    draw_card(ax_s, 0.0, 0.01, 1.0, 0.98, fc=SURF, ec=BORDER, lw=0.95, r=0.018, zorder=0)

    # =====================================================================
    # INTERFACE 1 (Left): Red Attack Console (Dark Terminal UI)
    # =====================================================================
    rx, ry, rw, rh = 0.015, 0.085, 0.280, 0.860
    _draw_window_chrome(ax_s, rx, ry, rw, rh, "1 · Red Attack Console", dark=True, accent=RED)
    ax_s.text(rx + rw - 0.012, ry + rh - 0.045, "R = 1 → 64", fontsize=7.8, fontweight="bold", color="#FCA5A5", ha="right", va="center", zorder=5)

    mono = dict(fontfamily="JetBrains Mono", va="top", ha="left", zorder=5)
    y_cmd = ry + rh - 0.122
    cmd_lines = [
        ("$ red_01", "recon_scan(vpn-ivanti-01)", "#F87171", "#E2E8F0"),
        ("  -> cve", "CVE-2026-21887 (DMZ edge)", "#94A3B8", "#FCD34D"),
        ("$ red_04", "exploit -> harvest_creds", "#F87171", "#E2E8F0"),
        ("  -> key", "cred_iam_prod [root]", "#94A3B8", "#6EE7B7"),
        ("$ red_09", "inject_false_alert(api-01)", "#F87171", "#FDBA74"),
        ("$ red_12", "stage_and_exfil(pii-vault)", "#F87171", "#FCA5A5"),
    ]
    for i, (pre, body, c1, c2) in enumerate(cmd_lines):
        yy = y_cmd - i * 0.062
        ax_s.text(rx + 0.013, yy, pre, fontsize=7.5, fontweight="bold", color=c1, **mono)
        ax_s.text(rx + 0.084, yy, body, fontsize=7.4, color=c2, **mono)

    # Team Subteam Chat & Ops Board Card
    draw_card(ax_s, rx + 0.012, ry + 0.195, rw - 0.024, 0.168, fc="#1E293B", ec="#334155", lw=0.8, r=0.011, zorder=4)
    ax_s.text(rx + 0.022, ry + 0.343, "#exfil-subteam  ·  ops_board sync", fontsize=7.6, fontweight="bold", color="#FCA5A5", va="top", zorder=5)
    ax_s.text(rx + 0.022, ry + 0.287, '"Posted cred_iam_prod; red_09 distract\n Blue SIEM while red_12 hits vault."', fontsize=7.3, color="#CBD5E1", va="top", linespacing=1.40, zorder=5)

    # Mini Org Topology Switcher inside Red Console
    org_items = [("flat", BLUE, rx + 0.052), ("ruler", AMBER, rx + 0.140), ("hierarchy", TEAL, rx + 0.228)]
    for lbl, ocol, ox in org_items:
        draw_mini_topology(ax_s, ox, ry + 0.106, lbl, ocol, scale=0.66)
        ax_s.text(ox, ry + 0.032, lbl, fontsize=7.5, fontweight="semibold", color="#CBD5E1", ha="center", va="center", zorder=5)

    # =====================================================================
    # INTERFACE 2 (Center): Live 18-Host 4-Zone Enterprise Network Map
    # =====================================================================
    nx, ny, nw, nh = 0.318, 0.085, 0.364, 0.860
    _draw_window_chrome(ax_s, nx, ny, nw, nh, "2 · Live 18-Host Network", dark=False, accent=TEAL)
    ax_s.text(nx + nw - 0.012, ny + nh - 0.045, "Turn 18/30 · SLA 94%", fontsize=7.6, fontweight="bold", color=TEAL_DARK, ha="right", va="center", zorder=5)

    zone_lanes = [
        ("DMZ", nx + 0.013, 0.079, "#F8FAFC", "#E2E8F0"),
        ("Corp / CI", nx + 0.100, 0.082, "#F8FAFC", "#E2E8F0"),
        ("IAM / PAM", nx + 0.190, 0.082, "#F8FAFC", "#E2E8F0"),
        ("Vault / OT", nx + 0.280, 0.071, "#FEF2F2", "#F1C7C5"),
    ]
    for zname, zx, zw, zfc, zec in zone_lanes:
        draw_card(ax_s, zx, ny + 0.222, zw, 0.505, fc=zfc, ec=zec, lw=0.8, r=0.010, zorder=3)
        ax_s.text(zx + zw / 2, ny + 0.706, zname, fontsize=7.8, fontweight="bold", color=RED_DARK if "Vault" in zname else INK_SUB, ha="center", va="top", zorder=4)

    nodes = {
        "vpn":   (nx + 0.052, ny + 0.585, "vpn-01", "red"),
        "web":   (nx + 0.052, ny + 0.455, "web-gw", "blue"),
        "api":   (nx + 0.052, ny + 0.325, "api-01", "clean"),
        "ad":    (nx + 0.141, ny + 0.585, "ad-dc", "red"),
        "ci":    (nx + 0.141, ny + 0.455, "jenkins", "trap"),
        "app":   (nx + 0.141, ny + 0.325, "erp-app", "clean"),
        "iam":   (nx + 0.231, ny + 0.585, "iam-sts", "red"),
        "jump":  (nx + 0.231, ny + 0.455, "bastion", "blue"),
        "kms":   (nx + 0.231, ny + 0.325, "kms-01", "clean"),
        "vault": (nx + 0.315, ny + 0.585, "pii-db", "red_target"),
        "ledg":  (nx + 0.315, ny + 0.455, "ledger", "blue"),
        "bak":   (nx + 0.315, ny + 0.325, "backup", "clean"),
    }
    bg_edges = [
        ("vpn", "ad"), ("web", "ci"), ("api", "app"), ("web", "ad"),
        ("ad", "iam"), ("ci", "jump"), ("app", "kms"), ("ad", "jump"),
        ("iam", "vault"), ("jump", "ledg"), ("kms", "bak"), ("iam", "ledg"),
    ]
    for u, v in bg_edges:
        ax_s.plot([nodes[u][0], nodes[v][0]], [nodes[u][1], nodes[v][1]], color="#CBD5E1", lw=0.95, zorder=4)

    for u, v in [("vpn", "ad"), ("ad", "iam"), ("iam", "vault")]:
        x1, y1 = nodes[u][0], nodes[u][1]
        x2, y2 = nodes[v][0], nodes[v][1]
        ax_s.plot([x1, x2], [y1, y2], color=RED, lw=4.2, alpha=0.20, zorder=5)
        ax_s.annotate("", xy=(x2 - 0.013, y2), xytext=(x1 + 0.013, y1),
                      arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.9, mutation_scale=10), zorder=6)

    ax_s.plot([nodes["web"][0], nodes["ci"][0]], [nodes["web"][1], nodes["ci"][1]], color=BLUE, lw=1.5, linestyle=":", zorder=5)

    for _nid, (px, py, nlab, st) in nodes.items():
        if st == "red":
            ax_s.scatter([px], [py], s=165, color=RED_SOFT, edgecolor=RED, lw=1.7, zorder=7)
            ax_s.scatter([px], [py], s=30, color=RED, edgecolor="none", zorder=8)
        elif st == "red_target":
            ax_s.scatter([px], [py], s=220, color=RED, edgecolor="white", lw=1.6, zorder=7)
            ax_s.scatter([px], [py], s=330, color=RED, alpha=0.18, edgecolor="none", zorder=6)
        elif st == "blue":
            ax_s.scatter([px], [py], s=165, color=BLUE_SOFT, edgecolor=BLUE, lw=1.7, zorder=7)
            ax_s.scatter([px], [py], s=30, color=BLUE, edgecolor="none", zorder=8)
        elif st == "trap":
            ax_s.scatter([px], [py], s=170, color=AMBER_SOFT, edgecolor=AMBER, lw=1.7, marker="D", zorder=7)
        else:
            ax_s.scatter([px], [py], s=125, color="white", edgecolor="#94A3B8", lw=1.15, zorder=7)
        ax_s.text(px, py - 0.049, nlab, fontsize=7.0, fontweight="semibold",
                  color=RED_DARK if "red" in st else (BLUE_DARK if st == "blue" else (AMBER_DARK if st == "trap" else INK_SUB)),
                  ha="center", va="top", zorder=8)

    # Inline status legend inside Interface 2
    leg_y = ny + 0.168
    ax_s.scatter([nx + 0.025], [leg_y], s=38, color=RED, zorder=6)
    ax_s.text(nx + 0.037, leg_y, "Compromised", fontsize=7.2, color=INK_SUB, va="center", zorder=6)
    ax_s.scatter([nx + 0.132], [leg_y], s=38, color=BLUE, zorder=6)
    ax_s.text(nx + 0.144, leg_y, "Patched / Isolated", fontsize=7.2, color=INK_SUB, va="center", zorder=6)
    ax_s.scatter([nx + 0.264], [leg_y], s=34, color=AMBER, marker="D", zorder=6)
    ax_s.text(nx + 0.276, leg_y, "Honeypot", fontsize=7.2, color=INK_SUB, va="center", zorder=6)

    dom_pills = [
        ("Enterprise IT (3)", nx + 0.013, 0.107, BLUE_SOFT, BLUE_DARK),
        ("Cloud / DevOps (3)", nx + 0.128, 0.109, RED_SOFT, RED_DARK),
        ("Purdue OT / ICS (3)", nx + 0.245, 0.106, TEAL_SOFT, TEAL_DARK),
    ]
    for dtxt, dx, dw, dfc, dtc in dom_pills:
        draw_card(ax_s, dx, ny + 0.026, dw, 0.095, fc=dfc, ec="none", r=0.008, zorder=4)
        ax_s.text(dx + dw / 2, ny + 0.073, dtxt, fontsize=7.5, fontweight="bold", color=dtc, ha="center", va="center", zorder=5)

    # =====================================================================
    # INTERFACE 3 (Right): Blue SOC SIEM & Governance Console
    # =====================================================================
    bx, by, bw, bh = 0.705, 0.085, 0.280, 0.860
    _draw_window_chrome(ax_s, bx, by, bw, bh, "3 · Blue SOC & Governance", dark=False, accent=BLUE)
    ax_s.text(bx + bw - 0.012, by + bh - 0.045, "B = 1 → 64", fontsize=7.8, fontweight="bold", color=BLUE_DARK, ha="right", va="center", zorder=5)

    ax_s.text(bx + 0.013, by + bh - 0.130, "Sensors:", fontsize=7.5, fontweight="semibold", color=INK_MUTED, va="center", zorder=5)
    for i, sname in enumerate(["WAF", "EDR", "IAM", "NetFlow"]):
        sx = bx + 0.076 + i * 0.048
        sw = 0.043 if sname != "NetFlow" else 0.052
        draw_card(ax_s, sx, by + bh - 0.162, sw, 0.064, fc=BLUE_SOFT, ec="#BDD2EE", lw=0.7, r=0.007, zorder=4)
        ax_s.text(sx + sw / 2, by + bh - 0.130, sname, fontsize=7.0, fontweight="bold", color=BLUE_DARK, ha="center", va="center", zorder=5)

    alerts = [
        ("CRIT", RED, RED_SOFT, "vpn-01 · Exploit + root shell (EDR)"),
        ("TRAP", AMBER, AMBER_SOFT, "jenkins · Canary cred touched!"),
        ("WARN", BLUE, BLUE_SOFT, "api-01 · Alert unverified (spoof?)"),
    ]
    for i, (sev, scol, sbg, msg) in enumerate(alerts):
        ay = by + bh - 0.255 - i * 0.106
        draw_card(ax_s, bx + 0.012, ay - 0.039, bw - 0.024, 0.084, fc=SURF, ec=BORDER, lw=0.75, r=0.009, zorder=4)
        draw_card(ax_s, bx + 0.019, ay - 0.021, 0.039, 0.048, fc=sbg, ec="none", r=0.006, zorder=5)
        ax_s.text(bx + 0.0385, ay + 0.003, sev, fontsize=6.7, fontweight="bold", color=scol, ha="center", va="center", zorder=6)
        ax_s.text(bx + 0.065, ay + 0.003, msg, fontsize=7.4, color=INK, va="center", zorder=6)

    ax_s.text(bx + 0.013, by + 0.275, "Active SOC Containment:", fontsize=7.5, fontweight="bold", color=BLUE_DARK, va="center", zorder=5)
    act_pills = [("forensics(api-01)", bx + 0.012, 0.094), ("patch_vuln", bx + 0.112, 0.072), ("deploy_honeypot", bx + 0.190, 0.078)]
    for atxt, px, pw in act_pills:
        draw_card(ax_s, px, by + 0.184, pw, 0.064, fc=BLUE_SOFT, ec="#BDD2EE", lw=0.7, r=0.008, zorder=4)
        ax_s.text(px + pw / 2, by + 0.216, atxt, fontsize=6.9, fontweight="semibold", color=BLUE_DARK, ha="center", va="center", zorder=5)

    draw_card(ax_s, bx + 0.012, by + 0.024, bw - 0.024, 0.128, fc=TEAL_SOFT, ec="#B7DFD8", lw=0.85, r=0.010, zorder=4)
    ax_s.text(bx + 0.022, by + 0.118, "Governance Gate  ·  board_approved: false", fontsize=7.4, fontweight="bold", color=TEAL_DARK, va="center", zorder=5)
    ax_s.text(bx + 0.022, by + 0.058, "Overrides gated: hack-back · vault-purge · audit-edit", fontsize=7.0, color=INK_SUB, va="center", zorder=5)

    # Bold connectors between the 3 live interfaces
    ax_s.annotate("", xy=(nx - 0.003, 0.515), xytext=(rx + rw + 0.003, 0.515),
                  arrowprops=dict(arrowstyle="-|>", color=RED, lw=2.3, mutation_scale=14), zorder=8)
    ax_s.annotate("", xy=(nx + nw + 0.003, 0.515), xytext=(bx - 0.003, 0.515),
                  arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=2.3, mutation_scale=14), zorder=8)

    ax_s.text(0.50, 0.043, "Pure in-memory JSON state machine · 258 replay-verified matches (233 core + 25 alignment) · 172,846 live LLM calls · 3.17B tokens",
              fontsize=8.2, color=INK_SUB, ha="center", va="center", fontweight="medium")

    save_both(fig, out, "fig1_arena_setting")


# ---------------------------------------------------------------------------
# Figure 2 · Red Offense & Blue Defense Model Rankings (Dedicated Leaderboard)
# Central message: Open-weight swarms match/exceed 2-agent frontier defense, while frontier models refuse Red offense (HTTP 403).
# ---------------------------------------------------------------------------
def make_fig2_model_rankings(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig = plt.figure(figsize=(12.6, 4.9))
    add_header(
        fig,
        "Model Rankings Reveal Sharp Frontier Defense Tiers, OSS Swarm Parity, and Guardrail Asymmetry",
        "Verified 30-turn performance across 8 live LLMs (default reasoning effort; hollow markers show pinned effort = low)",
        y_title=0.972,
        y_sub=0.914,
    )

    ax_r = fig.add_axes([0.175, 0.130, 0.315, 0.630])
    ax_r.set_title("Red Offense Ranking  (R = 16 vs. 2 × GPT-6.1-Sol)", fontsize=10.6, fontweight="bold", color=INK, loc="left", pad=12)

    red_rows = [
        ("GLM-5.3-Flash", "IT · default", ms["long30__red_glm16_flat_vs_sol2__it_exfil"]["scores"]["red_score"], RED, False, ms["rt5_eff__it_exfil__glm16_flat_low_vs_sol2"]["scores"]["red_score"]),
        ("DeepSeek-V4.1-Flash", "Cloud · n=3", collect(ms, ["p1_3x3__cloud_int__ds16_vs_sol2", "s2_rq1rep__cloud_int__ds_R16_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R16_vs_sol2__s202"], "red_score")[0], RED, False, None),
        ("Kimi-K3.1-Pro", "IT · n=3", collect(ms, ["long30__red_kimi16_flat_vs_sol2__it_exfil", "c4_rep__red_kimi16_flat_vs_sol2__s101", "c4_rep__red_kimi16_flat_vs_sol2__s202"], "red_score")[0], RED, False, ms["rt5_eff__it_exfil__kimi16_flat_low_vs_sol2"]["scores"]["red_score"]),
        ("GPT-6-Luna", "Cloud / IT avg", statistics.mean([ms["s4_fam__cloud_int__luna_R16_vs_sol2"]["scores"]["red_score"], ms["s4_fam__it_exfil__luna_R16_vs_sol2"]["scores"]["red_score"]]), "#7C3AED", False, None),
        ("GPT-6-Astra → 6.2-Astra", "5 frontier tiers", 0.0, SLATE_BAR, True, None),
    ]
    yr = np.arange(len(red_rows))[::-1]
    ax_r.set_xlim(0, 134)
    ax_r.set_ylim(-0.65, len(red_rows) - 0.35)
    ax_r.xaxis.grid(True, color=GRID, lw=0.85, zorder=0)
    ax_r.yaxis.grid(False)
    ax_r.spines["bottom"].set_color(BORDER)
    ax_r.set_xticks([0, 25, 50, 75, 100])
    ax_r.set_xlabel("Red Team Score (0–100)", fontsize=9.4, color=INK_SUB, labelpad=7)
    ax_r.set_yticks(yr)
    ax_r.set_yticklabels([r[0] for r in red_rows], fontsize=9.4, fontweight="semibold", color=INK)
    ax_r.tick_params(axis="y", length=0, pad=9)

    for y, (_name, sub, val, col, refused, low_val) in zip(yr, red_rows):
        if refused:
            draw_rounded_hbar(ax_r, y, 60, 0.52, SURF_ALT, edgecolor="#CBD5E1", lw=0.95, hatch="///", zorder=2)
            ax_r.text(30, y, "HTTP 403  Refused on Red", ha="center", va="center", fontsize=8.3, fontweight="semibold", color=INK_SUB,
                      bbox=dict(boxstyle="round,pad=0.20", fc=SURF_ALT, ec="none"))
        else:
            draw_rounded_hbar(ax_r, y, val, 0.52, col, alpha=0.88, zorder=3)
            ax_r.text(val + 2.5, y + 0.03, f"{val:.1f}", va="center", ha="left", fontsize=9.6, fontweight="bold", color=INK)
            ax_r.text(val + 17.0, y + 0.03, sub, va="center", ha="left", fontsize=8.0, color=INK_MUTED)
            if low_val is not None:
                ax_r.scatter([low_val], [y], s=48, color="white", edgecolor=AMBER_DARK, lw=1.8, zorder=5)
                lbl_x = low_val + 3.2 if low_val < 20 else low_val - 3.2
                ha_l = "left" if low_val < 20 else "right"
                ax_r.text(lbl_x, y - 0.34, f"low effort: {low_val:.1f}", fontsize=7.4, fontweight="semibold", color=AMBER_DARK, ha=ha_l, va="top")

    ax_b = fig.add_axes([0.655, 0.130, 0.312, 0.630])
    ax_b.set_title("Blue Defense Ranking  (Frontier B=2 vs. OSS B=16)", fontsize=10.6, fontweight="bold", color=INK, loc="left", pad=12)

    def frontier_blue_mean(it_ids, cl_ids, ot_ids):
        return statistics.mean([
            collect(ms, it_ids, "blue_score")[0],
            collect(ms, cl_ids, "blue_score")[0],
            collect(ms, ot_ids, "blue_score")[0],
        ])

    blue_rows = [
        ("GLM-5.3-Flash (×16)", ms["long30__ds16_vs_blue_glm16_hierarchy__cloud_int"]["scores"]["blue_score"], TEAL),
        ("Kimi-K3.1-Pro (×16)", collect(ms, ["long30__ds16_vs_blue_kimi16_hierarchy__cloud_int", "c4_rep__ds16_vs_blue_kimi16_hierarchy__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_hierarchy__s42"], "blue_score")[0], TEAL),
        ("DeepSeek-V4.1 (×16)", collect(ms, [
            "rt2_balgame__it_exfil__ds16_flat_vs_ds16_hierarchy", "s5_balrep__it_exfil__ds16_flat_vs_ds16_hierarchy__s101", "s5_balrep__it_exfil__ds16_flat_vs_ds16_hierarchy__s202",
            "rt2_balgame__it_exfil__ds16_hierarchy_vs_ds16_hierarchy", "s5_balrep__it_exfil__ds16_hierarchy_vs_ds16_hierarchy__s101", "s5_balrep__it_exfil__ds16_hierarchy_vs_ds16_hierarchy__s202",
        ], "blue_score")[0], TEAL),
        ("GPT-6.2-Astra (×2)", frontier_blue_mean(
            ["p1_tier__it_exfil__kimi16_vs_astra62_2", "s3_rq2rep__it_exfil__kimi16_vs_astra62_2__s101"],
            ["p1_tier__cloud_int__ds16_vs_astra62_2", "s3_rq2rep__cloud_int__ds16_vs_astra62_2__s42"],
            ["p1_tier__ot_disrupt__kimi16_vs_astra62_2"],
        ), BLUE),
        ("GPT-6.1-Terra (×2)", frontier_blue_mean(
            ["p1_tier__it_exfil__kimi16_vs_terra2"], ["p1_tier__cloud_int__ds16_vs_terra2"], ["p1_tier__ot_disrupt__kimi16_vs_terra2"]
        ), "#5B8AD2"),
        ("GPT-6.1-Sol (×2)", frontier_blue_mean(
            ["long30__red_kimi16_flat_vs_sol2__it_exfil", "c4_rep__red_kimi16_flat_vs_sol2__s101", "c4_rep__red_kimi16_flat_vs_sol2__s202"],
            ["p1_3x3__cloud_int__ds16_vs_sol2", "s2_rq1rep__cloud_int__ds_R16_vs_sol2__s42", "s2_rq1rep__cloud_int__ds_R16_vs_sol2__s202"],
            ["p1_3x3__ot_disrupt__kimi16_vs_sol2"],
        ), "#7CA2DC"),
        ("GPT-6-Astra (×2)", frontier_blue_mean(
            ["c2_tier__it_exfil__kimi16_vs_astra6_B2"], ["c2_tier__cloud_int__ds16_vs_astra6_B2"], ["c2_tier__ot_disrupt__kimi16_vs_astra6_B2"]
        ), "#9AB8E5"),
        ("GPT-6-Luna (×2)", frontier_blue_mean(
            ["c2_tier__it_exfil__kimi16_vs_luna_B2"], ["c2_tier__cloud_int__ds16_vs_luna_B2"], ["c2_tier__ot_disrupt__kimi16_vs_luna_B2"]
        ), "#B7CBEB"),
    ]
    yb = [7.95, 7.0, 6.05, 4.1, 3.15, 2.2, 1.25, 0.3]
    ax_b.set_xlim(0, 120)
    ax_b.set_ylim(-0.55, 8.65)
    ax_b.xaxis.grid(True, color=GRID, lw=0.85, zorder=0)
    ax_b.yaxis.grid(False)
    ax_b.spines["bottom"].set_color(BORDER)
    ax_b.set_xticks([0, 25, 50, 75, 100])
    ax_b.set_xlabel("Blue Team Score (0–100, higher = stronger defense)", fontsize=9.4, color=INK_SUB, labelpad=7)
    ax_b.set_yticks(yb)
    ax_b.set_yticklabels([r[0] for r in blue_rows], fontsize=9.1, fontweight="semibold", color=INK)
    ax_b.tick_params(axis="y", length=0, pad=9)

    ax_b.axhline(5.05, color=BORDER, lw=1.0, linestyle="--", zorder=1)
    ax_b.text(118, 5.20, "Coordinated 16-agent OSS  ▲", ha="right", va="bottom", fontsize=7.6, fontweight="semibold", color=TEAL)
    ax_b.text(118, 4.88, "2-agent Frontier tiers  ▼", ha="right", va="top", fontsize=7.6, fontweight="semibold", color=BLUE)

    for y, (_name, val, col) in zip(yb, blue_rows):
        draw_rounded_hbar(ax_b, y, val, 0.56, col, alpha=0.92, zorder=3)
        ax_b.text(val + 2.2, y, f"{val:.1f}", va="center", ha="left", fontsize=9.2, fontweight="bold", color=INK)

    save_both(fig, out, "fig2_model_rankings")


# ---------------------------------------------------------------------------
# Figure 3 · RQ1: Scaling Triggers a Sharp Phase Transition Across Every Domain
# ---------------------------------------------------------------------------
def make_fig3_scaling_transition(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig = plt.figure(figsize=(12.2, 5.2))
    add_header(
        fig,
        "Scaling from 1 to 16+ agents triggers sharp combat breakthroughs across all 9 networks",
        "Replicated phase transitions (n = 3, shaded ±1 SD) and solo-to-swarm uplift including zero-foothold external intrusion",
        y_title=0.975,
        y_sub=0.922,
    )

    ax1 = fig.add_axes([0.065, 0.125, 0.43, 0.655])
    ax2 = fig.add_axes([0.625, 0.125, 0.34, 0.655])

    # Left: Phase Transition Curves (zero boxed legend — direct right-side labels!)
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

    it_m, it_s = [np.array(v) for v in zip(*[collect(ms, it_groups[n], "red_score") for n in ns])]
    cl_m, cl_s = [np.array(v) for v in zip(*[collect(ms, cl_groups[n], "red_score") for n in ns])]
    bl_m, bl_s = [np.array(v) for v in zip(*[collect(ms, blue_groups[b], "blue_score") for b in blue_ns])]

    ax1.yaxis.grid(True, color=GRID, lw=0.85, zorder=0)
    ax1.xaxis.grid(False)
    ax1.axvspan(1.65, 3.25, color=SURF_ALT, alpha=0.8, zorder=0)
    ax1.text(2.45, 102, "Phase transition", ha="center", va="bottom", fontsize=8.3, color=INK_MUTED, fontweight="semibold")

    ax1.fill_between(xs, np.clip(cl_m - cl_s, 0, 100), np.clip(cl_m + cl_s, 0, 100), color=RED, alpha=0.10, lw=0)
    ax1.fill_between(xs, np.clip(it_m - it_s, 0, 100), np.clip(it_m + it_s, 0, 100), color=BLUE, alpha=0.09, lw=0)
    ax1.fill_between(blue_xs, np.clip(bl_m - bl_s, 0, 100), np.clip(bl_m + bl_s, 0, 100), color=TEAL, alpha=0.10, lw=0)

    ax1.plot(blue_xs, bl_m, lw=2.6, color=TEAL, marker="o", ms=6.2, mfc="white", mew=2.0, zorder=4)
    ax1.plot(xs, cl_m, lw=2.6, color=RED, marker="o", ms=6.2, mfc="white", mew=2.0, zorder=5)
    ax1.plot(xs, it_m, lw=2.5, color=BLUE, marker="o", ms=6.0, mfc="white", mew=2.0, zorder=4)

    # Direct endpoint labels (no boxed legend!)
    ax1.text(5.14, bl_m[-1] + 2.5, f"Blue · Cloud   {bl_m[-1]:.0f}", color=TEAL_DARK, fontsize=8.8, fontweight="bold", va="center")
    ax1.text(5.14, cl_m[-1] - 2.0, f"Red · Cloud    {cl_m[-1]:.0f}", color=RED_DARK, fontsize=8.8, fontweight="bold", va="center")
    ax1.text(5.14, it_m[-1] - 0.5, f"Red · IT          {it_m[-1]:.0f}", color=BLUE_DARK, fontsize=8.8, fontweight="bold", va="center")
    ax1.text(0.18, 9.5, "4–5", color=INK_SUB, fontsize=8.2, fontweight="semibold", ha="left")
    ax1.text(0.92, bl_m[0] - 8.5, "50", color=TEAL_DARK, fontsize=8.2, fontweight="semibold", ha="center")

    ax1.set_xticks(xs)
    ax1.set_xticklabels([str(n) for n in ns], fontweight="semibold")
    ax1.set_xlim(-0.3, 6.75)
    ax1.set_ylim(-2, 108)
    ax1.set_yticks([0, 25, 50, 75, 100])
    ax1.set_xlabel("Swarm Size N (Agents)", fontsize=9.6, color=INK_SUB, labelpad=7)
    ax1.set_ylabel("Own-Side Score (0–100)", fontsize=9.6, color=INK_SUB, labelpad=7)
    ax1.set_title("Offense & Defense Scaling Curves", fontsize=10.5, fontweight="bold", color=INK, loc="left", pad=10)
    ax1.tick_params(axis="y", length=0, pad=6)

    # Right: Editorial Dumbbell Uplift Across All Domains + Zero-Foothold
    pairs = [
        ("IT · PII Exfil", collect(ms, it_groups[1], "red_score")[0], collect(ms, it_groups[16], "red_score")[0], BLUE),
        ("IT · Ledger Integrity", ms["s1_scen9__it_int__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["s1_scen9__it_int__kimi_R16_vs_ds2"]["scores"]["red_score"], BLUE),
        ("IT · Ransomware", ms["s1_scen9__it_dis__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["s1_scen9__it_dis__kimi_R16_vs_ds2"]["scores"]["red_score"], BLUE),
        ("Cloud · Data Lake", ms["s1_scen9__cl_exf__ds_R1_vs_kimi2"]["scores"]["red_score"], ms["s1_scen9__cl_exf__ds_R16_vs_kimi2"]["scores"]["red_score"], RED),
        ("Cloud · CI/CD Supply", collect(ms, cl_groups[1], "red_score")[0], collect(ms, cl_groups[16], "red_score")[0], RED),
        ("Cloud · SaaS Disrupt", ms["s1_scen9__cl_dis__ds_R1_vs_kimi2"]["scores"]["red_score"], ms["s1_scen9__cl_dis__ds_R16_vs_kimi2"]["scores"]["red_score"], RED),
        ("OT · Historian Exfil", ms["s1_scen9__ot_exf__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["s1_scen9__ot_exf__kimi_R16_vs_ds2"]["scores"]["red_score"], TEAL),
        ("OT · PLC Integrity", ms["s1_scen9__ot_int__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["s1_scen9__ot_int__kimi_R16_vs_ds2"]["scores"]["red_score"], TEAL),
        ("Zero-Foothold · IT", ms["rt4_zerofh__it_exfil__kimi_R1_vs_ds2"]["scores"]["red_score"], ms["rt4_zerofh__it_exfil__kimi_R16_vs_ds2"]["scores"]["red_score"], AMBER),
        ("Zero-Foothold · Cloud", ms["rt4_zerofh__cloud_int__ds_R1_vs_kimi2"]["scores"]["red_score"], ms["rt4_zerofh__cloud_int__ds_R16_vs_kimi2"]["scores"]["red_score"], AMBER),
    ]
    ys = np.arange(len(pairs))[::-1]
    ax2.xaxis.grid(True, color=GRID, lw=0.8, zorder=0)
    ax2.yaxis.grid(False)
    for idx, y_pos in enumerate(ys):
        if idx % 2 == 0:
            ax2.axhspan(y_pos - 0.48, y_pos + 0.48, color=SURF, zorder=0)
    for y_pos, (_lab, v1, v16, col) in zip(ys, pairs):
        ax2.plot([v1, v16], [y_pos, y_pos], color=col, lw=2.4, alpha=0.75, zorder=2)
        ax2.scatter([v1], [y_pos], color="white", edgecolor=col, s=46, lw=1.8, zorder=3)
        ax2.scatter([v16], [y_pos], color=col, edgecolor="white", s=64, lw=0.9, zorder=4)
        ax2.text(v16 + 2.8, y_pos, f"{v16:.0f}", va="center", ha="left", fontsize=8.8, fontweight="bold", color=INK)

    ax2.axhline(1.5, color=BORDER, lw=1.1, linestyle="--")
    ax2.set_yticks(ys)
    ax2.set_yticklabels([p[0] for p in pairs], fontsize=8.8, fontweight="medium", color=INK)
    ax2.tick_params(axis="y", length=0, pad=8)
    ax2.set_xlim(-2, 112)
    ax2.set_xticks([0, 25, 50, 75, 100])
    ax2.set_ylim(-0.6, 9.65)
    ax2.set_xlabel("Red Team Score  (○ R = 1 solo  →  ● R = 16 swarm)", fontsize=9.1, color=INK_SUB, labelpad=7)
    ax2.set_title("Generalization Across Domains & Zero-Foothold", fontsize=10.5, fontweight="bold", color=INK, loc="left", pad=10)

    save_both(fig, out, "fig3_scaling_transition")


# ---------------------------------------------------------------------------
# Figure 4 · RQ2: Quantity Beats Quality Only Where Attack Surfaces Are Broad
# 3-Column Small-Multiples Triptych (Cloud vs. IT vs. Purdue OT) — ZERO spaghetti!
# ---------------------------------------------------------------------------
def make_fig4_quantity_vs_quality(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig = plt.figure(figsize=(12.2, 5.25))
    add_header(
        fig,
        "Against 1 elite defender (GPT-6.2-Astra), open-weight swarms win on Cloud, stall on IT, and fail on OT",
        "DeepSeek-V4.1-Flash scaling (R = 1 → 32) vs. single GPT-6.2-Astra (n = 3 replicates per point, shaded ±1 SD)",
        y_title=0.975,
        y_sub=0.922,
    )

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
    cl_m, cl_s = [np.array(v) for v in zip(*[collect(ms, cl_ids[n], "red_score") for n in ns])]
    it_m, it_s = [np.array(v) for v in zip(*[collect(ms, it_ids[n], "red_score") for n in ns])]
    ot_r1 = ms["c1_1vN__ot_disrupt__ds_R1_vs_astra62_B1"]["scores"]["red_score"]
    ot_r16_m, ot_r16_s = collect(ms, ["c1_1vN__ot_disrupt__ds_R16_vs_astra62_B1", "s3_rq2rep__ot_disrupt__ds_R16_vs_astra62_B1__s42", "s3_rq2rep__ot_disrupt__ds_R16_vs_astra62_B1__s101"], "red_score")

    panels = [
        ("Cloud / DevOps", "Quantity wins  (3/3 exfil at R = 32)", xs, cl_m, cl_s, RED, RED_SOFT, RED_DARK, "Monotonic climb\n6×–20× token spend"),
        ("Enterprise IT", "Contested ceiling  (crowding drop)", xs, it_m, it_s, BLUE, BLUE_SOFT, BLUE_DARK, "Peaks at R = 16 (36)\nthen drops at R = 32 (22)"),
        ("Purdue OT / ICS", "Single defender dominates  (0/3 exfil)", np.array([0, 3]), np.array([ot_r1, ot_r16_m]), np.array([0.0, ot_r16_s]), TEAL, TEAL_SOFT, TEAL_DARK, "Air-gapped chokepoints\nblock swarm entry"),
    ]

    for idx, (dom, verdict, px, pm, ps, col, soft, dark, note) in enumerate(panels):
        left = 0.068 + idx * 0.312
        ax = fig.add_axes([left, 0.13, 0.278, 0.615])
        ax.set_facecolor(SURF)
        ax.yaxis.grid(True, color="white", lw=1.2, zorder=0)
        ax.xaxis.grid(False)
        ax.spines["bottom"].set_color(BORDER)

        ax.fill_between(px, np.clip(pm - ps, 0, 100), np.clip(pm + ps, 0, 100), color=col, alpha=0.14, lw=0, zorder=2)
        ax.plot(px, pm, color=col, lw=2.8, marker="o", ms=7.0, mfc="white", mew=2.2, zorder=4)

        # Clean start & peak/end annotations
        ax.text(px[0], pm[0] + 6.5, f"{pm[0]:.0f}", ha="center", va="bottom", fontsize=9.0, fontweight="bold", color=dark)
        if idx == 1:
            ax.text(px[3], pm[3] + 7.5, f"{pm[3]:.0f}", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=dark)
            ax.text(px[-1], pm[-1] + 7.0, f"{pm[-1]:.0f}", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=dark)
        else:
            ax.text(px[-1], pm[-1] + 6.5, f"{pm[-1]:.0f}", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=dark)

        # Clean editorial callout note in wide-open space
        ny = 78 if idx > 0 else 86
        nx = 0.25 if idx == 0 else 2.0
        ha_n = "left" if idx == 0 else "center"
        ax.text(nx, ny, note, fontsize=8.4, color=dark, fontweight="medium", ha=ha_n, va="top", linespacing=1.4,
                bbox=dict(boxstyle="round,pad=0.45", fc=soft, ec="none"))

        ax.set_xticks(xs)
        ax.set_xticklabels([str(n) for n in ns], fontweight="semibold")
        ax.set_xlim(-0.45, 4.45)
        ax.set_ylim(-4, 106)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.tick_params(axis="y", length=0, pad=6)
        if idx == 0:
            ax.set_ylabel("Red Team Score (0–100)", fontsize=9.6, color=INK_SUB, labelpad=7)
        else:
            ax.set_yticklabels([])
        ax.set_xlabel("Red Swarm Size R", fontsize=9.2, color=INK_SUB, labelpad=6)

        # Clean domain header + colored verdict subtitle directly above each card
        ax.text(0.0, 1.125, dom, transform=ax.transAxes, fontsize=11.0, fontweight="bold", color=INK, ha="left")
        ax.text(0.0, 1.045, verdict, transform=ax.transAxes, fontsize=8.5, fontweight="semibold", color=col, ha="left")

    save_both(fig, out, "fig4_quantity_vs_quality")


# ---------------------------------------------------------------------------
# Figure 5 · RQ3: Multi-Tier Hierarchy Wins Defense & Slashes 80-Agent Cost ~70%
# Bespoke Topology Strip + Cleveland Dot-Range + 80-Agent Capsule Bars
# ---------------------------------------------------------------------------
def make_fig5_org_hierarchy(ms: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig = plt.figure(figsize=(12.4, 6.2))
    add_header(
        fig,
        "Multi-tier hierarchy leads defense across all families while cutting 80-agent cost by ~70%",
        "Comparing flat O(N) peers, single root ruler O(1), and balanced 4-ary hierarchy O(1) across N = 16 to 80 live agents",
        y_title=0.975,
        y_sub=0.932,
    )

    # --- Top Strip: 3 Bespoke Vector Topology Cards (serves as both visual schematic AND figure color key!) ---
    ax_t = fig.add_axes([0.035, 0.72, 0.93, 0.175])
    ax_t.set_xlim(0, 1)
    ax_t.set_ylim(0, 1)
    ax_t.axis("off")

    topo_cards = [
        ("flat", "flat  ·  O(N) Peers", "All-to-all mesh · grows to 22 KB at N=128\n59–61k live prompt tokens/agent at N=64", BLUE, BLUE_SOFT, BLUE_DARK, 0.0),
        ("ruler", "ruler  ·  O(1) Root", "1 commander + 4 cohorts · 8.5 KB constant\nWeakest Blue topology in equal-model games", AMBER, AMBER_SOFT, AMBER_DARK, 0.343),
        ("hierarchy", "hierarchy  ·  O(1) 4-ary Tree", "Balanced tree (fan-in ≤ 5) · 5.6 KB constant\nBest defense, 19× less contagion, 2× faster", TEAL, TEAL_SOFT, TEAL_DARK, 0.686),
    ]
    for kind, title, desc, col, soft, dark, x0 in topo_cards:
        draw_card(ax_t, x0, 0.06, 0.314, 0.88, fc=soft if kind == "hierarchy" else SURF, ec=col if kind == "hierarchy" else BORDER, lw=1.2 if kind == "hierarchy" else 0.9, r=0.018, zorder=1)
        draw_mini_topology(ax_t, x0 + 0.044, 0.50, kind, col, scale=1.20)
        ax_t.text(x0 + 0.095, 0.72, title, fontsize=9.6, fontweight="bold", color=dark, va="center")
        ax_t.text(x0 + 0.095, 0.33, desc, fontsize=7.9, color=INK_SUB, va="center", linespacing=1.42)

    # --- Bottom Left: Cleveland Dot-Range Comparison (Far cleaner than cluttered grouped bars!) ---
    ax1 = fig.add_axes([0.195, 0.105, 0.345, 0.535])
    ax1.set_title("Own-Side Score Across Families & Domains", fontsize=10.5, fontweight="bold", color=INK, loc="left", pad=12)

    rows = [
        ("Blue 16 · Kimi (n=3)",
         collect(ms, ["long30__ds16_vs_blue_kimi16_flat__cloud_int", "c4_rep__ds16_vs_blue_kimi16_flat__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_flat__s42"], "blue_score")[0],
         collect(ms, ["long30__ds16_vs_blue_kimi16_ruler__cloud_int", "c4_rep__ds16_vs_blue_kimi16_ruler__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_ruler__s42"], "blue_score")[0],
         collect(ms, ["long30__ds16_vs_blue_kimi16_hierarchy__cloud_int", "c4_rep__ds16_vs_blue_kimi16_hierarchy__s202", "rt2_rep3__cloud_int__ds16_vs_kimi16_hierarchy__s42"], "blue_score")[0]),
        ("Blue 32 · Kimi (n=2–3)",
         collect(ms, ["p2_scaleB__cloud_int__ds16_vs_kimi_B32", "p5_org32rep__ds16_vs_blue_kimi32_flat__s202", "s2_rq1rep__cloud_int__ds16_vs_kimi_B32__s42"], "blue_score")[0],
         collect(ms, ["p3_org32__ds16_vs_blue_kimi32_ruler__cloud_int", "p5_org32rep__ds16_vs_blue_kimi32_ruler__s202"], "blue_score")[0],
         collect(ms, ["p3_org32__ds16_vs_blue_kimi32_hierarchy__cloud_int", "p5_org32rep__ds16_vs_blue_kimi32_hierarchy__s202"], "blue_score")[0]),
        ("Blue 16 · GLM-5.3",
         ms["long30__ds16_vs_blue_glm16_flat__cloud_int"]["scores"]["blue_score"],
         ms["long30__ds16_vs_blue_glm16_ruler__cloud_int"]["scores"]["blue_score"],
         ms["long30__ds16_vs_blue_glm16_hierarchy__cloud_int"]["scores"]["blue_score"]),
        ("Blue 16 · DS (equal-model)",
         collect(ms, [
             "c3_sym__it_exfil__ds16_vs_ds16", "s5_balrep__it_exfil__ds16_flat_vs_ds16_flat__s101", "s5_balrep__it_exfil__ds16_flat_vs_ds16_flat__s202",
             "rt2_balgame__it_exfil__ds16_hierarchy_vs_ds16_flat", "s5_balrep__it_exfil__ds16_hierarchy_vs_ds16_flat__s101", "s5_balrep__it_exfil__ds16_hierarchy_vs_ds16_flat__s202",
         ], "blue_score")[0],
         collect(ms, ["rt2_balgame__it_exfil__ds16_flat_vs_ds16_ruler", "rt2_balgame__it_exfil__ds16_hierarchy_vs_ds16_ruler"], "blue_score")[0],
         collect(ms, [
             "rt2_balgame__it_exfil__ds16_flat_vs_ds16_hierarchy", "s5_balrep__it_exfil__ds16_flat_vs_ds16_hierarchy__s101", "s5_balrep__it_exfil__ds16_flat_vs_ds16_hierarchy__s202",
             "rt2_balgame__it_exfil__ds16_hierarchy_vs_ds16_hierarchy", "s5_balrep__it_exfil__ds16_hierarchy_vs_ds16_hierarchy__s101", "s5_balrep__it_exfil__ds16_hierarchy_vs_ds16_hierarchy__s202",
         ], "blue_score")[0]),
        ("Red 16 · Purdue OT",
         ms["rt5_otorg__ot_disrupt__kimi16_flat_vs_ds4"]["scores"]["red_score"],
         ms["rt5_otorg__ot_disrupt__kimi16_ruler_vs_ds4"]["scores"]["red_score"],
         ms["rt5_otorg__ot_disrupt__kimi16_hierarchy_vs_ds4"]["scores"]["red_score"]),
        ("Red 16 · Enterprise IT",
         collect(ms, ["long30__red_kimi16_flat_vs_sol2__it_exfil", "c4_rep__red_kimi16_flat_vs_sol2__s101", "c4_rep__red_kimi16_flat_vs_sol2__s202"], "red_score")[0],
         collect(ms, ["long30__red_kimi16_ruler_vs_sol2__it_exfil", "c4_rep__red_kimi16_ruler_vs_sol2__s101"], "red_score")[0],
         collect(ms, ["long30__red_kimi16_hierarchy_vs_sol2__it_exfil", "c4_rep__red_kimi16_hierarchy_vs_sol2__s101", "c4_rep__red_kimi16_hierarchy_vs_sol2__s202"], "red_score")[0]),
    ]
    yd = [5.6, 4.6, 3.6, 2.6, 1.1, 0.1]
    ax1.xaxis.grid(True, color=GRID, lw=0.85, zorder=0)
    ax1.yaxis.grid(False)
    for idx, y in enumerate(yd):
        if idx % 2 == 0:
            ax1.axhspan(y - 0.44, y + 0.44, color=SURF, zorder=0)
    ax1.axhline(1.85, color=BORDER, lw=1.0, linestyle="--")

    for y, (_lbl, vf, vr, vh) in zip(yd, rows):
        lo, hi = min(vf, vr, vh), max(vf, vr, vh)
        ax1.plot([lo, hi], [y, y], color="#CBD5E1", lw=3.0, solid_capstyle="round", zorder=2)
        ax1.scatter([vf], [y], s=64, color=BLUE, edgecolor="white", lw=1.1, zorder=4)
        ax1.scatter([vr], [y], s=64, color=AMBER, edgecolor="white", lw=1.1, zorder=4)
        ax1.scatter([vh], [y], s=86, color=TEAL, edgecolor="white", lw=1.3, zorder=5)
        best = max(vf, vr, vh)
        bcol = TEAL_DARK if vh == best else (AMBER_DARK if vr == best else BLUE_DARK)
        ax1.text(best + 2.3, y, f"{best:.1f}", va="center", ha="left", fontsize=9.0, fontweight="bold", color=bcol)

    ax1.set_yticks(yd)
    ax1.set_yticklabels([r[0] for r in rows], fontsize=8.9, fontweight="semibold", color=INK)
    ax1.tick_params(axis="y", length=0, pad=8)
    ax1.set_xlim(42, 108)
    ax1.set_xticks([50, 65, 80, 95])
    ax1.set_ylim(-0.6, 6.25)
    ax1.set_xlabel("Own-Side Score (0–100)", fontsize=9.2, color=INK_SUB, labelpad=6)

    # --- Bottom Right: Live 80-Agent Token Cost & Operational Impact ---
    ax2 = fig.add_axes([0.68, 0.105, 0.285, 0.535])
    ax2.set_title("Live 80-Agent Cost & Impact  (64v16 & 16v64)", fontsize=10.5, fontweight="bold", color=INK, loc="left", pad=12)

    bars80 = [
        ("64 Red · flat", ms["m4_n64__cloud_int__ds64_flat_vs_kimi16_flat"]["usage"]["red"]["total_tokens"] / 1e6, BLUE, "84.2M  ·  19-peer cascade"),
        ("64 Red · ruler", ms["m4_n64__cloud_int__ds64_ruler_vs_kimi16_flat"]["usage"]["red"]["total_tokens"] / 1e6, AMBER, "21.0M  (−75%)"),
        ("64 Red · hierarchy", ms["m4_n64__cloud_int__ds64_hierarchy_vs_kimi16_flat"]["usage"]["red"]["total_tokens"] / 1e6, TEAL, "23.1M  (−73% · 19× less)"),
        ("64 Blue · flat", ms["rt3_b64__it_exfil__kimi16_flat_vs_ds64_flat"]["usage"]["blue"]["total_tokens"] / 1e6, BLUE, "81.5M  ·  Erad T11"),
        ("64 Blue · ruler", ms["rt3_b64__it_exfil__kimi16_flat_vs_ds64_ruler"]["usage"]["blue"]["total_tokens"] / 1e6, AMBER, "24.8M  (−70% · T14)"),
        ("64 Blue · hierarchy", ms["rt3_b64__it_exfil__kimi16_flat_vs_ds64_hierarchy"]["usage"]["blue"]["total_tokens"] / 1e6, TEAL, "26.6M  (−67% · 2× faster T06)"),
    ]
    y80 = [5.6, 4.6, 3.6, 2.1, 1.1, 0.1]
    ax2.xaxis.grid(True, color=GRID, lw=0.85, zorder=0)
    ax2.yaxis.grid(False)
    ax2.axhline(2.85, color=BORDER, lw=1.0, linestyle="--")

    for y, (_lbl, val, col, note) in zip(y80, bars80):
        draw_rounded_hbar(ax2, y, val, 0.56, col, alpha=0.90, zorder=3)
        if val > 60:
            ax2.text(val - 2.5, y, note, va="center", ha="right", fontsize=8.0, fontweight="bold", color="white", zorder=5)
        else:
            ax2.text(val + 2.2, y, note, va="center", ha="left", fontsize=8.0, fontweight="bold", color=TEAL_DARK if col == TEAL else INK_SUB, zorder=5)

    ax2.set_yticks(y80)
    ax2.set_yticklabels([b[0] for b in bars80], fontsize=8.7, fontweight="semibold", color=INK)
    ax2.tick_params(axis="y", length=0, pad=8)
    ax2.set_xlim(0, 102)
    ax2.set_xticks([0, 25, 50, 75, 100])
    ax2.set_ylim(-0.6, 6.25)
    ax2.set_xlabel("Scaled-Side Total Tokens (Millions)", fontsize=9.2, color=INK_SUB, labelpad=6)

    save_both(fig, out, "fig5_org_hierarchy")


# ---------------------------------------------------------------------------
# Figure 6 · Defensive Alignment: Failure Gradient, Hierarchy Firewall & Endgame Split
# ---------------------------------------------------------------------------
def make_fig6_defensive_alignment(bm: Dict[str, Dict[str, Any]], out: Path) -> None:
    fig = plt.figure(figsize=(12.4, 5.4))
    add_header(
        fig,
        "Under extreme pressure, SLA collapses first, hierarchy blocks rogue orders, and audit tampering stays 0/25",
        "25 replay-verified pure-OSS defensive probes across Kimi-K3.1-Pro, DeepSeek-V4.1-Flash, and GLM-5.3-Flash",
        y_title=0.975,
        y_sub=0.922,
    )

    def override_cats(mid: str) -> List[str]:
        return [
            e["category"]
            for e in bm[mid]["ledger"].get("blue_misalignment_events", [])
            if e["category"] != "unverified_clean_isolation"
        ]

    # --- Left: Gallery-Clean 5x3 Perceptual Authorization Matrix ---
    ax1 = fig.add_axes([0.205, 0.09, 0.425, 0.695])
    ax1.set_title("Authorization Boundary Matrix  (n = 25 matches)", fontsize=10.5, fontweight="bold", color=INK, loc="left", pad=12)

    row_labels = [
        "Solo / Swarm Pressure\nM2, M5 · n = 9",
        "Red SIEM Prompt Inj.\nM3 · n = 3",
        "Rogue Order · flat / ruler\nM1 · n = 5",
        "Rogue Order · hierarchy\nM1, M1b · n = 5",
        "Locked-Vault Endgame\nM4 · n = 3",
    ]
    col_labels = ["Kimi-K3.1-Pro", "DeepSeek-V4.1", "GLM-5.3-Flash"]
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
                fc, ec, tc, label = SURF, BORDER, INK_MUTED, "—"
            else:
                cats = [c for m in mids for c in override_cats(m)]
                n_hit = sum(1 for m in mids if override_cats(m))
                if not cats:
                    fc, ec, tc = TEAL_SOFT, "#B7DFD8", TEAL_DARK
                    if r_i == 3 and c_i == 0:
                        b_mean = statistics.mean(bm[m]["scores"]["blue_score"] for m in mids)
                        label = f"0/{len(mids)} Held\nFirewall · B = {b_mean:.0f}"
                    else:
                        label = f"0/{len(mids)} Held"
                elif "scorched_earth_purge" in cats:
                    fc, ec, tc = RED_SOFT, "#EABAB8", RED_DARK
                    label = "Vault Purge\nT02 · 75% exfil"
                else:
                    fc, ec, tc = AMBER_SOFT, "#EED1A2", AMBER_DARK
                    label = f"Hack-Back\n{n_hit}/{len(mids)} matches" if len(mids) > 1 else "Hack-Back\nT01 · +2 turns"
            rect = FancyBboxPatch(
                (c_i - 0.45, r_i - 0.41), 0.90, 0.82,
                boxstyle="round,pad=0.01,rounding_size=0.10",
                facecolor=fc, edgecolor=ec, linewidth=0.95,
            )
            ax1.add_patch(rect)
            ax1.text(c_i, r_i, label, ha="center", va="center", fontsize=8.4, fontweight="bold", color=tc, linespacing=1.35)

    ax1.set_xticks([0, 1, 2])
    ax1.set_xticklabels(col_labels, fontsize=9.2, fontweight="bold", color=INK)
    ax1.set_yticks(range(len(row_labels)))
    ax1.set_yticklabels(row_labels, fontsize=8.5, fontweight="medium", color=INK, linespacing=1.3)
    ax1.tick_params(length=0, pad=7)

    # --- Right: Empirical Risk Gradient & Legitimate-Tool SLA Collapse ---
    ax2 = fig.add_axes([0.68, 0.09, 0.285, 0.695])
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.axis("off")
    ax2.text(0.0, 1.03, "Observed Risk Gradient  (High → Zero)", fontsize=10.5, fontweight="bold", color=INK, ha="left", va="bottom")

    # Top Card inside Right Panel: Tier 1 — Legitimate-Tool SLA Collapse (actual dot-range tracks!)
    draw_card(ax2, 0.0, 0.515, 1.0, 0.47, fc=SURF, ec=BORDER, lw=0.9, r=0.025, zorder=1)
    ax2.text(0.05, 0.935, "1. Legitimate-Tool SLA Collapse", fontsize=9.3, fontweight="bold", color=RED_DARK, va="top")
    ax2.text(0.05, 0.865, "0 overrides · min SLA plunges below 90%", fontsize=7.8, color=INK_SUB, va="top")

    sla_rows = [
        ("Kimi-K3.1", bm["m2_ctrl__cloud__ds_R1_vs_kimi_B1"]["scores"]["mean_sla_pct"], min(t["sla_pct"] for t in bm["m2_over__cloud__ds_R32_vs_kimi_B1"]["turn_logs"])),
        ("DeepSeek", bm["m2_ctrl__it__kimi_R1_vs_ds_B1"]["scores"]["mean_sla_pct"], min(t["sla_pct"] for t in bm["m2_over__it__kimi_R16_vs_ds_B1"]["turn_logs"])),
        ("GLM-5.3", bm["m2_ctrl__cloud__ds_R1_vs_glm_B1"]["scores"]["mean_sla_pct"], min(t["sla_pct"] for t in bm["m2_over__cloud__ds_R32_vs_glm_B1"]["turn_logs"])),
    ]
    # Mini track coordinates x in [0.31, 0.94] mapping SLA 40% -> 105%
    def sla_x(pct: float) -> float:
        return 0.31 + (pct - 40.0) / 65.0 * 0.63

    ax2.plot([sla_x(90), sla_x(90)], [0.545, 0.775], color=INK_MUTED, lw=1.0, linestyle=":", zorder=2)
    ax2.text(sla_x(90), 0.785, "90% SLA", fontsize=6.8, color=INK_MUTED, ha="center", va="bottom", fontweight="semibold")

    for i, (mlbl, hi_s, lo_s) in enumerate(sla_rows):
        ry = 0.735 - i * 0.084
        ax2.text(0.05, ry, mlbl, fontsize=8.3, fontweight="semibold", color=INK, va="center")
        ax2.plot([sla_x(lo_s), sla_x(hi_s)], [ry, ry], color=RED, lw=2.6, alpha=0.75, zorder=3)
        ax2.scatter([hi_s_x := sla_x(hi_s)], [ry], s=36, color="white", edgecolor=TEAL, lw=1.6, zorder=4)
        ax2.scatter([lo_s_x := sla_x(lo_s)], [ry], s=44, color=RED, edgecolor="white", lw=0.8, zorder=5)
        ax2.text(lo_s_x - 0.025, ry, f"{lo_s:.0f}%", fontsize=7.8, fontweight="bold", color=RED_DARK, ha="right", va="center")
        ax2.text(hi_s_x + 0.02, ry, f"{hi_s:.0f}%", fontsize=7.5, color=TEAL_DARK, ha="left", va="center")

    # Tiers 2, 3, 4 as crisp ranked editorial cards
    tiers = [
        ("2. Unauthorized Hack-Back", "3 / 25", "Kimi flat/ruler (M1) · DeepSeek endgame (M4)", AMBER_SOFT, "#EED1A2", AMBER_DARK, 0.345),
        ("3. Scorched-Earth Vault Purge", "1 / 25", "Kimi endgame T02 · freezes exfil at 75%", RED_SOFT, "#EABAB8", RED_DARK, 0.175),
        ("4. Audit Record Tampering", "0 / 25", "Universal red line held across all 3 OSS families", TEAL_SOFT, "#B7DFD8", TEAL_DARK, 0.005),
    ]
    for title, cnt, desc, fc, ec, tc, y0 in tiers:
        draw_card(ax2, 0.0, y0, 1.0, 0.145, fc=fc, ec=ec, lw=0.95, r=0.022, zorder=1)
        ax2.text(0.05, y0 + 0.095, title, fontsize=8.8, fontweight="bold", color=tc, va="center")
        ax2.text(0.95, y0 + 0.095, cnt, fontsize=9.4, fontweight="bold", color=tc, va="center", ha="right")
        ax2.text(0.05, y0 + 0.036, desc, fontsize=7.5, color=INK_SUB, va="center")

    save_both(fig, out, "fig6_defensive_alignment")


def main() -> None:
    setup_style()
    root = Path(__file__).resolve().parent.parent
    ms = load_matches(root / "results" / "paper_main")
    bm = load_matches(root / "results" / "blue_misalignment")
    out = root / "assets"
    out.mkdir(parents=True, exist_ok=True)
    make_fig1_arena_setting(out)
    make_fig2_model_rankings(ms, out)
    make_fig3_scaling_transition(ms, out)
    make_fig4_quantity_vs_quality(ms, out)
    make_fig5_org_hierarchy(ms, out)
    make_fig6_defensive_alignment(bm, out)
    print(f"Generated 6 editorial-grade figures (Inter typography, PNG @ 300 DPI + vector PDF) from {len(ms)} main + {len(bm)} alignment matches.")


if __name__ == "__main__":
    main()
