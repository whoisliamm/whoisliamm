"""Generator visual README profil whoisliamm (gaya "midnight glow").

Menulis semua SVG ke ../assets dan halaman pratinjau ke ../preview/.
Semua teks diubah menjadi path dari Plus Jakarta Sans (../fonts), jadi tampil sama
di GitHub walau SVG di dalam <img> tidak bisa memuat font web.
Garis cahaya acak memakai seed tetap; ganti SEED untuk susunan lain.

Pemakaian:
    pip install fonttools uharfbuzz
    python scripts/generate.py
"""

from __future__ import annotations

import random
from functools import lru_cache
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

SEED = 7
W = 1200
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PREVIEW = ROOT / "preview"
FONT_FILE = ROOT / "fonts" / "PlusJakartaSans[wght].ttf"

NAME = "whoisliamm"
ROLE = "Web designer & developer"

# ---------------------------------------------------------------- warna
BG_BASE = "#03050D"
BG_NAVY = "#0A1238"
BG_TOP = "#1A31AE"
BLUE = "#2F5BFF"
BLUE_GLOW = "#5B83FF"
STREAK = "#9DB2FF"
TEXT = "#F2F5FF"
TEXT_MUTED = "#98A2C6"
TEXT_DIM = "#5E6789"
CARD_BORDER = "#1E2B63"
CARD_TOP = "#0D1538"
CARD_BOTTOM = "#070B1C"
STATUS = "#4ADE80"

# Denyut glow pelan, dimatikan bila pengguna memilih kurangi animasi
ANIM_STYLE = (
    "<style>"
    "@keyframes pulse{0%,100%{opacity:.85}50%{opacity:1}}"
    ".glow{animation:pulse 6s ease-in-out infinite}"
    "@media (prefers-reduced-motion: reduce){.glow{animation:none}}"
    "</style>"
)

# ======================================================================
# Teks sebagai path
# ======================================================================

_FONT_DATA = FONT_FILE.read_bytes()


def esc(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


@lru_cache(maxsize=None)
def hb_font(weight: int) -> hb.Font:
    font = hb.Font(hb.Face(hb.Blob(_FONT_DATA)))
    font.set_variations({"wght": weight})
    return font


def _shape(text: str, weight: int):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hb_font(weight), buf, {"kern": True, "liga": True})
    return buf.glyph_infos, buf.glyph_positions


def measure(text: str, size: float, weight: int = 400, spacing: float = 0) -> float:
    _, pos = _shape(text, weight)
    scale = size / hb_font(weight).face.upem
    return sum(p.x_advance for p in pos) * scale + spacing * len(pos)


