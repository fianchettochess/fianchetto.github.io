#!/usr/bin/env python3
"""Canonical Fianchetto brand asset generator (Direction C — Pure Geometric Miter).

Generates:
  1. Master vector SVGs in fianchetto.github.io/brand/
  2. Platform app icons & wordmarks across Apple, Windows, Android, Linux, Web, and Docs
  3. Self-contained Light & Dark SVG README banners (baked Bezier glyph paths) for all repos
  4. 1280x640 GitHub social preview cards + 1200x630 website Open Graph card

Requires: Python 3, Pillow (PIL), fontTools, rsvg-convert.
"""

from __future__ import annotations

import math
import os
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw
from fontTools.ttLib import TTCollection, TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.varLib import instancer

CHESS_ROOT = Path("/Users/jared/Documents/chess")
WEB_ROOT = CHESS_ROOT / "fianchetto.github.io"
BRAND_DIR = WEB_ROOT / "brand"
SOCIAL_DIR = BRAND_DIR / "social"
FONTS_DIR = WEB_ROOT / "assets" / "fonts"
SNELL_TTC = Path("/System/Library/Fonts/Supplemental/SnellRoundhand.ttc")

# ---------------------------------------------------------------------------
# Font -> SVG <path> helper (bakes real Bezier outlines so GitHub SVG renders
# Playfair Display, Source Serif 4, Source Code Pro, and Snell Roundhand
# identically everywhere without external @font-face fetches)
# ---------------------------------------------------------------------------

_FONT_CACHE: dict[str, TTFont] = {}


def load_ttfont(key: str) -> TTFont:
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    if key == "snell_black":
        font = TTCollection(str(SNELL_TTC)).fonts[2]
    elif key == "playfair_normal":
        font = TTFont(str(FONTS_DIR / "playfair-display-normal-latin.woff2"))
    elif key == "playfair_italic":
        font = TTFont(str(FONTS_DIR / "playfair-display-italic-latin.woff2"))
    elif key == "serif_normal":
        font = TTFont(str(FONTS_DIR / "source-serif-4-normal-latin.woff2"))
    elif key == "serif_italic":
        font = TTFont(str(FONTS_DIR / "source-serif-4-italic-latin.woff2"))
    elif key == "mono":
        font = TTFont(str(FONTS_DIR / "source-code-pro-normal-latin.woff2"))
        if "fvar" in font:
            font = instancer.instantiateVariableFont(font, {"wght": 550})
    elif key == "playfair_bold":
        font = TTFont(str(FONTS_DIR / "playfair-display-normal-latin.woff2"))
        if "fvar" in font:
            font = instancer.instantiateVariableFont(font, {"wght": 600})
    else:
        raise KeyError(key)
    _FONT_CACHE[key] = font
    return font


def _kern_map(font: TTFont) -> dict[tuple[str, str], int]:
    out: dict[tuple[str, str], int] = {}
    if "kern" in font:
        for st in font["kern"].kernTables:
            if hasattr(st, "kernTable"):
                out.update(st.kernTable)
    return out


def text_to_svg_paths(
    text: str,
    font_key: str,
    size_px: float,
    x: float,
    y: float,
    fill: str,
    letter_spacing_px: float = 0.0,
    opacity: float = 1.0,
    align: str = "left",
) -> tuple[str, float]:
    """Render text as baked SVG <path> elements positioned at baseline (x, y).
    Returns (svg_group_markup, advance_width_px).
    """
    font = load_ttfont(font_key)
    cmap = font.getBestCmap()
    hmtx = font["hmtx"]
    gs = font.getGlyphSet()
    upm = font["head"].unitsPerEm
    scale = size_px / upm
    kern = _kern_map(font)

    glyphs: list[str] = []
    for ch in text:
        gname = cmap.get(ord(ch))
        if gname is None:
            gname = cmap.get(ord(" "))
        glyphs.append(gname)

    cursor = 0.0
    items: list[tuple[str, float]] = []
    ls_units = letter_spacing_px / scale if scale else 0.0
    for i, gname in enumerate(glyphs):
        if i > 0:
            cursor += kern.get((glyphs[i - 1], gname), 0) + ls_units
        pen = SVGPathPen(gs)
        gs[gname].draw(pen)
        d = pen.getCommands()
        if d:
            items.append((d, cursor))
        cursor += hmtx[gname][0]

    width_px = cursor * scale
    ox = x
    if align == "center":
        ox = x - width_px / 2.0
    elif align == "right":
        ox = x - width_px

    op_attr = f' opacity="{opacity:.3f}"' if opacity < 0.999 else ""
    parts = [f'<g fill="{fill}"{op_attr} transform="translate({ox:.2f},{y:.2f}) scale({scale:.6f},{-scale:.6f})">']
    for d, gx in items:
        if gx == 0:
            parts.append(f'<path d="{d}"/>')
        else:
            parts.append(f'<path d="{d}" transform="translate({gx:.1f},0)"/>')
    parts.append("</g>")
    return "\n".join(parts), width_px


# ---------------------------------------------------------------------------
# Master Icon C — Pure Geometric Miter SVGs
# ---------------------------------------------------------------------------

