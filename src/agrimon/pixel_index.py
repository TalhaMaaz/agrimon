"""Pixel index: every 10 m pixel whose centre lies inside a field, with its tile row/col and edge distance."""
import numpy as np
import pandas as pd
import rasterio
import shapely
from rasterio.features import rasterize


def build(outlines, x0, y1, res=10):
    """Pixel index for fields of one tile whose grid has its top-left corner at (x0, y1) in metres.

    Rasterizes with the pixel-centre rule (all_touched=False) on the tile's own grid, so row/col are the
    pixel's address in every image of that tile. metres_from_edge = distance from the pixel centre to the
    field's outline, floored to whole metres (int16), used for the edge filter at loading time.
    Returns columns field_id, row, col, metres_from_edge (pixel_id is assigned by the caller).
    """
    fb = outlines.total_bounds
    c0, r0 = int((fb[0] - x0) // res), int((y1 - fb[3]) // res)
    c1, r1 = int(-((fb[2] - x0) // -res)), int(-((y1 - fb[1]) // -res))
    tf = rasterio.transform.from_origin(x0 + c0 * res, y1 - r0 * res, res, res)
    ids = rasterize(zip(outlines.geometry, outlines.field_id), out_shape=(r1 - r0, c1 - c0), transform=tf,
                    fill=0, dtype="int32", all_touched=False)
    r, c = np.nonzero(ids)
    fid = ids[r, c]
    xs, ys = x0 + (c0 + c) * res + res / 2, y1 - (r0 + r) * res - res / 2
    edge = outlines.set_index("field_id").geometry.boundary.reindex(fid).values
    dist = shapely.distance(shapely.points(xs, ys), edge)
    out = pd.DataFrame({"field_id": fid.astype("int32"), "row": (r0 + r).astype("int32"),
                        "col": (c0 + c).astype("int32"), "metres_from_edge": np.floor(dist).astype("int16")})
    return out.sort_values(["row", "col"], ignore_index=True)
