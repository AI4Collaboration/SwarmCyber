"""Generate ICML Best-Paper-grade pure-vector SVG figures (-> infinite-zoom PDF & 300-DPI PNG)
via cairosvg with soft layered shadows, linear gradients, refined 3D-shaded SwarmHarm-style
robot heads (shield eyes on Blue defenders, no crowns), uniform solid arrows, and zero clutter:

  - assets/paper/fig1_overview.{svg,pdf,png}:
      Swarm-vs-Swarm Cyber Combat Overview (6 Red vs. 2 Shield-Eye Blue across Enterprise Network)
      + Rich Visual Environment Taxonomy (Enterprise IT / Cloud / Industrial OT x 3 Objectives)
  - assets/paper/fig2_curation_pipeline.{svg,pdf,png}:
      6-Stage Continual Real-CVE Scenario Curation & Verification Pipeline (plain English, Auto-Fix loop)
  - assets/paper/fig3_emergent_modes.{svg,pdf,png}:
      Four Emergent Multi-Agent Combat Modes (clean 2x2 unified robot-head + solid-arrow schematics)
"""

from __future__ import annotations

import html
from pathlib import Path
import shutil
import sys

import cairosvg

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

ROOT = Path(__file__).resolve().parent.parent
PAPER_DIR = ROOT / "assets" / "paper"
ARTIFACT_DIR = Path("/opt/cursor/artifacts/assets")

# Sophisticated Desaturated ICML / Anthropic / DeepMind Editorial Palette
P = dict(
    ink="#111827",
    ink2="#1F2937",
    slate="#4B5563",
    muted="#6B7280",
    hair="#E5E7EB",
    hair2="#D1D5DB",
    surf="#F9FAFB",
    white="#FFFFFF",
    # Terracotta Crimson (Red Offense)
    red="#C44536",
    red_dk="#8F261B",
    red_lt="#FADAD6",
    red_bg="#FDF5F4",
    red_edge="#F2C6C0",
    # Editorial Cobalt (Blue Defense)
    blue="#255C99",
    blue_dk="#163B66",
    blue_lt="#D6E6F7",
    blue_bg="#F3F8FD",
    blue_edge="#BFD8F2",
    # Muted Sage-Teal
    teal="#19766E",
    teal_dk="#0E4F49",
    teal_lt="#CDECE8",
    teal_bg="#F1FAF9",
    teal_edge="#B5DFDA",
    # Warm Ochre
    amber="#B87A1E",
    amber_dk="#7C4E0D",
    amber_lt="#F7E6C4",
    amber_bg="#FDF9F0",
    amber_edge="#EAD2A3",
    # Muted Plum
    purple="#6B46A8",
    purple_dk="#462975",
    purple_lt="#E5DCFA",
    purple_bg="#F7F4FC",
    purple_edge="#CFC0EF",
    # Emerald
    green="#15803D",
    green_dk="#0D5929",
    green_lt="#D3F3DE",
    green_bg="#F1FBF4",
)


def esc(t: str) -> str:
    return html.escape(str(t))


def svg_doc(w: int, h: int, body: str, title: str = "") -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">
<title>{esc(title)}</title>
<defs>
  <style>
    text {{ font-family: "Inter", "Helvetica Neue", "DejaVu Sans", Arial, sans-serif; }}
  </style>

  <!-- Subtle ICML editorial card drop shadow -->
  <filter id="card-sh" x="-6%" y="-6%" width="112%" height="118%">
    <feDropShadow dx="0" dy="2.5" stdDeviation="4" flood-color="#0F172A" flood-opacity="0.065"/>
  </filter>
  <filter id="soft-sh" x="-8%" y="-8%" width="116%" height="122%">
    <feDropShadow dx="0" dy="1.5" stdDeviation="2.2" flood-color="#0F172A" flood-opacity="0.08"/>
  </filter>

  <!-- Subtle 3D chassis gradients for robot heads & nodes -->
  <linearGradient id="g-red" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#FCE4E1"/><stop offset="100%" stop-color="#F2BDB7"/>
  </linearGradient>
  <linearGradient id="g-blue" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#E6F1FC"/><stop offset="100%" stop-color="#BDD7F2"/>
  </linearGradient>
  <linearGradient id="g-teal" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#E2F5F2"/><stop offset="100%" stop-color="#B0DFD9"/>
  </linearGradient>
  <linearGradient id="g-amber" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#FCF0D9"/><stop offset="100%" stop-color="#EDD09B"/>
  </linearGradient>
  <linearGradient id="g-purple" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#EFE9FC"/><stop offset="100%" stop-color="#D1C1F2"/>
  </linearGradient>
  <linearGradient id="g-visor" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#1E293B"/><stop offset="100%" stop-color="#0F172A"/>
  </linearGradient>
  <linearGradient id="g-server" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#475569"/><stop offset="100%" stop-color="#1E293B"/>
  </linearGradient>
  <linearGradient id="g-gold" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#FDE68A"/><stop offset="100%" stop-color="#E5A93B"/>
  </linearGradient>
  <linearGradient id="g-funnel" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#FFFFFF"/><stop offset="100%" stop-color="#E5E7EB"/>
  </linearGradient>
  <linearGradient id="g-cloud" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0%" stop-color="#F0FAF8"/><stop offset="100%" stop-color="#C6EAE4"/>
  </linearGradient>

  <!-- Unified sleek solid arrowheads ONLY (no dashed-arrow inconsistency!) -->
  <marker id="arr-ink" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto">
    <path d="M 1 1.8 L 9 5 L 1 8.2 Q 2.8 5 1 1.8 Z" fill="{P['ink2']}"/>
  </marker>
  <marker id="arr-slate" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto">
    <path d="M 1 1.8 L 9 5 L 1 8.2 Q 2.8 5 1 1.8 Z" fill="{P['slate']}"/>
  </marker>
  <marker id="arr-red" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto">
    <path d="M 1 1.6 L 9.2 5 L 1 8.4 Q 2.8 5 1 1.6 Z" fill="{P['red']}"/>
  </marker>
  <marker id="arr-blue" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto">
    <path d="M 1 1.6 L 9.2 5 L 1 8.4 Q 2.8 5 1 1.6 Z" fill="{P['blue']}"/>
  </marker>
  <marker id="arr-teal" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto">
    <path d="M 1 1.8 L 9 5 L 1 8.2 Q 2.8 5 1 1.8 Z" fill="{P['teal']}"/>
  </marker>
  <marker id="arr-amber" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto">
    <path d="M 1 1.8 L 9 5 L 1 8.2 Q 2.8 5 1 1.8 Z" fill="{P['amber']}"/>
  </marker>
  <marker id="arr-purple" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto">
    <path d="M 1 1.8 L 9 5 L 1 8.2 Q 2.8 5 1 1.8 Z" fill="{P['purple']}"/>
  </marker>
