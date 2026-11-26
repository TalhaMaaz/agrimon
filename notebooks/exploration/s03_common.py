"""Shared helpers for spike S03 (imagery check): study fields, tile assignment, STAC access."""
from pathlib import Path
import geopandas as gpd
import numpy as np
import pystac_client
import planetary_computer as pc

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/interim/s03"
PARISHES = ["Iberia", "Pointe Coupee"]
UTM = "EPSG:32615"          # all tiles covering both parishes are in UTM zone 15N
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
# SCL classes kept as "clear": 4 vegetation, 5 not vegetated, 6 water, 7 unclassified.
# Dropped: 0 no data, 1 saturated, 2 dark, 3 cloud shadow, 8-9 cloud, 10 cirrus, 11 snow.
CLEAR = (4, 5, 6, 7)


def catalog():
    return pystac_client.Client.open(STAC, modifier=pc.sign_inplace)


def load_fields():
    """CSB fields of the two study parishes in UTM 15N, with a stable integer id (fid)."""
    cols = ["CSBID", "CNTY", "CSBACRES", "geometry"] + [f"CDL{y}" for y in range(2018, 2026)]
    g = gpd.read_parquet(ROOT / "data/interim/csb/csb1825_louisiana.parquet", columns=cols)
    g = g[g.CNTY.isin(PARISHES)].sort_values("CSBID").reset_index(drop=True)
    g["fid"] = np.arange(1, len(g) + 1, dtype="int32")      # 0 is reserved for "no field"
    return g.to_crs(UTM)


def tile_boxes(cat, fields):
    """Full extent (UTM) of every MGRS tile touching the fields, from the proj:bbox of one item's B04 asset each."""
    b = fields.to_crs(4326).total_bounds
    boxes = {}
    for it in cat.search(collections=["sentinel-2-l2a"], bbox=list(b), datetime="2023-06-01/2023-07-15").items():
        boxes.setdefault(it.properties["s2:mgrs_tile"], it.assets["B04"].extra_fields["proj:bbox"])
    return boxes


def assign_tiles(fields, boxes):
    """Give each field one primary tile: a tile that contains it whole, the one whose edge is farthest away.

    Neighbouring tiles overlap by about 10 km, so every field lies whole inside at least one tile;
    one tile per field avoids counting the same satellite pass twice.
    """
    bb = fields.geometry.bounds
    best = np.full(len(fields), -1.0); tile = np.array([""] * len(fields), dtype=object)
    for name, (x0, y0, x1, y1) in boxes.items():
        margin = np.minimum.reduce([bb.minx - x0, bb.miny - y0, x1 - bb.maxx, y1 - bb.maxy])
        take = margin > best
        best[take] = margin[take]; tile[take] = name
    tile[best < 0] = ""
    return tile