def text_path(text: str, x: float, y: float, size: float, weight: int = 400, fill: str = TEXT,
              anchor: str = "start", spacing: float = 0, extra: str = "") -> str:
    """Satu <path> berisi seluruh glyph; (x, y) = titik baseline."""
    font = hb_font(weight)
    scale = size / font.face.upem
    width = measure(text, size, weight, spacing)
    if anchor == "middle":
        x -= width / 2
    elif anchor == "end":
        x -= width
    infos, pos = _shape(text, weight)
    pen = SVGPathPen(None, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    cursor = x
    for info, p in zip(infos, pos):
        gx = cursor + p.x_offset * scale
        gy = y - p.y_offset * scale
        font.draw_glyph_with_pen(info.codepoint, TransformPen(pen, (scale, 0, 0, -scale, gx, gy)))
        cursor += p.x_advance * scale + spacing
    return f'<path d="{pen.getCommands()}" fill="{fill}"{extra}/>'


def wrap(text: str, size: float, weight: int, max_w: float) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and measure(trial, size, weight) > max_w:
            lines.append(line)
            line = word
        else:
            line = trial
    if line:
        lines.append(line)
    return lines


def lines_path(lines: list[str], x: float, y0: float, size: float, weight: int, fill: str, gap: float,
               anchor: str = "start", spacing: float = 0) -> str:
    return "".join(text_path(l, x, y0 + i * gap, size, weight, fill, anchor, spacing) for i, l in enumerate(lines))


# ======================================================================
# Bagian umum
# ======================================================================

def svg_open(height: int, label: str, extra_defs: str = "", animated: bool = False) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" '
        f'role="img" aria-label="{esc(label)}">'
        + (ANIM_STYLE if animated else "")
        + "<defs>"
        + f'<clipPath id="panel"><rect width="{W}" height="{height}" rx="22"/></clipPath>'
        + '<filter id="blur6" x="-50%" y="-10%" width="200%" height="120%"><feGaussianBlur stdDeviation="6"/></filter>'
        + f'<linearGradient id="streakDown" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{STREAK}"/><stop offset="1" stop-color="{STREAK}" stop-opacity="0"/></linearGradient>'
        + f'<linearGradient id="streakUp" x1="0" y1="1" x2="0" y2="0">'
        f'<stop offset="0" stop-color="{STREAK}"/><stop offset="1" stop-color="{STREAK}" stop-opacity="0"/></linearGradient>'
        + f'<linearGradient id="hair" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{BLUE}" stop-opacity="0"/><stop offset=".5" stop-color="{BLUE_GLOW}"/>'
        f'<stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></linearGradient>'
        + extra_defs
        + "</defs>"
    )


def sparkle(cx: float, cy: float, r: float, fill: str) -> str:
    k = r * 0.18
    d = (
        f"M{cx},{cy - r} C{cx + k},{cy - k} {cx + k},{cy - k} {cx + r},{cy} "
        f"C{cx + k},{cy + k} {cx + k},{cy + k} {cx},{cy + r} "
        f"C{cx - k},{cy + k} {cx - k},{cy + k} {cx - r},{cy} "
        f"C{cx - k},{cy - k} {cx - k},{cy - k} {cx},{cy - r}Z"
    )
    return f'<path d="{d}" fill="{fill}"/>'


def streaks(rng: random.Random, height: int, count: int, blurred: int, from_bottom: bool = False,
            spread: float = 0.30) -> str:
    """Garis cahaya vertikal acak, lebih rapat di tengah seperti tirai cahaya."""

    def one() -> str:
        x = rng.gauss(W / 2, W * spread)
        while not 12 < x < W - 20:
            x = rng.gauss(W / 2, W * spread)
        w = rng.uniform(1, 8)
        h = height * rng.uniform(0.35, 0.95)
        y = height - h if from_bottom else 0
        op = rng.uniform(0.04, 0.32)
        grad = "streakUp" if from_bottom else "streakDown"
        return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="url(#{grad})" opacity="{op:.2f}"/>'

    sharp = "".join(one() for _ in range(count))
    soft = "".join(one() for _ in range(blurred))
    return f'<g filter="url(#blur6)">{soft}</g><g>{sharp}</g>'


def hairline(x1: float, x2: float, y: float, opacity: float = 1) -> str:
    return f'<rect x="{x1}" y="{y}" width="{x2 - x1}" height="1" fill="url(#hair)" opacity="{opacity}"/>'


def status_pill(right: float, cy: float, label: str) -> str:
    """Pill kaca (putih 6%, border 14%) dengan titik status hijau."""
    size, h = 14.5, 34
    w = measure(label, size, 500) + 16 + 16 + 16
    x = right - w
    return (
        f'<rect x="{x:.1f}" y="{cy - h / 2}" width="{w:.1f}" height="{h}" rx="{h / 2}" '
        f'fill="#FFFFFF" fill-opacity=".06" stroke="#FFFFFF" stroke-opacity=".14"/>'
        f'<circle cx="{x + 20:.1f}" cy="{cy}" r="7" fill="{STATUS}" opacity=".18"/>'
        f'<circle cx="{x + 20:.1f}" cy="{cy}" r="3.6" fill="{STATUS}"/>'
        + text_path(label, x + 32, cy + 5, size, 500, TEXT)
    )