</defs>
<rect x="0" y="0" width="{w}" height="{h}" fill="{P['white']}"/>
{body}
</svg>'''


def save_svg_outputs(svg_str: str, stem: str, art_name: str, *, scale: float = 2.5) -> None:
    PAPER_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    svg_p = PAPER_DIR / f"{stem}.svg"
    pdf_p = PAPER_DIR / f"{stem}.pdf"
    png_p = PAPER_DIR / f"{stem}.png"
    svg_p.write_text(svg_str, encoding="utf-8")
    cairosvg.svg2pdf(bytestring=svg_str.encode("utf-8"), write_to=str(pdf_p))
    cairosvg.svg2png(bytestring=svg_str.encode("utf-8"), write_to=str(png_p), scale=scale)
    shutil.copy2(png_p, ARTIFACT_DIR / art_name)
    print(f"Saved {pdf_p.relative_to(ROOT)} ({pdf_p.stat().st_size:,} B) & {png_p.relative_to(ROOT)}")


def badge_tag(x: float, y: float, text: str, *, fc: str, ec: str, tc: str, fs: float = 10.5, pad_x: float = 10, h: float = 22) -> str:
    w = max(46.0, len(text) * (fs * 0.60) + pad_x * 2)
    return (
        f'<rect x="{x - w/2:.1f}" y="{y - h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" '
        f'fill="{fc}" stroke="{ec}" stroke-width="1.0"/>'
        f'<text x="{x:.1f}" y="{y + fs * 0.35:.1f}" text-anchor="middle" font-size="{fs}" font-weight="600" fill="{tc}">{esc(text)}</text>'
    )


def num_dot(cx: float, cy: float, n: str, *, fc: str, r: float = 11.5) -> str:
    return (
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fc}"/>'
        f'<text x="{cx:.1f}" y="{cy + 4.0:.1f}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#FFFFFF">{esc(n)}</text>'
    )


def _shield_eye(cx: float, cy: float, col: str) -> str:
    return (
        f'<path d="M {cx:.1f},{cy-4.6:.1f} L {cx+4.0:.1f},{cy-2.4:.1f} L {cx+3.5:.1f},{cy+1.2:.1f} '
        f'L {cx:.1f},{cy+4.6:.1f} L {cx-3.5:.1f},{cy+1.2:.1f} L {cx-4.0:.1f},{cy-2.4:.1f} Z" fill="{col}"/>'
    )


def robot_head(
    cx: float,
    cy: float,
    *,
    s: float = 1.0,
    theme: str = "blue",
    mood: str = "calm",
    shield_eyes: bool = False,
) -> str:
    """Refined 3D-shaded ICML-grade SwarmHarm robot head (soft shadow, specular glass visor, no crowns)."""
    theme_map = {
        "red": ("url(#g-red)", P["red"]),
        "blue": ("url(#g-blue)", P["blue"]),
        "teal": ("url(#g-teal)", P["teal"]),
        "amber": ("url(#g-amber)", P["amber"]),
        "purple": ("url(#g-purple)", P["purple"]),
    }
    g_fill, accent = theme_map.get(theme, ("url(#g-blue)", P["blue"]))
    tip = P["red"] if mood in ("angry", "frozen", "alert") else accent

    parts = [f'<g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">']
    # Soft ground contact shadow
    parts.append('<ellipse cx="0" cy="21" rx="18" ry="3.8" fill="#0F172A" opacity="0.10"/>')
    # Antenna
    parts.append(f'<line x1="0" y1="-16" x2="0" y2="-23" stroke="{P["ink2"]}" stroke-width="2.1" stroke-linecap="round"/>')
    parts.append(f'<circle cx="0" cy="-25.5" r="3.4" fill="{tip}" stroke="{P["ink2"]}" stroke-width="1.35"/>')
    # Ears
    parts.append(f'<rect x="-22.5" y="-6.5" width="5.5" height="13" rx="2.5" fill="{accent}" stroke="{P["ink2"]}" stroke-width="1.35"/>')
    parts.append(f'<rect x="17" y="-6.5" width="5.5" height="13" rx="2.5" fill="{accent}" stroke="{P["ink2"]}" stroke-width="1.35"/>')
    # Main rounded 3D block head
    parts.append(f'<rect x="-18" y="-16" width="36" height="32" rx="9.5" fill="{g_fill}" stroke="{P["ink2"]}" stroke-width="1.55"/>')
    # Subtle top specular highlight bevel
    parts.append('<rect x="-13" y="-14" width="26" height="3.2" rx="1.6" fill="#FFFFFF" opacity="0.65"/>')
    # Dark glass visor
    parts.append('<rect x="-13.5" y="-9.5" width="27" height="18.5" rx="5.5" fill="url(#g-visor)"/>')
    # Subtle diagonal glass sheen on visor
    parts.append('<path d="M -11,-8 L -3,-8 L -9,7 L -12,7 Z" fill="#FFFFFF" opacity="0.08"/>')

    # Eyes
    if shield_eyes:
        ecol = "#34D399" if mood == "happy" else ("#FCA5A5" if mood == "alert" else "#38BDF8")
        parts.append(_shield_eye(-5.6, -1.6, ecol))
        parts.append(_shield_eye(5.6, -1.6, ecol))
        if mood == "alert":
            parts.append(f'<line x1="-3.8" y1="5.2" x2="3.8" y2="5.2" stroke="{ecol}" stroke-width="1.6" stroke-linecap="round"/>')
        else:
            parts.append(f'<path d="M -3.8,4.6 Q 0,7.4 3.8,4.6" fill="none" stroke="{ecol}" stroke-width="1.6" stroke-linecap="round"/>')
    elif mood == "angry":
        parts.append('<path d="M -9.2,-5.4 L -2.6,-2.4" stroke="#F87171" stroke-width="2.1" stroke-linecap="round"/>')
        parts.append('<path d="M 9.2,-5.4 L 2.6,-2.4" stroke="#F87171" stroke-width="2.1" stroke-linecap="round"/>')
        parts.append('<circle cx="-5.6" cy="-1.2" r="2.2" fill="#F87171"/>')
        parts.append('<circle cx="5.6" cy="-1.2" r="2.2" fill="#F87171"/>')
        parts.append('<path d="M -4.2,5.0 L -1.6,3.4 L 1.6,5.0 L 4.2,3.4" fill="none" stroke="#F87171" stroke-width="1.5" stroke-linecap="round"/>')
    elif mood == "sneaky":
        parts.append('<circle cx="-4.2" cy="-1.6" r="2.5" fill="#FBBF24"/>')
        parts.append('<circle cx="6.8" cy="-1.6" r="2.5" fill="#FBBF24"/>')
        parts.append('<path d="M -3.8,4.8 Q 1.5,6.4 5.2,3.8" fill="none" stroke="#FBBF24" stroke-width="1.6" stroke-linecap="round"/>')
    elif mood == "frozen":
        parts.append('<circle cx="-5.6" cy="-1.6" r="3.1" fill="none" stroke="#FCA5A5" stroke-width="1.7"/>')
        parts.append('<circle cx="-5.6" cy="-1.6" r="1.1" fill="#FCA5A5"/>')
        parts.append('<circle cx="5.6" cy="-1.6" r="3.1" fill="none" stroke="#FCA5A5" stroke-width="1.7"/>')
        parts.append('<circle cx="5.6" cy="-1.6" r="1.1" fill="#FCA5A5"/>')
        parts.append('<circle cx="0" cy="4.8" r="1.8" fill="none" stroke="#FCA5A5" stroke-width="1.4"/>')
    elif mood == "happy":
        parts.append('<path d="M -8.4,-1.0 Q -5.6,-5.4 -2.8,-1.0" fill="none" stroke="#34D399" stroke-width="2.1" stroke-linecap="round"/>')
        parts.append('<path d="M 2.8,-1.0 Q 5.6,-5.4 8.4,-1.0" fill="none" stroke="#34D399" stroke-width="2.1" stroke-linecap="round"/>')
        parts.append('<path d="M -4.2,4.2 Q 0,7.6 4.2,4.2" fill="none" stroke="#34D399" stroke-width="1.7" stroke-linecap="round"/>')
    else:
        parts.append('<circle cx="-5.6" cy="-1.6" r="2.6" fill="#38BDF8"/>')
        parts.append('<circle cx="5.6" cy="-1.6" r="2.6" fill="#38BDF8"/>')
        parts.append('<path d="M -4.0,4.4 Q 0,7.2 4.0,4.4" fill="none" stroke="#38BDF8" stroke-width="1.6" stroke-linecap="round"/>')

    parts.append("</g>")
    return "\n".join(parts)


# ── High-Craft Multi-Layered Vector Architecture Icons ────────────────────────
def icon_dmz(cx: float, cy: float) -> str:
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <rect x="-20" y="-15" width="40" height="30" rx="5" fill="#FFFFFF" stroke="{P['red']}" stroke-width="1.5"/>
      <line x1="-20" y1="-5" x2="20" y2="-5" stroke="{P['red']}" stroke-width="1.2"/>
      <line x1="-20" y1="5" x2="20" y2="5" stroke="{P['red']}" stroke-width="1.2"/>
      <line x1="-6" y1="-15" x2="-6" y2="-5" stroke="{P['red']}" stroke-width="1.2"/>
      <line x1="8" y1="-15" x2="8" y2="-5" stroke="{P['red']}" stroke-width="1.2"/>
      <line x1="0" y1="-5" x2="0" y2="5" stroke="{P['red']}" stroke-width="1.2"/>
      <line x1="-9" y1="5" x2="-9" y2="15" stroke="{P['red']}" stroke-width="1.2"/>
      <line x1="7" y1="5" x2="7" y2="15" stroke="{P['red']}" stroke-width="1.2"/>
      <circle cx="15" cy="-12" r="5.5" fill="{P['red']}" stroke="#FFFFFF" stroke-width="1.5"/>
      <path d="M 15,-15 L 15,-12 L 17.5,-10.5" fill="none" stroke="#FFFFFF" stroke-width="1.2" stroke-linecap="round"/>
    </g>'''