def squircle_svg_path(size: float = 1024.0, n: float = 4.8) -> str:
    """Smooth continuous Apple-style superellipse path."""
    cx = cy = size / 2.0
    a = size / 2.0
    pts = []
    steps = 160
    for i in range(steps):
        t = 2.0 * math.pi * i / steps
        ct, st = math.cos(t), math.sin(t)
        px = cx + a * math.copysign(abs(ct) ** (2.0 / n), ct)
        py = cy + a * math.copysign(abs(st) ** (2.0 / n), st)
        pts.append(f"{px:.2f},{py:.2f}")
    return "M" + " L".join(pts) + " Z"


def icon_defs_and_body(prefix: str = "ic", include_bg: bool = True, include_back: bool = True,
                       include_front: bool = True, scale_mark: float = 1.0,
                       squircle_clip: bool = False) -> str:
    sq_clip_def = ""
    sq_open = ""
    sq_close = ""
    if squircle_clip:
        sq_clip_def = f'<clipPath id="{prefix}_sq"><path d="{squircle_svg_path(1024.0)}"/></clipPath>'
        sq_open = f'<g clip-path="url(#{prefix}_sq)">'
        sq_close = "</g>"

    mark_open = f'<g transform="translate(512,512) scale({scale_mark:.4f}) translate(-512,-512)">' if scale_mark != 1.0 else "<g>"
    bg_layer = f'<rect width="1024" height="1024" fill="url(#{prefix}_bg)"/>' if include_bg else ""
    back_layer = f'''
      <g filter="url(#{prefix}_backSh)">
        <rect x="200" y="200" width="624" height="624" rx="44"
              transform="rotate(15 512 512)"
              fill="url(#{prefix}_parch)" stroke="url(#{prefix}_parchRim)" stroke-width="3.5"/>
      </g>''' if include_back else ""
    front_layer = f'''
      <g filter="url(#{prefix}_frontSh)">
        <rect x="200" y="200" width="624" height="624" rx="44"
              transform="rotate(-15 512 512)"
              fill="url(#{prefix}_walnut)" stroke="url(#{prefix}_walnutRim)" stroke-width="4"/>
        <rect x="200" y="200" width="624" height="624" rx="44"
              transform="rotate(-15 512 512)"
              fill="url(#{prefix}_glow)"/>
      </g>''' if include_front else ""
    brass_layer = f'''
      <g clip-path="url(#{prefix}_union)">
        <g transform="rotate(-45 512 512)" filter="url(#{prefix}_slitSh)">
          <rect x="486" y="484" width="600" height="56" rx="4"
                fill="none" stroke="url(#{prefix}_brass)" stroke-width="4.5"/>
        </g>
      </g>''' if include_front else ""

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">
  <defs>
    {sq_clip_def}
    <radialGradient id="{prefix}_bg" cx="50%" cy="46%" r="68%" fx="50%" fy="44%">
      <stop offset="0%" stop-color="#1E5D3E"/>
      <stop offset="50%" stop-color="#133D28"/>
      <stop offset="100%" stop-color="#092115"/>
    </radialGradient>
    <linearGradient id="{prefix}_parch" x1="12%" y1="8%" x2="88%" y2="92%">
      <stop offset="0%" stop-color="#F6ECD6" stop-opacity="0.86"/>
      <stop offset="50%" stop-color="#D7C9A7" stop-opacity="0.64"/>
      <stop offset="100%" stop-color="#B5A88A" stop-opacity="0.50"/>
    </linearGradient>
    <linearGradient id="{prefix}_parchRim" x1="12%" y1="5%" x2="88%" y2="95%">
      <stop offset="0%" stop-color="#FFF9EB" stop-opacity="0.78"/>
      <stop offset="48%" stop-color="#E5D6B5" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#FFF5DF" stop-opacity="0.48"/>
    </linearGradient>
    <linearGradient id="{prefix}_walnut" x1="16%" y1="8%" x2="84%" y2="92%">
      <stop offset="0%" stop-color="#CFA782" stop-opacity="0.80"/>
      <stop offset="50%" stop-color="#B28864" stop-opacity="0.76"/>
      <stop offset="100%" stop-color="#8C6648" stop-opacity="0.74"/>
    </linearGradient>
    <linearGradient id="{prefix}_walnutRim" x1="10%" y1="8%" x2="90%" y2="92%">
      <stop offset="0%" stop-color="#FAF0DC" stop-opacity="0.84"/>
      <stop offset="38%" stop-color="#D8B98A" stop-opacity="0.34"/>
      <stop offset="72%" stop-color="#7A5820" stop-opacity="0.24"/>
      <stop offset="100%" stop-color="#ECD4A6" stop-opacity="0.58"/>
    </linearGradient>
    <radialGradient id="{prefix}_glow" cx="44%" cy="40%" r="54%">
      <stop offset="0%" stop-color="#F7E6CA" stop-opacity="0.20"/>
      <stop offset="100%" stop-color="#5C3F28" stop-opacity="0.06"/>
    </radialGradient>
    <linearGradient id="{prefix}_brass" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#9A7437"/>
      <stop offset="25%" stop-color="#E7CE9B"/>
      <stop offset="52%" stop-color="#FFF2CE"/>
      <stop offset="78%" stop-color="#C8A060"/>
      <stop offset="100%" stop-color="#F2DDA8"/>
    </linearGradient>
    <filter id="{prefix}_backSh" x="-18%" y="-18%" width="136%" height="136%">
      <feDropShadow dx="0" dy="14" stdDeviation="20" flood-color="#04110A" flood-opacity="0.54"/>
    </filter>
    <filter id="{prefix}_frontSh" x="-18%" y="-18%" width="136%" height="136%">
      <feDropShadow dx="0" dy="10" stdDeviation="15" flood-color="#05140C" flood-opacity="0.38"/>
    </filter>
    <filter id="{prefix}_slitSh" x="-10%" y="-10%" width="120%" height="120%">
      <feDropShadow dx="0" dy="3" stdDeviation="5" flood-color="#05120A" flood-opacity="0.42"/>
    </filter>
    <mask id="{prefix}_miter" maskUnits="userSpaceOnUse" x="0" y="0" width="1024" height="1024">
      <rect x="0" y="0" width="1024" height="1024" fill="white"/>
      <g transform="rotate(-45 512 512)">
        <rect x="486" y="484" width="600" height="56" rx="4" fill="black"/>
      </g>
    </mask>
    <clipPath id="{prefix}_union">
      <rect x="200" y="200" width="624" height="624" rx="44" transform="rotate(15 512 512)"/>
      <rect x="200" y="200" width="624" height="624" rx="44" transform="rotate(-15 512 512)"/>
    </clipPath>
  </defs>
  {sq_open}
    {bg_layer}
    {mark_open}
      <g mask="url(#{prefix}_miter)">
        {back_layer}
        {front_layer}
      </g>
      {brass_layer}
    </g>
  {sq_close}
