"""The data pipeline as 13 short animated clips, one per presentation slide.

Render (see render.sh for the full run and the ffmpeg post-processing):
    manim -qh --fps 30 notebooks/animation/pipeline.py S01Pipeline

Design (user, 2026-12-12): the clips explain how the pipeline is built, not the dataset. So there are
no place, dataset or service names on screen, and the table rows are simple example rows written
for teaching (tagged "example rows"). Table names are simplified; the mapping to the real tables
is in docs/presentations/end_semester/README.md. Headline counts (fields, rows, GB, run time,
checks) are real and come from facts.py, which cites each source. Field outlines and image dates
drawn on screen are real geometry and dates from media/cache/anim_data.json, shown unlabelled.
"""

import sys
from pathlib import Path

import numpy as np
from manim import (
    BOLD,
    DOWN,
    DR,
    LEFT,
    NORMAL,
    PI,
    RIGHT,
    UL,
    UP,
    Arrow,
    Circle,
    Create,
    CurvedArrow,
    DashedVMobject,
    Dot,
    FadeIn,
    FadeOut,
    GrowFromCenter,
    LaggedStart,
    Line,
    MoveAlongPath,
    Polygon,
    Rectangle,
    RoundedRectangle,
    Scene,
    Square,
    Transform,
    TransformFromCopy,
    ValueTracker,
    VGroup,
    Write,
    config,
    linear,
    smooth,
)

sys.path.insert(0, str(Path(__file__).parent))
import facts as F
from theme import (
    BG,
    BG_DARK,
    CLASS_COL,
    CREAM2,
    GREEN,
    HEAD,
    INK,
    INK2,
    LINE,
    MINT,
    MONO,
    MUTED,
    ORANGE,
    WHITE,
    DataTable,
    T,
    card,
    counter,
    fitter,
    load_data,
    title_tag,
)

config.background_color = BG
D = load_data()
TOTAL = 13
# The progress strip shown on every step slide; index = position of the current step.
STAGES = ["clean", "labels", "pixels", "images", "fetch", "store", "schema", "next"]
CODE_CLASS = {45: "sugarcane", 5: "soybeans", 61: "fallow", 176: "pasture", 1: "corn"}
FAINT = "#a9b3ac"
# Darker text shades for the two light crop colours, so class names stay readable on white.
TEXT_COL = {"fallow": "#9a7b1c", "pasture": "#5f8f2c"}


def comma(v):
    return f"{round(v):,}"


def strip(stage):
    """Small step names bottom-right; done steps dark, the current one green, later ones faint."""
    parts = []
    for i, s in enumerate(STAGES):
        col = GREEN if i == stage else (INK2 if i < stage else FAINT)
        parts.append(T(s, 16, col, weight=BOLD if i == stage else NORMAL))
        if i < len(STAGES) - 1:
            parts.append(T("›", 16, FAINT))
    return VGroup(*parts).arrange(RIGHT, buff=0.12)


def header(scene, label, title, n, stage=None):
    """Section label, title, slide number and (on step slides) the progress strip."""
    lab = T(label.upper(), 20, GREEN, weight=BOLD).to_corner(UL, buff=0.5)
    tit = T(title, 40, INK, HEAD, BOLD)
    if tit.width > 13.2:
        tit.scale_to_fit_width(13.2)
    tit.next_to(lab, DOWN, aligned_edge=LEFT, buff=0.14)
    foot = T(f"{n:02d} / {TOTAL}   ·   Data pipeline", 18, MUTED).to_corner(DOWN + LEFT, buff=0.35)
    g = VGroup(lab, tit, foot)
    if stage is not None:
        st = strip(stage).to_corner(DR, buff=0.35)
        st.match_y(foot)
        g.add(st)
    scene.play(*[FadeIn(m, shift=0.15 * RIGHT) for m in g], run_time=0.8)
    return g


def ex_tag(mob, text="example rows", direction=DOWN, edge=RIGHT):
    """The small orange tag that marks rows written for teaching, not read from the data."""
    return T(text, 16, ORANGE, weight=BOLD).next_to(mob, direction, aligned_edge=edge, buff=0.08)


def polys(rings, f, cls=None, stroke=INK, width=1.5, fill_op=0.9):
    g = VGroup()
    for i, ring in enumerate(rings):
        p = Polygon(*[f(x, y) for x, y in ring[:-1]], stroke_color=stroke, stroke_width=width)
        if cls is not None:
            p.set_fill(CLASS_COL[cls[i]], fill_op)
        g.add(p)
    return g


def ring_fitter(rings, w, h, center):
    xs = [p[0] for r in rings for p in r]
    ys = [p[1] for r in rings for p in r]
    return fitter(xs, ys, w, h, center)


def node(txt, w, h, num=None, fill=WHITE, stroke=GREEN, color=INK, size=22, dashed=False):
    """A pipeline box; num adds a step badge; dashed marks planned work."""
    r = RoundedRectangle(width=w, height=h, corner_radius=0.12, fill_color=fill, fill_opacity=1)
    r.set_stroke(stroke, 2.5)
    g = VGroup(r)
    if dashed:
        r.set_stroke(opacity=0)
        g.add(DashedVMobject(r.copy().set_stroke(stroke, 2.5, opacity=1), num_dashes=40))
    t = T(txt, size, color, weight=BOLD, line_spacing=0.9)
    if t.width > w - 0.3:
        t.scale_to_fit_width(w - 0.3)
    g.add(t.move_to(r))
    if num is not None:
        b = VGroup(Circle(radius=0.17, fill_color=stroke, fill_opacity=1, stroke_width=0), T(str(num), 16, WHITE, weight=BOLD))
        b[1].move_to(b[0])
        b.move_to(r.get_corner(UL) + np.array([0.05, -0.05, 0]))
        g.add(b)
    return g


def arrow(a, b, color=INK2, width=3, buff=0.08):
    return Arrow(a, b, buff=buff, stroke_width=width, color=color, max_tip_length_to_length_ratio=0.3, max_stroke_width_to_length_ratio=8)


def add_rows(table):
    return [FadeIn(table.head)] + [LaggedStart(*[FadeIn(r, shift=0.1 * RIGHT) for r in table.body], lag_ratio=0.2)]


# ---------------------------------------------------------------- 1. title


class S01Pipeline(Scene):
    """Title: three sources become one schema; the field map from the mid-semester deck."""

    def construct(self):
        self.camera.background_color = BG_DARK
        X = -6.3
        lab = T("AgriMon · end of semester", 22, MINT, weight=BOLD).move_to([X, 3.1, 0], aligned_edge=LEFT)
        tit = T("The data pipeline", 62, BG, HEAD, BOLD).next_to(lab, DOWN, aligned_edge=LEFT, buff=0.3)
        sub = T("from three sources to one schema", 32, CREAM2).next_to(tit, DOWN, aligned_edge=LEFT, buff=0.25)
        foot = T(f"01 / {TOTAL}   ·   Data pipeline", 18, CREAM2).to_corner(DOWN + LEFT, buff=0.35)
        self.play(FadeIn(lab), Write(tit), FadeIn(foot), run_time=1.5)
        self.play(FadeIn(sub, shift=0.1 * UP))

        # The field map, drawn as on the mid-semester deck's cover: filled fields, gaps between them.
        rings, cls = D["area"]["utm"], D["area"]["cls"]
        f = ring_fitter(rings, 5.6, 6.3, (3.8, -0.15))
        fmap = polys(rings, f, cls, stroke=BG_DARK, width=1.6, fill_op=1)
        self.play(LaggedStart(*[FadeIn(p, scale=0.8) for p in fmap], lag_ratio=0.02), run_time=2.5)

        # Two numbers on one grid: tops aligned, labels on a shared line below.
        top, lab_y = 0.75, -0.35
        stats = VGroup()
        for x, num, word in [(X, comma(F.FIELDS), "fields"), (X + 3.9, "8", "years")]:
            n = T(num, 72, MINT, HEAD, BOLD).move_to([x, top, 0], aligned_edge=UL)
            w = T(word, 26, CREAM2).move_to([x, lab_y, 0], aligned_edge=UL)
            stats.add(VGroup(n, w))
        self.play(LaggedStart(*[FadeIn(s, shift=0.15 * UP) for s in stats], lag_ratio=0.3), run_time=1.2)

        # Three sources flow into one schema.
        chips = VGroup()
        for i, s in enumerate(["field outlines", "satellite images", "crop maps"]):
            c = node(s, 2.8, 0.52, fill="#1f3a2a", stroke=MINT, color=BG, size=20)
            c.move_to([X + 1.4, -1.6 - 0.66 * i, 0])
            chips.add(c)
        schema = node("one schema\n7 tables", 2.3, 1.0, fill=GREEN, stroke=GREEN, color=WHITE, size=22)
        schema.move_to([-0.75, chips[1].get_y(), 0])
        arrows = VGroup(*[arrow(c.get_right(), schema.get_left(), color=MINT, width=2.5) for c in chips])
        self.play(LaggedStart(*[FadeIn(c, shift=0.1 * RIGHT) for c in chips], lag_ratio=0.25), run_time=1.2)
        self.play(LaggedStart(*[Create(a) for a in arrows], lag_ratio=0.15), FadeIn(schema, scale=0.9), run_time=1.3)
        self.wait(1.5)


