"""Figures for the end-of-semester deck's pipeline slides (real geometry, drawn without labels).

Run with the spikes env (geopandas, matplotlib):
    ~/miniforge3/envs/agrimon-spikes/bin/python notebooks/presentation/build_figures.py \
        --data-dir ../agrimon/data --anim media/cache/anim_data.json --out media/deck

Every figure follows one real field (CSB id below; called "field 7" on the slides, because the
slides use simple teaching ids). Colours are the deck's. No text is drawn into the figures:
labels live in the slide HTML so they use the deck's fonts.
"""

import argparse
import json
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.patches import Rectangle

BG = "#f6f5ef"
INK = "#14261c"
ORANGE = "#c8742a"
LINE = "#c9d3cc"
CANE = "#388E3C"
CLASS_COL = {"sugarcane": "#388E3C", "soybeans": "#4A9BD9", "fallow": "#D8C27A", "pasture": "#9CCC65",
             "corn": "#F9A825", "rice": "#8D6E63", "aquaculture": "#26A69A", "other": "#6F7D74"}
FIELD_CSB = "221825014863864"   # the field followed on every slide (field 616 in the pipeline)
UTM = "EPSG:32615"              # the satellite grid's CRS for this tile


def save(fig, path):
    fig.savefig(path, dpi=200, facecolor=BG, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("wrote", path)


def outlines_map(csb_path, out):
    """Source 1: the field's neighbourhood as outlines, the followed field filled orange."""
    csb = gpd.read_parquet(csb_path)  # EPSG:5070
    me = csb[csb["CSBID"].astype(str) == FIELD_CSB]
    near = csb[csb.intersects(me.geometry.iloc[0].buffer(1400))].to_crs(UTM)
    fig, ax = plt.subplots(figsize=(6, 6))
    near.plot(ax=ax, facecolor="white", edgecolor=INK, linewidth=0.7)
    near[near["CSBID"].astype(str) == FIELD_CSB].plot(ax=ax, facecolor=ORANGE, edgecolor=INK, linewidth=1.2)
    ax.set_axis_off()
    ax.set_aspect("equal")
    save(fig, out)


def pixel_figure(pf, out):
    """Step 3: the field's 10 m pixels coloured by distance to the edge, on the pixel grid."""
    x0, y1 = pf["x0"], pf["y1"]
    rows, cols, edge = np.array(pf["row"]), np.array(pf["col"]), np.array(pf["edge"])
    r0, r1, c0, c1 = rows.min() - 2, rows.max() + 2, cols.min() - 2, cols.max() + 2
    fig, ax = plt.subplots(figsize=(8, 8 * (r1 - r0 + 1) / (c1 - c0 + 1)))
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            ax.add_patch(Rectangle((x0 + 10 * c, y1 - 10 * (r + 1)), 10, 10, facecolor="none", edgecolor=LINE, linewidth=0.4))
    shades = ["#dcedc8", "#81c784", "#1b5e20"]
    for r, c, e in zip(rows, cols, edge):
        col = shades[2] if e >= 20 else shades[1] if e >= 10 else shades[0]
        ax.add_patch(Rectangle((x0 + 10 * c, y1 - 10 * (r + 1)), 10, 10, facecolor=col, edgecolor="white", linewidth=0.4))
    ax.add_patch(MplPolygon(np.array(pf["outline"]), closed=True, facecolor="none", edgecolor=INK, linewidth=2.2))
    ax.set_xlim(x0 + 10 * c0, x0 + 10 * (c1 + 1))
    ax.set_ylim(y1 - 10 * (r1 + 1), y1 - 10 * r0)
    ax.set_aspect("equal")
    ax.set_axis_off()
    save(fig, out)


def windows_figure(ft, tile_ext, out, chunk_px=1024, size_px=10980):
    """Step 5: one image (tile) cut into read windows; only windows holding fields are read."""
    x0, y0, x1, y1 = tile_ext
    pts = [(x, y) for x, y, t in zip(ft["x"], ft["y"], ft["tile"]) if t == "15RXP"]
    step = (x1 - x0) * chunk_px / size_px
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="white", edgecolor=INK, linewidth=2))
    n = int(np.ceil(size_px / chunk_px))
    used = {(int((x - x0) // step), int((y1 - y) // step)) for x, y in pts}
    for i, j in used:
        if i < n and j < n:
            ax.add_patch(Rectangle((x0 + i * step, y1 - (j + 1) * step), step, step, facecolor="#f3dcc6", edgecolor=ORANGE, linewidth=1.2))
    for k in range(1, n):
        ax.plot([x0 + k * step] * 2, [y0, y1], color=LINE, linewidth=0.6)
        ax.plot([x0, x1], [y1 - k * step] * 2, color=LINE, linewidth=0.6)
    ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=2.5, color=CANE, linewidths=0)
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.set_axis_off()
    save(fig, out)


def crop_map(out):
    """Source 3: a crop-code grid with one field whose squares all carry the same code."""
    g = np.full((8, 12), 5)          # soybeans around it
    g[0:3, 8:12] = 61
    g[5:8, 0:3] = 176
    g[2:6, 3:9] = 45                 # the field: every square is sugarcane (45)
    g[0, 0:2] = 1
    cls = {45: "sugarcane", 5: "soybeans", 61: "fallow", 176: "pasture", 1: "corn"}
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    for r in range(8):
        for c in range(12):
            code = int(g[r, c])
            ax.add_patch(Rectangle((c, 7 - r), 1, 1, facecolor=CLASS_COL[cls[code]], edgecolor=BG, linewidth=1.5))
            # The code itself, as a crop map stores it (matplotlib font: this is a picture, not slide text).
            ax.text(c + 0.5, 7.5 - r, str(code), ha="center", va="center", fontsize=13, fontweight="bold",
                    family="DejaVu Sans Mono", color=INK if cls[code] in ("fallow", "pasture", "corn") else "white")
    ax.add_patch(Rectangle((3, 2), 6, 4, facecolor="none", edgecolor=INK, linewidth=3.2))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 8)
    ax.set_aspect("equal")
    ax.set_axis_off()
    save(fig, out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--anim", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    D = json.loads(a.anim.read_text())
    outlines_map(a.data_dir / "interim/csb/csb1825_louisiana.parquet", a.out / "src1_outlines.png")
    pixel_figure(D["pixel_field"], a.out / "step3_pixels.png")
    windows_figure(D["field_tiles"], (600000, 3290220, 709800, 3400020), a.out / "step5_windows.png")
    crop_map(a.out / "src3_cropmap.png")


if __name__ == "__main__":
    main()