</svg>
'''


def mono_emblem_svg(fill: str = "#F5EDD8", accent: str = "#D8B98A") -> str:
    """Clean crisp monochrome / two-tone emblem for MkDocs navbar & small stamps."""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128">
  <defs>
    <mask id="m_slit" maskUnits="userSpaceOnUse" x="0" y="0" width="128" height="128">
      <rect width="128" height="128" fill="white"/>
      <g transform="rotate(-45 64 64)">
        <rect x="60" y="59.5" width="84" height="9" rx="1.5" fill="black"/>
      </g>
    </mask>
  </defs>
  <g mask="url(#m_slit)">
    <rect x="24" y="24" width="80" height="80" rx="8" transform="rotate(15 64 64)" fill="{fill}" fill-opacity="0.45"/>
    <rect x="24" y="24" width="80" height="80" rx="8" transform="rotate(-15 64 64)" fill="{fill}" fill-opacity="0.92" stroke="{accent}" stroke-width="1.5"/>
  </g>
</svg>
'''


def wordmark_svg(fill: str, width_vb: int = 2202, height_vb: int = 702) -> str:
    """Exact unclipped calligraphic 'Fianchetto' wordmark from Snell Roundhand Black."""
    paths, _ = text_to_svg_paths("Fianchetto", "snell_black", size_px=420.0, x=width_vb / 2.0 - 14.0, y=492.0, fill=fill, align="center")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width_vb} {height_vb}" width="{width_vb}" height="{height_vb}">
  {paths}
</svg>
'''


def wordmark_tight_svg(fill: str) -> str:
    """Tight-cropped calligraphic wordmark matching Windows Wordmark.png aspect (2162x348)."""
    paths, _ = text_to_svg_paths("Fianchetto", "snell_black", size_px=278.0, x=1074.0, y=254.0, fill=fill, align="center")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2162 348" width="2162" height="348">
  {paths}
</svg>
'''


def rsvg_png(svg_path: Path, png_path: Path, width: int, height: int | None = None) -> None:
    png_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["rsvg-convert", "-w", str(width)]
    if height is not None:
        cmd += ["-h", str(height)]
    cmd += [str(svg_path), "-o", str(png_path)]
    subprocess.run(cmd, check=True)


# ---------------------------------------------------------------------------
# Unified Study README Banners (1200x236) & Social Preview Cards (1280x640)
# ---------------------------------------------------------------------------