# ---------------------------------------------------------------- 2–4. the sources


class S02Outlines(Scene):
    """Source 1: field outlines, each with one crop code per year."""

    def construct(self):
        header(self, "Source 1 of 3 · as stored", "Every field stored as an outline", 2)
        rings, cls = D["area"]["albers"], D["area"]["cls"]
        f = ring_fitter(rings, 5.0, 4.5, (3.9, -0.3))
        outl = polys(rings, f, None, INK, 1.2)
        self.play(LaggedStart(*[Create(p) for p in outl], lag_ratio=0.01), run_time=2)

        icon = VGroup(Rectangle(width=0.44, height=0.56, stroke_color=GREEN, stroke_width=3))
        icon.add(*[Line([-0.12, 0.12 - 0.12 * k, 0], [0.12, 0.12 - 0.12 * k, 0], stroke_color=GREEN, stroke_width=2) for k in range(3)])
        txt = T("field outlines and their\nplanted crop codes", 26, INK, line_spacing=1.0)
        inner = VGroup(icon, txt).arrange(RIGHT, buff=0.3)
        box = card(inner.width + 0.7, inner.height + 0.5, WHITE, LINE)
        fcard = VGroup(box, inner.move_to(box)).move_to([-6.5, 1.6, 0], aligned_edge=LEFT)
        self.play(FadeIn(fcard, shift=0.1 * UP))

        rows = [["1", 45, 45, 5, 45, 45, 61, 45, 45],
                ["2", 5, 45, 45, 45, 61, 45, 45, 5],
                ["3", 61, 45, 45, 45, 45, 5, 45, 45],
                ["4", 45, 45, 45, 1, 45, 45, 61, 45],
                ["…"] + ["…"] * 8]
        tab = DataTable(["id"] + [""] * 8, [[str(v) for v in r] for r in rows], [0.9] + [0.62] * 8,
                        size=20, row_h=0.46, mono_cols=tuple(range(9)))
        for c in tab.head[1:]:
            c[0].set_stroke(INK, 1)  # one merged header over the eight code columns
        tab.move_to([-6.5, 0.4, 0], aligned_edge=UL)
        merged = T("crop codes, one per year", 18, BG, MONO, BOLD).move_to(VGroup(*tab.head[1:]))
        self.play(FadeIn(tab.head), FadeIn(merged))
        self.play(LaggedStart(*[FadeIn(r, shift=0.1 * RIGHT) for r in tab.body], lag_ratio=0.2), run_time=1.4)
        self.play(FadeIn(ex_tag(tab, direction=UP)))

        codes = VGroup(*[c for r in tab.body for c in r[1:]])
        hl = Rectangle(width=codes.width + 0.1, height=codes.height + 0.1, stroke_color=ORANGE, stroke_width=4).move_to(codes)
        note = T("crop code in that field, that year", 22, ORANGE, weight=BOLD).next_to(hl, DOWN, aligned_edge=LEFT, buff=0.15)
        self.play(Create(hl), FadeIn(note))

        # Each code is a crop: the map fills with the crops of one year.
        legend = VGroup(*[VGroup(Square(0.24, fill_color=CLASS_COL[c], fill_opacity=1, stroke_width=0), T(c, 18, INK2)).arrange(RIGHT, buff=0.1)
                          for c in ["sugarcane", "soybeans", "fallow", "pasture"]]).arrange(RIGHT, buff=0.3)
        legend.next_to(outl, DOWN, buff=0.3)
        self.play(*[p.animate.set_fill(CLASS_COL[c], 0.9) for p, c in zip(outl, cls)], FadeIn(legend), run_time=1.5)
        self.wait(2)


class S03Images(Scene):
    """Source 2: an image is a stack of colour layers; a new one arrives every few days."""

    def construct(self):
        header(self, "Source 2 of 3 · as stored", "Satellite images: the same ground, every few days", 3)
        cols = ["#3b6fb6", "#3f9a4a", "#c0504d", "#8e3b5c", "#b0603a", "#6d4c41"]
        S, off = 2.3, np.array([0.17, -0.17, 0])
        front = np.array([-4.65, 1.0, 0])
        layers = VGroup(*[Square(S, fill_color=cols[i], fill_opacity=0.95, stroke_color=BG, stroke_width=2).move_to(front + i * off)
                          for i in reversed(range(6))])
        self.play(LaggedStart(*[FadeIn(sq, shift=0.25 * UP) for sq in layers], lag_ratio=0.2), run_time=1.8)
        cap = T("one image = one layer per colour of light", 22, INK2).next_to(layers, DOWN, buff=0.25).align_to(layers, LEFT)
        self.play(FadeIn(cap))

        px = Square(0.18, stroke_color=ORANGE, stroke_width=4).move_to(front + np.array([0.55, 0.35, 0]))
        ttl = T("one pixel = 10 m × 10 m of ground", 24, INK, weight=BOLD)
        # Two multi-line Texts in the same font family, so both columns share one baseline grid.
        names = T("blue\ngreen\nred\nnear-infrared\n…\ncloud flag", 22, INK2, line_spacing=0.95)
        vals = T("351\n692\n374\n5104\n…\nclear", 22, INK, weight=BOLD, line_spacing=0.95, t2c={"clear": GREEN, "…": MUTED})
        vals.next_to(names, RIGHT, buff=1.2).align_to(names, UP)
        lines = VGroup(names, vals)
        body = VGroup(ttl, lines).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        panel = card(body.width + 0.7, body.height + 0.6, WHITE, LINE)
        VGroup(panel, body.move_to(panel)).move_to([3.2, 0.6, 0])
        link = Line(px.get_center(), panel.get_left(), stroke_color=ORANGE, stroke_width=2.5)
        self.play(Create(px))
        self.play(Create(link), FadeIn(panel), FadeIn(ttl))
        self.play(FadeIn(names, shift=0.1 * RIGHT), FadeIn(vals, shift=0.1 * RIGHT), run_time=1.2)
        self.play(FadeIn(ex_tag(panel, "example values")))

        tl = D["timeline"]
        y = -2.5
        axis = Line([-6.3, y, 0], [6.3, y, 0], color=INK, stroke_width=2.5)
        months = VGroup(*[T(m, 16, MUTED).move_to([-6.3 + 12.6 * (i + 0.5) / 12, y - 0.28, 0]) for i, m in enumerate("JFMAMJJASOND")])
        ticks = VGroup(*[Rectangle(width=0.06, height=0.38, fill_color=GREEN, fill_opacity=1, stroke_width=0).move_to([-6.3 + 12.6 * (d - 0.5) / 366, y + 0.21, 0])
                         for d in tl["doy"]])
        tcap = T("a new image every few days, all year", 22, INK2).move_to([6.3, y + 0.68, 0], aligned_edge=RIGHT)
        self.play(Create(axis), FadeIn(months), run_time=0.8)
        self.play(LaggedStart(*[GrowFromCenter(t) for t in ticks], lag_ratio=0.03), FadeIn(tcap), run_time=2)
        self.wait(2)


