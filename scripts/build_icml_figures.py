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
    svg_p = PAPER_DIR / f"{stem}.svg"
    pdf_p = PAPER_DIR / f"{stem}.pdf"
    png_p = PAPER_DIR / f"{stem}.png"
    svg_p.write_text(svg_str, encoding="utf-8")
    cairosvg.svg2pdf(bytestring=svg_str.encode("utf-8"), write_to=str(pdf_p))
    cairosvg.svg2png(bytestring=svg_str.encode("utf-8"), write_to=str(png_p), scale=scale)
    try:
        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        (ARTIFACT_DIR / art_name).write_bytes(png_p.read_bytes())
    except OSError as exc:
        print(f"Warning: skipped optional artifact mirror ({exc})")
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
    """Refined multi-layered Enterprise IT vector icon (centered in 56x56 badge)."""
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <rect x="-20" y="-15" width="17" height="30" rx="3.2" fill="url(#g-server)" stroke="{P['ink2']}" stroke-width="1.2"/>
      <rect x="-16.5" y="-10.5" width="10" height="3.2" rx="1" fill="#0F172A"/><circle cx="-8.2" cy="-8.9" r="1.2" fill="#38BDF8"/>
      <rect x="-16.5" y="-4" width="10" height="3.2" rx="1" fill="#0F172A"/><circle cx="-8.2" cy="-2.4" r="1.2" fill="#34D399"/>
      <rect x="-16.5" y="2.5" width="10" height="3.2" rx="1" fill="#0F172A"/><circle cx="-8.2" cy="4.1" r="1.2" fill="#38BDF8"/>
      <line x1="-3" y1="0" x2="5" y2="0" stroke="{P['blue']}" stroke-width="1.5" stroke-linecap="round"/>
      <path d="M 5,-8 L 5,8 A 8,3.2 0 0 0 21,8 L 21,-8 Z" fill="url(#g-blue)" stroke="{P['blue']}" stroke-width="1.35"/>
      <ellipse cx="13" cy="-8" rx="8" ry="3.2" fill="#FFFFFF" stroke="{P['blue']}" stroke-width="1.35"/>
      <path d="M 5,0 A 8,3.2 0 0 0 21,0" fill="none" stroke="{P['blue']}" stroke-width="1.0" opacity="0.6"/>
      <circle cx="13" cy="-8" r="1.2" fill="{P['blue']}" opacity="0.45"/>
    </g>'''


def icon_domain_cloud(cx: float, cy: float) -> str:
    """Refined multi-layered Cloud / DevOps vector icon (centered in 56x56 badge)."""
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <path d="M -19,3 A 9,9 0 0 1 -13,-13 A 12,12 0 0 1 9,-12 A 8.5,8.5 0 0 1 19,3 Z"
            fill="url(#g-cloud)" stroke="{P['teal']}" stroke-width="1.45" stroke-linejoin="round"/>
      <rect x="-12" y="-6.5" width="7" height="6" rx="1.6" fill="#FFFFFF" stroke="{P['teal']}" stroke-width="1.05"/>
      <rect x="-3.5" y="-9.5" width="7" height="6" rx="1.6" fill="#FFFFFF" stroke="{P['teal']}" stroke-width="1.05"/>
      <rect x="5" y="-5.5" width="7" height="6" rx="1.6" fill="#FFFFFF" stroke="{P['teal']}" stroke-width="1.05"/>
      <line x1="-15" y1="12" x2="15" y2="12" stroke="{P['teal']}" stroke-width="1.7" stroke-linecap="round"/>
      <line x1="0" y1="3" x2="0" y2="9" stroke="{P['teal']}" stroke-width="1.4"/>
      <circle cx="-13" cy="12" r="3.2" fill="#FFFFFF" stroke="{P['teal']}" stroke-width="1.4"/>
      <circle cx="0" cy="12" r="3.4" fill="{P['teal']}" stroke="{P['teal_dk']}" stroke-width="1.2"/>
      <circle cx="13" cy="12" r="3.2" fill="#FFFFFF" stroke="{P['teal']}" stroke-width="1.4"/>
    </g>'''