def embedded_icon_group(x: float, y: float, size: float, prefix: str) -> str:
    scale = size / 1024.0
    sq_path = squircle_svg_path(1024.0)
    return f'''
  <defs>
    <clipPath id="{prefix}_sq"><path d="{sq_path}"/></clipPath>
    <radialGradient id="{prefix}_bg" cx="50%" cy="46%" r="68%">
      <stop offset="0%" stop-color="#1E5D3E"/>
      <stop offset="52%" stop-color="#133D28"/>
      <stop offset="100%" stop-color="#092115"/>
    </radialGradient>
    <linearGradient id="{prefix}_parch" x1="12%" y1="8%" x2="88%" y2="92%">
      <stop offset="0%" stop-color="#F6ECD6" stop-opacity="0.88"/>
      <stop offset="50%" stop-color="#D7C9A7" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="#B5A88A" stop-opacity="0.50"/>
    </linearGradient>
    <linearGradient id="{prefix}_walnut" x1="16%" y1="8%" x2="84%" y2="92%">
      <stop offset="0%" stop-color="#CFA782" stop-opacity="0.82"/>
      <stop offset="50%" stop-color="#B28864" stop-opacity="0.78"/>
      <stop offset="100%" stop-color="#8C6648" stop-opacity="0.76"/>
    </linearGradient>
    <linearGradient id="{prefix}_brass" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#9A7437"/>
      <stop offset="30%" stop-color="#E7CE9B"/>
      <stop offset="55%" stop-color="#FFF2CE"/>
      <stop offset="82%" stop-color="#C8A060"/>
      <stop offset="100%" stop-color="#F2DDA8"/>
    </linearGradient>
    <mask id="{prefix}_miter" maskUnits="userSpaceOnUse" x="0" y="0" width="1024" height="1024">
      <rect width="1024" height="1024" fill="white"/>
      <g transform="rotate(-45 512 512)"><rect x="486" y="484" width="600" height="56" rx="4" fill="black"/></g>
    </mask>
    <clipPath id="{prefix}_union">
      <rect x="200" y="200" width="624" height="624" rx="44" transform="rotate(15 512 512)"/>
      <rect x="200" y="200" width="624" height="624" rx="44" transform="rotate(-15 512 512)"/>
    </clipPath>
  </defs>
  <g transform="translate({x:.1f},{y:.1f}) scale({scale:.6f})">
    <g clip-path="url(#{prefix}_sq)">
      <rect width="1024" height="1024" fill="url(#{prefix}_bg)"/>
      <g mask="url(#{prefix}_miter)">
        <rect x="200" y="200" width="624" height="624" rx="44" transform="rotate(15 512 512)"
              fill="url(#{prefix}_parch)" stroke="#FFF9EB" stroke-opacity="0.55" stroke-width="4"/>
        <rect x="200" y="200" width="624" height="624" rx="44" transform="rotate(-15 512 512)"
              fill="url(#{prefix}_walnut)" stroke="#FAF0DC" stroke-opacity="0.65" stroke-width="4.5"/>
      </g>
      <g clip-path="url(#{prefix}_union)">
        <g transform="rotate(-45 512 512)">
          <rect x="486" y="484" width="600" height="56" rx="4" fill="none" stroke="url(#{prefix}_brass)" stroke-width="6"/>
        </g>
      </g>
    </g>
  </g>'''


def watermark_miter_group(cx: float, cy: float, size: float, stroke: str, opacity: float) -> str:
    """Subtle architectural fianchetto miter watermark on the right side of banners/cards."""
    s = size / 2.0
    return f'''
  <g opacity="{opacity:.3f}" transform="translate({cx:.1f},{cy:.1f})">
    <rect x="{-s:.1f}" y="{-s:.1f}" width="{size:.1f}" height="{size:.1f}" rx="18"
          transform="rotate(15)" fill="none" stroke="{stroke}" stroke-width="1.5"/>
    <rect x="{-s:.1f}" y="{-s:.1f}" width="{size:.1f}" height="{size:.1f}" rx="18"
          transform="rotate(-15)" fill="none" stroke="{stroke}" stroke-width="1.5"/>
    <line x1="0" y1="0" x2="{size*0.85:.1f}" y2="{-size*0.85:.1f}" stroke="{stroke}" stroke-width="2" stroke-dasharray="6 6"/>
    <circle cx="0" cy="0" r="4" fill="{stroke}"/>
  </g>'''