class S04CropMap(Scene):
    """Source 3: a crop code for every square, one map per year; used only to check labels."""

    def construct(self):
        header(self, "Source 3 of 3 · as stored", "Crop maps: a crop code for every square", 4)
        nr, nc, s = 8, 11, 0.44
        g = np.full((nr, nc), 45)
        g[0:3, 0:3] = 5
        g[5:8, 7:9] = 61
        g[3:6, 9:11] = 176
        g[6:8, 0:2] = 1
        g[4, 6] = 61
        g[1, 10] = 1
        g[2, 7] = 5
        left, topy = -5.85, 1.45
        ghosts = VGroup(*[Rectangle(width=nc * s, height=nr * s, fill_color=WHITE, fill_opacity=1, stroke_color=LINE, stroke_width=2)
                          .move_to([left + nc * s / 2 + k * 0.2, topy - nr * s / 2 + k * 0.2, 0]) for k in (2, 1)])
        cells = VGroup()
        for r in range(nr):
            for c in range(nc):
                cl = CODE_CLASS[int(g[r, c])]
                sq = Square(s, fill_color=CLASS_COL[cl], fill_opacity=0.92, stroke_color=BG, stroke_width=1.5)
                sq.move_to([left + (c + 0.5) * s, topy - (r + 0.5) * s, 0])
                t = T(str(g[r, c]), 15, INK if cl in ("fallow", "pasture", "corn") else WHITE, MONO, BOLD).move_to(sq)
                cells.add(VGroup(sq, t))
        self.play(FadeIn(ghosts, shift=0.1 * UP), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(c) for c in cells], lag_ratio=0.006), run_time=1.6)
        cap = T("one map per year · one code per square", 20, INK2).next_to(cells, DOWN, buff=0.25).align_to(cells, LEFT)
        self.play(FadeIn(cap))

        leg = DataTable(["code", "crop"], [[str(k), v] for k, v in CODE_CLASS.items()], [1.0, 2.0], size=20, row_h=0.42, mono_cols=(0,))
        leg.move_to([1.3, 1.75, 0], aligned_edge=UL)
        sw = VGroup(*[Square(0.24, fill_color=CLASS_COL[v], fill_opacity=1, stroke_width=0).next_to(row, LEFT, buff=0.12)
                      for row, v in zip(leg.body, CODE_CLASS.values())])
        self.play(*add_rows(leg), FadeIn(sw), run_time=1.4)

        # Planned use: how many squares inside a field agree with its label (label purity).
        r0, r1, c0, c1 = 1, 6, 3, 9

        def corner(r, c):
            return np.array([left + c * s, topy - r * s, 0])

        field = Polygon(corner(r0, c0), corner(r0, c1), corner(r1, c1), corner(r1, c0), stroke_color=INK, stroke_width=5)
        inside_idx = {r * nc + c for r in range(r0, r1) for c in range(c0, c1)}
        outside = [cells[i] for i in range(nr * nc) if i not in inside_idx]
        agree = sum(1 for r in range(r0, r1) for c in range(c0, c1) if g[r, c] == 45)
        total = (r1 - r0) * (c1 - c0)
        self.play(Create(field), *[o.animate.set_opacity(0.25) for o in outside], run_time=1.2)
        use = VGroup(T("Used later to check each field's label", 22, INK, weight=BOLD),
                     T(f"label says sugarcane: {agree} of {total} squares agree", 20, INK2),
                     T("never an input to a model", 20, MUTED)).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        use.move_to([0.95, -1.75, 0], aligned_edge=LEFT)
        self.play(LaggedStart(*[FadeIn(u, shift=0.1 * RIGHT) for u in use], lag_ratio=0.3), run_time=1.4)
        self.play(FadeIn(ex_tag(use, "example field", edge=LEFT)))
        self.wait(2)


# ---------------------------------------------------------------- 5. overview


class S05Overview(Scene):
    """The whole pipeline as one flow: built steps solid, planned steps dashed."""

    def construct(self):
        header(self, "Overview", "The pipeline at a glance", 5)
        W, H = 1.9, 0.72
        src = [node(t, 2.05, H, fill="#eef3ec", stroke=INK2, size=20) for t in ["field outlines", "satellite images", "crop maps"]]
        for n, y in zip(src, [1.3, -0.7, -2.6]):
            n.move_to([-5.6, y, 0])
        steps = {k: node(t, W, H, num=i + 1, size=20) for i, (k, t) in enumerate(
            [("clean", "clean outlines"), ("labels", "labels"), ("pixels", "pixel index"),
             ("images", "image list"), ("fetch", "fetch"), ("store", "store")])}
        for k, (x, y) in {"clean": (-2.9, 1.3), "labels": (-0.4, 1.3), "pixels": (2.1, 1.3),
                          "images": (-2.9, -0.7), "fetch": (-0.4, -0.7), "store": (2.1, -0.7)}.items():
            steps[k].move_to([x, y, 0])
        schema = node("schema\n7 tables", 2.0, 1.15, fill=GREEN, stroke=GREEN, color=WHITE, size=22).move_to([5.0, 0.3, 0])
        prep = node("preprocessing", 2.15, H, stroke=ORANGE, size=20, dashed=True).move_to([2.1, -2.6, 0])
        model = node("model-ready\ntable", 2.0, 0.9, stroke=ORANGE, size=20, dashed=True).move_to([5.0, -2.6, 0])

        self.play(LaggedStart(*[FadeIn(n, shift=0.1 * RIGHT) for n in src], lag_ratio=0.2), run_time=1)
        a_clean = arrow(src[0].get_right(), steps["clean"].get_left())
        a_lab = arrow(steps["clean"].get_right(), steps["labels"].get_left())
        a_pix = CurvedArrow(steps["clean"].get_top() + np.array([0.3, 0, 0]), steps["pixels"].get_top() + np.array([-0.3, 0, 0]),
                            angle=-PI / 3, color=INK2, stroke_width=3, tip_length=0.18)
        self.play(Create(a_clean), FadeIn(steps["clean"]), run_time=0.7)
        self.play(Create(a_lab), FadeIn(steps["labels"]), Create(a_pix), FadeIn(steps["pixels"]), run_time=1)
        a_img = arrow(src[1].get_right(), steps["images"].get_left())
        a_f1 = arrow(steps["images"].get_right(), steps["fetch"].get_left())
        a_f2 = arrow(steps["pixels"].get_bottom(), steps["fetch"].get_top() + np.array([0.4, 0, 0]))
        a_st = arrow(steps["fetch"].get_right(), steps["store"].get_left())
        self.play(Create(a_img), FadeIn(steps["images"]), run_time=0.7)
        self.play(Create(a_f1), Create(a_f2), FadeIn(steps["fetch"]), run_time=0.8)
        self.play(Create(a_st), FadeIn(steps["store"]), run_time=0.7)
        a_s1 = arrow(steps["pixels"].get_right(), schema.get_left() + np.array([0, 0.25, 0]))
        a_s2 = arrow(steps["store"].get_right(), schema.get_left() + np.array([0, -0.25, 0]))
        self.play(Create(a_s1), Create(a_s2), FadeIn(schema, scale=0.9), run_time=1)
        built = T("built and checked", 18, GREEN, weight=BOLD).next_to(schema, UP, buff=0.12)
        self.play(FadeIn(built))
        self.wait(0.8)

        a_p1 = arrow(schema.get_bottom(), prep.get_top() + np.array([0.6, 0, 0]), color=ORANGE)
        a_p2 = arrow(src[2].get_right(), prep.get_left(), color=ORANGE)
        chk = T("label check", 16, ORANGE).next_to(a_p2, UP, buff=0.06)
        a_p3 = arrow(prep.get_right(), model.get_left(), color=ORANGE)
        self.play(Create(a_p1), FadeIn(prep), run_time=0.8)
        self.play(Create(a_p2), FadeIn(chk), run_time=0.8)
        self.play(Create(a_p3), FadeIn(model), run_time=0.8)
        plan = T("planned", 18, ORANGE, weight=BOLD).next_to(model, UP, buff=0.12)
        self.play(FadeIn(plan))
        self.wait(2)


