"""Which Sentinel-2 tile each field is read from.

Neighbouring MGRS tiles overlap by about 10 km, so a field can sit in two tiles. Each field gets one
primary tile, a tile that contains it whole with the largest margin, so no pass is counted twice.
"""
import numpy as np
import pandas as pd


def tile_boxes(catalog, outlines, collection):
    """Extent (UTM metres: x0, y0, x1, y1) of every tile touching the fields, from one item's B04 proj:bbox."""
    b = outlines.to_crs(4326).total_bounds
    boxes = {}
    for it in catalog.search(collections=[collection], bbox=list(b), datetime="2023-06-01/2023-07-15").items():
        boxes.setdefault(it.properties["s2:mgrs_tile"], tuple(it.assets["B04"].extra_fields["proj:bbox"]))
    return pd.DataFrame([(k, *v) for k, v in sorted(boxes.items())], columns=["tile_group", "x0", "y0", "x1", "y1"])


def assign(outlines, boxes):
    """Primary tile per field ('' if no tile holds the field whole)."""
    bb = outlines.geometry.bounds
    best = np.full(len(outlines), -1.0)
    tile = np.array([""] * len(outlines), dtype=object)
    for t in boxes.itertuples():
        margin = np.minimum.reduce([bb.minx - t.x0, bb.miny - t.y0, t.x1 - bb.maxx, t.y1 - bb.maxy])
        take = margin > best
        best[take] = margin[take]
        tile[take] = t.tile_group
    tile[best < 0] = ""
    return tile