# ======================================================================
# header.svg
# ======================================================================

def header(rng: random.Random) -> str:
    H = 600
    defs = (
        f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{BG_TOP}"/><stop offset=".32" stop-color="{BG_NAVY}"/>'
        f'<stop offset="1" stop-color="{BG_BASE}"/></linearGradient>'
        f'<radialGradient id="topGlow" cx=".5" cy="0" r=".62">'
        f'<stop offset="0" stop-color="#4F75FF" stop-opacity=".55"/>'
        f'<stop offset="1" stop-color="#4F75FF" stop-opacity="0"/></radialGradient>'
    )
    label = (f"{NAME}, {ROLE}. I design websites in Figma and build them until they're live. "
             "Tools: Figma, WordPress, Elementor, HTML and CSS, TypeScript, Cloudflare.")
    s = [svg_open(H, label, defs, animated=True), '<g clip-path="url(#panel)">']
    s.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    s.append(f'<rect class="glow" width="{W}" height="{H}" fill="url(#topGlow)"/>')
    s.append(streaks(rng, H, 60, 25))

    # Nav: wordmark, pemisah, peran; status di kanan
    name_w = measure(NAME, 21, 700, -0.6)
    s.append(text_path(NAME, 40, 59, 21, 700, TEXT, spacing=-0.6))
    s.append(f'<rect x="{40 + name_w + 14:.1f}" y="43" width="1" height="18" fill="#FFFFFF" opacity=".22"/>')
    # Peran duduk di atas garis cahaya paling terang; warna lebih terang agar tetap 4.5:1
    s.append(text_path(ROLE, 40 + name_w + 29, 57.5, 15, 400, "#ECEFFC"))
    s.append(status_pill(W - 40, 52, "Open for projects"))

    # Judul jadi satu-satunya fokus
    s.append(lines_path(["I design websites in Figma", "and build them until they're live"],
                        W / 2, 200, 52, 600, TEXT, 62, "middle", -1.6))
    s.append(lines_path([
        "Every page starts in Figma, then gets built in WordPress and Elementor.",
        "When the tool I need doesn't exist yet, I write the code myself.",
    ], W / 2, 324, 17, 400, TEXT_MUTED, 28, "middle"))

    s.append(hairline(150, 1050, 430, 0.9))
    tools = ["Figma", "WordPress", "Elementor", "HTML & CSS", "TypeScript", "Cloudflare"]
    step = 900 / len(tools)
    for i, tool in enumerate(tools):
        s.append(text_path(tool, 150 + step * (i + 0.5), 505, 18, 700, TEXT_DIM, "middle"))

    s.append("</g></svg>")
    return "".join(s)


# ======================================================================
# Tombol
# ======================================================================