# ---------------------------------------------------------------- 6–11. the steps


class S06Clean(Scene):
    """Step 1: repair broken outlines; move every outline onto the satellite's pixel grid."""

    def construct(self):
        header(self, "Step 1 · clean", "Clean outlines, one coordinate system", 6, stage=0)
        bow = Polygon([-6.3, 1.95, 0], [-4.7, 0.55, 0], [-4.7, 1.95, 0], [-6.3, 0.55, 0], stroke_color=ORANGE, stroke_width=4, fill_color=ORANGE, fill_opacity=0.15)
        t1 = T("an outline that\ncrosses itself", 22, INK2, line_spacing=0.95).move_to([-4.3, 1.25, 0], aligned_edge=LEFT)
        self.play(Create(bow), FadeIn(t1), run_time=1.2)
        fixed = VGroup(
            Polygon([-6.3, 1.95, 0], [-5.5, 1.25, 0], [-6.3, 0.55, 0], stroke_color=GREEN, stroke_width=4, fill_color=GREEN, fill_opacity=0.35),
            Polygon([-4.7, 1.95, 0], [-4.7, 0.55, 0], [-5.5, 1.25, 0], stroke_color=GREEN, stroke_width=4, fill_color=GREEN, fill_opacity=0.35))
        t2 = VGroup(T("rebuilt as valid shapes", 22, INK, weight=BOLD), T(f"{F.BROKEN} outlines repaired", 22, INK2)).arrange(DOWN, aligned_edge=LEFT, buff=0.08)
        t2.move_to(t1, aligned_edge=LEFT)
        self.play(FadeOut(bow), FadeIn(fixed), FadeOut(t1), FadeIn(t2), run_time=1.2)

        # Right: the same fields in map coordinates, then on the satellite grid.
        a = D["area"]
        center, bw, bh = (3.7, -0.35), 5.0, 4.6
        fa = ring_fitter(a["albers"], bw, bh, center)
        fu = ring_fitter(a["utm"], bw, bh, center)
        grid = VGroup(*[Line([center[0] - 2.8 + 0.28 * k, center[1] - 2.55, 0], [center[0] - 2.8 + 0.28 * k, center[1] + 2.55, 0], stroke_color=LINE, stroke_width=1) for k in range(21)],
                      *[Line([center[0] - 2.8, center[1] - 2.52 + 0.28 * k, 0], [center[0] + 2.8, center[1] - 2.52 + 0.28 * k, 0], stroke_color=LINE, stroke_width=1) for k in range(19)])
        p_a = polys(a["albers"], fa, None, ORANGE, 1.4)
        p_u = polys(a["utm"], fu, a["cls"], INK, 1.2, fill_op=0.85)
        cap = T("map coordinates", 20, ORANGE, weight=BOLD).next_to(grid, UP, buff=0.12)
        self.play(LaggedStart(*[Create(p) for p in p_a], lag_ratio=0.01), FadeIn(cap), run_time=1.5)
        cap2 = T("the satellite's pixel grid (metres)", 20, GREEN, weight=BOLD).move_to(cap)
        self.play(FadeIn(grid), run_time=0.6)
        self.play(Transform(p_a, p_u), Transform(cap, cap2), run_time=1.6)

        tag = title_tag("fields", INK, 24).move_to([-6.5, -0.2, 0], aligned_edge=LEFT)
        tr = ValueTracker(0)
        num = counter(tr, lambda v: f"{comma(v)} rows", 24, GREEN, anchor=tag.get_right() + np.array([0.3, 0, 0]))
        tab = DataTable(["field_id", "tile", "outline"],
                        [["1", "A", "POLYGON((…))"], ["2", "A", "POLYGON((…))"], ["3", "B", "POLYGON((…))"], ["…", "…", "…"]],
                        [1.4, 1.0, 2.6], size=20, row_h=0.42, mono_cols=(0, 1, 2), key_cols=(0,))
        tab.move_to([-6.5, -0.5, 0], aligned_edge=UL)
        self.play(FadeIn(tag), *add_rows(tab), run_time=1.3)
        self.add(num)
        self.play(tr.animate.set_value(F.FIELDS), FadeIn(ex_tag(tab)), run_time=1.5, rate_func=smooth)
        self.wait(2)


class S07Labels(Scene):
    """Step 2: one row per field with eight codes becomes eight rows, one per field and year."""

    def construct(self):
        header(self, "Step 2 · labels", "Eight crop codes per field become eight rows", 7, stage=1)
        years = [str(y) for y in range(2018, 2026)]
        codes = [45, 45, 5, 45, 45, 61, 45, 45]
        wide = DataTable(["field_id"] + years, [["7"] + [str(c) for c in codes]], [1.3] + [0.78] * 8, size=20, row_h=0.46, mono_cols=tuple(range(9)), key_cols=(0,))
        wide.move_to([-6.5, 1.95, 0], aligned_edge=UL)
        wl = T("wide: one row per field", 20, MUTED).next_to(wide, RIGHT, buff=0.3)
        self.play(*add_rows(wide), FadeIn(wl), run_time=1.2)

        rows = [["7", y, str(c), CODE_CLASS[c]] for y, c in zip(years, codes)]
        long = DataTable(["field_id", "year", "crop_code", "crop_class"], rows, [1.25, 0.95, 1.4, 1.75], size=20, row_h=0.36, mono_cols=(0, 1, 2), key_cols=(0, 1))
        long.move_to([-6.5, 0.8, 0], aligned_edge=UL)
        for r, (_, _, _, cl) in zip(long.body, rows):
            r[3][1].set_color(TEXT_COL.get(cl, CLASS_COL[cl]))
        ll = T("long: one row per field and year", 20, MUTED).move_to([-0.6, long.head.get_y(), 0], aligned_edge=LEFT)
        self.play(FadeIn(long.head), FadeIn(ll))
        frame = [VGroup(r[0], r[1], r[2][0], r[3][0]) for r in long.body]
        self.play(LaggedStart(*[FadeIn(fr) for fr in frame], lag_ratio=0.08), run_time=1)
        self.play(LaggedStart(*[TransformFromCopy(wide.body[0][i + 1][1], long.body[i][2][1]) for i in range(8)], lag_ratio=0.12), run_time=2)
        mp = T("codes → our classes:\n45 sugarcane · 5 soybeans · 61 fallow", 20, INK2, line_spacing=0.95).next_to(ll, DOWN, aligned_edge=LEFT, buff=0.35)
        self.play(FadeIn(mp), LaggedStart(*[FadeIn(r[3][1]) for r in long.body], lag_ratio=0.08), run_time=1.2)
        self.play(FadeIn(ex_tag(long)))

        mult = T(f"{comma(F.FIELDS)} fields × 8 years =", 28, INK, HEAD, BOLD).move_to([-0.6, -1.05, 0], aligned_edge=LEFT)
        self.play(FadeIn(mult, shift=0.1 * UP))
        tr = ValueTracker(0)
        num = counter(tr, lambda v: f"{comma(v)} rows", 54, GREEN, anchor=np.array([-0.6, -1.8, 0]))
        self.add(num)
        self.play(tr.animate.set_value(F.FIELD_YEARS), run_time=1.5, rate_func=smooth)
        one = T("one row = one training example", 22, INK2).move_to([-0.6, -2.5, 0], aligned_edge=LEFT)
        self.play(FadeIn(one))
        self.wait(2)