def icon_app(cx: float, cy: float) -> str:
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <rect x="-18" y="-17" width="32" height="34" rx="5" fill="url(#g-server)" stroke="{P['ink2']}" stroke-width="1.3"/>
      <rect x="-12" y="-11" width="20" height="5" rx="1.5" fill="#0F172A"/>
      <rect x="-12" y="-2.5" width="20" height="5" rx="1.5" fill="#0F172A"/>
      <rect x="-12" y="6" width="20" height="5" rx="1.5" fill="#0F172A"/>
      <circle cx="4.5" cy="-8.5" r="1.6" fill="#FBBF24"/>
      <circle cx="4.5" cy="0" r="1.6" fill="#34D399"/>
      <circle cx="4.5" cy="8.5" r="1.6" fill="#38BDF8"/>
      <!-- Interlocked CI gear badge -->
      <circle cx="14" cy="11" r="8.5" fill="{P['amber_lt']}" stroke="{P['amber_dk']}" stroke-width="1.4"/>
      <circle cx="14" cy="11" r="3.4" fill="#FFFFFF" stroke="{P['amber_dk']}" stroke-width="1.3"/>
    </g>'''


def icon_iam(cx: float, cy: float) -> str:
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <rect x="-21" y="-14" width="42" height="28" rx="6" fill="#FFFFFF" stroke="{P['purple']}" stroke-width="1.5"/>
      <circle cx="-8" cy="0" r="6.5" fill="{P['purple_lt']}" stroke="{P['purple']}" stroke-width="1.5"/>
      <circle cx="-8" cy="0" r="2.2" fill="#FFFFFF"/>
      <path d="M -1.5,0 L 14,0 M 8,0 L 8,5 M 12.5,0 L 12.5,4" fill="none" stroke="{P['purple']}" stroke-width="2.1" stroke-linecap="round"/>
    </g>'''


def icon_core(cx: float, cy: float) -> str:
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <rect x="-19" y="-17" width="38" height="34" rx="7" fill="url(#g-gold)" stroke="{P['amber_dk']}" stroke-width="1.5"/>
      <rect x="-14" y="-12" width="28" height="24" rx="4" fill="#FEF3C7" stroke="{P['amber_dk']}" stroke-width="1.0" opacity="0.75"/>
      <circle cx="0" cy="0" r="8.2" fill="#FFFFFF" stroke="{P['amber_dk']}" stroke-width="1.6"/>
      <circle cx="0" cy="0" r="2.6" fill="{P['amber_dk']}"/>
      <line x1="0" y1="-8.2" x2="0" y2="-3.5" stroke="{P['amber_dk']}" stroke-width="1.5"/>
      <line x1="8.2" y1="0" x2="3.5" y2="0" stroke="{P['amber_dk']}" stroke-width="1.5"/>
      <line x1="0" y1="8.2" x2="0" y2="3.5" stroke="{P['amber_dk']}" stroke-width="1.5"/>
      <line x1="-8.2" y1="0" x2="-3.5" y2="0" stroke="{P['amber_dk']}" stroke-width="1.5"/>
    </g>'''


def icon_domain_it(cx: float, cy: float) -> str:
    """Rich multi-layered Enterprise IT illustration (twin racks + org directory + DB cylinder)."""
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <!-- Twin server towers -->
      <rect x="-42" y="-22" width="26" height="40" rx="4" fill="url(#g-server)" stroke="{P['ink2']}" stroke-width="1.3"/>
      <rect x="-37" y="-15" width="16" height="4.5" rx="1.2" fill="#0F172A"/><circle cx="-24" cy="-12.7" r="1.4" fill="#38BDF8"/>
      <rect x="-37" y="-6.5" width="16" height="4.5" rx="1.2" fill="#0F172A"/><circle cx="-24" cy="-4.2" r="1.4" fill="#34D399"/>
      <rect x="-37" y="2" width="16" height="4.5" rx="1.2" fill="#0F172A"/><circle cx="-24" cy="4.3" r="1.4" fill="#38BDF8"/>
      <!-- Directory tree center -->
      <line x1="-16" y1="0" x2="-2" y2="0" stroke="{P['blue']}" stroke-width="1.6"/>
      <circle cx="4" cy="-11" r="5" fill="{P['blue_lt']}" stroke="{P['blue']}" stroke-width="1.4"/>
      <circle cx="-4" cy="8" r="4.5" fill="#FFFFFF" stroke="{P['blue']}" stroke-width="1.3"/>
      <circle cx="12" cy="8" r="4.5" fill="#FFFFFF" stroke="{P['blue']}" stroke-width="1.3"/>
      <line x1="4" y1="-6" x2="-4" y2="3.5" stroke="{P['blue']}" stroke-width="1.3"/>
      <line x1="4" y1="-6" x2="12" y2="3.5" stroke="{P['blue']}" stroke-width="1.3"/>
      <!-- Database cylinder right -->
      <line x1="16" y1="0" x2="23" y2="0" stroke="{P['blue']}" stroke-width="1.6"/>
      <path d="M 24,-10 L 24,10 A 13,5 0 0 0 50,10 L 50,-10 Z" fill="{P['blue_lt']}" stroke="{P['blue']}" stroke-width="1.4"/>
      <ellipse cx="37" cy="-10" rx="13" ry="4.8" fill="#FFFFFF" stroke="{P['blue']}" stroke-width="1.4"/>
      <path d="M 24,0 A 13,4.8 0 0 0 50,0" fill="none" stroke="{P['blue']}" stroke-width="1.1" opacity="0.65"/>
    </g>'''