def button(label: str, primary: bool) -> str:
    size, h = 15.5, 52
    icon_w = 24 if primary else 0
    tw = measure(label, size, 600)
    w = round(tw + icon_w + 52)
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(label)}">',
        '<defs><linearGradient id="btn" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#3A66FF"/><stop offset="1" stop-color="#2447D6"/></linearGradient></defs>',
    ]
    tx = (w - tw - icon_w) / 2
    if primary:
        s.append(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="11" fill="url(#btn)"/>')
        s.append(f'<rect x="10" y="1" width="{w - 20}" height="1" rx=".5" fill="#FFFFFF" opacity=".45"/>')
        s.append(sparkle(tx + 7, h / 2, 6.5, "#FFFFFF"))
        s.append(text_path(label, tx + icon_w, h / 2 + 5.5, size, 600, "#FFFFFF"))
    else:
        s.append(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="11" fill="#0C1230" stroke="#34418A"/>')
        s.append(text_path(label, tx, h / 2 + 5.5, size, 600, TEXT))
    s.append("</svg>")
    return "".join(s)


# ======================================================================
# work.svg
# ======================================================================

def dark_panel_defs() -> str:
    return (
        f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{CARD_BOTTOM}"/><stop offset="1" stop-color="{BG_BASE}"/></linearGradient>'
        f'<radialGradient id="softGlow" cx=".5" cy="0" r=".55">'
        f'<stop offset="0" stop-color="{BLUE}" stop-opacity=".28"/>'
        f'<stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="card" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{CARD_TOP}"/><stop offset="1" stop-color="{CARD_BOTTOM}"/></linearGradient>'
    )


def icon_box(x: float, y: float, glyph: str) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="40" height="40" rx="10" fill="{BLUE}" fill-opacity=".14" '
        f'stroke="{BLUE}" stroke-opacity=".45"/>'
        f'<g transform="translate({x + 10} {y + 10})" fill="none" stroke="{BLUE_GLOW}" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round">{glyph}</g>'
    )


# Ikon dipilih sesuai isi kartu: bingkai desain, susunan section, dan terminal kode
GLYPH_FRAMES = '<rect x="1" y="3" width="11" height="14" rx="2"/><rect x="14" y="7" width="5" height="10" rx="1.5"/><path d="M4 7h5M4 10h3"/>'
GLYPH_LAYOUT = '<rect x="1" y="1" width="18" height="18" rx="3"/><path d="M1 7h18M8 7v12"/>'
GLYPH_CODE = '<path d="M6.5 5 1.5 10l5 5M13.5 5l5 5-5 5M11.5 3l-3 14"/>'


def illo_box(x: float, y: float, w: float, h: float) -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#050816" stroke="{CARD_BORDER}"/>'


def bar(x: float, y: float, w: float, h: float = 5, op: float = 0.6, fill: str = TEXT_DIM) -> str:
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="{h / 2}" fill="{fill}" opacity="{op}"/>'


def illo_figma(x: float, y: float, w: float, h: float) -> str:
    """Bingkai desktop dan mobile berdampingan, seperti di kanvas Figma."""
    s = [illo_box(x, y, w, h)]
    # Desktop
    dx, dy, dw, dh = x + 16, y + 30, w * 0.58, h - 46
    s.append(text_path("Desktop", dx, dy - 8, 11, 500, TEXT_MUTED))
    s.append(f'<rect x="{dx}" y="{dy}" width="{dw:.1f}" height="{dh}" rx="6" fill="#FFFFFF" fill-opacity=".04" stroke="{BLUE_GLOW}" stroke-opacity=".7"/>')
    s.append(f'<rect x="{dx + 10}" y="{dy + 10}" width="{dw - 20:.1f}" height="30" rx="4" fill="{BLUE}" fill-opacity=".25"/>')
    s.append(bar(dx + 10, dy + 50, dw * 0.5, op=0.9))
    s.append(bar(dx + 10, dy + 61, dw * 0.7))
    s.append(bar(dx + 10, dy + 72, dw * 0.4))
    # Mobile
    mw = w * 0.22
    mx, my, mh = x + w - 16 - mw, dy, dh
    s.append(text_path("Mobile", mx, my - 8, 11, 500, TEXT_MUTED))
    s.append(f'<rect x="{mx:.1f}" y="{my}" width="{mw:.1f}" height="{mh}" rx="8" fill="#FFFFFF" fill-opacity=".04" stroke="#FFFFFF" stroke-opacity=".14"/>')
    s.append(f'<rect x="{mx + 7:.1f}" y="{my + 9}" width="{mw - 14:.1f}" height="24" rx="4" fill="{BLUE}" fill-opacity=".25"/>')
    s.append(bar(mx + 7, my + 42, mw * 0.6, op=0.9))
    s.append(bar(mx + 7, my + 53, mw * 0.75))
    s.append(bar(mx + 7, my + 64, mw * 0.5))
    return "".join(s)


def illo_elementor(x: float, y: float, w: float, h: float) -> str:
    """Section bergaris putus-putus berisi dua kolom, seperti di editor Elementor."""
    s = [illo_box(x, y, w, h)]
    lw = measure("Section", 11, 500) + 16
    s.append(f'<rect x="{x + 16}" y="{y + 14}" width="{lw:.1f}" height="20" rx="6" fill="{BLUE}" fill-opacity=".18" stroke="{BLUE}" stroke-opacity=".6"/>')
    s.append(text_path("Section", x + 16 + lw / 2, y + 28, 11, 500, BLUE_GLOW, "middle"))
    bx, by, bw, bh = x + 16, y + 42, w - 32, h - 58
    s.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="8" fill="none" stroke="{BLUE_GLOW}" stroke-opacity=".55" stroke-dasharray="5 4"/>')
    col = (bw - 30) / 2
    for i in range(2):
        cx = bx + 10 + i * (col + 10)
        s.append(f'<rect x="{cx}" y="{by + 10}" width="{col}" height="{bh - 20}" rx="6" fill="#FFFFFF" fill-opacity=".04" stroke="#FFFFFF" stroke-opacity=".08"/>')
        s.append(bar(cx + 10, by + 20, col * 0.55, 6, 0.9))
        s.append(bar(cx + 10, by + 33, col * 0.8, op=0.5))
        s.append(bar(cx + 10, by + 44, col * 0.65, op=0.5))
    return "".join(s)


def illo_tools(rng: random.Random, x: float, y: float, w: float, h: float) -> str:
    """Chat dengan bot QR: URL dikirim, bot membalas file QR (proyek QR Generator)."""
    s = [illo_box(x, y, w, h)]
    # Pesan pengguna (kanan)
    url = "example.com/menu"
    uw = measure(url, 11, 500) + 22
    s.append(f'<rect x="{x + w - 16 - uw:.1f}" y="{y + 16}" width="{uw:.1f}" height="26" rx="9" fill="{BLUE}" fill-opacity=".85"/>')
    s.append(text_path(url, x + w - 16 - uw + 11, y + 33, 11, 500, "#FFFFFF"))
    # Balasan bot (kiri): QR + nama file
    bx, by, bw, bh = x + 16, y + 52, w * 0.62, h - 68
    s.append(f'<rect x="{bx}" y="{by}" width="{bw:.1f}" height="{bh}" rx="9" fill="#FFFFFF" fill-opacity=".05" stroke="#FFFFFF" stroke-opacity=".1"/>')
    q = bh - 20
    qx, qy = bx + 10, by + 10
    s.append(f'<rect x="{qx}" y="{qy}" width="{q}" height="{q}" rx="4" fill="#F2F5FF"/>')
    n = 11
    m = (q - 8) / n
    cells = []
    for r in range(n):
        for c in range(n):
            finder = (r < 3 and c < 3) or (r < 3 and c >= n - 3) or (r >= n - 3 and c < 3)
            if finder:
                continue
            if rng.random() < 0.45:
                cells.append(f'<rect x="{qx + 4 + c * m:.1f}" y="{qy + 4 + r * m:.1f}" width="{m:.1f}" height="{m:.1f}" fill="#0A1238"/>')
    for fx, fy in ((0, 0), (n - 3, 0), (0, n - 3)):
        px, py = qx + 4 + fx * m, qy + 4 + fy * m
        cells.append(f'<rect x="{px + m * 0.25:.1f}" y="{py + m * 0.25:.1f}" width="{m * 2.5:.1f}" height="{m * 2.5:.1f}" fill="none" stroke="#0A1238" stroke-width="{m * 0.5:.1f}"/>')
        cells.append(f'<rect x="{px + m:.1f}" y="{py + m:.1f}" width="{m:.1f}" height="{m:.1f}" fill="#0A1238"/>')
    s.append("".join(cells))
    tx = qx + q + 12
    s.append(text_path("qr-menu.png", tx, by + 26, 11.5, 600, TEXT))
    s.append(text_path("4000 px", tx, by + 43, 11, 400, TEXT_MUTED))
    s.append(bar(tx, by + 54, bw - (tx - bx) - 12, 4, 0.5))
    return "".join(s)


def card(x: float, y: float, w: float, h: float, glyph: str, title: str, body: str, illo: str) -> str:
    s = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="url(#card)" stroke="{CARD_BORDER}"/>',
        hairline(x + 28, x + w - 28, y, 0.85),
        icon_box(x + 24, y + 28, glyph),
        text_path(title, x + 24, y + 102, 20, 600, TEXT, spacing=-0.3),
    ]
    lines = wrap(body, 15.5, 400, w - 48)
    s.append(lines_path(lines, x + 24, y + 134, 15.5, 400, TEXT_MUTED, 24))
    s.append(illo)
    return "".join(s)