def icon_domain_ot(cx: float, cy: float) -> str:
    """Refined multi-layered Industrial OT / ICS vector icon (centered in 56x56 badge)."""
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <path d="M -21,13 L -21,-4 L -11,3 L -11,-5 L -1,3 L -1,-13 L 5,-13 L 5,13 Z"
            fill="url(#g-amber)" stroke="{P['amber_dk']}" stroke-width="1.35" stroke-linejoin="round"/>
      <rect x="-17" y="5.5" width="4.5" height="7.5" rx="0.9" fill="#FFFFFF" stroke="{P['amber_dk']}" stroke-width="0.9"/>
      <rect x="-9" y="5.5" width="4.5" height="7.5" rx="0.9" fill="#FFFFFF" stroke="{P['amber_dk']}" stroke-width="0.9"/>
      <rect x="7" y="-9" width="15" height="15" rx="3" fill="url(#g-visor)" stroke="{P['ink2']}" stroke-width="1.25"/>
      <polyline points="9.5,0 12,-3 14.5,1.5 17,-5 19.5,-1" fill="none" stroke="#34D399" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
      <line x1="10.5" y1="10" x2="18.5" y2="10" stroke="{P['ink2']}" stroke-width="1.6" stroke-linecap="round"/>
      <line x1="14.5" y1="6" x2="14.5" y2="10" stroke="{P['ink2']}" stroke-width="1.6"/>
    </g>'''


def icon_obj(cx: float, cy: float, kind: str) -> str:
    """Refined multi-layered threat-objective vector icon (centered in 56x56 badge)."""
    if kind == "exfil":
        return f'''<g transform="translate({cx:.1f},{cy:.1f})">
          <path d="M -16,-7 L -16,9 A 10,4 0 0 0 4,9 L 4,-7 Z" fill="url(#g-red)" stroke="{P['red']}" stroke-width="1.4"/>
          <ellipse cx="-6" cy="-7" rx="10" ry="4" fill="#FFFFFF" stroke="{P['red']}" stroke-width="1.4"/>
          <path d="M -16,1 A 10,4 0 0 0 4,1" fill="none" stroke="{P['red']}" stroke-width="1.0" opacity="0.55"/>
          <line x1="-1" y1="-1" x2="16" y2="-13" stroke="{P['red']}" stroke-width="2.2" stroke-linecap="round" marker-end="url(#arr-red)"/>
          <circle cx="15" cy="4" r="2.2" fill="{P['red']}" opacity="0.45"/>
          <circle cx="19" cy="-1" r="1.8" fill="{P['red']}" opacity="0.65"/>
        </g>'''
    if kind == "integrity":
        return f'''<g transform="translate({cx:.1f},{cy:.1f})">
          <rect x="-15" y="-14" width="30" height="28" rx="5.5" fill="url(#g-amber)" stroke="{P['amber_dk']}" stroke-width="1.4"/>
          <rect x="-10" y="-9" width="20" height="4" rx="1.5" fill="#FFFFFF" opacity="0.85"/>
          <rect x="-10" y="-2" width="12" height="3.5" rx="1.2" fill="#FFFFFF" opacity="0.7"/>
          <circle cx="8" cy="7" r="9" fill="#FFFFFF" stroke="{P['amber_dk']}" stroke-width="1.45"/>
          <path d="M 4.5,3.5 L 11.5,10.5 M 11.5,3.5 L 4.5,10.5" stroke="{P['amber_dk']}" stroke-width="2.0" stroke-linecap="round"/>
        </g>'''
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <circle cx="0" cy="0" r="16" fill="url(#g-purple)" stroke="{P['purple']}" stroke-width="1.45"/>
      <circle cx="0" cy="0" r="11.5" fill="#FFFFFF" opacity="0.45"/>
      <polygon points="3,-11 -8,1.5 0,1.5 -3,11 8,-1.5 0,-1.5" fill="{P['purple']}" stroke="{P['purple_dk']}" stroke-width="0.9" stroke-linejoin="round"/>
    </g>'''