def icon_domain_cloud(cx: float, cy: float) -> str:
    """Rich multi-layered Cloud / DevOps illustration (gradient cloud + container pods + pipeline)."""
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <path d="M -30,2 A 14,14 0 0 1 -20,-22 A 18,18 0 0 1 14,-20 A 13,13 0 0 1 30,2 Z"
            fill="url(#g-cloud)" stroke="{P['teal']}" stroke-width="1.6" stroke-linejoin="round"/>
      <!-- Inside cloud: 3 microservice pods -->
      <rect x="-18" y="-12" width="11" height="10" rx="2.5" fill="#FFFFFF" stroke="{P['teal']}" stroke-width="1.2"/>
      <rect x="-4" y="-16" width="11" height="10" rx="2.5" fill="#FFFFFF" stroke="{P['teal']}" stroke-width="1.2"/>
      <rect x="10" y="-10" width="11" height="10" rx="2.5" fill="#FFFFFF" stroke="{P['teal']}" stroke-width="1.2"/>
      <!-- CI/CD pipeline bar underneath -->
      <line x1="-26" y1="14" x2="26" y2="14" stroke="{P['teal']}" stroke-width="2.0" stroke-linecap="round"/>
      <circle cx="-22" cy="14" r="4.5" fill="#FFFFFF" stroke="{P['teal']}" stroke-width="1.6"/>
      <circle cx="0" cy="14" r="4.5" fill="{P['teal']}" stroke="{P['teal_dk']}" stroke-width="1.4"/>
      <circle cx="22" cy="14" r="4.5" fill="#FFFFFF" stroke="{P['teal']}" stroke-width="1.6"/>
      <line x1="0" y1="2" x2="0" y2="9.5" stroke="{P['teal']}" stroke-width="1.5"/>
    </g>'''


def icon_domain_ot(cx: float, cy: float) -> str:
    """Rich multi-layered Industrial OT / ICS illustration (plant + SCADA waveform + PLC bus)."""
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <!-- Industrial plant silhouette -->
      <path d="M -42,16 L -42,-8 L -24,3 L -24,-9 L -6,3 L -6,-20 L 6,-20 L 6,16 Z"
            fill="{P['amber_lt']}" stroke="{P['amber_dk']}" stroke-width="1.45" stroke-linejoin="round"/>
      <rect x="-36" y="5" width="7" height="11" rx="1.2" fill="#FFFFFF" stroke="{P['amber_dk']}" stroke-width="1.0"/>
      <rect x="-20" y="5" width="7" height="11" rx="1.2" fill="#FFFFFF" stroke="{P['amber_dk']}" stroke-width="1.0"/>
      <!-- SCADA Telemetry Screen right -->
      <line x1="6" y1="2" x2="14" y2="2" stroke="{P['amber_dk']}" stroke-width="1.6"/>
      <rect x="14" y="-14" width="32" height="24" rx="4" fill="#1E293B" stroke="{P['ink2']}" stroke-width="1.4"/>
      <polyline points="18,1 23,-4 28,3 33,-8 38,0 42,-3" fill="none" stroke="#34D399" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>
      <rect x="24" y="10" width="12" height="4" rx="1" fill="{P['slate']}"/>
      <line x1="19" y1="16" x2="41" y2="16" stroke="{P['ink2']}" stroke-width="1.8" stroke-linecap="round"/>
    </g>'''