def work(rng: random.Random) -> str:
    H = 640
    label = "What I do: UI design in Figma, WordPress and Elementor builds, and tools and automation."
    s = [svg_open(H, label, dark_panel_defs(), animated=True), '<g clip-path="url(#panel)">']
    s.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    s.append(f'<rect class="glow" width="{W}" height="{H}" fill="url(#softGlow)"/>')
    s.append(text_path("What I do", W / 2, 76, 15, 500, BLUE_GLOW, "middle"))
    s.append(lines_path(["One workflow, from a Figma frame", "to a website that's live"],
                        W / 2, 126, 36, 600, TEXT, 44, "middle", -1))

    cw = (W - 96 - 48) / 3
    cy, ch = 222, 378
    ix = lambda i: 48 + i * (cw + 24)
    iy, iw, ih = cy + 212, cw - 48, ch - 236
    cards = [
        (GLYPH_FRAMES, "UI design in Figma",
         "Layouts, components, and mobile versions are designed in Figma before anything gets built.",
         illo_figma(ix(0) + 24, iy, iw, ih)),
        (GLYPH_LAYOUT, "WordPress & Elementor",
         "Designs move into Elementor with the same spacing, fonts, and colors, then get checked on tablet and mobile.",
         illo_elementor(ix(1) + 24, iy, iw, ih)),
        (GLYPH_CODE, "Tools & automation",
         "When the tool I need doesn't exist, I build it, like a Telegram QR bot that runs free on Cloudflare.",
         illo_tools(rng, ix(2) + 24, iy, iw, ih)),
    ]
    for i, (glyph, title, body, illo) in enumerate(cards):
        s.append(card(ix(i), cy, cw, ch, glyph, title, body, illo))
    s.append("</g></svg>")
    return "".join(s)


