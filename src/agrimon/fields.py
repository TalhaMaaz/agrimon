"""Field tables from CSB: one outline per field, one label row per field and year.

CSB 2018-2025 ("CSBYEARS 1825") has a single outline per field for all eight years and one CDL crop
code column per year, so outlines are stored once (`field_outlines`) and labels per year (`fields`).
Columns dropped from CSB are constant or empty in our parishes (checked 2026-11-14): CSBYEARS, STATEFIPS,
STATEASD, ASD, CNTYFIPS, INSIDE_X/Y, ORIG_FID, Shape_Length/Area.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import shapely


def code_to_class(codes, classes):
    """Map CDL codes to class names; codes not listed in `classes` become 'other'."""
    lut = {c: name for name, cs in classes.items() for c in cs}
    return pd.Series(codes).map(lut).fillna("other").values


def load_outlines(cfg):
    """Study-area fields in the UTM grid with repaired geometry.

    field_id is a stable integer (1..N in CSBID order; 0 is reserved for 'no field' in rasters).
    201 CSB outlines have self-intersecting rings; shapely.make_valid fixes them without changing area.
    """
    g = gpd.read_parquet(cfg["csb_path"], columns=["CSBID", "CNTY", "CSBACRES", "geometry"]
                         + [f"CDL{y}" for y in cfg["years"]])
    g = g[g.CNTY.isin(cfg["parishes"])].sort_values("CSBID").reset_index(drop=True)
    g["field_id"] = np.arange(1, len(g) + 1, dtype="int32")
    if cfg.get("csb_ids"):               # sample runs: same field_ids as the full run, fewer fields
        g = g[g.CSBID.isin(cfg["csb_ids"])].reset_index(drop=True)
    g["geometry"] = shapely.make_valid(g.geometry.values)
    g = g.to_crs(cfg["crs"])
    return g.rename(columns={"CSBID": "csb_id", "CNTY": "parish", "CSBACRES": "area_acres"})


def label_table(outlines, cfg):
    """Long table: one row per field and year with the CDL code and its class."""
    rows = []
    for y in cfg["years"]:
        d = outlines[["field_id", "csb_id", "parish", "area_acres"]].copy()
        d.insert(1, "year", np.int16(y))
        d["crop_code"] = outlines[f"CDL{y}"].astype("int16").values
        d["crop_class"] = code_to_class(d.crop_code, cfg["classes"])
        rows.append(d)
    return pd.concat(rows, ignore_index=True)