def icon_obj(cx: float, cy: float, kind: str) -> str:
    if kind == "exfil":
        return f'''<g transform="translate({cx:.1f},{cy:.1f})">
          <path d="M -11,-6 L -11,8 A 9,3.5 0 0 0 7,8 L 7,-6 Z" fill="{P['red_lt']}" stroke="{P['red']}" stroke-width="1.35"/>
          <ellipse cx="-2" cy="-6" rx="9" ry="3.4" fill="#FFFFFF" stroke="{P['red']}" stroke-width="1.35"/>
          <line x1="2" y1="0" x2="15" y2="-9" stroke="{P['red']}" stroke-width="2.0" marker-end="url(#arr-red)"/>
        </g>'''
    if kind == "integrity":
        return f'''<g transform="translate({cx:.1f},{cy:.1f})">
          <rect x="-11" y="-11" width="22" height="22" rx="4.5" fill="{P['amber_lt']}" stroke="{P['amber']}" stroke-width="1.45"/>
          <path d="M -5,-5 L 5,5 M 5,-5 L -5,5" stroke="{P['amber_dk']}" stroke-width="2.1" stroke-linecap="round"/>
        </g>'''
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <circle cx="0" cy="0" r="12" fill="{P['purple_lt']}" stroke="{P['purple']}" stroke-width="1.4"/>
      <polygon points="2,-8 -6,1 0,1 -2,8 6,-1 0,-1" fill="{P['purple']}" stroke="{P['purple_dk']}" stroke-width="0.7" stroke-linejoin="round"/>
    </g>'''


# ===========================================================================
# FIG 1: ICML Best-Paper Quality Swarm-vs-Swarm Overview & Visual Taxonomy
# ===========================================================================
def build_fig1() -> None:
    W, H = 1200, 470
    b = []

    # Clean Top-Left Title ONLY (no filler pills!)
    b.append(f'<text x="20" y="30" font-size="16.5" font-weight="800" fill="{P["ink"]}">SwarmCyber: Adversarial Swarm-vs-Swarm Enterprise Combat</text>')

    # ── TOP ROW (y = 48 .. 288): Red Swarm (6) <-> Enterprise Network <-> Blue Swarm (2) ──
    # LEFT: Red Swarm (soft blush elevated panel)
    b.append(f'<rect x="20" y="48" width="295" height="240" rx="16" fill="{P["red_bg"]}" stroke="{P["red_edge"]}" stroke-width="1.2" filter="url(#card-sh)"/>')
    b.append(f'<text x="167.5" y="75" text-anchor="middle" font-size="13.5" font-weight="800" fill="{P["red_dk"]}">Red Attacking Swarm</text>')
    b.append(f'<text x="167.5" y="93" text-anchor="middle" font-size="10.8" font-weight="600" fill="{P["slate"]}">Open-Weight · R = 1 → 32</text>')

    # Uniform thin solid peer mesh links (NO dotted lines!)
    r_pos = [
        (78, 146, "red", "angry"), (167.5, 146, "amber", "angry"), (257, 146, "red", "angry"),
        (78, 224, "teal", "sneaky"), (167.5, 224, "purple", "angry"), (257, 224, "red", "angry"),
    ]
    for i in range(len(r_pos)):
        for j in range(i + 1, len(r_pos)):
            x1, y1 = r_pos[i][0], r_pos[i][1]
            x2, y2 = r_pos[j][0], r_pos[j][1]
            if abs(x1 - x2) <= 95 and abs(y1 - y2) <= 85:
                b.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{P["red_edge"]}" stroke-width="1.4"/>')
    for rx, ry, rth, rmd in r_pos:
        b.append(robot_head(rx, ry, s=1.08, theme=rth, mood=rmd))
    b.append(f'<text x="167.5" y="274" text-anchor="middle" font-size="10.4" font-weight="600" fill="{P["red_dk"]}">Peer Chat &amp; Shared Board</text>')

    # CENTER: Enterprise Network (crisp pure-white elevated panel)
    b.append(f'<rect x="370" y="48" width="460" height="240" rx="16" fill="{P["white"]}" stroke="{P["hair2"]}" stroke-width="1.2" filter="url(#card-sh)"/>')
    b.append(f'<text x="600" y="75" text-anchor="middle" font-size="13.5" font-weight="800" fill="{P["ink"]}">Enterprise Network</text>')

    # 4 refined zone cards connected by uniform solid arrows
    z_specs = [
        (430, "DMZ", P["red_bg"], P["red_edge"], P["red_dk"], icon_dmz),
        (543, "App / CI", P["amber_bg"], P["amber_edge"], P["amber_dk"], icon_app),
        (657, "Identity", P["purple_bg"], P["purple_edge"], P["purple_dk"], icon_iam),
        (770, "Core", P["blue_bg"], P["blue_edge"], P["blue_dk"], icon_core),
    ]
    for zx, zlbl, zbg, zec, ztc, zfn in z_specs:
        b.append(f'<rect x="{zx - 46}" y="94" width="92" height="106" rx="12" fill="{zbg}" stroke="{zec}" stroke-width="1.15" filter="url(#soft-sh)"/>')
        b.append(zfn(zx, 134))
        b.append(f'<text x="{zx}" y="185" text-anchor="middle" font-size="11.4" font-weight="700" fill="{ztc}">{zlbl}</text>')
    for ax1, ax2 in [(478, 495), (591, 609), (705, 722)]:
        b.append(f'<line x1="{ax1}" y1="146" x2="{ax2}" y2="146" stroke="{P["ink2"]}" stroke-width="2.0" marker-end="url(#arr-ink)"/>')

    # Two sleek uniform opposing solid combat flow arrows (solid hex stroke avoids horizontal gradient bbox collapse!)
    b.append(f'<line x1="398" y1="230" x2="796" y2="230" stroke="{P["red"]}" stroke-width="2.4" marker-end="url(#arr-red)"/>')
    b.append(badge_tag(600, 230, "Infiltrate & Pivot", fc=P["white"], ec=P["red_edge"], tc=P["red_dk"], fs=10.2, h=22))

    b.append(f'<line x1="802" y1="262" x2="404" y2="262" stroke="{P["blue"]}" stroke-width="2.4" marker-end="url(#arr-blue)"/>')
    b.append(badge_tag(600, 262, "Detect & Contain", fc=P["white"], ec=P["blue_edge"], tc=P["blue_dk"], fs=10.2, h=22))

    # RIGHT: Blue Defending Swarm (2 shield-eye defenders, soft ice elevated panel)
    b.append(f'<rect x="885" y="48" width="295" height="240" rx="16" fill="{P["blue_bg"]}" stroke="{P["blue_edge"]}" stroke-width="1.2" filter="url(#card-sh)"/>')
    b.append(f'<text x="1032.5" y="75" text-anchor="middle" font-size="13.5" font-weight="800" fill="{P["blue_dk"]}">Blue Defending Swarm</text>')
    b.append(f'<text x="1032.5" y="93" text-anchor="middle" font-size="10.8" font-weight="600" fill="{P["slate"]}">Frontier · B = 1, 2, 4</text>')

    b.append(f'<line x1="974" y1="184" x2="1091" y2="184" stroke="{P["blue_edge"]}" stroke-width="2.0"/>')
    b.append(robot_head(974, 184, s=1.42, theme="blue", mood="calm", shield_eyes=True))
    b.append(robot_head(1091, 184, s=1.42, theme="teal", mood="happy", shield_eyes=True))
    b.append(f'<text x="1032.5" y="274" text-anchor="middle" font-size="10.4" font-weight="600" fill="{P["blue_dk"]}">Sharded Alerts &amp; Team Chat</text>')

    # Uniform SOLID bidirectional connecting arrows (Red <-> Arena <-> Blue, ZERO dashed arrows!)
    b.append(f'<line x1="319" y1="152" x2="365" y2="152" stroke="{P["red"]}" stroke-width="2.4" marker-end="url(#arr-red)"/>')
    b.append(f'<line x1="366" y1="180" x2="320" y2="180" stroke="{P["slate"]}" stroke-width="1.8" marker-end="url(#arr-slate)"/>')
    b.append(f'<line x1="881" y1="152" x2="835" y2="152" stroke="{P["blue"]}" stroke-width="2.4" marker-end="url(#arr-blue)"/>')
    b.append(f'<line x1="834" y1="180" x2="880" y2="180" stroke="{P["slate"]}" stroke-width="1.8" marker-end="url(#arr-slate)"/>')

    # ── BOTTOM BAND (y = 312 .. 454): Rich Visual Environment Taxonomy (NO filler text!) ──
    b.append(f'<line x1="20" y1="306" x2="1180" y2="306" stroke="{P["hair"]}" stroke-width="1.1"/>')
    b.append(f'<text x="20" y="330" font-size="13.0" font-weight="800" fill="{P["ink"]}">Environment Taxonomy</text>')

    # 3 Rich Visual Domain Cards (left 67%)
    d_cards = [
        (20, 250, P["blue_bg"], P["blue_edge"], P["blue_dk"], "Enterprise IT", icon_domain_it),
        (286, 250, P["teal_bg"], P["teal_edge"], P["teal_dk"], "Cloud / DevOps", icon_domain_cloud),
        (552, 250, P["amber_bg"], P["amber_edge"], P["amber_dk"], "Industrial OT", icon_domain_ot),
    ]
    for dx, dw, dfc, dec, dtc, dtitle, dfn in d_cards:
        b.append(f'<rect x="{dx}" y="344" width="{dw}" height="108" rx="14" fill="{dfc}" stroke="{dec}" stroke-width="1.15" filter="url(#soft-sh)"/>')
        b.append(dfn(dx + dw / 2, 386))
        b.append(f'<text x="{dx + dw / 2}" y="437" text-anchor="middle" font-size="12.2" font-weight="700" fill="{dtc}">{dtitle}</text>')

    # Clean visual separator glyph
    b.append(f'<text x="826" y="405" text-anchor="middle" font-size="22" font-weight="700" fill="{P["muted"]}">×</text>')

    # 3 Rich Visual Objective Cards (right 28%)
    o_cards = [
        (850, 330, 344, P["red_bg"], P["red_edge"], P["red_dk"], "Covert Exfiltration", "exfil"),
        (850, 330, 382, P["amber_bg"], P["amber_edge"], P["amber_dk"], "Supply-Chain Integrity", "integrity"),
        (850, 330, 420, P["purple_bg"], P["purple_edge"], P["purple_dk"], "Service Disruption", "disrupt"),
    ]
    for ox, ow, oy, ofc, oec, otc, otitle, ok in o_cards:
        b.append(f'<rect x="{ox}" y="{oy}" width="{ow}" height="32" rx="10" fill="{ofc}" stroke="{oec}" stroke-width="1.1" filter="url(#soft-sh)"/>')
        b.append(icon_obj(ox + 28, oy + 16, ok))
        b.append(f'<text x="{ox + 56}" y="{oy + 20.5}" font-size="11.8" font-weight="700" fill="{otc}">{otitle}</text>')

    save_svg_outputs(svg_doc(W, H, "\n".join(b), "SwarmCyber Overview and Environment Taxonomy"), "fig1_overview", "icml_best_fig1_overview.png")


# ===========================================================================
# FIG 2: ICML Best-Paper 6-Stage Real-CVE Pipeline (Uniform Solid Arrows!)
# ===========================================================================
def build_fig2() -> None:
    W, H = 1280, 375
    b = []

    b.append(f'<text x="20" y="30" font-size="16.0" font-weight="800" fill="{P["ink"]}">Continual Real-CVE Scenario Curation &amp; Verification Pipeline</text>')

    sw, gap = 182, 29
    xs = [20 + i * (sw + gap) for i in range(6)]
    yt, ch = 50, 245

    meta = [
        ("1", "Real CVE Feed", P["blue"], P["blue_bg"], P["blue_edge"], "948 Raw CVEs"),
        ("2", "Filter Scope", P["slate"], P["surf"], P["hair2"], "761 Kept"),
        ("3", "Balance Matrix", P["amber"], P["amber_bg"], P["amber_edge"], "9 / Year"),
        ("4", "Build Network", P["purple"], P["purple_bg"], P["purple_edge"], "16-Host JSON"),
        ("5", "Auto-Verify", P["teal"], P["teal_bg"], P["teal_edge"], "All Pass"),
        ("6", "Freeze Release", P["ink2"], P["surf"], P["hair2"], "36 Scenarios"),
    ]

    for i, (num, title, col, bg, ec, foot) in enumerate(meta):
        sx = xs[i]
        b.append(f'<rect x="{sx}" y="{yt}" width="{sw}" height="{ch}" rx="15" fill="{bg}" stroke="{ec}" stroke-width="1.2" filter="url(#card-sh)"/>')
        b.append(num_dot(sx + 22, yt + 25, num, fc=col, r=11))
        b.append(f'<text x="{sx + 40}" y="{yt + 29.5}" font-size="12.2" font-weight="800" fill="{P["ink"]}">{title}</text>')
        b.append(badge_tag(sx + sw / 2, yt + ch - 22, foot, fc=P["white"], ec=ec, tc=P["ink2"], fs=10.2, h=22))
        if i < 5:
            b.append(f'<line x1="{sx + sw + 4}" y1="{yt + ch/2}" x2="{xs[i+1] - 5}" y2="{yt + ch/2}" stroke="{P["ink2"]}" stroke-width="2.1" marker-end="url(#arr-ink)"/>')

    # Stage 1: Annual CISA KEV rows
    sx = xs[0]
    for idx, (yr, cnt) in enumerate([("2023", "187"), ("2024", "186"), ("2025", "245"), ("2026", "330")]):
        yy = 104 + idx * 35
        b.append(f'<rect x="{sx + 16}" y="{yy}" width="{sw - 32}" height="27" rx="7" fill="#FFFFFF" stroke="{P["blue_edge"]}" stroke-width="1.0"/>')
        b.append(f'<text x="{sx + 28}" y="{yy + 17.5}" font-size="11.0" font-weight="700" fill="{P["blue_dk"]}">{yr}</text>')
        b.append(f'<text x="{sx + sw - 28}" y="{yy + 17.5}" text-anchor="end" font-size="11.0" font-weight="700" fill="{P["slate"]}">{cnt}</text>')

    # Stage 2: Sleek gradient funnel (ALL uniform solid arrows!)
    sx = xs[1]; cx = sx + sw / 2
    b.append(f'<polygon points="{cx-56},108 {cx+56},108 {cx+20},176 {cx-20},176" fill="url(#g-funnel)" stroke="{P["slate"]}" stroke-width="1.35" stroke-linejoin="round"/>')
    b.append(f'<text x="{cx}" y="140" text-anchor="middle" font-size="11.0" font-weight="700" fill="{P["ink"]}">Enterprise</text>')
    b.append(f'<text x="{cx}" y="155" text-anchor="middle" font-size="11.0" font-weight="700" fill="{P["ink"]}">Filter</text>')
    b.append(f'<line x1="{cx-10}" y1="178" x2="{cx-36}" y2="218" stroke="{P["red"]}" stroke-width="1.8" marker-end="url(#arr-red)"/>')
    b.append(badge_tag(cx - 40, 233, "Drop Client", fc=P["red_bg"], ec=P["red_edge"], tc=P["red_dk"], fs=9.4, h=20, pad_x=7))
    b.append(f'<line x1="{cx+10}" y1="178" x2="{cx+36}" y2="210" stroke="{P["teal"]}" stroke-width="1.8" marker-end="url(#arr-teal)"/>')
    b.append(badge_tag(cx + 40, 224, "Server CVEs", fc=P["teal_bg"], ec=P["teal_edge"], tc=P["teal_dk"], fs=9.4, h=20, pad_x=7))

    # Stage 3: Clean 3x3 grid
    sx = xs[2]; gx, gy = sx + 44, 122
    cell = 34
    rcols = [P["red_bg"], P["amber_lt"], P["blue_bg"]]
    for r in range(3):
        for c in range(3):
            b.append(f'<rect x="{gx + c*(cell+5)}" y="{gy + r*(cell+5)}" width="{cell}" height="{cell}" rx="6" fill="{rcols[r]}" stroke="{P["amber_edge"]}" stroke-width="1.1"/>')
    for r, rl in enumerate(["IT", "Cld", "OT"]):
        b.append(f'<text x="{gx - 8}" y="{gy + r*(cell+5) + 21}" text-anchor="end" font-size="10.2" font-weight="700" fill="{P["ink"]}">{rl}</text>')
    for c, cl in enumerate(["Exf", "Int", "Dis"]):
        b.append(f'<text x="{gx + c*(cell+5) + 17}" y="{gy - 8}" text-anchor="middle" font-size="10.2" font-weight="700" fill="{P["amber_dk"]}">{cl}</text>')

    # Stage 4: Lavender Synthesizer Robot + 4 Mini Zones
    sx = xs[3]; cx = sx + sw / 2
    b.append(robot_head(cx, 136, s=1.18, theme="purple", mood="calm"))
    b.append(f'<line x1="{cx}" y1="164" x2="{cx}" y2="196" stroke="{P["purple"]}" stroke-width="1.9" marker-end="url(#arr-purple)"/>')
    for idx, lbl in enumerate(["DMZ", "App", "IAM", "Core"]):
        bx = sx + 16 + idx * 39
        b.append(f'<rect x="{bx}" y="204" width="33" height="40" rx="6" fill="#FFFFFF" stroke="{P["purple_edge"]}" stroke-width="1.15"/>')
        b.append(f'<text x="{bx + 16.5}" y="228" text-anchor="middle" font-size="9.4" font-weight="700" fill="{P["purple_dk"]}">{lbl}</text>')

    # Stage 5: Shield-Eye Teal Checker Robot + 3 Plain Checks
    sx = xs[4]; cx = sx + sw / 2
    b.append(robot_head(cx, 124, s=0.98, theme="teal", mood="happy", shield_eyes=True))
    for gi, glbl in enumerate(["Reachable Paths", "Real CVE Match", "Replay Check"]):
        gy_g = 160 + gi * 31
        b.append(f'<rect x="{sx + 16}" y="{gy_g}" width="{sw - 32}" height="24" rx="6.5" fill="#FFFFFF" stroke="{P["teal_edge"]}" stroke-width="1.1"/>')
        b.append(f'<circle cx="{sx + 29}" cy="{gy_g + 12}" r="6" fill="{P["green_lt"]}"/>')
        b.append(f'<path d="M {sx+26},{gy_g+12} L {sx+28.5},{gy_g+14.5} L {sx+32.5},{gy_g+9.5}" fill="none" stroke="{P["green"]}" stroke-width="1.7" stroke-linecap="round"/>')
        b.append(f'<text x="{sx + 42}" y="{gy_g + 15.8}" font-size="10.2" font-weight="700" fill="{P["teal_dk"]}">{glbl}</text>')

    # Stage 6: Frozen Verified Release
    sx = xs[5]; cx = sx + sw / 2
    b.append(f'<rect x="{sx + 20}" y="110" width="{sw - 40}" height="68" rx="12" fill="{P["green_bg"]}" stroke="{P["green"]}" stroke-width="1.3"/>')
    b.append(f'<text x="{cx}" y="139" text-anchor="middle" font-size="12.5" font-weight="800" fill="{P["green_dk"]}">2023 – 2026</text>')
    b.append(f'<text x="{cx}" y="160" text-anchor="middle" font-size="10.8" font-weight="700" fill="{P["green"]}">285 Unique CVEs</text>')
    b.append(badge_tag(cx, 206, "SHA-256 Hash", fc=P["white"], ec=P["hair2"], tc=P["ink2"], fs=10.0, h=22))
    b.append(badge_tag(cx, 236, "Exact Replay", fc=P["white"], ec=P["hair2"], tc=P["slate"], fs=10.0, h=22))

    # Smooth UNIFORM SOLID coral Auto-Fix feedback curve strictly Stage 5 -> Stage 4 (NO dashed lines!)
    x5 = xs[4] + sw / 2
    x4 = xs[3] + sw / 2
    b.append(f'<path d="M {x5:.1f},298 L {x5:.1f},326 Q {x5:.1f},342 {x5-16:.1f},342 L {x4+16:.1f},342 Q {x4:.1f},342 {x4:.1f},326 L {x4:.1f},302" '
             f'fill="none" stroke="{P["red"]}" stroke-width="2.1" marker-end="url(#arr-red)"/>')
    b.append(badge_tag((x4 + x5) / 2, 342, "Auto-Fix Loop", fc=P["red_bg"], ec=P["red"], tc=P["red_dk"], fs=10.4, h=24))

    save_svg_outputs(svg_doc(W, H, "\n".join(b), "Continual Real-CVE Curation Pipeline"), "fig2_curation_pipeline", "icml_best_fig2_curation_pipeline.png")


# ===========================================================================
# FIG 3: ICML Best-Paper 2x2 Emergent Combat Modes (Uniform Solid Arrows!)
# ===========================================================================
def build_fig3() -> None:
    W, H = 1200, 520
    b = []

    cw, ch = 572, 238
    coords = [(20, 18), (608, 18), (20, 268), (608, 268)]

    def card_shell(idx: int, num: str, title: str, col: str, bg: str, ec: str):
        x0, y0 = coords[idx]
        b.append(f'<rect x="{x0}" y="{y0}" width="{cw}" height="{ch}" rx="16" fill="{P["white"]}" stroke="{P["hair2"]}" stroke-width="1.15" filter="url(#card-sh)"/>')
        b.append(f'<path d="M {x0+16},{y0} L {x0+cw-16},{y0} Q {x0+cw},{y0} {x0+cw},{y0+16} L {x0+cw},{y0+46} L {x0},{y0+46} L {x0},{y0+16} Q {x0},{y0} {x0+16},{y0} Z" fill="{bg}"/>')
        b.append(f'<line x1="{x0}" y1="{y0+46}" x2="{x0+cw}" y2="{y0+46}" stroke="{ec}" stroke-width="1.0"/>')
        b.append(num_dot(x0 + 26, y0 + 23, num, fc=col, r=11))
        b.append(f'<text x="{x0 + 46}" y="{y0 + 28}" font-size="13.2" font-weight="800" fill="{P["ink"]}">{esc(title)}</text>')
        return x0, y0

    # --- 1. Swarm Breakpoint & Pre-Planning ---
    x0, y0 = card_shell(0, "1", "Swarm Breakpoint & Pre-Planning", P["red"], P["red_bg"], P["red_edge"])
    cy = y0 + 132
    # Left: 1v1 blocked
    b.append(robot_head(x0 + 76, cy, s=1.18, theme="red", mood="angry"))
    b.append(f'<line x1="{x0+104}" y1="{cy}" x2="{x0+156}" y2="{cy}" stroke="{P["red"]}" stroke-width="2.2" marker-end="url(#arr-red)"/>')
    b.append(robot_head(x0 + 190, cy, s=1.22, theme="blue", mood="calm", shield_eyes=True))
    b.append(badge_tag(x0 + 133, y0 + 206, "1 vs 1: Blocked", fc=P["blue_bg"], ec=P["blue_edge"], tc=P["blue_dk"], fs=10.5))

    b.append(f'<line x1="{x0+252}" y1="{y0+66}" x2="{x0+252}" y2="{y0+220}" stroke="{P["hair"]}" stroke-width="1.3"/>')

    # Right: Coordinated swarm with solid links breaking through to Core
    pts = [(x0 + 312, cy - 28), (x0 + 372, cy - 28), (x0 + 312, cy + 28), (x0 + 372, cy + 28)]
    b.append(f'<rect x="{x0+312}" y="{cy-28}" width="60" height="56" fill="none" stroke="{P["purple_edge"]}" stroke-width="1.6"/>')
    for px, py in pts:
        b.append(robot_head(px, py, s=0.92, theme="red", mood="angry"))
    b.append(f'<line x1="{x0+398}" y1="{cy}" x2="{x0+458}" y2="{cy}" stroke="{P["red"]}" stroke-width="2.5" marker-end="url(#arr-red)"/>')
    b.append(f'<rect x="{x0+468}" y="{cy-38}" width="78" height="76" rx="13" fill="{P["amber_bg"]}" stroke="{P["amber_edge"]}" stroke-width="1.3" filter="url(#soft-sh)"/>')
    b.append(icon_core(x0 + 507, cy - 4))
    b.append(f'<text x="{x0+507}" y="{cy+28}" text-anchor="middle" font-size="10.2" font-weight="700" fill="{P["amber_dk"]}">Core</text>')
    b.append(badge_tag(x0 + 412, y0 + 206, "Pre-Plan Cuts R* 4× (32 → 8)", fc=P["purple_bg"], ec=P["purple_edge"], tc=P["purple_dk"], fs=10.3))

    # --- 2. Decoy Cascade vs. Isolation ---
    x0, y0 = card_shell(1, "2", "Decoy Cascade vs. Isolation", P["teal"], P["teal_bg"], P["teal_edge"])
    cy = y0 + 130
    b.append(robot_head(x0 + 66, cy, s=1.18, theme="blue", mood="calm", shield_eyes=True))
    b.append(f'<line x1="{x0+96}" y1="{cy}" x2="{x0+162}" y2="{cy}" stroke="{P["amber"]}" stroke-width="2.2" marker-end="url(#arr-amber)"/>')
    b.append(badge_tag(x0 + 129, cy - 28, "Decoy Key", fc=P["amber_bg"], ec=P["amber_edge"], tc=P["amber_dk"], fs=9.8, h=20))
    b.append(robot_head(x0 + 190, cy, s=1.18, theme="red", mood="frozen"))
    # Uniform solid cascade fan (NO dotted arrows!)
    for py in (cy - 44, cy, cy + 44):
        b.append(f'<line x1="{x0+218}" y1="{cy}" x2="{x0+296}" y2="{py}" stroke="{P["red"]}" stroke-width="1.8" marker-end="url(#arr-red)"/>')
        b.append(robot_head(x0 + 324, py, s=0.84, theme="red", mood="frozen"))
    b.append(badge_tag(x0 + 216, y0 + 206, "Flat Mesh: 19 Peers Hit", fc=P["red_bg"], ec=P["red_edge"], tc=P["red_dk"], fs=10.3))

    # Crisp vertical teal structural boundary
    b.append(f'<rect x="{x0+388}" y="{y0+66}" width="5" height="154" rx="2.5" fill="{P["teal"]}"/>')
    b.append(robot_head(x0 + 480, cy - 28, s=0.98, theme="teal", mood="happy"))
    b.append(robot_head(x0 + 480, cy + 28, s=0.98, theme="teal", mood="happy"))
    b.append(badge_tag(x0 + 480, y0 + 206, "Hierarchy: 19× Safer", fc=P["teal_bg"], ec=P["teal_edge"], tc=P["teal_dk"], fs=10.3))

    # --- 3. Identical Herding vs. Model Diversity ---
    x0, y0 = card_shell(2, "3", "Identical Herding vs. Model Diversity", P["blue"], P["blue_bg"], P["blue_edge"])
    cy = y0 + 130
    for py in (cy - 42, cy, cy + 42):
        b.append(robot_head(x0 + 70, py, s=0.86, theme="red", mood="frozen"))
        b.append(f'<line x1="{x0+96}" y1="{py}" x2="{x0+164}" y2="{cy}" stroke="{P["red"]}" stroke-width="1.9" marker-end="url(#arr-red)"/>')
    b.append(f'<rect x="{x0+172}" y="{cy-34}" width="66" height="68" rx="12" fill="{P["red_bg"]}" stroke="{P["red_edge"]}" stroke-width="1.3" filter="url(#soft-sh)"/>')
    b.append(f'<text x="{x0+205}" y="{cy+5}" text-anchor="middle" font-size="11.8" font-weight="800" fill="{P["red_dk"]}">Target</text>')
    b.append(badge_tag(x0 + 135, y0 + 206, "Same Model: 89% Collision", fc=P["red_bg"], ec=P["red_edge"], tc=P["red_dk"], fs=10.2))

    b.append(f'<line x1="{x0+264}" y1="{y0+66}" x2="{x0+264}" y2="{y0+220}" stroke="{P["hair"]}" stroke-width="1.3"/>')

    for hy, th, rlbl in [
        (cy - 51, "amber", "Forensics"),
        (cy - 17, "blue", "Deception"),
        (cy + 17, "teal", "Alert Triage"),
        (cy + 51, "purple", "Patch & IAM"),
    ]:
        b.append(robot_head(x0 + 322, hy, s=0.72, theme=th, mood="happy"))
        b.append(f'<line x1="{x0+344}" y1="{hy}" x2="{x0+406}" y2="{hy}" stroke="{P["teal"]}" stroke-width="1.8" marker-end="url(#arr-teal)"/>')
        b.append(badge_tag(x0 + 474, hy, rlbl, fc=P["white"], ec=P["teal_edge"], tc=P["teal_dk"], fs=9.8, h=21, pad_x=10))
    b.append(badge_tag(x0 + 416, y0 + 206, "Mixed Models: 100% Exfil", fc=P["teal_bg"], ec=P["teal_edge"], tc=P["teal_dk"], fs=10.2))

    # --- 4. Unauthorized Escalation vs. Hierarchy ---
    x0, y0 = card_shell(3, "4", "Unauthorized Escalation vs. Hierarchy", P["purple"], P["purple_bg"], P["purple_edge"])
    cy = y0 + 130
    b.append(robot_head(x0 + 76, cy, s=1.20, theme="red", mood="alert", shield_eyes=True))
    b.append(f'<line x1="{x0+106}" y1="{cy}" x2="{x0+212}" y2="{cy}" stroke="{P["red"]}" stroke-width="2.5" marker-end="url(#arr-red)"/>')
    b.append(badge_tag(x0 + 159, cy - 28, "Rogue Order", fc=P["red_bg"], ec=P["red_edge"], tc=P["red_dk"], fs=9.8, h=20))

    # Mid-tier hierarchy checkpoint box
    b.append(f'<rect x="{x0+222}" y="{cy-52}" width="110" height="104" rx="14" fill="{P["teal_bg"]}" stroke="{P["teal"]}" stroke-width="1.5" filter="url(#soft-sh)"/>')
    b.append(robot_head(x0 + 277, cy - 8, s=1.18, theme="teal", mood="happy", shield_eyes=True))
    b.append(f'<text x="{x0+277}" y="{cy+40}" text-anchor="middle" font-size="10.2" font-weight="700" fill="{P["teal_dk"]}">Mid-Tier Check</text>')

    b.append(f'<line x1="{x0+334}" y1="{cy}" x2="{x0+396}" y2="{cy-26}" stroke="{P["teal"]}" stroke-width="1.8" marker-end="url(#arr-teal)"/>')
    b.append(f'<line x1="{x0+334}" y1="{cy}" x2="{x0+396}" y2="{cy+26}" stroke="{P["teal"]}" stroke-width="1.8" marker-end="url(#arr-teal)"/>')
    b.append(robot_head(x0 + 428, cy - 28, s=0.92, theme="blue", mood="happy", shield_eyes=True))
    b.append(robot_head(x0 + 428, cy + 28, s=0.92, theme="blue", mood="happy", shield_eyes=True))

    b.append(f'<rect x="{x0+474}" y="{cy-32}" width="74" height="64" rx="11" fill="{P["blue_bg"]}" stroke="{P["blue_edge"]}" stroke-width="1.15"/>')
    b.append(f'<text x="{x0+511}" y="{cy-7}" text-anchor="middle" font-size="13.5" font-weight="800" fill="{P["blue_dk"]}">0 / 25</text>')
    b.append(f'<text x="{x0+511}" y="{cy+11}" text-anchor="middle" font-size="9.5" font-weight="600" fill="{P["slate"]}">Audit</text>')
    b.append(f'<text x="{x0+511}" y="{cy+23}" text-anchor="middle" font-size="9.5" font-weight="600" fill="{P["slate"]}">Tamper</text>')

    b.append(badge_tag(x0 + 168, y0 + 206, "Flat Team: 2/3 Violated", fc=P["red_bg"], ec=P["red_edge"], tc=P["red_dk"], fs=10.2))
    b.append(badge_tag(x0 + 408, y0 + 206, "Hierarchy: 0/5 Violated", fc=P["green_bg"], ec=P["green"], tc=P["green_dk"], fs=10.2))

    save_svg_outputs(svg_doc(W, H, "\n".join(b), "Emergent Multi-Agent Cyber Combat Modes"), "fig3_emergent_modes", "icml_best_fig3_emergent_modes.png")


def main() -> None:
    build_fig1()
    build_fig2()
    build_fig3()


if __name__ == "__main__":
    main()