# ======================================================================
# section-stats.svg
# ======================================================================

def section_stats(rng: random.Random) -> str:
    H = 170
    s = [svg_open(H, "Activity: my work on GitHub", dark_panel_defs(), animated=True), '<g clip-path="url(#panel)">']
    s.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    s.append(f'<rect class="glow" width="{W}" height="{H}" fill="url(#softGlow)"/>')
    s.append(text_path("Activity", W / 2, 70, 15, 500, BLUE_GLOW, "middle"))
    s.append(text_path("My work on GitHub", W / 2, 118, 36, 600, TEXT, "middle", -1))
    s.append(hairline(300, 900, H - 1, 0.7))
    s.append("</g></svg>")
    return "".join(s)


# ======================================================================
# footer.svg
# ======================================================================

def footer(rng: random.Random) -> str:
    H = 460
    defs = (
        f'<radialGradient id="horizon" cx=".5" cy=".5" r=".5">'
        f'<stop offset="0" stop-color="{BLUE}" stop-opacity=".75"/>'
        f'<stop offset=".55" stop-color="{BLUE}" stop-opacity=".22"/>'
        f'<stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="horizonLine" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{STREAK}" stop-opacity="0"/><stop offset=".5" stop-color="#FFFFFF"/>'
        f'<stop offset="1" stop-color="{STREAK}" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="word" x1="0" x2="0" y1="330" y2="470" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="#8E9BCB" stop-opacity=".6"/>'
        f'<stop offset="1" stop-color="#8E9BCB" stop-opacity=".14"/></linearGradient>'
        '<filter id="blur24" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="24"/></filter>'
    )
    label = "Have a website you want built? Tell me what you want to make."
    s = [svg_open(H, label, defs, animated=True), '<g clip-path="url(#panel)">']
    s.append(f'<rect width="{W}" height="{H}" fill="{BG_BASE}"/>')
    s.append(streaks(rng, H, 40, 16, from_bottom=True, spread=0.26))

    s.append(text_path("Have a website you want built?", 64, 104, 36, 600, TEXT, spacing=-1))
    s.append(lines_path(["Tell me what you want to make.",
                         "I'll take it from the first Figma frame to the live site."],
                        64, 146, 17, 400, TEXT_MUTED, 28))

    # Cakrawala: glow elips besar + garis terang tipis
    s.append(f'<g class="glow"><ellipse cx="600" cy="312" rx="560" ry="96" fill="url(#horizon)" filter="url(#blur24)"/></g>')
    s.append(f'<rect x="220" y="296" width="760" height="1.5" fill="url(#horizonLine)" opacity=".9"/>')
    s.append(f'<rect x="420" y="295.5" width="360" height="2.5" rx="1.2" fill="url(#horizonLine)" filter="url(#blur6)" opacity=".8"/>')

    # Wordmark raksasa, sedikit terpotong di tepi bawah
    s.append(text_path(NAME, W / 2, 480, 184, 800, "url(#word)", "middle", -8))
    s.append("</g></svg>")
    return "".join(s)


