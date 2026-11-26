"""Spike S04 (extraction backend comparison): shared test set-up.

The test is one tile and one year (15RWP, 2024): every pixel inside a CSB field, on every pass,
10 bands + SCL. Both backends (Planetary Computer read locally, Earth Engine export) are compared
against the same pixel index built here, so their outputs can be joined pixel by pixel.
"""
import numpy as np, pandas as pd, rasterio, shapely
from rasterio.features import rasterize
import s03_common as c

TILE, YEAR = "15RWP", 2024
OUT = c.ROOT / "data/interim/s04"
BANDS = ["B02", "B03", "B04", "B05", "B06", "B07", "B08", "B8A", "B11", "B12"]
B10 = {"B02", "B03", "B04", "B08"}           # native 10 m; the rest (and SCL) are 20 m


def test_fields():
    """Study fields whose primary tile is TILE, geometry repaired (201 CSB rings self-intersect), in UTM 15N."""
    f = c.load_fields(); cat = c.catalog(); boxes = c.tile_boxes(cat, f)
    f["tile"] = c.assign_tiles(f, boxes)
    sub = f[f.tile == TILE].copy()
    sub["geometry"] = shapely.make_valid(sub.geometry.values)
    return sub, boxes[TILE], cat


def grid(sub, box):
    """10 m window over the fields in the tile grid, snapped to even rows/cols so it also aligns with the 20 m grid."""
    x0, y0, x1, y1 = box
    fb = sub.total_bounds
    c0, r0 = int((fb[0] - x0) // 20) * 2, int((y1 - fb[3]) // 20) * 2
    c1, r1 = int(-((fb[2] - x0) // -20)) * 2, int(-((y1 - fb[1]) // -20)) * 2
    return rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)


def pixel_index(sub, box, win):
    """One row per 10 m pixel whose centre lies inside a field: pixel_id, field (fid), tile row/col, metres_from_edge."""
    x0, _, _, y1 = box
    tf = rasterio.transform.from_origin(x0 + win.col_off * 10, y1 - win.row_off * 10, 10, 10)
    ids = rasterize(zip(sub.geometry, sub.fid), out_shape=(win.height, win.width), transform=tf,
                    fill=0, dtype="int32", all_touched=False)          # all_touched=False = pixel-centre rule
    r, cc = np.nonzero(ids)
    fid = ids[r, cc]
    # pixel centres in metres (UTM 15N), then distance to the field's own outline, floored to whole metres
    xs, ys = x0 + (win.col_off + cc) * 10 + 5, y1 - (win.row_off + r) * 10 - 5
    edge = sub.set_index("fid").geometry.boundary.reindex(fid).values
    dist = shapely.distance(shapely.points(xs, ys), edge)
    return pd.DataFrame({"pixel_id": np.arange(1, len(r) + 1, dtype="int32"), "fid": fid,
                         "row": (win.row_off + r).astype("int32"), "col": (win.col_off + cc).astype("int32"),
                         "metres_from_edge": np.floor(dist).astype("int16")})


def net_bytes():
    """Bytes received on all network interfaces so far (Linux /proc/net/dev); differences approximate download size."""
    tot = 0
    for line in open("/proc/net/dev").readlines()[2:]:
        name, data = line.split(":", 1)
        if name.strip() != "lo":
            tot += int(data.split()[0])
    return tot


if __name__ == "__main__":
    sub, box, _ = test_fields(); win = grid(sub, box)
    pi = pixel_index(sub, box, win)
    pi.to_parquet(OUT / "pixel_index.parquet")
    print(f"fields {len(sub)}, window {win.width}x{win.height}, pixels {len(pi)}, fields without a pixel {len(sub) - pi.fid.nunique()}")