class S08Pixels(Scene):
    """Step 3: which 10 m pixels belong to a field, and how far each is from the edge."""

    def construct(self):
        header(self, "Step 3 · pixel index", "Which pixels belong to which field", 8, stage=2)
        p = D["pixel_field"]
        x0, y1 = p["x0"], p["y1"]
        rows, cols, edge = np.array(p["row"]), np.array(p["col"]), np.array(p["edge"])
        ol = np.array(p["outline"])
        r0, r1, c0, c1 = rows.min() - 1, rows.max() + 1, cols.min() - 1, cols.max() + 1
        f = fitter([x0 + 10 * c0, x0 + 10 * (c1 + 1)], [y1 - 10 * (r1 + 1), y1 - 10 * r0], 6.6, 5.4, (-3.1, -0.5))
        cell = 10 * f.scale

        def ctr(r, c):
            return f(x0 + 10 * c + 5, y1 - 10 * r - 5)

        outline = Polygon(*[f(x, y) for x, y in ol[:-1]], stroke_color=INK, stroke_width=4)
        squares = VGroup(*[Square(cell, stroke_color=LINE, stroke_width=0.8).move_to(ctr(r, c)) for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)])
        self.play(Create(outline), run_time=1.2)
        self.play(FadeIn(squares), run_time=0.8)

        X = 1.0
        rule = VGroup(T("pixel-centre rule", 24, INK, weight=BOLD),
                      T("a pixel belongs to a field\nif its centre is inside the outline", 22, INK2, line_spacing=0.95)).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        rule.move_to([X, 1.75, 0], aligned_edge=LEFT)
        inside = set(zip(rows.tolist(), cols.tolist()))
        din = VGroup(*[Dot(ctr(r, c), radius=cell * 0.18, color=GREEN) for r, c in zip(rows, cols)])
        dout = VGroup(*[Dot(ctr(r, c), radius=cell * 0.14, color="#b9c2bb") for r in range(r0, r1 + 1) for c in range(c0, c1 + 1) if (r, c) not in inside])
        self.play(FadeIn(rule), FadeIn(dout), LaggedStart(*[GrowFromCenter(d) for d in din], lag_ratio=0.004), run_time=2)

        cols3 = ["#dcedc8", "#81c784", "#1b5e20"]
        fills = VGroup(*[Square(cell, stroke_width=0, fill_color=cols3[2] if e >= 20 else (cols3[1] if e >= 10 else cols3[0]), fill_opacity=0.9).move_to(ctr(r, c))
                         for r, c, e in zip(rows, cols, edge)])
        legend = VGroup(*[VGroup(Square(0.26, fill_color=c, fill_opacity=0.9, stroke_width=0), T(t, 20, INK2)).arrange(RIGHT, buff=0.12)
                          for c, t in zip(cols3, ["under 10 m from the edge", "10–19 m", "20 m or more inside"])])
        legend.arrange(DOWN, aligned_edge=LEFT, buff=0.1).next_to(rule, DOWN, aligned_edge=LEFT, buff=0.4)
        self.play(FadeOut(dout), FadeOut(din), FadeIn(fills), FadeIn(legend), run_time=1.4)
        self.bring_to_front(outline)
        why = T("edge pixels mix field and road:\nstore the distance, choose the cut-off later", 20, MUTED, line_spacing=0.95)
        why.next_to(legend, DOWN, aligned_edge=LEFT, buff=0.3)
        self.play(FadeIn(why))
        self.wait(1.2)

        # Make room: the rule has done its job; the table takes its place.
        self.play(FadeOut(rule), FadeOut(why), legend.animate.move_to([X, 2.0, 0], aligned_edge=UL))
        tag = title_tag("pixels", INK, 24).move_to([X, 0.2, 0], aligned_edge=LEFT)
        tab = DataTable(["pixel_id", "field_id", "row", "col", "edge_m"],
                        [["1", "7", "772", "5396", "48"], ["2", "7", "772", "5397", "45"], ["3", "7", "773", "5396", "41"], ["…"] * 5],
                        [1.3, 1.2, 0.9, 1.0, 1.1], size=20, row_h=0.42, mono_cols=(0, 1, 2, 3, 4), key_cols=(0,))
        tab.move_to([X, -0.1, 0], aligned_edge=UL)
        tr = ValueTracker(0)
        num = counter(tr, lambda v: f"{comma(v)} rows", 24, GREEN, anchor=tag.get_right() + np.array([0.3, 0, 0]))
        self.play(FadeIn(tag), *add_rows(tab), run_time=1.3)
        self.add(num)
        self.play(tr.animate.set_value(F.PIXELS), FadeIn(ex_tag(tab)), run_time=1.6, rate_func=smooth)
        built = T("built once, reused for every image", 20, INK2).next_to(tab, DOWN, aligned_edge=LEFT, buff=0.4)
        self.play(FadeIn(built))
        self.wait(2)


class S09Images(Scene):
    """Step 4: list every image; a date processed twice keeps only the newest version."""

    def construct(self):
        header(self, "Step 4 · image list", "List every image, keep one per date", 9, stage=3)
        tl = D["timeline"]
        y = 1.3
        axis = Line([-6.3, y, 0], [6.3, y, 0], color=INK, stroke_width=2.5)
        months = VGroup(*[T(m, 16, MUTED).move_to([-6.3 + 12.6 * (i + 0.5) / 12, y - 0.28, 0]) for i, m in enumerate("JFMAMJJASOND")])
        xs = [-6.3 + 12.6 * (d - 0.5) / 366 for d in tl["doy"]]
        ticks = VGroup(*[Rectangle(width=0.06, height=0.42, fill_color=GREEN, fill_opacity=1, stroke_width=0).move_to([x, y + 0.23, 0]) for x in xs])
        cap = T(f"one area, one year: {len(xs)} images", 20, INK2).move_to([-6.3, y + 0.75, 0], aligned_edge=LEFT)
        self.play(Create(axis), FadeIn(months), FadeIn(cap), run_time=0.8)
        self.play(LaggedStart(*[GrowFromCenter(t) for t in ticks], lag_ratio=0.03), run_time=2)

        k = int(np.argmin(np.abs(np.array(tl["doy"]) - 73)))  # a tick in mid-March
        self.play(ticks[k].animate.set_fill(ORANGE).stretch(1.4, 1))
        d1 = T("image · 14 Mar · version 1", 22, MUTED, MONO)
        d2 = T("image · 14 Mar · version 2", 22, INK, MONO)
        dups = VGroup(d1, d2).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to([-6.3, -0.25, 0], aligned_edge=UL)
        link = Line(ticks[k].get_bottom() + np.array([0, -0.3, 0]), dups.get_top() + np.array([0.6, 0.05, 0]), stroke_color=ORANGE, stroke_width=2)
        self.play(Create(link), FadeIn(dups, shift=0.1 * DOWN))
        why = T("the same date, processed twice", 20, INK2).next_to(dups, DOWN, aligned_edge=LEFT, buff=0.3)
        self.play(FadeIn(why))
        strike = Line(d1.get_left(), d1.get_right(), stroke_color=ORANGE, stroke_width=3)
        keep = T("keep the newest", 22, GREEN, weight=BOLD).next_to(why, DOWN, aligned_edge=LEFT, buff=0.15)
        self.play(Create(strike), d2.animate.set_color(GREEN), FadeIn(keep))

        tag = title_tag("images", INK, 24).move_to([0.8, 0.0, 0], aligned_edge=LEFT)
        tab = DataTable(["image_id", "tile", "date", "version"],
                        [["411", "A", "2024-03-09", "1"], ["412", "A", "2024-03-14", "2"], ["413", "B", "2024-03-14", "1"], ["…"] * 4],
                        [1.4, 0.8, 1.9, 1.3], size=20, row_h=0.42, mono_cols=(0, 1, 2, 3), key_cols=(0,))
        tab.move_to([0.8, -0.3, 0], aligned_edge=UL)
        tr = ValueTracker(0)
        num = counter(tr, lambda v: f"{comma(v)} rows", 24, GREEN, anchor=tag.get_right() + np.array([0.3, 0, 0]))
        self.play(FadeIn(tag), *add_rows(tab), run_time=1.3)
        self.add(num)
        self.play(tr.animate.set_value(F.IMAGES), FadeIn(ex_tag(tab)), run_time=1.5, rate_func=smooth)
        self.wait(2)