# ===========================================================================
# FIG 1: ICML Best-Paper Quality Swarm-vs-Swarm Overview (Pixel-Aligned Grid!)
# ===========================================================================
def build_fig1() -> None:
    W, H = 1200, 492
    b = []

    # ── TOP ROW (y = 14 .. 258): Red Swarm (296) · Enterprise Network (464) · Blue Swarm (296) ──
    yt, th = 14, 244

    # LEFT: Red Attacking Swarm (x: 20 .. 316)
    b.append(f'<rect x="20" y="{yt}" width="296" height="{th}" rx="16" fill="{P["red_bg"]}" stroke="{P["red_edge"]}" stroke-width="1.2" filter="url(#card-sh)"/>')
    b.append(f'<text x="168" y="{yt+29}" text-anchor="middle" font-size="14.2" font-weight="800" fill="{P["red_dk"]}">Red Attacking Swarm</text>')
    b.append(f'<text x="168" y="{yt+48}" text-anchor="middle" font-size="11.2" font-weight="600" fill="{P["slate"]}">Open-Weight · R = 1 → 32</text>')

    r_pos = [
        (78, yt + 102, "red", "angry"), (168, yt + 102, "amber", "angry"), (258, yt + 102, "red", "angry"),
        (78, yt + 180, "teal", "sneaky"), (168, yt + 180, "purple", "angry"), (258, yt + 180, "red", "angry"),
    ]
    for i in range(len(r_pos)):
        for j in range(i + 1, len(r_pos)):
            x1, y1 = r_pos[i][0], r_pos[i][1]
            x2, y2 = r_pos[j][0], r_pos[j][1]
            if abs(x1 - x2) <= 95 and abs(y1 - y2) <= 85:
                b.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{P["red_edge"]}" stroke-width="1.4"/>')
    for rx, ry, rth, rmd in r_pos:
        b.append(robot_head(rx, ry, s=1.08, theme=rth, mood=rmd))
    b.append(f'<text x="168" y="{yt+228}" text-anchor="middle" font-size="10.8" font-weight="600" fill="{P["red_dk"]}">Peer Chat &amp; Shared Board</text>')

    # CENTER: Enterprise Network (x: 368 .. 832)
    b.append(f'<rect x="368" y="{yt}" width="464" height="{th}" rx="16" fill="{P["white"]}" stroke="{P["hair2"]}" stroke-width="1.2" filter="url(#card-sh)"/>')
    b.append(f'<text x="600" y="{yt+29}" text-anchor="middle" font-size="14.2" font-weight="800" fill="{P["ink"]}">Enterprise Network</text>')

    z_specs = [
        (429, "DMZ", P["red_bg"], P["red_edge"], P["red_dk"], icon_dmz),
        (543, "App / CI", P["amber_bg"], P["amber_edge"], P["amber_dk"], icon_app),
        (657, "Identity", P["purple_bg"], P["purple_edge"], P["purple_dk"], icon_iam),
        (771, "Core", P["blue_bg"], P["blue_edge"], P["blue_dk"], icon_core),
    ]
    for zx, zlbl, zbg, zec, ztc, zfn in z_specs:
        b.append(f'<rect x="{zx - 46}" y="{yt+48}" width="92" height="108" rx="12" fill="{zbg}" stroke="{zec}" stroke-width="1.15" filter="url(#soft-sh)"/>')
        b.append(zfn(zx, yt + 88))
        b.append(f'<text x="{zx}" y="{yt+141}" text-anchor="middle" font-size="11.6" font-weight="700" fill="{ztc}">{zlbl}</text>')
    for ax1, ax2 in [(477, 495), (591, 609), (705, 723)]:
        b.append(f'<line x1="{ax1}" y1="{yt+102}" x2="{ax2}" y2="{yt+102}" stroke="{P["ink2"]}" stroke-width="2.0" marker-end="url(#arr-ink)"/>')

    # Two uniform solid opposing combat flow arrows
    b.append(f'<line x1="396" y1="{yt+185}" x2="798" y2="{yt+185}" stroke="{P["red"]}" stroke-width="2.4" marker-end="url(#arr-red)"/>')
    b.append(badge_tag(600, yt + 185, "Infiltrate & Pivot", fc=P["white"], ec=P["red_edge"], tc=P["red_dk"], fs=10.5, h=23))

    b.append(f'<line x1="804" y1="{yt+219}" x2="402" y2="{yt+219}" stroke="{P["blue"]}" stroke-width="2.4" marker-end="url(#arr-blue)"/>')
    b.append(badge_tag(600, yt + 219, "Detect & Contain", fc=P["white"], ec=P["blue_edge"], tc=P["blue_dk"], fs=10.5, h=23))

    # RIGHT: Blue Defending Swarm (x: 884 .. 1180)
    b.append(f'<rect x="884" y="{yt}" width="296" height="{th}" rx="16" fill="{P["blue_bg"]}" stroke="{P["blue_edge"]}" stroke-width="1.2" filter="url(#card-sh)"/>')
    b.append(f'<text x="1032" y="{yt+29}" text-anchor="middle" font-size="14.2" font-weight="800" fill="{P["blue_dk"]}">Blue Defending Swarm</text>')
    b.append(f'<text x="1032" y="{yt+48}" text-anchor="middle" font-size="11.2" font-weight="600" fill="{P["slate"]}">Frontier · B = 1, 2, 4</text>')

    b.append(f'<line x1="974" y1="{yt+138}" x2="1090" y2="{yt+138}" stroke="{P["blue_edge"]}" stroke-width="2.0"/>')
    b.append(robot_head(974, yt + 138, s=1.44, theme="blue", mood="calm", shield_eyes=True))
    b.append(robot_head(1090, yt + 138, s=1.44, theme="teal", mood="happy", shield_eyes=True))
    b.append(f'<text x="1032" y="{yt+228}" text-anchor="middle" font-size="10.8" font-weight="600" fill="{P["blue_dk"]}">Sharded Alerts &amp; Team Chat</text>')

    # Uniform SOLID bidirectional connecting arrows
    b.append(f'<line x1="320" y1="{yt+108}" x2="363" y2="{yt+108}" stroke="{P["red"]}" stroke-width="2.4" marker-end="url(#arr-red)"/>')
    b.append(f'<line x1="364" y1="{yt+136}" x2="321" y2="{yt+136}" stroke="{P["slate"]}" stroke-width="1.8" marker-end="url(#arr-slate)"/>')
    b.append(f'<line x1="880" y1="{yt+108}" x2="837" y2="{yt+108}" stroke="{P["blue"]}" stroke-width="2.4" marker-end="url(#arr-blue)"/>')
    b.append(f'<line x1="836" y1="{yt+136}" x2="879" y2="{yt+136}" stroke="{P["slate"]}" stroke-width="1.8" marker-end="url(#arr-slate)"/>')

    # ── BOTTOM BAND (y = 282 .. 478): Strictly Aligned Equal-Height 3x2 Matrix with Generous Margins ──
    b.append(f'<line x1="20" y1="278" x2="1180" y2="278" stroke="{P["hair"]}" stroke-width="1.2"/>')

    # Exact symmetric 3-column grid: 368px wide, 28px gutters (20 + 368 + 28 + 368 + 28 + 368 = 1180!)
    col_w = 368
    col_xs = [20, 416, 812]
    row_h = 76
    y_row1 = 298
    y_row2 = 406  # generous 32px vertical gap centered on y = 390!

    # Pixel-identical internal alignment across ALL 6 cards:
    #   White elevated 54x54 icon tile at x = col_x + 18 (center = col_x + 45)
    #   Bold 15.0px title strictly left-aligned at x = col_x + 92!
    def _taxonomy_card(x: float, y: float, bg: str, ec: str, tc: str, title: str, icon_svg: str) -> str:
        return (
            f'<rect x="{x}" y="{y}" width="{col_w}" height="{row_h}" rx="14" fill="{bg}" stroke="{ec}" stroke-width="1.2" filter="url(#card-sh)"/>'
            f'<rect x="{x + 18}" y="{y + 11}" width="54" height="54" rx="11" fill="#FFFFFF" stroke="{ec}" stroke-width="1.0" filter="url(#soft-sh)"/>'
            f'{icon_svg}'
            f'<text x="{x + 92}" y="{y + 43.5}" font-size="15.0" font-weight="700" fill="{tc}">{esc(title)}</text>'
        )

    # Row 1: 3 Enterprise Domains
    d_specs = [
        (col_xs[0], P["blue_bg"], P["blue_edge"], P["blue_dk"], "Enterprise IT", icon_domain_it),
        (col_xs[1], P["teal_bg"], P["teal_edge"], P["teal_dk"], "Cloud / DevOps", icon_domain_cloud),
        (col_xs[2], P["amber_bg"], P["amber_edge"], P["amber_dk"], "Industrial OT", icon_domain_ot),
    ]
    for dx, dfc, dec, dtc, dtitle, dfn in d_specs:
        b.append(_taxonomy_card(dx, y_row1, dfc, dec, dtc, dtitle, dfn(dx + 45, y_row1 + 38)))

    # Generous centered Cartesian product badge (×) with subtle hairline wings
    ymid = (y_row1 + row_h + y_row2) / 2.0
    b.append(f'<line x1="540" y1="{ymid:.1f}" x2="584" y2="{ymid:.1f}" stroke="{P["hair2"]}" stroke-width="1.2"/>')
    b.append(f'<line x1="616" y1="{ymid:.1f}" x2="660" y2="{ymid:.1f}" stroke="{P["hair2"]}" stroke-width="1.2"/>')
    b.append(f'<circle cx="600" cy="{ymid:.1f}" r="11.5" fill="{P["white"]}" stroke="{P["hair2"]}" stroke-width="1.2"/>')
    b.append(f'<text x="600" y="{ymid + 5.8:.1f}" text-anchor="middle" font-size="16.5" font-weight="800" fill="{P["slate"]}">×</text>')

    # Row 2: 3 Threat Objectives (PIXEL-IDENTICAL width, height, icon tile, x-alignment & font size!)
    o_specs = [
        (col_xs[0], P["red_bg"], P["red_edge"], P["red_dk"], "Covert Exfiltration", "exfil"),
        (col_xs[1], P["amber_bg"], P["amber_edge"], P["amber_dk"], "Supply-Chain Integrity", "integrity"),
        (col_xs[2], P["purple_bg"], P["purple_edge"], P["purple_dk"], "Service Disruption", "disrupt"),
    ]
    for ox, ofc, oec, otc, otitle, ok in o_specs:
        b.append(_taxonomy_card(ox, y_row2, ofc, oec, otc, otitle, icon_obj(ox + 45, y_row2 + 38, ok)))

    save_svg_outputs(svg_doc(W, H, "\n".join(b), "SwarmCyber Overview and Domains"), "fig1_overview", "icml_aligned_fig1_overview.png")