def make_repo_banner_svg(
    title: str,
    subtitle: str,
    category: str,
    theme: str,  # "light" | "dark"
    is_face: bool = False,
    face_label: str = "",
    accent_color: str = "#1E5C3A",
) -> str:
    W, H = 1200, 236
    if theme == "light":
        bg0, bg1 = "#FAF6EE", "#F2E7CE"
        border = "#C9B080"
        inner_rule = "#D8C49B"
        ink = "#1A150E"
        sub_ink = "#4A3F30"
        cat_bg = "#0F2E1D"
        cat_fg = "#E6CE9D"
        wm_stroke = "#9A7A42"
        wm_op = 0.16
        icon_shadow = "#1A150E"
    else:
        bg0, bg1 = "#133622", "#0B2215"
        border = "#7A5820"
        inner_rule = "#3B5B44"
        ink = "#F5EDD8"
        sub_ink = "#C7BC9F"
        cat_bg = "#1D4A31"
        cat_fg = "#E6CE9D"
        wm_stroke = "#D8B98A"
        wm_op = 0.16
        icon_shadow = "#040D08"

    # Subtle 3-engine triad bar along the left inside accent edge (Stockfish / Maia / Reckless)
    triad = f'''
  <rect x="2" y="18" width="4" height="66" rx="2" fill="#1E5C3A"/>
  <rect x="2" y="88" width="4" height="60" rx="2" fill="#8C5D88"/>
  <rect x="2" y="152" width="4" height="66" rx="2" fill="#9B2B22"/>'''

    # Category pill (top-left of text column)
    cat_paths, cat_w = text_to_svg_paths(category.upper(), "mono", 12.5, 224.0, 62.0, cat_fg, letter_spacing_px=2.2)
    pill_w = cat_w + 26.0
    pill = f'''
  <rect x="211" y="43" width="{pill_w:.1f}" height="27" rx="3" fill="{cat_bg}" stroke="#7A5820" stroke-opacity="0.55" stroke-width="1"/>
  {cat_paths}'''

    # Main title
    if is_face:
        # Calligraphic "Fianchetto" + Playfair italic face_label beside it
        f_paths, fw = text_to_svg_paths("Fianchetto", "snell_black", 84.0, 211.0, 144.0, ink)
        if face_label:
            fl_paths, _ = text_to_svg_paths(face_label, "playfair_italic", 36.0, 211.0 + fw + 22.0, 140.0, "#7A5820" if theme == "light" else "#D8B98A")
            title_markup = f"{f_paths}\n{fl_paths}"
        else:
            title_markup = f_paths
    else:
        title_markup, _ = text_to_svg_paths(title, "playfair_normal", 58.0, 211.0, 140.0, ink, letter_spacing_px=-0.4)

    sub_paths, _ = text_to_svg_paths(subtitle, "serif_normal", 21.0, 213.0, 184.0, sub_ink)
    icon_g = embedded_icon_group(46.0, 48.0, 136.0, f"bn_{theme}")
    wm = watermark_miter_group(1080.0, 118.0, 176.0, wm_stroke, wm_op)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <defs>
    <linearGradient id="cardBg_{theme}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg0}"/>
      <stop offset="100%" stop-color="{bg1}"/>
    </linearGradient>
    <filter id="icSh_{theme}" x="-12%" y="-12%" width="124%" height="128%">
      <feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="{icon_shadow}" flood-opacity="0.28"/>
    </filter>
    <clipPath id="cardClip_{theme}"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12"/></clipPath>
  </defs>
  <g clip-path="url(#cardClip_{theme})">
    <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12" fill="url(#cardBg_{theme})"/>
    {wm}
    {triad}
    <rect x="14" y="12" width="{W-28}" height="{H-24}" rx="7" fill="none" stroke="{inner_rule}" stroke-opacity="0.55" stroke-width="1"/>
    <g filter="url(#icSh_{theme})">{icon_g}</g>
    {pill}
    {title_markup}
    {sub_paths}
  </g>
  <rect x="1" y="1" width="{W-2}" height="{H-2}" rx="12" fill="none" stroke="{border}" stroke-width="1.5"/>
</svg>
'''


def make_social_card_svg(
    title: str,
    subtitle: str,
    category: str,
    is_face: bool = False,
    face_label: str = "",
    footer_note: str = "fianchettochess.app  ·  Three engines. On-device. Free software.",
    W: int = 1280,
    H: int = 640,
) -> str:
    """1280x640 (GitHub social preview) or 1200x630 (Open Graph) editorial Study card."""
    # Deep Study Forest outer frame with warm Study Parchment editorial inset
    cat_paths, cat_w = text_to_svg_paths(category.upper(), "mono", 15.0, 98.0, 128.0, "#E6CE9D", letter_spacing_px=2.8)
    pill_w = cat_w + 30.0

    if is_face:
        f_paths, fw = text_to_svg_paths("Fianchetto", "snell_black", 128.0, 82.0, 294.0, "#F5EDD8")
        if face_label:
            fl_paths, _ = text_to_svg_paths(face_label, "playfair_italic", 48.0, 86.0, 362.0, "#D8B98A")
            title_markup = f"{f_paths}\n{fl_paths}"
            sub_y = 424.0
        else:
            title_markup = f_paths
            sub_y = 368.0
    else:
        title_markup, _ = text_to_svg_paths(title, "playfair_normal", 88.0, 82.0, 286.0, "#F5EDD8", letter_spacing_px=-0.6)
        sub_y = 360.0

    # Word-wrap subtitle cleanly into max 2 lines (~54 chars per line)
    words = subtitle.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        if len(cur) + len(w) + 1 <= 50:
            cur = f"{cur} {w}".strip()
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    sub_svg = []
    for idx, line in enumerate(lines[:3]):
        lp, _ = text_to_svg_paths(line, "serif_normal", 27.0, 84.0, sub_y + idx * 40.0, "#D9CEB4")
        sub_svg.append(lp)

    footer_paths, _ = text_to_svg_paths(footer_note, "mono", 15.0, 84.0, H - 62.0, "#EBD5A7", letter_spacing_px=0.8, opacity=0.92)
    icon_size = 330.0
    icon_x = W - icon_size - 84.0
    icon_y = (H - icon_size) / 2.0 - 12.0
    icon_g = embedded_icon_group(icon_x, icon_y, icon_size, f"sc_{W}")
    wm = watermark_miter_group(icon_x + icon_size / 2.0, icon_y + icon_size / 2.0, 440.0, "#D8B98A", 0.12)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
  <defs>
    <radialGradient id="scBg_{W}" cx="74%" cy="46%" r="72%">
      <stop offset="0%" stop-color="#1A4D33"/>
      <stop offset="55%" stop-color="#0F2E1D"/>
      <stop offset="100%" stop-color="#081A10"/>
    </radialGradient>
    <filter id="scSh_{W}" x="-15%" y="-15%" width="130%" height="135%">
      <feDropShadow dx="0" dy="18" stdDeviation="24" flood-color="#030C07" flood-opacity="0.58"/>
    </filter>
  </defs>
  <rect width="{W}" height="{H}" fill="url(#scBg_{W})"/>
  {wm}
  <!-- Double antique brass editorial border -->
  <rect x="26" y="26" width="{W-52}" height="{H-52}" rx="6" fill="none" stroke="#7A5820" stroke-width="1.5"/>
  <rect x="34" y="34" width="{W-68}" height="{H-68}" rx="4" fill="none" stroke="#D8B98A" stroke-opacity="0.30" stroke-width="1"/>
  <!-- Engine triad accent bar -->
  <rect x="84" y="{H-106}" width="44" height="4" rx="2" fill="#3D9966"/>
  <rect x="136" y="{H-106}" width="44" height="4" rx="2" fill="#8C5D88"/>
  <rect x="188" y="{H-106}" width="44" height="4" rx="2" fill="#B8443A"/>

  <rect x="83" y="106" width="{pill_w:.1f}" height="32" rx="3" fill="#18442C" stroke="#D8B98A" stroke-opacity="0.45" stroke-width="1"/>
  {cat_paths}
  {title_markup}
  {"".join(sub_svg)}
  {footer_paths}
  <g filter="url(#scSh_{W})">{icon_g}</g>
</svg>
'''


# ---------------------------------------------------------------------------
# Repository catalog
# ---------------------------------------------------------------------------

REPOS = [
    # (folder_name, banner_title, subtitle, category, is_face, face_label)
    ("Fianchetto", "Fianchetto", "Native chess study, analysis, and repertoire app for macOS, iPadOS, and iOS.", "APPLE FACE", True, "for Apple"),
    ("fianchetto-winui", "Fianchetto", "Native Windows desktop face built with WinUI 3 and FianchettoFaceC.", "WINDOWS FACE", True, "for Windows"),
    ("fianchetto-skip", "Fianchetto", "Native Android face built with Swift, SkipFuse, and FianchettoKit.", "ANDROID FACE", True, "for Android"),
    ("fianchetto-gtk", "Fianchetto", "Native Linux desktop face built with GTK 4, libadwaita, and FianchettoKit.", "LINUX FACE", True, "for Linux"),
    ("fianchetto-cli", "Fianchetto", "Headless analysis, classification, and backup verification command-line tools.", "CLI TOOLS", True, "CLI"),
    ("FianchettoKit", "FianchettoKit", "Shared Swift core: SQLite library, analysis math, drills, sync, and C ABI.", "SHARED CORE KIT", False, ""),
    ("ChessCore", "ChessCore", "Fast, Foundation-only Swift chess rules, perft move generation, FEN, PGN, and UCI.", "CHESS ENGINE CORE", False, ""),
    ("BoardKit", "BoardKit", "Protocol adapters and state reconciliation for Bluetooth & USB chessboards.", "HARDWARE ADAPTERS", False, ""),
    ("SwiftStockfish", "SwiftStockfish", "In-process Stockfish Swift package with C++ UCI bridge and NNUE verification.", "ENGINE WRAPPER", False, ""),
    ("SwiftReckless", "SwiftReckless", "In-process Reckless chess engine Swift package for sharp second-opinion analysis.", "ENGINE WRAPPER", False, ""),
    ("CSQLite", "CSQLite", "Self-contained SQLite 3 amalgamation Swift package for Apple, Linux, Android, and Windows.", "PORTABLE STORAGE", False, ""),
    ("ModelContracts", "ModelContracts", "Cross-runtime Core ML & ONNX tensor contracts, parity fixtures, and asset digests.", "ML CONTRACTS", False, ""),
    ("EloPredictor", "EloPredictor", "Reproducible research and artifact tooling for provider-conditioned Elo estimation.", "RESEARCH", False, ""),
]


def save_ico(src_png: Path, ico_path: Path) -> None:
    im = Image.open(src_png).convert("RGBA")
    ico_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(
        ico_path,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


def main() -> None:
    BRAND_DIR.mkdir(parents=True, exist_ok=True)
    SOCIAL_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Master Icon SVGs
    (BRAND_DIR / "fianchetto-icon.svg").write_text(icon_defs_and_body("ic", True, True, True, 1.0, False))
    (BRAND_DIR / "fianchetto-icon-squircle.svg").write_text(icon_defs_and_body("ics", True, True, True, 1.0, True))
    (BRAND_DIR / "fianchetto-icon-mono.svg").write_text(mono_emblem_svg("#F5EDD8", "#D8B98A"))
    (BRAND_DIR / "apple-layer-background.svg").write_text(icon_defs_and_body("abg", True, False, False, 1.0, False))
    (BRAND_DIR / "apple-layer-middle.svg").write_text(icon_defs_and_body("amd", False, True, False, 1.0, False))
    (BRAND_DIR / "apple-layer-foreground.svg").write_text(icon_defs_and_body("afg", False, False, True, 1.0, False))
    # Android adaptive foreground: scale mark to 0.72 so all 8 rotated corners stay cleanly inside the 66% adaptive safe circle
    (BRAND_DIR / "android-adaptive-foreground.svg").write_text(icon_defs_and_body("aaf", False, True, True, 0.72, False))

    # 2. Master Wordmark SVGs (unclipped Snell Roundhand Black)
    (BRAND_DIR / "wordmark-ink.svg").write_text(wordmark_svg("#1A150E"))
    (BRAND_DIR / "wordmark-parchment.svg").write_text(wordmark_svg("#F5EDD8"))
    (BRAND_DIR / "wordmark-white.svg").write_text(wordmark_svg("#FFFFFF"))
    (BRAND_DIR / "wordmark-tight-white.svg").write_text(wordmark_tight_svg("#F5EDD8"))

    # 3. Website assets (fianchetto.github.io/assets/)
    web_assets = WEB_ROOT / "assets"
    (web_assets / "icon.svg").write_text((BRAND_DIR / "fianchetto-icon-squircle.svg").read_text())
    (web_assets / "wordmark.svg").write_text((BRAND_DIR / "wordmark-parchment.svg").read_text())
    rsvg_png(BRAND_DIR / "fianchetto-icon-squircle.svg", web_assets / "icon-512.png", 512, 512)
    rsvg_png(BRAND_DIR / "fianchetto-icon-squircle.svg", web_assets / "icon-64.png", 64, 64)
    rsvg_png(BRAND_DIR / "fianchetto-icon-squircle.svg", web_assets / "icon-32.png", 32, 32)
    rsvg_png(BRAND_DIR / "wordmark-parchment.svg", web_assets / "wordmark.png", 2202, 702)

    # Website 1200x630 Open Graph card
    og_svg = make_social_card_svg(
        "Fianchetto",
        "A serious chess companion — Stockfish, Maia, and Reckless, all on-device.",
        "THE STUDY  ·  OPEN-SOURCE CHESS WORKBENCH",
        is_face=True,
        face_label="",
        footer_note="fianchettochess.app  ·  macOS · iPadOS · iOS · Android · Windows · Linux",
        W=1200,
        H=630,
    )
    (BRAND_DIR / "og-card.svg").write_text(og_svg)
    rsvg_png(BRAND_DIR / "og-card.svg", web_assets / "og-card.png", 1200, 630)

    # 4. Apple app icons & wordmarks (Fianchetto/)
    apple_icon_assets = CHESS_ROOT / "Fianchetto" / "Fianchetto" / "Fianchetto.icon" / "Assets"
    if apple_icon_assets.exists():
        rsvg_png(BRAND_DIR / "apple-layer-background.svg", apple_icon_assets / "background.png", 2048, 2048)
        rsvg_png(BRAND_DIR / "apple-layer-middle.svg", apple_icon_assets / "middle.png", 2048, 2048)
        rsvg_png(BRAND_DIR / "apple-layer-foreground.svg", apple_icon_assets / "foreground.png", 2048, 2048)
        (apple_icon_assets.parent / "icon.json").write_text('''{
  "fill" : {
    "automatic-gradient" : "extended-srgb:0.05882,0.18039,0.11373,1.00000"
  },
  "groups" : [
    {
      "layers" : [
        {
          "glass" : true,
          "image-name" : "foreground.png",
          "name" : "foreground",
          "position" : {
            "scale" : 1,
            "translation-in-points" : [
              0,
              0
            ]
          }
        },
        {
          "glass" : true,
          "image-name" : "middle.png",
          "name" : "middle",
          "position" : {
            "scale" : 1,
            "translation-in-points" : [
              0,
              0
            ]
          }
        },
        {
          "glass" : false,
          "image-name" : "background.png",
          "name" : "background",
          "position" : {
            "scale" : 1,
            "translation-in-points" : [
              0,
              0
            ]
          }
        }
      ],
      "shadow" : {
        "kind" : "neutral",
        "opacity" : 0.45
      },
      "translucency" : {
        "enabled" : true,
        "value" : 0.45
      }
    }
  ],
  "supported-platforms" : {
    "circles" : [
      "watchOS"
    ],
    "squares" : "shared"
  }
}
''')
    apple_docs = CHESS_ROOT / "Fianchetto" / "docs"
    if apple_docs.exists():
        rsvg_png(BRAND_DIR / "fianchetto-icon-squircle.svg", apple_docs / "icon.png", 512, 512)
        rsvg_png(BRAND_DIR / "wordmark-ink.svg", apple_docs / "title-light.png", 2202, 702)
        rsvg_png(BRAND_DIR / "wordmark-white.svg", apple_docs / "title-dark.png", 2202, 702)

    # 5. Windows icons (fianchetto-winui/)
    win_icons = CHESS_ROOT / "fianchetto-winui" / "src" / "Fianchetto" / "Assets" / "AppIcons"
    if win_icons.exists():
        rsvg_png(BRAND_DIR / "fianchetto-icon-squircle.svg", win_icons / "icon-source-512.png", 512, 512)
        for name, sz in [
            ("Square44x44Logo.png", 44),
            ("Square44x44Logo.scale-200.png", 88),
            ("Square150x150Logo.png", 150),
            ("Square150x150Logo.scale-200.png", 300),
            ("StoreLogo.png", 50),
            ("StoreLogo.scale-200.png", 100),
        ]:
            rsvg_png(BRAND_DIR / "fianchetto-icon-squircle.svg", win_icons / name, sz, sz)
        save_ico(win_icons / "icon-source-512.png", win_icons / "Fianchetto.ico")
        rsvg_png(BRAND_DIR / "wordmark-tight-white.svg", win_icons / "Wordmark.png", 2162, 348)

    # 6. Linux GTK hicolor icons (fianchetto-gtk/)
    gtk_hicolor = CHESS_ROOT / "fianchetto-gtk" / "data" / "icons" / "hicolor"
    if gtk_hicolor.exists():
        for sz in [48, 64, 128, 256, 512]:
            rsvg_png(
                BRAND_DIR / "fianchetto-icon-squircle.svg",
                gtk_hicolor / f"{sz}x{sz}" / "apps" / "app.fianchettochess.Fianchetto.png",
                sz,
                sz,
            )

    # 7. Android / Skip icons (fianchetto-skip/)
    skip_res = CHESS_ROOT / "fianchetto-skip" / "Android" / "app" / "src" / "main" / "res"
    if skip_res.exists():
        rsvg_png(BRAND_DIR / "apple-layer-background.svg", skip_res / "drawable" / "ic_launcher_background.png", 432, 432)
        rsvg_png(BRAND_DIR / "android-adaptive-foreground.svg", skip_res / "drawable" / "ic_launcher_foreground.png", 864, 864)
        for density, sz in [("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)]:
            rsvg_png(BRAND_DIR / "fianchetto-icon-squircle.svg", skip_res / f"mipmap-{density}" / "ic_launcher.png", sz, sz)
    skip_xc = CHESS_ROOT / "fianchetto-skip" / "Sources" / "Fianchetto" / "Resources" / "Module.xcassets"
    if skip_xc.exists():
        tmp384 = BRAND_DIR / "_tmp_384.png"
        rsvg_png(BRAND_DIR / "fianchetto-icon.svg", tmp384, 384, 384)
        Image.open(tmp384).convert("RGB").save(skip_xc / "app-icon.imageset" / "app-icon.png", "PNG")
        tmp384.unlink(missing_ok=True)
        rsvg_png(BRAND_DIR / "wordmark-parchment.svg", skip_xc / "wordmark.imageset" / "wordmark.png", 1520, 596)

    # 8. Docs site assets (FianchettoKit + public package docs-sites)
    kit_docs_assets = CHESS_ROOT / "FianchettoKit" / "docs-site" / "docs" / "assets"
    if kit_docs_assets.parent.exists():
        kit_docs_assets.mkdir(parents=True, exist_ok=True)
        (kit_docs_assets / "logo.svg").write_text((BRAND_DIR / "fianchetto-icon-mono.svg").read_text())
        rsvg_png(BRAND_DIR / "fianchetto-icon-squircle.svg", kit_docs_assets / "favicon.png", 64, 64)
    for pkg in ["ChessCore", "BoardKit", "SwiftStockfish", "SwiftReckless", "EloPredictor"]:
        pkg_assets = CHESS_ROOT / pkg / "docs-site" / "docs" / "assets"
        if (pkg_assets / "icon.png").exists():
            rsvg_png(BRAND_DIR / "fianchetto-icon-squircle.svg", pkg_assets / "icon.png", 128, 128)

    # 9. Unified Light & Dark README banners + 1280x640 Social Preview Cards for all repos
    for folder, title, subtitle, category, is_face, face_label in REPOS:
        repo_path = CHESS_ROOT / folder
        if not repo_path.exists():
            continue
        entries = set(os.listdir(repo_path))
        docs_name = "Docs" if "Docs" in entries and "docs" not in entries else "docs"
        banner_dir = repo_path / docs_name / "brand"
        banner_dir.mkdir(parents=True, exist_ok=True)
        light_svg = make_repo_banner_svg(title, subtitle, category, "light", is_face, face_label)
        dark_svg = make_repo_banner_svg(title, subtitle, category, "dark", is_face, face_label)
        (banner_dir / "banner-light.svg").write_text(light_svg)
        (banner_dir / "banner-dark.svg").write_text(dark_svg)

        social_svg = make_social_card_svg(title, subtitle, category, is_face, face_label)
        slug = folder.lower()
        sc_svg_path = SOCIAL_DIR / f"{slug}.svg"
        sc_png_path = SOCIAL_DIR / f"{slug}.png"
        sc_svg_path.write_text(social_svg)
        rsvg_png(sc_svg_path, sc_png_path, 1280, 640)

    # 10. Org Profile banner (for fianchettochess/.github)
    org_light = make_repo_banner_svg(
        "Fianchetto",
        "One shared Swift chess core across Apple, Android, Windows, Linux, and CLI.",
        "FIANCHETTOCHESS ORGANIZATION",
        "light",
        True,
        "Ecosystem",
    )
    org_dark = make_repo_banner_svg(
        "Fianchetto",
        "One shared Swift chess core across Apple, Android, Windows, Linux, and CLI.",
        "FIANCHETTOCHESS ORGANIZATION",
        "dark",
        True,
        "Ecosystem",
    )
    (BRAND_DIR / "org-banner-light.svg").write_text(org_light)
    (BRAND_DIR / "org-banner-dark.svg").write_text(org_dark)

    print("Brand export complete across all repositories and platforms.")


if __name__ == "__main__":
    main()
