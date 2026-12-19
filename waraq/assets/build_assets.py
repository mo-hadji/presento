"""Build the illustration and icon PNGs from the vendored SVGs.

Run by hand when the art changes; the app only ever reads the built PNGs.

    python3 -m waraq.assets.build_assets          # from the repo root

The source SVGs are unDraw (undraw.co) and Lucide (lucide.dev). They are
recoloured here, once, to the Waraq palette so that every picture sits on the
navy panel as if it was drawn for it: cream figures, deep navy paper, terracotta
accents, skin tones left alone.
"""

from __future__ import annotations

import os
import re

import cairosvg

HERE = os.path.dirname(os.path.abspath(__file__))
SVG_ILL = os.path.join(HERE, "illustrations")
SVG_ICO = os.path.join(HERE, "icons")
OUT = os.path.join(HERE, "png")

CREAM = "F4EFE6"
CREAM_DIM = "D9D2C5"
NAVY_MID = "38425F"
NAVY_MID_HI = "465270"
ACCENT = "E0703F"
SAGE = "86BFA6"

# source hex -> palette hex (lowercase, with the leading #)
MAP = {
    # structure and figures
    "#2f2e41": "#" + CREAM, "#3f3d56": "#" + CREAM,
    "#535461": "#" + CREAM_DIM, "#565171": "#" + CREAM_DIM,
    "#000": "#" + CREAM, "#000000": "#" + CREAM,
    # paper, cards and screens inside the drawing
    "#fff": "#" + NAVY_MID_HI, "#ffffff": "#" + NAVY_MID_HI,
    "#f2f2f2": "#" + NAVY_MID, "#f0f0f0": "#" + NAVY_MID,
    "#e6e6e6": "#" + NAVY_MID, "#e6e7e8": "#" + NAVY_MID,
    "#e0e0e0": "#" + NAVY_MID, "#e4e4e4": "#" + NAVY_MID,
    "#ccc": "#" + NAVY_MID, "#cacaca": "#" + NAVY_MID,
    "#cbcbcb": "#" + NAVY_MID, "#b3b3b3": "#" + NAVY_MID_HI,
    # accent
    "#6c63ff": "#" + ACCENT, "#ff6584": "#" + ACCENT,
    "#57b894": "#" + SAGE,
    # skin and hair stay as drawn
}

ILLUSTRATIONS = [
    "ideas", "goal", "target", "growth-analytics", "charts", "business-analytics",
    "team-collaboration", "meeting", "launching", "finance", "invest", "security",
    "education", "presentation", "environment", "city-life", "marketing",
    "mobile-app",
]

ICONS = ["lightbulb", "target", "trending-up", "users", "rocket", "shield-check",
         "wallet", "graduation-cap", "globe", "sparkles", "leaf", "cpu"]


SKIN_KEEP = {"#a0616a", "#9e616a", "#b77983", "#d39999", "#ffb8b8", "#ffb6b6",
             "#ffb7b7", "#fbbebe", "#f7bbc3", "#b45181", "#74585e"}


def _hex_out(core: str) -> str:
    key = "#" + core
    if key in MAP:
        return MAP[key]
    if key in SKIN_KEEP:
        return key
    r, g, b = int(core[0:2], 16), int(core[2:4], 16), int(core[4:6], 16)
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    if lum < 0.32:
        return "#" + CREAM
    if lum > 0.82:
        return "#" + NAVY_MID
    return "#" + ACCENT


def recolour(svg: str) -> str:
    """Every colour in the drawing lands in the palette, including the
    eight-digit hex and the near-blacks the original files carry."""
    def sub(m):
        h = m.group(0).lower()
        core, alpha = h[1:], ""
        if len(core) in (4, 8):
            core, alpha = core[:-1], core[-1]
        if len(core) == 3:
            core = "".join(c * 2 for c in core)
        return _hex_out(core) + alpha
    out = re.sub(r"#[0-9a-fA-F]{3,8}", sub, svg)
    # SVG's default fill is black: shapes that leave it out would punch a
    # hole in the panel, so the root hands them the cream instead
    out = re.sub(r"<svg\b", '<svg fill="#%s"' % CREAM, out, count=1)
    return out


def _shrink(path: str, width: int = 760, colors: int = 64):
    """The panel is about 3 in wide, so 760 px is more than enough; keeping
    the files small keeps the repo small."""
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    # a palette PNG keeps the transparency and the flat colours, and is a
    # fifth of the size of the true-colour version
    im.quantize(colors=colors, method=Image.FASTOCTREE).save(path, optimize=True)


def _scrub_black(path: str):
    """Any pure black left in the raster becomes cream, so no illustration
    can put an ink blot on the navy panel."""
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a and r < 24 and g < 24 and b < 24:
                px[x, y] = (244, 239, 230, a)
    im.save(path, optimize=True)


def build_illustrations():
    os.makedirs(OUT, exist_ok=True)
    for slug in ILLUSTRATIONS:
        src = os.path.join(SVG_ILL, slug + ".svg")
        if not os.path.exists(src):
            print("missing", slug)
            continue
        svg = recolour(open(src, encoding="utf-8").read())
        dst = os.path.join(OUT, slug + ".png")
        cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=dst,
                         output_width=1100, background_color=None)
        _scrub_black(dst)
        _shrink(dst)
        print("illustration", slug, os.path.getsize(os.path.join(OUT, slug + ".png")) // 1024, "KB")


def build_icons():
    for name in ICONS:
        src = os.path.join(SVG_ICO, name + ".svg")
        if not os.path.exists(src):
            print("missing icon", name)
            continue
        svg = open(src, encoding="utf-8").read()
        svg = svg.replace('stroke="currentColor"', 'stroke="#%s"' % CREAM)
        svg = svg.replace('stroke-width="2"', 'stroke-width="1.9"')
        cairosvg.svg2png(bytestring=svg.encode("utf-8"),
                         write_to=os.path.join(OUT, "icon-%s.png" % name),
                         output_width=128, background_color=None)
        print("icon", name)


if __name__ == "__main__":
    build_illustrations()
    build_icons()