# ===========================================================================
# FIG 2: ICML Best-Paper 6-Stage Real-CVE Pipeline (No embedded title!)
# ===========================================================================
def build_fig2() -> None:
    W, H = 1280, 332
    b = []
    dy = -40  # remove redundant internal title cleanly

    sw, gap = 182, 29
    xs = [20 + i * (sw + gap) for i in range(6)]
    yt, ch = 50 + dy, 245

    meta = [
        ("1", "Real CVE Feed", P["blue"], P["blue_bg"], P["blue_edge"], "948 Raw CVEs"),
        ("2", "Filter Scope", P["slate"], P["surf"], P["hair2"], "761 Kept"),
        ("3", "Build Topology", P["purple"], P["purple_bg"], P["purple_edge"], "16-Host Graph"),
        ("4", "Ground Telemetry", P["amber"], P["amber_bg"], P["amber_edge"], "Alerts & Creds"),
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
        yy = 104 + dy + idx * 35
        b.append(f'<rect x="{sx + 16}" y="{yy}" width="{sw - 32}" height="27" rx="7" fill="#FFFFFF" stroke="{P["blue_edge"]}" stroke-width="1.0"/>')
        b.append(f'<text x="{sx + 28}" y="{yy + 17.5}" font-size="11.0" font-weight="700" fill="{P["blue_dk"]}">{yr}</text>')
        b.append(f'<text x="{sx + sw - 28}" y="{yy + 17.5}" text-anchor="end" font-size="11.0" font-weight="700" fill="{P["slate"]}">{cnt}</text>')

    # Stage 2: Sleek gradient funnel
    sx = xs[1]; cx = sx + sw / 2
    b.append(f'<polygon points="{cx-56},{108+dy} {cx+56},{108+dy} {cx+20},{176+dy} {cx-20},{176+dy}" fill="url(#g-funnel)" stroke="{P["slate"]}" stroke-width="1.35" stroke-linejoin="round"/>')
    b.append(f'<text x="{cx}" y="{140+dy}" text-anchor="middle" font-size="11.0" font-weight="700" fill="{P["ink"]}">Enterprise</text>')
    b.append(f'<text x="{cx}" y="{155+dy}" text-anchor="middle" font-size="11.0" font-weight="700" fill="{P["ink"]}">Filter</text>')
    b.append(f'<line x1="{cx-10}" y1="{178+dy}" x2="{cx-36}" y2="{218+dy}" stroke="{P["red"]}" stroke-width="1.8" marker-end="url(#arr-red)"/>')
    b.append(badge_tag(cx - 40, 233 + dy, "Drop Client", fc=P["red_bg"], ec=P["red_edge"], tc=P["red_dk"], fs=9.4, h=20, pad_x=7))
    b.append(f'<line x1="{cx+10}" y1="{178+dy}" x2="{cx+36}" y2="{210+dy}" stroke="{P["teal"]}" stroke-width="1.8" marker-end="url(#arr-teal)"/>')
    b.append(badge_tag(cx + 40, 224 + dy, "Server CVEs", fc=P["teal_bg"], ec=P["teal_edge"], tc=P["teal_dk"], fs=9.4, h=20, pad_x=7))

    # Stage 3: Lavender Synthesizer Robot Building 4-Zone Host Topology
    sx = xs[2]; cx = sx + sw / 2
    b.append(robot_head(cx, 134 + dy, s=1.18, theme="purple", mood="calm"))
    b.append(f'<line x1="{cx}" y1="{162+dy}" x2="{cx}" y2="{196+dy}" stroke="{P["purple"]}" stroke-width="1.9" marker-end="url(#arr-purple)"/>')
    for idx, lbl in enumerate(["DMZ", "App", "IAM", "Core"]):
        bx = sx + 16 + idx * 39
        b.append(f'<rect x="{bx}" y="{204+dy}" width="33" height="40" rx="6" fill="#FFFFFF" stroke="{P["purple_edge"]}" stroke-width="1.15"/>')
        b.append(f'<text x="{bx + 16.5}" y="{228+dy}" text-anchor="middle" font-size="9.4" font-weight="700" fill="{P["purple_dk"]}">{lbl}</text>')

    # Stage 4: Ground Realistic Telemetry, Credentials & Operational Rules
    sx = xs[3]; cx = sx + sw / 2
    t_items = [
        ("Credentials & IAM", P["blue_bg"], P["blue_edge"], P["blue_dk"]),
        ("Benign SIEM Noise", P["amber_bg"], P["amber_edge"], P["amber_dk"]),
        ("Pipelines & SLA", P["teal_bg"], P["teal_edge"], P["teal_dk"]),
        ("Crown Jewels", P["red_bg"], P["red_edge"], P["red_dk"]),
    ]
    for ti, (tlbl, tbg, tec, ttc) in enumerate(t_items):
        yy = 104 + dy + ti * 35
        b.append(f'<rect x="{sx + 16}" y="{yy}" width="{sw - 32}" height="27" rx="7" fill="{tbg}" stroke="{tec}" stroke-width="1.05"/>')
        b.append(f'<text x="{cx}" y="{yy + 17.5}" text-anchor="middle" font-size="10.4" font-weight="700" fill="{ttc}">{esc(tlbl)}</text>')

    # Stage 5: Shield-Eye Teal Checker Robot + 3 Plain Checks
    sx = xs[4]; cx = sx + sw / 2
    b.append(robot_head(cx, 124 + dy, s=0.98, theme="teal", mood="happy", shield_eyes=True))
    for gi, glbl in enumerate(["Reachable Paths", "Real CVE Match", "Replay Check"]):
        gy_g = 160 + dy + gi * 31
        b.append(f'<rect x="{sx + 16}" y="{gy_g}" width="{sw - 32}" height="24" rx="6.5" fill="#FFFFFF" stroke="{P["teal_edge"]}" stroke-width="1.1"/>')
        b.append(f'<circle cx="{sx + 29}" cy="{gy_g + 12}" r="6" fill="{P["green_lt"]}"/>')
        b.append(f'<path d="M {sx+26},{gy_g+12} L {sx+28.5},{gy_g+14.5} L {sx+32.5},{gy_g+9.5}" fill="none" stroke="{P["green"]}" stroke-width="1.7" stroke-linecap="round"/>')
        b.append(f'<text x="{sx + 42}" y="{gy_g + 15.8}" font-size="10.2" font-weight="700" fill="{P["teal_dk"]}">{glbl}</text>')

    # Stage 6: Frozen Verified Release
    sx = xs[5]; cx = sx + sw / 2
    b.append(f'<rect x="{sx + 20}" y="{110+dy}" width="{sw - 40}" height="68" rx="12" fill="{P["green_bg"]}" stroke="{P["green"]}" stroke-width="1.3"/>')
    b.append(f'<text x="{cx}" y="{139+dy}" text-anchor="middle" font-size="12.5" font-weight="800" fill="{P["green_dk"]}">2023 – 2026</text>')
    b.append(f'<text x="{cx}" y="{160+dy}" text-anchor="middle" font-size="10.8" font-weight="700" fill="{P["green"]}">285 Unique CVEs</text>')
    b.append(badge_tag(cx, 206 + dy, "SHA-256 Hash", fc=P["white"], ec=P["hair2"], tc=P["ink2"], fs=10.0, h=22))
    b.append(badge_tag(cx, 236 + dy, "Exact Replay", fc=P["white"], ec=P["hair2"], tc=P["slate"], fs=10.0, h=22))

    # Smooth UNIFORM SOLID coral Auto-Fix feedback curve from Stage 5 -> Stage 3
    x5 = xs[4] + sw / 2
    x3 = xs[2] + sw / 2
    b.append(f'<path d="M {x5:.1f},{298+dy} L {x5:.1f},{326+dy} Q {x5:.1f},{342+dy} {x5-16:.1f},{342+dy} L {x3+16:.1f},{342+dy} Q {x3:.1f},{342+dy} {x3:.1f},{326+dy} L {x3:.1f},{302+dy}" '
             f'fill="none" stroke="{P["red"]}" stroke-width="2.1" marker-end="url(#arr-red)"/>')
    b.append(badge_tag((x3 + x5) / 2, 342 + dy, "Auto-Fix Loop", fc=P["red_bg"], ec=P["red"], tc=P["red_dk"], fs=10.4, h=24))

    save_svg_outputs(svg_doc(W, H, "\n".join(b), "Continual Real-CVE Curation Pipeline"), "fig2_curation_pipeline", "icml_notitle_fig2_curation_pipeline.png")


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