class S10Fetch(Scene):
    """Step 5: read only the windows that hold fields, many requests at once, then tidy the values."""

    def construct(self):
        header(self, "Step 5 · fetch", "Fetch only the pixels inside fields", 10, stage=4)
        size = 4.2
        tile = Square(size, stroke_color=INK, stroke_width=3).move_to([-4.3, -0.45, 0])
        tl = T("one image · fields in green", 20, MUTED).next_to(tile, UP, buff=0.12)
        self.play(Create(tile), FadeIn(tl))
        ft = D["field_tiles"]
        tname = "15RXP"
        x0, y0, x1, y1 = next((a, b, c, d) for n, a, b, c, d in F.TILES6 if n == tname)
        pts = [(x, y) for x, y, t in zip(ft["x"], ft["y"], ft["tile"]) if t == tname]

        def tp(x, y):
            return tile.get_center() + np.array([(x - (x0 + x1) / 2) / (x1 - x0) * size, (y - (y0 + y1) / 2) / (y1 - y0) * size, 0])

        dots = VGroup(*[Dot(tp(x, y), radius=0.022, color=GREEN) for x, y in pts])
        self.play(FadeIn(dots))
        n = 11  # windows of 1024 px across a 10,980 px image, rounded up
        step = size / (10980 / F.CHUNK_PX)
        ul = tile.get_corner(UL)
        grid = VGroup(*[Line(ul + np.array([k * step, 0, 0]), ul + np.array([k * step, -size, 0]), stroke_color=LINE, stroke_width=1) for k in range(1, n)],
                      *[Line(ul + np.array([0, -k * step, 0]), ul + np.array([size, -k * step, 0]), stroke_color=LINE, stroke_width=1) for k in range(1, n)])
        self.play(Create(grid), run_time=0.8)
        used = set()
        for x, y in pts:
            d = tp(x, y) - ul
            used.add((int(d[0] // step), int(-d[1] // step)))
        wins = VGroup(*[Square(step, stroke_color=ORANGE, stroke_width=2.5, fill_color=ORANGE, fill_opacity=0.15).move_to(ul + np.array([(i + 0.5) * step, -(j + 0.5) * step, 0]))
                        for i, j in sorted(used) if i < n and j < n])
        wcap = T(f"read only windows that hold fields: {F.READ_SHARE} of the image", 20, INK2).next_to(tile, DOWN, buff=0.2).align_to(tile, LEFT)
        self.play(LaggedStart(*[FadeIn(w) for w in wins], lag_ratio=0.05), FadeIn(wcap), run_time=1.5)

        me = node("our machine", 2.4, 0.85, stroke=INK2, size=22).move_to([0.9, 1.35, 0])
        srv = node("imagery server", 2.4, 0.85, fill="#eef3ec", stroke=GREEN, size=22).move_to([5.3, 1.35, 0])
        self.play(FadeIn(me), FadeIn(srv))
        packets = VGroup()
        anims = []
        for i in range(F.THREADS):
            yy = 1.35 + (i % 4 - 1.5) * 0.15
            pth = Line([srv.get_left()[0] - 0.1, yy, 0], [me.get_right()[0] + 0.1, yy, 0])
            sq = Square(0.13, fill_color=ORANGE, fill_opacity=1, stroke_width=0).move_to(pth.get_start())
            packets.add(sq)
            anims.append(MoveAlongPath(sq, pth, rate_func=linear))
        self.play(LaggedStart(*anims, lag_ratio=0.1), run_time=2.2)
        self.remove(*packets)
        pc = T(f"{F.THREADS} window requests at once · {F.PASSES_PARALLEL} images at a time", 20, INK2).move_to([3.1, 0.55, 0])
        self.play(FadeIn(pc))

        big = Square(0.9, fill_color="#d17a5a", fill_opacity=1, stroke_width=0).move_to([0.3, -1.15, 0])
        small = VGroup(*[Square(0.45, fill_color="#d17a5a", fill_opacity=1, stroke_color=BG, stroke_width=3) for _ in range(4)]).arrange_in_grid(2, 2, buff=0)
        small.move_to([1.85, -1.15, 0])
        ar = arrow(big.get_right(), small.get_left())
        c1 = T("one 20 m pixel = four 10 m pixels", 18, INK2).next_to(VGroup(big, small), DOWN, buff=0.2)
        self.play(FadeIn(big), run_time=0.5)
        self.play(Create(ar), TransformFromCopy(big, small), FadeIn(c1), run_time=1)
        tidy = VGroup(T("raw numbers → small integers", 19, INK, weight=BOLD), T("remove the offset", 19, INK2),
                      T("drop no-data", 19, INK2), T("count clear pixels", 19, INK2)).arrange(DOWN, aligned_edge=LEFT, buff=0.08)
        tidy.move_to([3.0, -1.25, 0], aligned_edge=LEFT)
        self.play(LaggedStart(*[FadeIn(t, shift=0.1 * RIGHT) for t in tidy], lag_ratio=0.2), run_time=1.2)
        self.wait(2)


class S11Store(Scene):
    """Step 6: one file per image in tile/year folders, written safely; the per-field summary."""

    def construct(self):
        header(self, "Step 6 · store", "Every field pixel on every image, stored safely", 11, stage=5)
        tree = VGroup(*[T(s, 17, INK if i < 3 else INK2, MONO) for i, s in enumerate([
            "observations/",
            "├ tile=A/",
            "│ ├ year=2024/",
            "│ │ ├ image_411.parquet",
            "│ │ └ image_412.parquet",
            "└ tile=B/ …",
        ])]).arrange(DOWN, aligned_edge=LEFT, buff=0.07).move_to([-6.5, 2.0, 0], aligned_edge=UL)
        self.play(LaggedStart(*[FadeIn(t, shift=0.1 * RIGHT) for t in tree], lag_ratio=0.12), run_time=1.6)
        notes = VGroup(*[T(s, 17, INK2, line_spacing=0.95) for s in [
            "readers skip folders they do not need",
            "each file written whole, then renamed:\nnever half a file",
            "a restart skips finished images",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.15).next_to(tree, DOWN, aligned_edge=LEFT, buff=0.35)
        notes.shift(0.3 * RIGHT)
        bullets = VGroup(*[T("✓", 17, GREEN, HEAD, BOLD).next_to(nt, LEFT, buff=0.12).align_to(nt, UP) for nt in notes])

        X = -1.3
        t1 = title_tag("observations", INK, 22).move_to([X, 1.95, 0], aligned_edge=LEFT)
        s1 = T("one row = one pixel on one image", 18, MUTED).next_to(t1, RIGHT, buff=0.3)
        obs = DataTable(["image_id", "pixel_id", "blue", "green", "red", "nir", "…", "cloud"],
                        [["412", "1", "351", "692", "374", "5104", "…", "clear"], ["…"] * 8],
                        [1.25, 1.15, 0.8, 0.9, 0.75, 0.85, 0.5, 0.95], size=18, row_h=0.4, mono_cols=tuple(range(8)), key_cols=(0, 1))
        obs.move_to([X, 1.7, 0], aligned_edge=UL)
        self.play(FadeIn(t1), FadeIn(s1), *add_rows(obs), run_time=1.3)
        self.play(LaggedStart(*[FadeIn(VGroup(b, nt), shift=0.1 * RIGHT) for b, nt in zip(bullets, notes)], lag_ratio=0.4), run_time=1.8)

        t2 = title_tag("image_fields", INK, 22).move_to([X, 0.15, 0], aligned_edge=LEFT)
        s2 = T("one row = one field on one image", 18, MUTED).next_to(t2, RIGHT, buff=0.3)
        imf = DataTable(["image_id", "field_id", "pixels", "clear", "clear_share"],
                        [["412", "7", "362", "362", "1.00"], ["413", "7", "362", "90", "0.25"], ["…"] * 5],
                        [1.25, 1.2, 1.0, 1.0, 1.6], size=18, row_h=0.4, mono_cols=tuple(range(5)), key_cols=(0, 1))
        imf.move_to([X, -0.1, 0], aligned_edge=UL)
        self.play(FadeIn(t2), FadeIn(s2), *add_rows(imf), run_time=1.3)
        self.play(FadeIn(ex_tag(imf)))

        base_y = -2.5
        trs = [ValueTracker(0) for _ in range(3)]
        specs = [(F.ROWS, comma, "rows", -6.3), (F.GB, lambda v: f"{v:.1f} GB", "on disk", -2.4), (F.IMAGES, comma, "images", 0.6)]
        nums, labs = [], []
        for tr, (_, fmt, lab, x) in zip(trs, specs):
            nums.append(counter(tr, fmt, 38, GREEN, anchor=np.array([x, base_y, 0])))
            labs.append(T(lab, 18, INK2).move_to([x, base_y - 0.45, 0], aligned_edge=LEFT))
        self.add(*nums)
        self.play(*[tr.animate.set_value(sp[0]) for tr, sp in zip(trs, specs)], *[FadeIn(lb) for lb in labs], run_time=2, rate_func=smooth)
        fin = VGroup(T(F.RUN_TIME, 34, INK, HEAD, BOLD), T(f"{F.FAILURES} failures", 18, INK2)).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        fin.move_to([3.2, base_y - 0.12, 0], aligned_edge=LEFT)
        self.play(FadeIn(fin, shift=0.1 * UP))
        self.wait(2)


# ---------------------------------------------------------------- 12. schema


class S12Schema(Scene):
    """The seven tables as a star, one row followed to its meaning, and the checks."""

    def construct(self):
        header(self, "Result", "Seven tables in a star: one big table, six small", 12, stage=6)

        def box(name, cols, n, pos, big=False):
            w = 3.6 if big else 3.1
            head = Rectangle(width=w, height=0.46, fill_color=GREEN if big else INK, fill_opacity=1, stroke_width=0)
            nm = T(name, 22, BG, MONO, BOLD)
            lines = VGroup(*[T(c, 18, INK, MONO) for c in cols]).arrange(DOWN, aligned_edge=LEFT, buff=0.05)
            panel = Rectangle(width=w, height=lines.height + 0.3, fill_color=WHITE, fill_opacity=1, stroke_color=LINE, stroke_width=1.5)
            panel.next_to(head, DOWN, buff=0)
            lines.move_to(panel).align_to(panel, LEFT).shift(0.15 * RIGHT)
            nm.move_to(head).align_to(head, LEFT).shift(0.15 * RIGHT)
            cnt = T(n, 16, MUTED).next_to(panel, DOWN, buff=0.05).align_to(panel, LEFT)
            return VGroup(head, nm, panel, lines, cnt).move_to(pos)

        obs = box("observations", ["image_id", "pixel_id", "blue … nir", "cloud"], f"{comma(F.ROWS)} rows · {F.GB} GB", [0, -0.75, 0], big=True)
        pix = box("pixels", ["pixel_id", "field_id", "row, col", "edge_m"], f"{comma(F.PIXELS)} rows", [-4.9, 0.3, 0])
        img = box("images", ["image_id", "tile", "date", "version"], f"{comma(F.IMAGES)} rows", [4.9, 0.3, 0])
        lab = box("labels", ["field_id, year", "crop_class"], f"{comma(F.FIELD_YEARS)} rows", [-4.9, -2.25, 0])
        fld = box("fields", ["field_id", "tile", "outline"], f"{comma(F.FIELDS)} rows", [-1.8, 1.5, 0])
        til = box("tiles", ["tile", "x0, y0, x1, y1"], f"{F.TILES_TOUCH} rows", [1.8, 1.6, 0])
        imf = box("image_fields", ["image_id, field_id", "clear_share"], f"{comma(F.PASS_FIELDS_ROWS)} rows", [4.9, -2.25, 0])
        allb = [obs, pix, img, lab, fld, til, imf]
        self.play(FadeIn(obs, scale=0.9), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(b, scale=0.9) for b in allb[1:]], lag_ratio=0.15), run_time=2)
        links = VGroup(
            Line(obs[0].get_left(), pix[2].get_right(), color=INK2, stroke_width=3),
            Line(obs[0].get_right(), img[2].get_left(), color=INK2, stroke_width=3),
            Line(pix[2].get_bottom(), lab[0].get_top(), color=INK2, stroke_width=3),
            Line(pix[0].get_top(), fld[2].get_left(), color=MUTED, stroke_width=2),
            Line(img[0].get_top(), til[2].get_right(), color=MUTED, stroke_width=2),
            Line(img[2].get_bottom(), imf[0].get_top(), color=MUTED, stroke_width=2),
        )
        self.play(LaggedStart(*[Create(ln) for ln in links], lag_ratio=0.15), run_time=1.5)
        why = T("each measurement stored once; the rest found by joins", 18, MUTED).to_edge(DOWN, buff=0.75)
        self.play(FadeIn(why))
        self.wait(1)

        # Follow one example row from the big table to its meaning.
        self.play(*[b.animate.set_opacity(0.15) for b in allb], links.animate.set_opacity(0.1), FadeOut(why))
        lines = VGroup(*[T(t, 22, INK, MONO) for t in [
            "observations:  pixel 1 · red 400 · nir 4600 · cloud: clear",
            "pixels:        pixel 1 is in field 7, 34 m from the edge",
            "images:        image 412 was taken on 14 Mar 2024",
            "labels:        field 7 in 2024 = sugarcane",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.14)
        sent = T("On 14 Mar 2024, a clear pixel 34 m inside field 7 had NDVI 0.84; the field was sugarcane.", 22, GREEN, weight=BOLD)
        grp = VGroup(lines, sent).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        if grp.width > 12.4:
            grp.scale_to_fit_width(12.4)
        panel = card(grp.width + 0.6, grp.height + 0.6, "#fffdf6", ORANGE)
        whole = VGroup(panel, grp.move_to(panel)).move_to([0, -0.4, 0])
        exl = T("example values", 16, ORANGE, weight=BOLD).next_to(panel, UP, aligned_edge=RIGHT, buff=0.06)
        self.play(FadeIn(panel), FadeIn(exl))
        self.play(LaggedStart(*[FadeIn(ln, shift=0.1 * RIGHT) for ln in lines], lag_ratio=0.35), run_time=2.2)
        self.play(Write(sent), run_time=1.5)
        self.wait(1)

        self.play(FadeOut(whole), FadeOut(exl))
        checks = VGroup(*[VGroup(T("✓", 40, GREEN, HEAD, BOLD), T(t, 26, INK)).arrange(RIGHT, buff=0.3) for t in [
            f"{comma(F.SAME_AS_SCRIPT)} rows identical to an independent script",
            f"{F.AGREE} of rows identical between two image providers",
            f"{F.TESTS} automatic tests for the tricky rules",
        ]]).arrange(DOWN, aligned_edge=LEFT, buff=0.3)
        ct = T("How we know it is right", 30, INK, HEAD, BOLD)
        cg = VGroup(ct, checks).arrange(DOWN, aligned_edge=LEFT, buff=0.35)
        cp = card(cg.width + 0.9, cg.height + 0.8, WHITE, GREEN)
        VGroup(cp, cg.move_to(cp)).move_to([0, -0.4, 0])
        self.play(FadeIn(cp), FadeIn(ct))
        self.play(LaggedStart(*[FadeIn(c, shift=0.15 * RIGHT) for c in checks], lag_ratio=0.4), run_time=2)
        self.wait(2.5)


# ---------------------------------------------------------------- 13. planned preprocessing


class S13Next(Scene):
    """Planned (protocol draft): from stored rows to one model-ready table per field and year."""

    def construct(self):
        header(self, "Next · planned", "From stored rows to a model-ready table", 13, stage=7)
        steps = [
            "label check: drop fields the crop map disagrees with",
            "keep only clear pixels (cloud flag)",
            f"drop pixels within {F.EDGE_M} m of the edge",
            "drop dates that are mostly cloud",
            f"per field and date: medians + 3 indices ({F.FEATURES_PER_DATE} numbers)",
            f"{F.SLOTS} ten-day slots, gaps filled by interpolation",
            f"split by {F.BLOCK_KM} km blocks: neighbours never cross train/test",
        ]
        X = -6.5
        items = VGroup()
        for i, s in enumerate(steps):
            b = VGroup(Circle(radius=0.16, fill_color=ORANGE, fill_opacity=1, stroke_width=0), T(str(i + 1), 15, WHITE, weight=BOLD))
            b[1].move_to(b[0])
            items.add(VGroup(b, T(s, 19, INK)).arrange(RIGHT, buff=0.18))
        items.arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to([X, 0.2, 0], aligned_edge=LEFT)
        note = T("planned · cut-offs still to be decided", 18, ORANGE, weight=BOLD).next_to(items, DOWN, aligned_edge=LEFT, buff=0.4)
        self.play(FadeIn(note))

        def show(i):
            return [FadeIn(items[i], shift=0.1 * RIGHT)] + [items[j].animate.set_opacity(0.4) for j in range(i)]

        # Visual A (steps 1–4): one field's pixels being cleaned.
        VX, VY = 3.9, 0.3
        nr, nc, s = 6, 9, 0.36
        rng = np.random.default_rng(7)  # fixed seed: the same "cloudy" pixels every render
        px = VGroup()
        cloudy, edge = [], []
        for r in range(nr):
            for c in range(nc):
                sq = Square(s, fill_color=CLASS_COL["sugarcane"], fill_opacity=0.9, stroke_color=BG, stroke_width=1.5)
                sq.move_to([VX + (c - (nc - 1) / 2) * s, VY + 0.6 - (r - (nr - 1) / 2) * s, 0])
                px.add(sq)
                if r in (0, nr - 1) or c in (0, nc - 1):
                    edge.append(sq)
                elif rng.random() < 0.2:
                    cloudy.append(sq)
        badge = T("label: sugarcane ✓ crop map agrees", 18, GREEN, weight=BOLD).next_to(px, UP, buff=0.2)
        self.play(*show(0), FadeIn(px), FadeIn(badge), run_time=1.2)
        self.wait(0.4)
        self.play(*show(1), *[sq.animate.set_fill("#b9c2bb") for sq in cloudy], run_time=0.8)
        self.play(*[sq.animate.set_opacity(0.08) for sq in cloudy], run_time=0.6)
        self.play(*show(2), *[sq.animate.set_opacity(0.08) for sq in edge], run_time=0.9)
        dates = VGroup(*[Square(0.3, fill_color=GREEN, fill_opacity=0.85, stroke_width=0) for _ in range(10)]).arrange(RIGHT, buff=0.1)
        dates.next_to(px, DOWN, buff=0.45)
        dl = T("dates", 16, MUTED).next_to(dates, LEFT, buff=0.15)
        self.play(*show(3), FadeIn(dates), FadeIn(dl), run_time=0.8)
        bad = [2, 5, 6]
        crosses = VGroup(*[VGroup(Line(dates[k].get_corner(UL), dates[k].get_corner(DR)), Line(dates[k].get_corner(DOWN + LEFT), dates[k].get_corner(UP + RIGHT))).set_stroke(ORANGE, 3) for k in bad])
        self.play(Create(crosses), *[dates[k].animate.set_fill("#b9c2bb") for k in bad], run_time=0.8)
        self.wait(0.4)
        visA = VGroup(px, badge, dates, dl, crosses)

        # Visual B (steps 5–6): a field's index over the year, irregular dates → regular slots.
        ox, oy, w, h = 1.7, -1.4, 4.9, 2.9
        ax = VGroup(Line([ox, oy, 0], [ox + w, oy, 0], color=INK, stroke_width=2), Line([ox, oy, 0], [ox, oy + h, 0], color=INK, stroke_width=2))
        ylab = T("index", 16, MUTED).next_to(ax[1], UP, buff=0.08)
        xlab = T("one year →", 16, MUTED).next_to(ax[0], DOWN, aligned_edge=RIGHT, buff=0.08)

        def curve(t):  # a cane-like season shape, illustration only
            return 0.2 + 0.6 / (1 + np.exp(-(t - 0.35) * 14)) - 0.25 / (1 + np.exp(-(t - 0.9) * 30))

        obs_t = np.sort(rng.uniform(0.02, 0.98, 24))
        obs_t = obs_t[(obs_t < 0.45) | (obs_t > 0.6)]  # a cloudy gap mid-year
        pts = VGroup(*[Dot([ox + w * t, oy + h * (curve(t) + rng.normal(0, 0.025)), 0], radius=0.05, color=GREEN) for t in obs_t])
        self.play(FadeOut(visA), *show(4), Create(ax), FadeIn(ylab), FadeIn(xlab), run_time=1)
        self.play(LaggedStart(*[GrowFromCenter(d) for d in pts], lag_ratio=0.05), run_time=1.2)
        nslot = F.SLOTS
        bands = VGroup(*[Rectangle(width=w / nslot, height=h, fill_color=ORANGE if k % 2 else WHITE, fill_opacity=0.12, stroke_width=0)
                         .move_to([ox + w * (k + 0.5) / nslot, oy + h / 2, 0]) for k in range(nslot)])
        slot_t = (np.arange(nslot) + 0.5) / nslot
        real = [(t < 0.45) or (t > 0.6) for t in slot_t]
        sp = [np.array([ox + w * t, oy + h * curve(t), 0]) for t in slot_t]
        segs = VGroup(*[Line(sp[k], sp[k + 1], stroke_color=GREEN if real[k] and real[k + 1] else ORANGE, stroke_width=4) for k in range(nslot - 1)])
        gap = T("gap filled", 16, ORANGE, weight=BOLD).move_to([ox + w * 0.53, oy + h * curve(0.53) - 0.4, 0])
        self.play(*show(5), FadeIn(bands), run_time=0.8)
        self.play(Create(segs), FadeIn(gap), pts.animate.set_opacity(0.35), run_time=1.5)
        self.wait(0.4)
        visB = VGroup(ax, ylab, xlab, pts, bands, segs, gap)

        # Visual C (step 7): blocks grouped into folds; one fold is the test.
        fold_col = ["#2e7d32", "#1f6fb0", "#c8742a", "#7b5ea7", "#8d6e63"]
        bl = VGroup()
        folds = []
        for r in range(4):
            for c in range(6):
                k = int(rng.integers(0, F.FOLDS))
                folds.append(k)
                sq = Square(0.62, fill_color=fold_col[k], fill_opacity=0.35, stroke_color=BG, stroke_width=3)
                sq.move_to([2.35 + c * 0.62, 1.2 - r * 0.62, 0])
                bl.add(sq)
        bcap = T(f"{F.BLOCK_KM} km blocks → {F.FOLDS} folds", 18, INK2).next_to(bl, DOWN, buff=0.2)
        self.play(FadeOut(visB), *show(6), FadeIn(bl), FadeIn(bcap), run_time=1)
        tcap = T("this fold tests; the others train", 18, GREEN, weight=BOLD).next_to(bcap, DOWN, buff=0.1)
        self.play(*[b.animate.set_fill(opacity=0.9 if k == 0 else 0.06) for b, k in zip(bl, folds)], FadeIn(tcap), run_time=1)
        self.wait(0.6)

        # The result: one row per field and year.
        self.play(FadeOut(VGroup(bl, bcap, tcap)), *[it.animate.set_opacity(1) for it in items])
        tag = title_tag("model table", INK, 22).move_to([1.0, 1.4, 0], aligned_edge=LEFT)
        sub = T("one row = one field in one year", 18, MUTED).next_to(tag, RIGHT, buff=0.3)
        mt = DataTable(["field_id", "year", "slot 1", "…", f"slot {F.SLOTS}", "class"],
                       [["7", "2024", f"{F.FEATURES_PER_DATE} nums", "…", f"{F.FEATURES_PER_DATE} nums", "sugarcane"], ["…"] * 6],
                       [0.95, 0.75, 1.1, 0.4, 1.1, 1.25], size=18, row_h=0.42, mono_cols=(0, 1, 2, 3, 4), key_cols=(0, 1))
        mt.move_to([1.0, 1.1, 0], aligned_edge=UL)
        self.play(FadeIn(tag), FadeIn(sub), *add_rows(mt), run_time=1.2)
        self.play(FadeIn(ex_tag(mt)))
        self.wait(2.5)
