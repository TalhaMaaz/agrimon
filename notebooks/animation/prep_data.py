"""Collect the small, real inputs the pipeline animation draws, into one JSON cache.

Run with the project's data environment (geopandas, pyarrow), not the Manim one:

    ~/miniforge3/envs/agrimon-spikes/bin/python notebooks/animation/prep_data.py \
        --data-dir ../agrimon/data --out media/cache/anim_data.json

Inputs (all local, none committed): the Louisiana CSB extract and the 8-field Earth Engine
sample run (data/processed/sample_ee). The per-field tile assignment of the full run comes from
the lab PC via `lab_field_tiles.py` (see render.sh) and is optional.
The output is a cache under media/ (gitignored): derived data, never committed (project rule 8).
"""

import argparse
import glob
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Transformer

PARISHES = ["Iberia", "Pointe Coupee"]
CLASS_OF = {45: "sugarcane", 5: "soybeans", 61: "fallow", 176: "pasture", 92: "aquaculture", 1: "corn", 3: "rice"}
# One sample field whose pixels the animation draws: 616 is a small sugarcane field in 15RXP
# (362 pixels, 134 of them at least 20 m inside), so its 10 m grid stays readable on screen.
PIXEL_FIELD = 616
SEED = 0


def ring_coords(geom, tol):
    """Exterior ring of the largest part, simplified, as a list of [x, y]."""
    if geom.geom_type == "MultiPolygon":
        geom = max(geom.geoms, key=lambda g: g.area)
    return np.round(np.asarray(geom.simplify(tol).exterior.coords), 1).tolist()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True, help="the main checkout's data/ folder")
    ap.add_argument("--out", required=True)
    ap.add_argument("--field-tiles", default=None, help="CSV from lab_field_tiles.py (optional)")
    a = ap.parse_args()
    d = Path(a.data_dir)
    out = {}

    csb = gpd.read_parquet(d / "interim/csb/csb1825_louisiana.parquet")  # EPSG:5070
    out["la_field_count"] = int(len(csb))

    # Louisiana farmland as dots: CSB's own interior points (INSIDE_X/Y, EPSG:5070), sampled.
    pts = csb[["INSIDE_X", "INSIDE_Y", "CNTY"]].copy()
    study = pts[pts.CNTY.isin(PARISHES)]
    rest = pts[~pts.CNTY.isin(PARISHES)].sample(4500, random_state=SEED)
    study = study.sample(1500, random_state=SEED)
    dots = pd.concat([rest, study])
    out["la_dots"] = {
        "x": dots.INSIDE_X.round(0).tolist(),
        "y": dots.INSIDE_Y.round(0).tolist(),
        "parish": [c if c in PARISHES else "" for c in dots.CNTY],
    }

    # Real CSB attribute rows for the "as stored" table: Iberia fields, as they sit in the file.
    cols = ["CSBID", "CNTY", "CSBACRES"] + [f"CDL{y}" for y in range(2018, 2026)]
    ib = csb[csb.CNTY == "Iberia"].sort_values("CSBID")
    out["csb_rows"] = ib[cols].iloc[[10, 200, 900, 2000]].assign(CSBACRES=lambda t: t.CSBACRES.round(1)).astype(str).to_dict("records")

    # Field outlines around one Iberia sample field, in both projections (for the reprojection step).
    so = gpd.read_parquet(d / "processed/sample_ee/field_outlines.parquet")  # UTM 15N
    anchor = so[so.field_id == 4574].to_crs(csb.crs).geometry.iloc[0].centroid
    near = csb[csb.geometry.centroid.distance(anchor) < 2200].copy()
    near["cls"] = near.CDL2023.map(CLASS_OF).fillna("other")
    utm = near.to_crs("EPSG:32615")
    out["area"] = {
        "albers": [ring_coords(g, 5) for g in near.geometry],
        "utm": [ring_coords(g, 5) for g in utm.geometry],
        "cls": near.cls.tolist(),
    }

    # Sample tables (Earth Engine run on 8 fields): real rows for the table pictures.
    s = d / "processed/sample_ee"
    fo = gpd.read_parquet(s / "field_outlines.parquet")
    out["field_outlines_rows"] = fo.drop(columns="geometry").assign(area_acres=lambda t: t.area_acres.round(1)).astype(str).to_dict("records")
    fl = pd.read_parquet(s / "fields.parquet")
    out["fields_rows"] = fl.astype(str).to_dict("records")
    pf_csb = csb[csb.CSBID == fo.loc[fo.field_id == PIXEL_FIELD, "csb_id"].iloc[0]]
    out["wide_row"] = {"field_id": str(PIXEL_FIELD), **{f"CDL{y}": int(pf_csb[f"CDL{y}"].iloc[0]) for y in range(2018, 2026)}}

    # The pixel field: outline and its real pixel-index rows, with the tile corner to place them.
    tiles = pd.read_parquet(s / "tiles.parquet")
    px = pd.read_parquet(s / "pixel_index.parquet")
    px = px[px.field_id == PIXEL_FIELD]
    tg = px.tile_group.iloc[0]
    t = tiles[tiles.tile_group == tg].iloc[0]
    geom = fo[fo.field_id == PIXEL_FIELD].geometry.iloc[0]
    out["pixel_field"] = {
        "field_id": PIXEL_FIELD,
        "tile_group": tg,
        "x0": float(t.x0),
        "y1": float(t.y1),
        "outline": ring_coords(geom, 0),
        "row": px.row.tolist(),
        "col": px.col.tolist(),
        "edge": px.metres_from_edge.tolist(),
        "pixel_id": px.pixel_id.tolist(),
    }

    # Passes of one tile-year (dates and satellites for the timeline), and a few real rows.
    pa = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(str(s / "passes/*/*.parquet")))])
    pa_t = pa[(pa.tile_group == "15RXP") & (pa.year == 2024)].sort_values("date")
    out["timeline"] = {
        "tile": "15RXP",
        "year": 2024,
        "doy": pd.to_datetime(pa_t.date).dt.dayofyear.tolist(),
        "platform": pa_t.platform.tolist(),
    }
    out["passes_rows"] = pa_t.iloc[[3, 4, 5]][["pass_id", "tile_group", "date", "processing_version", "platform"]].astype(str).to_dict("records")

    # A real pixel_store and pass_fields excerpt: the pixel field on its clearest 2024 image.
    pfs = pd.concat([pd.read_parquet(f) for f in glob.glob(str(s / f"pass_fields/tile_group={tg}/year=2024/*.parquet"))])
    pfs = pfs[pfs.field_id == PIXEL_FIELD].sort_values(["clear_share", "pass_id"], ascending=[False, True])
    best = pfs.pass_id.iloc[0]
    st = pd.read_parquet(s / f"pixel_store/tile_group={tg}/year=2024/{best}.parquet")
    st = st[st.pixel_id.isin(px.pixel_id)].sort_values("pixel_id")
    deep = px.sort_values("metres_from_edge", ascending=False).pixel_id.iloc[:3].tolist()
    out["pixel_store_rows"] = st[st.pixel_id.isin(deep)].astype(str).to_dict("records")
    out["pass_fields_rows"] = pfs.head(3).astype(str).to_dict("records")

    # Tile assignment of the full run (lab PC), optional: centroid per field and its tile.
    if a.field_tiles and Path(a.field_tiles).exists():
        ft = pd.read_csv(a.field_tiles).sample(3000, random_state=SEED)
        out["field_tiles"] = {"x": ft.x.round(0).tolist(), "y": ft.y.round(0).tolist(), "tile": ft.tile_group.tolist()}

    # Study-area dots in UTM too (for the tiles picture), from CSB interior points.
    tr = Transformer.from_crs("EPSG:5070", "EPSG:32615", always_xy=True)
    sx, sy = tr.transform(study.INSIDE_X.values, study.INSIDE_Y.values)
    out["study_utm"] = {"x": np.round(sx).tolist(), "y": np.round(sy).tolist()}

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out))
    print(f"wrote {a.out}: {len(out['area']['utm'])} area fields, {len(px)} pixels, best pass {best}")


if __name__ == "__main__":
    main()