# ======================================================================
# Pratinjau
# ======================================================================

PREVIEW_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Profile README preview</title>
<style>
body{margin:0;font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}
.page{max-width:900px;margin:0 auto;padding:32px 24px;display:flex;flex-direction:column;gap:16px}
.light{background:#ffffff}.dark{background:#0d1117}
img{display:block;width:100%;height:auto}
.btns{display:flex;justify-content:center;gap:10px}.btns img{width:auto;height:52px}
.note{font:13px/1.4 sans-serif;color:#8b949e;text-align:center;border:1px dashed #8b949e;border-radius:12px;padding:28px}
</style></head>
<body class="THEME"><div class="page">
<img src="../assets/header.svg" alt="">
<div class="btns"><img src="../assets/btn-primary.svg" alt=""><img src="../assets/btn-secondary.svg" alt=""></div>
<img src="../assets/work.svg" alt="">
<img src="../assets/section-stats.svg" alt="">
<div class="note">github-readme-stats, top-langs, and the activity graph load here on GitHub</div>
<img src="../assets/footer.svg" alt="">
</div></body></html>
"""


def main() -> None:
    rng = random.Random(SEED)
    ASSETS.mkdir(exist_ok=True)
    PREVIEW.mkdir(exist_ok=True)
    files = {
        "header.svg": header(rng),
        "btn-primary.svg": button("View portfolio", primary=True),
        "btn-secondary.svg": button("Email me", primary=False),
        "work.svg": work(rng),
        "section-stats.svg": section_stats(rng),
        "footer.svg": footer(rng),
    }
    for name, svg in files.items():
        (ASSETS / name).write_text(svg, encoding="utf-8")
        print(f"assets/{name}  {len(svg) / 1024:.1f} KB")
    for theme in ("light", "dark"):
        (PREVIEW / f"preview-{theme}.html").write_text(PREVIEW_HTML.replace("THEME", theme), encoding="utf-8")
    print("preview/preview-light.html, preview/preview-dark.html")


if __name__ == "__main__":
    main()
