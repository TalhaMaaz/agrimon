"""Look and shared helpers for the pipeline animation: the mid-semester deck's colours and fonts.

Units: Manim's frame is 14.22 × 8 units at 16:9; at 1920 × 1080 one unit is 135 px.
No LaTeX is used anywhere (Text only), so the scenes render without a TeX install.
"""

import json
from pathlib import Path

import numpy as np
from manim import (
    BOLD,
    DL,
    DOWN,
    LEFT,
    NORMAL,
    RIGHT,
    UL,
    UP,
    FadeIn,
    Rectangle,
    RoundedRectangle,
    Text,
    VGroup,
    always_redraw,
)

# Colours from the mid-semester deck (docs/presentations, artifact N6e6SsWzupuPcMasPJ46eX)
BG_DARK = "#14261c"
BG = "#f6f5ef"
INK = "#14261c"
INK2 = "#3d4a42"
MUTED = "#5e6b63"
GREEN = "#2e7d32"
SOFT = "#e9eee6"
WHITE = "#ffffff"
LINE = "#c9d3cc"
BLUE = "#1f6fb0"
ORANGE = "#c8742a"
MINT = "#9fd3a6"
CREAM2 = "#bfd8c4"
RED = "#9c3d24"
# Crop colours, as on the deck's cover map, plus the four extra classes
CLASS_COL = {
    "sugarcane": "#388E3C",
    "soybeans": "#4A9BD9",
    "fallow": "#D8C27A",
    "pasture": "#9CCC65",
    "aquaculture": "#26A69A",
    "corn": "#F9A825",
    "rice": "#8D6E63",
    "other": "#6F7D74",
}

HEAD = "Space Grotesk"
BODY = "Inter"
MONO = "DejaVu Sans Mono"

DATA = Path(__file__).resolve().parents[2] / "media" / "cache" / "anim_data.json"


def load_data():
    """The real inputs collected by prep_data.py."""
    return json.loads(DATA.read_text())


def T(s, size=28, color=INK, font=BODY, weight=NORMAL, **kw):
    """Text in the deck's fonts. size is Manim font_size (48 ≈ 0.5 units cap height)."""
    return Text(str(s), font=font, font_size=size, color=color, weight=weight, **kw)


def header(scene, label, title, step, dark=False):
    """Section label, title and step counter, placed like the deck's slide headings."""
    lab = T(label.upper(), 20, MINT if dark else GREEN, weight=BOLD).to_corner(UL, buff=0.5)
    tit = T(title, 40, BG if dark else INK, HEAD, BOLD).next_to(lab, DOWN, aligned_edge=LEFT, buff=0.14)
    foot = T(f"{step:02d} / 12   ·   AgriMon data pipeline", 18, CREAM2 if dark else MUTED).to_corner(DL, buff=0.35)
    scene.play(FadeIn(lab, shift=0.15 * RIGHT), FadeIn(tit, shift=0.15 * RIGHT), FadeIn(foot), run_time=0.8)
    return VGroup(lab, tit, foot)


def card(w, h, fill=SOFT, stroke=None, r=0.16):
    """A rounded panel."""
    c = RoundedRectangle(width=w, height=h, corner_radius=r, fill_color=fill, fill_opacity=1)
    c.set_stroke(stroke or fill, 2 if stroke else 0)
    return c


class DataTable(VGroup):
    """A small table drawn from rectangles and Text: a dark header row, then zebra rows.

    widths are column widths in units; cells shrink their text to fit rather than overflow.
    self.head is the header row; self.body is a list of row groups, for row-by-row animation.
    """

    def __init__(self, headers, rows, widths, size=20, row_h=0.42, mono_cols=(), head_fill=INK, key_cols=()):
        super().__init__()
        self.widths = widths
        x_edges = np.concatenate([[0], np.cumsum(widths)])
        total = x_edges[-1]

        def cell(text, i, y, fill, color, font, weight):
            w = widths[i]
            r = Rectangle(width=w, height=row_h, fill_color=fill, fill_opacity=1).set_stroke(LINE, 1)
            r.move_to([x_edges[i] + w / 2 - total / 2, y, 0])
            # An empty Text has no points and cannot be placed: draw an invisible dot instead.
            t = T(text if str(text).strip() else ".", size, color, font, weight)
            if not str(text).strip():
                t.set_opacity(0)
            if t.width > w - 0.2:
                t.scale_to_fit_width(w - 0.2)
            if t.height > row_h * 0.7:
                t.scale_to_fit_height(row_h * 0.7)
            t.move_to(r).align_to(r, LEFT).shift(0.1 * RIGHT)
            return VGroup(r, t)

        self.head = VGroup(*[
            cell(h, i, 0, GREEN if i in key_cols else head_fill, BG, MONO, BOLD) for i, h in enumerate(headers)
        ])
        self.add(self.head)
        self.body = []
        for j, row in enumerate(rows):
            fill = WHITE if j % 2 == 0 else SOFT
            g = VGroup(*[
                cell(v, i, -(j + 1) * row_h, fill, INK if v != "…" else MUTED, MONO if i in mono_cols else BODY, NORMAL)
                for i, v in enumerate(row)
            ])
            self.body.append(g)
            self.add(g)


def title_tag(text, color=INK, size=24):
    """A small table name above a table, in the mono face."""
    return T(text, size, color, MONO, BOLD)


def counter(tracker, fmt, size=44, color=GREEN, font=HEAD, anchor=None, edge=LEFT):
    """A number that follows a ValueTracker, redrawn every frame (no LaTeX)."""

    def draw():
        m = T(fmt(tracker.get_value()), size, color, font, BOLD)
        if anchor is not None:
            m.move_to(anchor, aligned_edge=edge)
        return m

    return always_redraw(draw)


def fitter(xs, ys, w, h, center):
    """Map data coordinates into a w × h box around center, keeping aspect ratio."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    minx, maxx, miny, maxy = xs.min(), xs.max(), ys.min(), ys.max()
    s = min(w / (maxx - minx), h / (maxy - miny))
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2

    def f(x, y):
        return np.array([center[0] + (x - cx) * s, center[1] + (y - cy) * s, 0.0])

    f.scale = s
    return f


__all__ = [n for n in dir() if not n.startswith("_")] + ["UP", "DOWN", "LEFT", "RIGHT", "DL", "UL"]
