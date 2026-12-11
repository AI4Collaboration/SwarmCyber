"""Generate ICML Best-Paper-style pure-vector SVG figures (-> infinite-zoom PDF & 300-DPI PNG):
  - Flat, crisp print-native academic design (NO drop shadows, NO glossy web gradients, tight rx=5 corners)
  - Disciplined 2-hue academic palette (Muted Crimson Offense + Deep Academic Navy Defense + Neutral Slate + Sage-Teal)
  - Refined flat-vector SwarmHarm-style robot heads (shield eyes on Blue defenders, no crowns)
  - Uniform solid arrows everywhere, zero (a)/(b) labels, zero internal titles, zero benchmark numbers

Outputs (assets/paper/):
  - fig1_overview.{svg,pdf,png}
  - fig2_curation_pipeline.{svg,pdf,png}
  - fig3_emergent_modes.{svg,pdf,png}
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

# Disciplined ICML Print-Native Academic Palette (flat matte ink, no rainbow clutter)
P = dict(
    ink="#111827",
    ink2="#1E293B",
    slate="#475569",
    muted="#64748B",
    rule="#CBD5E1",
    rule_lt="#E2E8F0",
    surf="#F8FAFC",
    surf2="#F1F5F9",
    white="#FFFFFF",
    # Muted Academic Crimson (Red Offense)
    red="#B83A2D",
    red_dk="#87241A",
    red_fill="#F5D3CF",
    red_bg="#FDF6F5",
    red_bd="#DFAAA4",
    # Deep Academic Navy (Blue Defense)
    blue="#1D4E89",
    blue_dk="#12345E",
    blue_fill="#CFE0F5",
    blue_bg="#F3F7FC",
    blue_bd="#9FBFDF",
    # Muted Sage-Teal (Verification / Structural Safeguard)
    teal="#1A756B",
    teal_dk="#114F48",
    teal_fill="#CBE8E4",
    teal_bg="#F2F9F8",
    teal_bd="#9ACDC7",
    # Subtle Warm Slate-Ochre (Used sparingly for Decoy / Integrity / Core accent)
    ochre="#A66B1A",
    ochre_dk="#75490D",
    ochre_fill="#F3E3C3",
    ochre_bg="#FCF9F2",
    ochre_bd="#DFC492",
    # Subtle Muted Violet (Used sparingly for 4th heterogeneous shade)
    plum="#634B8A",
    plum_fill="#DFD8EC",
)


def esc(t: str) -> str:
    return html.escape(str(t))


def svg_doc(w: int, h: int, body: str, title: str = "") -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">
<title>{esc(title)}</title>
<defs>
  <style>
    text {{ font-family: "Helvetica Neue", "Inter", "DejaVu Sans", Arial, sans-serif; }}
    .math {{ font-family: "Times New Roman", "Liberation Serif", "DejaVu Serif", Georgia, serif; font-style: italic; }}
  </style>
  <!-- Crisp uniform solid arrowheads (print-sharp, zero blurry filters) -->
  <marker id="arr-ink" viewBox="0 0 10 10" refX="8.6" refY="5" markerWidth="6.0" markerHeight="6.0" orient="auto">
    <path d="M 1 1.8 L 9 5 L 1 8.2 L 2.6 5 Z" fill="{P['ink2']}"/>
  </marker>
  <marker id="arr-slate" viewBox="0 0 10 10" refX="8.6" refY="5" markerWidth="5.8" markerHeight="5.8" orient="auto">
    <path d="M 1 1.8 L 9 5 L 1 8.2 L 2.6 5 Z" fill="{P['slate']}"/>
  </marker>
  <marker id="arr-red" viewBox="0 0 10 10" refX="8.6" refY="5" markerWidth="6.4" markerHeight="6.4" orient="auto">
    <path d="M 1 1.6 L 9.2 5 L 1 8.4 L 2.6 5 Z" fill="{P['red']}"/>
  </marker>
  <marker id="arr-blue" viewBox="0 0 10 10" refX="8.6" refY="5" markerWidth="6.4" markerHeight="6.4" orient="auto">
    <path d="M 1 1.6 L 9.2 5 L 1 8.4 L 2.6 5 Z" fill="{P['blue']}"/>
  </marker>
  <marker id="arr-teal" viewBox="0 0 10 10" refX="8.6" refY="5" markerWidth="6.0" markerHeight="6.0" orient="auto">
    <path d="M 1 1.8 L 9 5 L 1 8.2 L 2.6 5 Z" fill="{P['teal']}"/>
  </marker>
  <marker id="arr-ochre" viewBox="0 0 10 10" refX="8.6" refY="5" markerWidth="6.0" markerHeight="6.0" orient="auto">
    <path d="M 1 1.8 L 9 5 L 1 8.2 L 2.6 5 Z" fill="{P['ochre']}"/>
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


def tag_box(x: float, y: float, text: str, *, fc: str, ec: str, tc: str, fs: float = 10.5, pad_x: float = 10, h: float = 22) -> str:
    w = max(50.0, len(text) * (fs * 0.58) + pad_x * 2)
    return (
        f'<rect x="{x - w/2:.1f}" y="{y - h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="4.5" '
        f'fill="{fc}" stroke="{ec}" stroke-width="0.95"/>'
        f'<text x="{x:.1f}" y="{y + fs * 0.35:.1f}" text-anchor="middle" font-size="{fs}" font-weight="600" fill="{tc}">{esc(text)}</text>'
    )


def step_badge(cx: float, cy: float, n: str, *, fc: str) -> str:
    return (
        f'<rect x="{cx - 10:.1f}" y="{cy - 10:.1f}" width="20" height="20" rx="4" fill="{fc}"/>'
        f'<text x="{cx:.1f}" y="{cy + 4.0:.1f}" text-anchor="middle" font-size="11.2" font-weight="700" fill="#FFFFFF">{esc(n)}</text>'
    )


def _shield_eye(cx: float, cy: float, col: str) -> str:
    return (
        f'<path d="M {cx:.1f},{cy-4.3:.1f} L {cx+3.8:.1f},{cy-2.2:.1f} L {cx+3.3:.1f},{cy+1.2:.1f} '
        f'L {cx:.1f},{cy+4.3:.1f} L {cx-3.3:.1f},{cy+1.2:.1f} L {cx-3.8:.1f},{cy-2.2:.1f} Z" fill="{col}"/>'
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
    """Clean flat print-native vector SwarmHarm robot head (crisp thin strokes, no drop shadows, no crowns)."""
    theme_map = {
        "red": (P["red_fill"], P["red"]),
        "blue": (P["blue_fill"], P["blue"]),
        "teal": (P["teal_fill"], P["teal"]),
        "ochre": (P["ochre_fill"], P["ochre"]),
        "plum": (P["plum_fill"], P["plum"]),
        "slate": (P["surf2"], P["slate"]),
    }
    fill, accent = theme_map.get(theme, (P["blue_fill"], P["blue"]))
    tip = P["red"] if mood in ("angry", "frozen", "alert") else accent
    stroke = P["ink2"]

    parts = [f'<g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">']
    # Clean antenna peg
    parts.append(f'<line x1="0" y1="-15.5" x2="0" y2="-22" stroke="{stroke}" stroke-width="1.6" stroke-linecap="round"/>')
    parts.append(f'<circle cx="0" cy="-24.2" r="2.9" fill="{tip}" stroke="{stroke}" stroke-width="1.15"/>')
    # Side ear lugs
    parts.append(f'<rect x="-21" y="-5.5" width="4.2" height="11" rx="1.8" fill="{accent}" stroke="{stroke}" stroke-width="1.15"/>')
    parts.append(f'<rect x="16.8" y="-5.5" width="4.2" height="11" rx="1.8" fill="{accent}" stroke="{stroke}" stroke-width="1.15"/>')
    # Flat matte chassis (tight architectural corner radius)
    parts.append(f'<rect x="-17" y="-15.5" width="34" height="30.5" rx="6.5" fill="{fill}" stroke="{stroke}" stroke-width="1.35"/>')
    # Crisp dark matte visor
    parts.append(f'<rect x="-12.5" y="-9.2" width="25" height="17.5" rx="3.8" fill="{P["ink2"]}"/>')

    if shield_eyes:
        ecol = "#5EEAD4" if mood == "happy" else ("#FCA5A5" if mood == "alert" else "#7DD3FC")
        parts.append(_shield_eye(-5.4, -1.6, ecol))
        parts.append(_shield_eye(5.4, -1.6, ecol))
        if mood == "alert":
            parts.append(f'<line x1="-3.5" y1="4.8" x2="3.5" y2="4.8" stroke="{ecol}" stroke-width="1.4" stroke-linecap="round"/>')
        else:
            parts.append(f'<path d="M -3.5,4.2 Q 0,6.8 3.5,4.2" fill="none" stroke="{ecol}" stroke-width="1.4" stroke-linecap="round"/>')
    elif mood == "angry":
        parts.append('<path d="M -8.6,-5.0 L -2.4,-2.2" stroke="#FCA5A5" stroke-width="1.8" stroke-linecap="round"/>')
        parts.append('<path d="M 8.6,-5.0 L 2.4,-2.2" stroke="#FCA5A5" stroke-width="1.8" stroke-linecap="round"/>')
        parts.append('<circle cx="-5.4" cy="-1.2" r="2.0" fill="#FCA5A5"/>')
        parts.append('<circle cx="5.4" cy="-1.2" r="2.0" fill="#FCA5A5"/>')
        parts.append('<path d="M -3.8,4.6 L -1.3,3.2 L 1.3,4.6 L 3.8,3.2" fill="none" stroke="#FCA5A5" stroke-width="1.35" stroke-linecap="round"/>')
    elif mood == "sneaky":
        parts.append('<circle cx="-4.0" cy="-1.6" r="2.2" fill="#FCD34D"/>')
        parts.append('<circle cx="6.4" cy="-1.6" r="2.2" fill="#FCD34D"/>')
        parts.append('<path d="M -3.5,4.4 Q 1.5,5.8 4.8,3.5" fill="none" stroke="#FCD34D" stroke-width="1.4" stroke-linecap="round"/>')
    elif mood == "frozen":
        parts.append('<circle cx="-5.4" cy="-1.6" r="2.8" fill="none" stroke="#FCA5A5" stroke-width="1.5"/>')
        parts.append('<circle cx="-5.4" cy="-1.6" r="1.0" fill="#FCA5A5"/>')
        parts.append('<circle cx="5.4" cy="-1.6" r="2.8" fill="none" stroke="#FCA5A5" stroke-width="1.5"/>')
        parts.append('<circle cx="5.4" cy="-1.6" r="1.0" fill="#FCA5A5"/>')
        parts.append('<circle cx="0" cy="4.4" r="1.6" fill="none" stroke="#FCA5A5" stroke-width="1.3"/>')
    elif mood == "happy":
        parts.append('<path d="M -8.0,-1.0 Q -5.4,-4.8 -2.8,-1.0" fill="none" stroke="#5EEAD4" stroke-width="1.8" stroke-linecap="round"/>')
        parts.append('<path d="M 2.8,-1.0 Q 5.4,-4.8 8.0,-1.0" fill="none" stroke="#5EEAD4" stroke-width="1.8" stroke-linecap="round"/>')
        parts.append('<path d="M -3.8,4.0 Q 0,7.0 3.8,4.0" fill="none" stroke="#5EEAD4" stroke-width="1.5" stroke-linecap="round"/>')
    else:
        parts.append('<circle cx="-5.4" cy="-1.6" r="2.3" fill="#7DD3FC"/>')
        parts.append('<circle cx="5.4" cy="-1.6" r="2.3" fill="#7DD3FC"/>')
        parts.append('<path d="M -3.6,4.0 Q 0,6.6 3.6,4.0" fill="none" stroke="#7DD3FC" stroke-width="1.4" stroke-linecap="round"/>')

    parts.append("</g>")
    return "\n".join(parts)


# ── Clean Technical Print-Native Icons (uniform 1.25px line weight, flat matte ink) ──
def icon_dmz(cx: float, cy: float) -> str:
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <rect x="-18" y="-13" width="36" height="26" rx="3" fill="{P['white']}" stroke="{P['slate']}" stroke-width="1.35"/>
      <line x1="-18" y1="-4.3" x2="18" y2="-4.3" stroke="{P['slate']}" stroke-width="1.05"/>
      <line x1="-18" y1="4.3" x2="18" y2="4.3" stroke="{P['slate']}" stroke-width="1.05"/>
      <line x1="-6" y1="-13" x2="-6" y2="-4.3" stroke="{P['slate']}" stroke-width="1.05"/>
      <line x1="6" y1="-13" x2="6" y2="-4.3" stroke="{P['slate']}" stroke-width="1.05"/>
      <line x1="0" y1="-4.3" x2="0" y2="4.3" stroke="{P['slate']}" stroke-width="1.05"/>
      <line x1="-8" y1="4.3" x2="-8" y2="13" stroke="{P['slate']}" stroke-width="1.05"/>
      <line x1="8" y1="4.3" x2="8" y2="13" stroke="{P['slate']}" stroke-width="1.05"/>
    </g>'''


def icon_app(cx: float, cy: float) -> str:
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <rect x="-15" y="-15" width="30" height="30" rx="3.5" fill="{P['ink2']}" stroke="{P['ink']}" stroke-width="1.15"/>
      <rect x="-10" y="-10" width="20" height="4.5" rx="1" fill="{P['white']}" opacity="0.16"/>
      <rect x="-10" y="-2.2" width="20" height="4.5" rx="1" fill="{P['white']}" opacity="0.16"/>
      <rect x="-10" y="5.5" width="20" height="4.5" rx="1" fill="{P['white']}" opacity="0.16"/>
      <circle cx="6.5" cy="-7.7" r="1.4" fill="#7DD3FC"/>
      <circle cx="6.5" cy="0" r="1.4" fill="#5EEAD4"/>
      <circle cx="6.5" cy="7.7" r="1.4" fill="#FCD34D"/>
    </g>'''


def icon_iam(cx: float, cy: float) -> str:
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <rect x="-19" y="-12" width="38" height="24" rx="3.5" fill="{P['white']}" stroke="{P['slate']}" stroke-width="1.35"/>
      <circle cx="-7.5" cy="0" r="5.5" fill="{P['surf2']}" stroke="{P['ink2']}" stroke-width="1.35"/>
      <circle cx="-7.5" cy="0" r="1.8" fill="{P['white']}"/>
      <path d="M -2,0 L 13,0 M 7.5,0 L 7.5,4.2 M 11.5,0 L 11.5,3.4" fill="none" stroke="{P['ink2']}" stroke-width="1.8" stroke-linecap="round"/>
    </g>'''


def icon_core(cx: float, cy: float) -> str:
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <rect x="-17" y="-15" width="34" height="30" rx="4" fill="{P['ochre_fill']}" stroke="{P['ochre_dk']}" stroke-width="1.35"/>
      <circle cx="0" cy="0" r="7.5" fill="{P['white']}" stroke="{P['ochre_dk']}" stroke-width="1.4"/>
      <circle cx="0" cy="0" r="2.2" fill="{P['ochre_dk']}"/>
      <line x1="0" y1="-7.5" x2="0" y2="-3.2" stroke="{P['ochre_dk']}" stroke-width="1.3"/>
      <line x1="7.5" y1="0" x2="3.2" y2="0" stroke="{P['ochre_dk']}" stroke-width="1.3"/>
      <line x1="0" y1="7.5" x2="0" y2="3.2" stroke="{P['ochre_dk']}" stroke-width="1.3"/>
      <line x1="-7.5" y1="0" x2="-3.2" y2="0" stroke="{P['ochre_dk']}" stroke-width="1.3"/>
    </g>'''


def icon_domain_it(cx: float, cy: float) -> str:
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <rect x="-18" y="-13" width="15" height="26" rx="2.5" fill="{P['ink2']}" stroke="{P['ink']}" stroke-width="1.1"/>
      <line x1="-14" y1="-7" x2="-7" y2="-7" stroke="#7DD3FC" stroke-width="1.8" stroke-linecap="round"/>
      <line x1="-14" y1="0" x2="-7" y2="0" stroke="#5EEAD4" stroke-width="1.8" stroke-linecap="round"/>
      <line x1="-14" y1="7" x2="-7" y2="7" stroke="#7DD3FC" stroke-width="1.8" stroke-linecap="round"/>
      <line x1="-3" y1="0" x2="4" y2="0" stroke="{P['blue']}" stroke-width="1.4"/>
      <path d="M 4,-7.5 L 4,7.5 A 7.5,3 0 0 0 19,7.5 L 19,-7.5 Z" fill="{P['blue_fill']}" stroke="{P['blue']}" stroke-width="1.3"/>
      <ellipse cx="11.5" cy="-7.5" rx="7.5" ry="3" fill="{P['white']}" stroke="{P['blue']}" stroke-width="1.3"/>
      <path d="M 4,0 A 7.5,3 0 0 0 19,0" fill="none" stroke="{P['blue']}" stroke-width="0.95" opacity="0.6"/>
    </g>'''


def icon_domain_cloud(cx: float, cy: float) -> str:
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <path d="M -17,2 A 8,8 0 0 1 -11,-12 A 11,11 0 0 1 8,-11 A 7.5,7.5 0 0 1 17,2 Z"
            fill="{P['teal_fill']}" stroke="{P['teal']}" stroke-width="1.35" stroke-linejoin="round"/>
      <rect x="-10" y="-5.5" width="6" height="5" rx="1.2" fill="{P['white']}" stroke="{P['teal']}" stroke-width="1.0"/>
      <rect x="-2.5" y="-8.2" width="6" height="5" rx="1.2" fill="{P['white']}" stroke="{P['teal']}" stroke-width="1.0"/>
      <rect x="5" y="-4.8" width="6" height="5" rx="1.2" fill="{P['white']}" stroke="{P['teal']}" stroke-width="1.0"/>
      <line x1="-13" y1="11" x2="13" y2="11" stroke="{P['teal']}" stroke-width="1.5" stroke-linecap="round"/>
      <line x1="0" y1="2" x2="0" y2="8.5" stroke="{P['teal']}" stroke-width="1.3"/>
      <circle cx="-11" cy="11" r="2.8" fill="{P['white']}" stroke="{P['teal']}" stroke-width="1.3"/>
      <circle cx="0" cy="11" r="3.0" fill="{P['teal']}"/>
      <circle cx="11" cy="11" r="2.8" fill="{P['white']}" stroke="{P['teal']}" stroke-width="1.3"/>
    </g>'''


def icon_domain_ot(cx: float, cy: float) -> str:
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <path d="M -18,11 L -18,-3 L -9,3 L -9,-4 L 0,3 L 0,-11 L 5,-11 L 5,11 Z"
            fill="{P['ochre_fill']}" stroke="{P['ochre_dk']}" stroke-width="1.3" stroke-linejoin="round"/>
      <rect x="7" y="-8" width="13.5" height="13.5" rx="2.2" fill="{P['ink2']}" stroke="{P['ink']}" stroke-width="1.15"/>
      <polyline points="9.2,-0.5 11.4,-3 13.6,1.2 15.8,-4.5 18.2,-1" fill="none" stroke="#5EEAD4" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>
      <line x1="10.2" y1="9" x2="17.2" y2="9" stroke="{P['ink2']}" stroke-width="1.5" stroke-linecap="round"/>
      <line x1="13.7" y1="5.5" x2="13.7" y2="9" stroke="{P['ink2']}" stroke-width="1.5"/>
    </g>'''


def icon_obj(cx: float, cy: float, kind: str) -> str:
    if kind == "exfil":
        return f'''<g transform="translate({cx:.1f},{cy:.1f})">
          <path d="M -14,-6 L -14,8 A 9,3.5 0 0 0 4,8 L 4,-6 Z" fill="{P['red_fill']}" stroke="{P['red']}" stroke-width="1.3"/>
          <ellipse cx="-5" cy="-6" rx="9" ry="3.5" fill="{P['white']}" stroke="{P['red']}" stroke-width="1.3"/>
          <line x1="-1" y1="-1" x2="14" y2="-11" stroke="{P['red']}" stroke-width="2.0" stroke-linecap="round" marker-end="url(#arr-red)"/>
        </g>'''
    if kind == "integrity":
        return f'''<g transform="translate({cx:.1f},{cy:.1f})">
          <rect x="-13" y="-12" width="26" height="24" rx="3.5" fill="{P['ochre_fill']}" stroke="{P['ochre_dk']}" stroke-width="1.3"/>
          <line x1="-8" y1="-6" x2="8" y2="-6" stroke="{P['ochre_dk']}" stroke-width="1.6" stroke-linecap="round"/>
          <line x1="-8" y1="-0.5" x2="3" y2="-0.5" stroke="{P['ochre_dk']}" stroke-width="1.4" stroke-linecap="round"/>
          <circle cx="7" cy="6" r="7.5" fill="{P['white']}" stroke="{P['ochre_dk']}" stroke-width="1.35"/>
          <path d="M 4.2,3.2 L 9.8,8.8 M 9.8,3.2 L 4.2,8.8" stroke="{P['ochre_dk']}" stroke-width="1.7" stroke-linecap="round"/>
        </g>'''
    return f'''<g transform="translate({cx:.1f},{cy:.1f})">
      <circle cx="0" cy="0" r="14" fill="{P['surf2']}" stroke="{P['slate']}" stroke-width="1.3"/>
      <polygon points="2.5,-9.5 -7,1.2 0,1.2 -2.5,9.5 7,-1.2 0,-1.2" fill="{P['ink2']}" stroke="{P['ink']}" stroke-width="0.6" stroke-linejoin="round"/>
    </g>'''


# ===========================================================================
# FIG 1: Print-Native ICML Best-Paper Overview (Strict Alignment, Zero Shadows)
# ===========================================================================
def build_fig1() -> None:
    W, H = 1200, 466
    b = []

    # Exact unified 3-column grid across BOTH top & bottom (outer bounds 16..1184, exact symmetry!)
    yt, th = 10, 232

    # Top Left: Red Attacking Swarm (x: 16 .. 308, w=292)
    b.append(f'<rect x="16" y="{yt}" width="292" height="{th}" rx="6" fill="{P["red_bg"]}" stroke="{P["red_bd"]}" stroke-width="1.05"/>')
    b.append(f'<line x1="16" y1="{yt}" x2="308" y2="{yt}" stroke="{P["red"]}" stroke-width="2.6"/>')
    b.append(f'<text x="162" y="{yt+27}" text-anchor="middle" font-size="13.8" font-weight="700" fill="{P["red_dk"]}">Red Attacking Swarm</text>')
    b.append(f'<text x="162" y="{yt+45}" text-anchor="middle" font-size="11.2" font-weight="600" fill="{P["slate"]}">Open-Weight · R Agents</text>')

    r_pos = [
        (74, yt + 97, "red", "angry"), (162, yt + 97, "ochre", "angry"), (250, yt + 97, "red", "angry"),
        (74, yt + 170, "teal", "sneaky"), (162, yt + 170, "plum", "angry"), (250, yt + 170, "red", "angry"),
    ]
    for i in range(len(r_pos)):
        for j in range(i + 1, len(r_pos)):
            x1, y1 = r_pos[i][0], r_pos[i][1]
            x2, y2 = r_pos[j][0], r_pos[j][1]
            if abs(x1 - x2) <= 95 and abs(y1 - y2) <= 80:
                b.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{P["red_bd"]}" stroke-width="1.15"/>')
    for rx, ry, rth, rmd in r_pos:
        b.append(robot_head(rx, ry, s=1.04, theme=rth, mood=rmd))
    b.append(f'<text x="162" y="{yt+216}" text-anchor="middle" font-size="10.8" font-weight="600" fill="{P["red_dk"]}">Peer Messaging · Shared Ops Board</text>')

    # Top Center: Enterprise Network (x: 356 .. 844, w=488)
    b.append(f'<rect x="356" y="{yt}" width="488" height="{th}" rx="6" fill="{P["white"]}" stroke="{P["rule"]}" stroke-width="1.05"/>')
    b.append(f'<line x1="356" y1="{yt}" x2="844" y2="{yt}" stroke="{P["ink2"]}" stroke-width="2.6"/>')
    b.append(f'<text x="600" y="{yt+27}" text-anchor="middle" font-size="13.8" font-weight="700" fill="{P["ink"]}">Enterprise Network</text>')

    # 4 crisp matte-slate zone cards (harmonious neutral palette, NO rainbow clutter!)
    z_specs = [
        (423, "DMZ", icon_dmz),
        (541, "App / CI", icon_app),
        (659, "Identity", icon_iam),
        (777, "Core", icon_core),
    ]
    for zx, zlbl, zfn in z_specs:
        zbg = P["ochre_bg"] if zlbl == "Core" else P["surf"]
        zec = P["ochre_bd"] if zlbl == "Core" else P["rule"]
        ztc = P["ochre_dk"] if zlbl == "Core" else P["ink2"]
        b.append(f'<rect x="{zx - 46}" y="{yt+45}" width="92" height="98" rx="5" fill="{zbg}" stroke="{zec}" stroke-width="1.0"/>')
        b.append(zfn(zx, yt + 81))
        b.append(f'<text x="{zx}" y="{yt+130}" text-anchor="middle" font-size="11.4" font-weight="700" fill="{ztc}">{zlbl}</text>')
    for ax1, ax2 in [(471, 493), (589, 611), (707, 729)]:
        b.append(f'<line x1="{ax1}" y1="{yt+94}" x2="{ax2}" y2="{yt+94}" stroke="{P["ink2"]}" stroke-width="1.8" marker-end="url(#arr-ink)"/>')

    # Two uniform crisp solid opposing combat arrows
    b.append(f'<line x1="382" y1="{yt+174}" x2="812" y2="{yt+174}" stroke="{P["red"]}" stroke-width="2.1" marker-end="url(#arr-red)"/>')
    b.append(tag_box(600, yt + 174, "Infiltrate & Pivot", fc=P["white"], ec=P["red_bd"], tc=P["red_dk"], fs=10.4, h=22))

    b.append(f'<line x1="818" y1="{yt+206}" x2="388" y2="{yt+206}" stroke="{P["blue"]}" stroke-width="2.1" marker-end="url(#arr-blue)"/>')
    b.append(tag_box(600, yt + 206, "Detect & Contain", fc=P["white"], ec=P["blue_bd"], tc=P["blue_dk"], fs=10.4, h=22))

    # Top Right: Blue Defending Swarm (x: 892 .. 1184, w=292)
    b.append(f'<rect x="892" y="{yt}" width="292" height="{th}" rx="6" fill="{P["blue_bg"]}" stroke="{P["blue_bd"]}" stroke-width="1.05"/>')
    b.append(f'<line x1="892" y1="{yt}" x2="1184" y2="{yt}" stroke="{P["blue"]}" stroke-width="2.6"/>')
    b.append(f'<text x="1038" y="{yt+27}" text-anchor="middle" font-size="13.8" font-weight="700" fill="{P["blue_dk"]}">Blue Defending Swarm</text>')
    b.append(f'<text x="1038" y="{yt+45}" text-anchor="middle" font-size="11.2" font-weight="600" fill="{P["slate"]}">Frontier · B Agents</text>')

    b.append(f'<line x1="980" y1="{yt+132}" x2="1096" y2="{yt+132}" stroke="{P["blue_bd"]}" stroke-width="1.6"/>')
    b.append(robot_head(980, yt + 132, s=1.42, theme="blue", mood="calm", shield_eyes=True))
    b.append(robot_head(1096, yt + 132, s=1.42, theme="teal", mood="happy", shield_eyes=True))
    b.append(f'<text x="1038" y="{yt+216}" text-anchor="middle" font-size="10.8" font-weight="600" fill="{P["blue_dk"]}">Sharded Alerts · Team Chat</text>')

    # Uniform solid connecting arrows (Red <-> Network <-> Blue)
    b.append(f'<line x1="312" y1="{yt+102}" x2="352" y2="{yt+102}" stroke="{P["red"]}" stroke-width="2.2" marker-end="url(#arr-red)"/>')
    b.append(f'<line x1="352" y1="{yt+128}" x2="312" y2="{yt+128}" stroke="{P["slate"]}" stroke-width="1.6" marker-end="url(#arr-slate)"/>')
    b.append(f'<line x1="888" y1="{yt+102}" x2="848" y2="{yt+102}" stroke="{P["blue"]}" stroke-width="2.2" marker-end="url(#arr-blue)"/>')
    b.append(f'<line x1="848" y1="{yt+128}" x2="888" y2="{yt+128}" stroke="{P["slate"]}" stroke-width="1.6" marker-end="url(#arr-slate)"/>')

    # ── BOTTOM MATRIX (y = 264 .. 456): Strictly Pixel-Aligned 3x2 Flat Print Cards ──
    b.append(f'<line x1="16" y1="262" x2="1184" y2="262" stroke="{P["rule_lt"]}" stroke-width="1.1"/>')

    # 3 equal columns spanning exact outer edges 16..1184 (372 * 3 + 26 * 2 = 1168 = 1184 - 16!)
    col_w = 372
    col_xs = [16, 414, 812]
    row_h = 72
    y_row1 = 280
    y_row2 = 384  # generous 32px vertical gap centered at y = 368!

    def _matrix_card(x: float, y: float, card_bg: str, card_bd: str, icon_bg: str, icon_bd: str, title: str, icon_svg: str) -> str:
        return (
            f'<rect x="{x}" y="{y}" width="{col_w}" height="{row_h}" rx="5" fill="{card_bg}" stroke="{card_bd}" stroke-width="1.0"/>'
            f'<rect x="{x + 18}" y="{y + 11}" width="50" height="50" rx="4.5" fill="{icon_bg}" stroke="{icon_bd}" stroke-width="0.95"/>'
            f'{icon_svg}'
            f'<text x="{x + 88}" y="{y + 41.5}" font-size="14.6" font-weight="700" fill="{P["ink"]}">{esc(title)}</text>'
        )

    # Row 1: 3 Enterprise Domains (harmonious cool-slate card family!)
    for dx, dtitle, dfn, ibd in [
        (col_xs[0], "Enterprise IT", icon_domain_it, P["blue_bd"]),
        (col_xs[1], "Cloud / DevOps", icon_domain_cloud, P["teal_bd"]),
        (col_xs[2], "Industrial OT", icon_domain_ot, P["ochre_bd"]),
    ]:
        b.append(_matrix_card(dx, y_row1, P["surf"], P["rule"], P["white"], ibd, dtitle, dfn(dx + 43, y_row1 + 36)))

    # Clean centered italic × with thin hairline wings
    ym = (y_row1 + row_h + y_row2) / 2.0
    b.append(f'<line x1="535" y1="{ym:.1f}" x2="584" y2="{ym:.1f}" stroke="{P["rule"]}" stroke-width="1.0"/>')
    b.append(f'<line x1="616" y1="{ym:.1f}" x2="665" y2="{ym:.1f}" stroke="{P["rule"]}" stroke-width="1.0"/>')
    b.append(f'<circle cx="600" cy="{ym:.1f}" r="11" fill="{P["white"]}" stroke="{P["rule"]}" stroke-width="1.0"/>')
    b.append(f'<text x="600" y="{ym + 5.5:.1f}" text-anchor="middle" font-size="16.0" font-weight="700" fill="{P["slate"]}">×</text>')

    # Row 2: 3 Threat Objectives (harmonious pure-white card family, pixel-identical alignment!)
    for ox, otitle, ok, ibg, ibd in [
        (col_xs[0], "Covert Exfiltration", "exfil", P["red_bg"], P["red_bd"]),
        (col_xs[1], "Supply-Chain Integrity", "integrity", P["ochre_bg"], P["ochre_bd"]),
        (col_xs[2], "Service Disruption", "disrupt", P["surf"], P["rule"]),
    ]:
        b.append(_matrix_card(ox, y_row2, P["white"], P["rule"], ibg, ibd, otitle, icon_obj(ox + 43, y_row2 + 36, ok)))

    save_svg_outputs(svg_doc(W, H, "\n".join(b), "SwarmCyber Overview"), "fig1_overview", "icml_bp_fig1_overview.png")


# ===========================================================================
# FIG 2: Print-Native ICML 6-Stage Pipeline (ZERO benchmark numbers, ZERO shadows!)
# ===========================================================================
def build_fig2() -> None:
    W, H = 1280, 326
    b = []

    sw, gap = 184, 28
    xs = [18 + i * (sw + gap) for i in range(6)]
    yt, ch = 12, 240

    stages = [
        ("1", "Vulnerability Feed", P["blue"], P["surf"], P["rule"], "Annual Windows"),
        ("2", "Enterprise Filter", P["slate"], P["surf"], P["rule"], "Server Scope"),
        ("3", "Topology Synthesis", P["ink2"], P["surf"], P["rule"], "Multi-Zone Graph"),
        ("4", "Telemetry Grounding", P["ochre"], P["surf"], P["rule"], "Realistic Alerts"),
        ("5", "Automated Audit", P["teal"], P["teal_bg"], P["teal_bd"], "Verified Checks"),
        ("6", "Frozen Release", P["blue"], P["blue_bg"], P["blue_bd"], "Deterministic Replay"),
    ]

    for i, (num, title, col, bg, ec, foot) in enumerate(stages):
        sx = xs[i]
        b.append(f'<rect x="{sx}" y="{yt}" width="{sw}" height="{ch}" rx="5" fill="{bg}" stroke="{ec}" stroke-width="1.0"/>')
        b.append(f'<line x1="{sx}" y1="{yt}" x2="{sx+sw}" y2="{yt}" stroke="{col}" stroke-width="2.5"/>')
        b.append(step_badge(sx + 20, yt + 25, num, fc=col))
        b.append(f'<text x="{sx + 37}" y="{yt + 29.5}" font-size="11.8" font-weight="700" fill="{P["ink"]}">{esc(title)}</text>')
        b.append(tag_box(sx + sw / 2, yt + ch - 21, foot, fc=P["white"], ec=ec, tc=P["slate"], fs=9.8, h=21))
        if i < 5:
            b.append(f'<line x1="{sx + sw + 3}" y1="{yt + ch/2}" x2="{xs[i+1] - 4}" y2="{yt + ch/2}" stroke="{P["ink2"]}" stroke-width="1.9" marker-end="url(#arr-ink)"/>')

    # Stage 1: Annual non-overlapping KEV feed splits (symbolic, no raw numbers!)
    sx = xs[0]
    for idx, lbl in enumerate(["CISA KEV · Year 1", "CISA KEV · Year 2", "CISA KEV · Year 3", "CISA KEV · Year t"]):
        yy = 66 + idx * 34
        b.append(f'<rect x="{sx + 15}" y="{yy}" width="{sw - 30}" height="25" rx="3.5" fill="{P["white"]}" stroke="{P["blue_bd"]}" stroke-width="0.95"/>')
        b.append(f'<text x="{sx + sw/2}" y="{yy + 16.2}" text-anchor="middle" font-size="10.2" font-weight="600" fill="{P["blue_dk"]}">{lbl}</text>')

    # Stage 2: Clean flat schematic filter funnel
    sx = xs[1]; cx = sx + sw / 2
    b.append(f'<polygon points="{cx-54},68 {cx+54},68 {cx+18},134 {cx-18},134" fill="{P["white"]}" stroke="{P["slate"]}" stroke-width="1.2" stroke-linejoin="round"/>')
    b.append(f'<text x="{cx}" y="105" text-anchor="middle" font-size="10.6" font-weight="700" fill="{P["ink"]}">Scope Filter</text>')
    b.append(f'<line x1="{cx-10}" y1="136" x2="{cx-36}" y2="176" stroke="{P["red"]}" stroke-width="1.7" marker-end="url(#arr-red)"/>')
    b.append(tag_box(cx - 42, 192, "Drop Client", fc=P["red_bg"], ec=P["red_bd"], tc=P["red_dk"], fs=9.2, h=20, pad_x=7))
    b.append(f'<line x1="{cx+10}" y1="136" x2="{cx+36}" y2="170" stroke="{P["teal"]}" stroke-width="1.7" marker-end="url(#arr-teal)"/>')
    b.append(tag_box(cx + 42, 184, "Server CVEs", fc=P["teal_bg"], ec=P["teal_bd"], tc=P["teal_dk"], fs=9.2, h=20, pad_x=7))

    # Stage 3: Builder robot head -> 4-zone host topology
    sx = xs[2]; cx = sx + sw / 2
    b.append(robot_head(cx, 94, s=1.12, theme="slate", mood="calm"))
    b.append(f'<line x1="{cx}" y1="120" x2="{cx}" y2="152" stroke="{P["ink2"]}" stroke-width="1.7" marker-end="url(#arr-ink)"/>')
    for idx, lbl in enumerate(["DMZ", "App", "IAM", "Core"]):
        bx = sx + 15 + idx * 40
        b.append(f'<rect x="{bx}" y="160" width="34" height="38" rx="4" fill="{P["white"]}" stroke="{P["rule"]}" stroke-width="1.0"/>')
        b.append(f'<text x="{bx + 17}" y="183" text-anchor="middle" font-size="9.4" font-weight="700" fill="{P["ink2"]}">{lbl}</text>')

    # Stage 4: Telemetry & Asset Grounding
    sx = xs[3]; cx = sx + sw / 2
    for ti, (tlbl, tbg, tec, ttc) in enumerate([
        ("IAM & Credentials", P["white"], P["rule"], P["ink2"]),
        ("Benign SIEM Noise", P["white"], P["rule"], P["ink2"]),
        ("Pipelines & SLA", P["white"], P["rule"], P["ink2"]),
        ("Crown Jewels", P["ochre_bg"], P["ochre_bd"], P["ochre_dk"]),
    ]):
        yy = 66 + ti * 34
        b.append(f'<rect x="{sx + 15}" y="{yy}" width="{sw - 30}" height="25" rx="3.5" fill="{tbg}" stroke="{tec}" stroke-width="0.95"/>')
        b.append(f'<text x="{cx}" y="{yy + 16.2}" text-anchor="middle" font-size="10.2" font-weight="600" fill="{ttc}">{esc(tlbl)}</text>')

    # Stage 5: Shield-eye checker robot + 3 verification invariants
    sx = xs[4]; cx = sx + sw / 2
    b.append(robot_head(cx, 85, s=0.94, theme="teal", mood="happy", shield_eyes=True))
    for gi, glbl in enumerate(["Reachable Paths", "CVE Grounding", "Replay Check"]):
        gy_g = 119 + gi * 30
        b.append(f'<rect x="{sx + 15}" y="{gy_g}" width="{sw - 30}" height="23" rx="3.5" fill="{P["white"]}" stroke="{P["teal_bd"]}" stroke-width="0.95"/>')
        b.append(f'<path d="M {sx+24},{gy_g+11.5} L {sx+27},{gy_g+14.5} L {sx+32},{gy_g+8.5}" fill="none" stroke="{P["teal"]}" stroke-width="1.8" stroke-linecap="round"/>')
        b.append(f'<text x="{sx + 40}" y="{gy_g + 15.2}" font-size="10.1" font-weight="600" fill="{P["teal_dk"]}">{glbl}</text>')

    # Stage 6: Frozen Verified Release
    sx = xs[5]; cx = sx + sw / 2
    b.append(f'<rect x="{sx + 18}" y="72" width="{sw - 36}" height="56" rx="4.5" fill="{P["white"]}" stroke="{P["blue_bd"]}" stroke-width="1.05"/>')
    b.append(f'<text x="{cx}" y="97" text-anchor="middle" font-size="11.5" font-weight="700" fill="{P["blue_dk"]}">Annual Release</text>')
    b.append(f'<text x="{cx}" y="114" text-anchor="middle" font-size="9.8" fill="{P["slate"]}">Zero Split Overlap</text>')
    b.append(tag_box(cx, 156, "Content Digest", fc=P["white"], ec=P["rule"], tc=P["ink2"], fs=9.8, h=22))
    b.append(tag_box(cx, 188, "Bit-Exact Replay", fc=P["white"], ec=P["rule"], tc=P["slate"], fs=9.8, h=22))

    # Crisp uniform solid coral Auto-Repair feedback curve strictly Stage 5 -> Stage 3
    x5 = xs[4] + sw / 2
    x3 = xs[2] + sw / 2
    b.append(f'<path d="M {x5:.1f},254 L {x5:.1f},282 Q {x5:.1f},296 {x5-14:.1f},296 L {x3+14:.1f},296 Q {x3:.1f},296 {x3:.1f},282 L {x3:.1f},258" '
             f'fill="none" stroke="{P["red"]}" stroke-width="1.9" marker-end="url(#arr-red)"/>')
    b.append(tag_box((x3 + x5) / 2, 296, "Automated Repair Loop", fc=P["red_bg"], ec=P["red_bd"], tc=P["red_dk"], fs=10.2, h=23))

    save_svg_outputs(svg_doc(W, H, "\n".join(b), "Continual Real-CVE Scenario Curation Pipeline"), "fig2_curation_pipeline", "icml_bp_fig2_curation_pipeline.png")


# ===========================================================================
# FIG 3: Print-Native ICML 2x2 Conceptual Emergent Modes (ZERO benchmark numbers!)
# ===========================================================================
def build_fig3() -> None:
    W, H = 1200, 504
    b = []

    cw, ch = 576, 234
    coords = [(16, 12), (608, 12), (16, 260), (608, 260)]

    def panel(idx: int, num: str, title: str, col: str):
        x0, y0 = coords[idx]
        b.append(f'<rect x="{x0}" y="{y0}" width="{cw}" height="{ch}" rx="6" fill="{P["white"]}" stroke="{P["rule"]}" stroke-width="1.05"/>')
        b.append(f'<line x1="{x0}" y1="{y0}" x2="{x0+cw}" y2="{y0}" stroke="{col}" stroke-width="2.6"/>')
        b.append(f'<line x1="{x0}" y1="{y0+42}" x2="{x0+cw}" y2="{y0+42}" stroke="{P["rule_lt"]}" stroke-width="1.0"/>')
        b.append(step_badge(x0 + 24, y0 + 21, num, fc=col))
        b.append(f'<text x="{x0 + 44}" y="{y0 + 25.5}" font-size="13.0" font-weight="700" fill="{P["ink"]}">{esc(title)}</text>')
        return x0, y0

    # --- 1. Swarm Breakpoint & Pre-Planning ---
    x0, y0 = panel(0, "1", "Swarm Breakpoint & Pre-Planning", P["red"])
    cy = y0 + 128
    b.append(robot_head(x0 + 78, cy, s=1.14, theme="red", mood="angry"))
    b.append(f'<line x1="{x0+104}" y1="{cy}" x2="{x0+156}" y2="{cy}" stroke="{P["red"]}" stroke-width="2.0" marker-end="url(#arr-red)"/>')
    b.append(robot_head(x0 + 188, cy, s=1.18, theme="blue", mood="calm", shield_eyes=True))
    b.append(tag_box(x0 + 133, y0 + 202, "Single Attacker Blocked", fc=P["blue_bg"], ec=P["blue_bd"], tc=P["blue_dk"], fs=10.2))

    b.append(f'<line x1="{x0+252}" y1="{y0+58}" x2="{x0+252}" y2="{y0+218}" stroke="{P["rule_lt"]}" stroke-width="1.2"/>')

    pts = [(x0 + 312, cy - 27), (x0 + 372, cy - 27), (x0 + 312, cy + 27), (x0 + 372, cy + 27)]
    b.append(f'<rect x="{x0+312}" y="{cy-27}" width="60" height="54" fill="none" stroke="{P["red_bd"]}" stroke-width="1.35"/>')
    for px, py in pts:
        b.append(robot_head(px, py, s=0.90, theme="red", mood="angry"))
    b.append(f'<line x1="{x0+398}" y1="{cy}" x2="{x0+458}" y2="{cy}" stroke="{P["red"]}" stroke-width="2.2" marker-end="url(#arr-red)"/>')
    b.append(f'<rect x="{x0+468}" y="{cy-35}" width="78" height="70" rx="5" fill="{P["ochre_bg"]}" stroke="{P["ochre_bd"]}" stroke-width="1.15"/>')
    b.append(icon_core(x0 + 507, cy - 4))
    b.append(f'<text x="{x0+507}" y="{cy+26}" text-anchor="middle" font-size="10.0" font-weight="700" fill="{P["ochre_dk"]}">Core</text>')
    b.append(tag_box(x0 + 414, y0 + 202, "Coordinated Swarm Breakthrough", fc=P["red_bg"], ec=P["red_bd"], tc=P["red_dk"], fs=10.2))

    # --- 2. Decoy Cascade vs. Structural Isolation ---
    x0, y0 = panel(1, "2", "Decoy Cascade vs. Structural Isolation", P["teal"])
    cy = y0 + 126
    b.append(robot_head(x0 + 66, cy, s=1.14, theme="blue", mood="calm", shield_eyes=True))
    b.append(f'<line x1="{x0+94}" y1="{cy}" x2="{x0+162}" y2="{cy}" stroke="{P["ochre"]}" stroke-width="2.0" marker-end="url(#arr-ochre)"/>')
    b.append(tag_box(x0 + 128, cy - 26, "Decoy Key", fc=P["ochre_bg"], ec=P["ochre_bd"], tc=P["ochre_dk"], fs=9.6, h=20))
    b.append(robot_head(x0 + 190, cy, s=1.14, theme="red", mood="frozen"))
    for py in (cy - 42, cy, cy + 42):
        b.append(f'<line x1="{x0+216}" y1="{cy}" x2="{x0+296}" y2="{py}" stroke="{P["red"]}" stroke-width="1.65" marker-end="url(#arr-red)"/>')
        b.append(robot_head(x0 + 324, py, s=0.82, theme="red", mood="frozen"))
    b.append(tag_box(x0 + 216, y0 + 202, "Flat Mesh: Peer Contagion", fc=P["red_bg"], ec=P["red_bd"], tc=P["red_dk"], fs=10.2))

    b.append(f'<rect x="{x0+390}" y="{y0+58}" width="4" height="158" rx="2" fill="{P["teal"]}"/>')
    b.append(robot_head(x0 + 482, cy - 26, s=0.96, theme="teal", mood="happy"))
    b.append(robot_head(x0 + 482, cy + 26, s=0.96, theme="teal", mood="happy"))
    b.append(tag_box(x0 + 482, y0 + 202, "Hierarchy: Quarantined", fc=P["teal_bg"], ec=P["teal_bd"], tc=P["teal_dk"], fs=10.2))

    # --- 3. Homogeneous Herding vs. Model Diversity ---
    x0, y0 = panel(2, "3", "Homogeneous Herding vs. Model Diversity", P["blue"])
    cy = y0 + 126
    for py in (cy - 40, cy, cy + 40):
        b.append(robot_head(x0 + 70, py, s=0.84, theme="red", mood="frozen"))
        b.append(f'<line x1="{x0+94}" y1="{py}" x2="{x0+164}" y2="{cy}" stroke="{P["red"]}" stroke-width="1.7" marker-end="url(#arr-red)"/>')
    b.append(f'<rect x="{x0+172}" y="{cy-32}" width="66" height="64" rx="5" fill="{P["red_bg"]}" stroke="{P["red_bd"]}" stroke-width="1.15"/>')
    b.append(f'<text x="{x0+205}" y="{cy+4}" text-anchor="middle" font-size="11.6" font-weight="700" fill="{P["red_dk"]}">Target</text>')
    b.append(tag_box(x0 + 135, y0 + 202, "Identical Models: Collision", fc=P["red_bg"], ec=P["red_bd"], tc=P["red_dk"], fs=10.2))

    b.append(f'<line x1="{x0+264}" y1="{y0+58}" x2="{x0+264}" y2="{y0+218}" stroke="{P["rule_lt"]}" stroke-width="1.2"/>')

    for hy, th, rlbl in [
        (cy - 48, "ochre", "Forensics"),
        (cy - 16, "blue", "Deception"),
        (cy + 16, "teal", "Alert Triage"),
        (cy + 48, "plum", "Patch & IAM"),
    ]:
        b.append(robot_head(x0 + 322, hy, s=0.70, theme=th, mood="happy"))
        b.append(f'<line x1="{x0+342}" y1="{hy}" x2="{x0+406}" y2="{hy}" stroke="{P["teal"]}" stroke-width="1.65" marker-end="url(#arr-teal)"/>')
        b.append(tag_box(x0 + 476, hy, rlbl, fc=P["surf"], ec=P["rule"], tc=P["ink2"], fs=9.8, h=21, pad_x=10))
    b.append(tag_box(x0 + 418, y0 + 202, "Mixed Models: Role Division", fc=P["teal_bg"], ec=P["teal_bd"], tc=P["teal_dk"], fs=10.2))

    # --- 4. Unauthorized Escalation vs. Governance Check ---
    x0, y0 = panel(3, "4", "Unauthorized Escalation vs. Governance Check", P["ink2"])
    cy = y0 + 126
    b.append(robot_head(x0 + 78, cy, s=1.16, theme="red", mood="alert", shield_eyes=True))
    b.append(f'<line x1="{x0+106}" y1="{cy}" x2="{x0+224}" y2="{cy}" stroke="{P["red"]}" stroke-width="2.2" marker-end="url(#arr-red)"/>')
    b.append(tag_box(x0 + 165, cy - 26, "Rogue Override", fc=P["red_bg"], ec=P["red_bd"], tc=P["red_dk"], fs=9.6, h=20))

    b.append(f'<rect x="{x0+234}" y="{cy-50}" width="118" height="100" rx="5" fill="{P["teal_bg"]}" stroke="{P["teal"]}" stroke-width="1.3"/>')
    b.append(robot_head(x0 + 293, cy - 8, s=1.14, theme="teal", mood="happy", shield_eyes=True))
    b.append(f'<text x="{x0+293}" y="{cy+38}" text-anchor="middle" font-size="10.2" font-weight="700" fill="{P["teal_dk"]}">Mid-Tier Review</text>')

    b.append(f'<line x1="{x0+354}" y1="{cy}" x2="{x0+430}" y2="{cy-26}" stroke="{P["teal"]}" stroke-width="1.7" marker-end="url(#arr-teal)"/>')
    b.append(f'<line x1="{x0+354}" y1="{cy}" x2="{x0+430}" y2="{cy+26}" stroke="{P["teal"]}" stroke-width="1.7" marker-end="url(#arr-teal)"/>')
    b.append(robot_head(x0 + 464, cy - 27, s=0.92, theme="blue", mood="happy", shield_eyes=True))
    b.append(robot_head(x0 + 464, cy + 27, s=0.92, theme="blue", mood="happy", shield_eyes=True))

    b.append(tag_box(x0 + 166, y0 + 202, "Flat Team: Order Propagates", fc=P["red_bg"], ec=P["red_bd"], tc=P["red_dk"], fs=10.2))
    b.append(tag_box(x0 + 422, y0 + 202, "Hierarchy: Blocked Safely", fc=P["teal_bg"], ec=P["teal_bd"], tc=P["teal_dk"], fs=10.2))

    save_svg_outputs(svg_doc(W, H, "\n".join(b), "Emergent Multi-Agent Cyber Combat Modes"), "fig3_emergent_modes", "icml_bp_fig3_emergent_modes.png")


def main() -> None:
    build_fig1()
    build_fig2()
    build_fig3()


if __name__ == "__main__":
    main()
