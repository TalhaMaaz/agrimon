"""Unit tests for the extraction pipeline's pure parts (no network)."""
import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import box

from agrimon import extract as E, fields as F, passes as P, pixel_index as PI, sources as S

X0, Y1 = 500000.0, 3400000.0      # top-left corner of a made-up tile grid (UTM metres)


def square(x, y, size, fid):
    """A field outline whose top-left corner is (x, y) metres from the grid corner."""
    return gpd.GeoDataFrame({"field_id": [fid]}, geometry=[box(X0 + x, Y1 - y - size, X0 + x + size, Y1 - y)],
                            crs="EPSG:32615")


def test_pixel_centre_rule_and_edge_distance():
    # a 40 m square aligned to the grid covers exactly 4 x 4 pixels
    pi = PI.build(square(100, 200, 40, 7), X0, Y1)
    assert len(pi) == 16 and set(pi.field_id) == {7}
    assert pi.row.min() == 20 and pi.col.min() == 10          # 200 m down, 100 m right
    # centres are 5 m (outer ring) or 15 m (inner 2x2) from the outline
    assert sorted(pi.metres_from_edge.value_counts().items()) == [(5, 12), (15, 4)]


def test_shifted_square_uses_pixel_centres():
    # shifted by 4 m: a pixel counts only if its centre is inside, still 4 x 4
    pi = PI.build(square(104, 204, 40, 1), X0, Y1)
    assert len(pi) == 16 and pi.row.min() == 20 and pi.col.min() == 10


def test_classes():
    classes = {"sugarcane": [45], "soybeans": [5]}
    assert list(F.code_to_class([45, 5, 190], classes)) == ["sugarcane", "soybeans", "other"]


def test_dedupe_keeps_newest_processing():
    ids = ["S2A_MSIL2A_20240105T164701_R126_T15RWP_20240105T213926",
           "S2A_MSIL2A_20240105T164701_R126_T15RWP_20240301T000000",
           "S2B_MSIL2A_20240110T164659_R126_T15RWP_20240110T200000"]
    assert P.dedupe(ids) == ids[1:]
    # Earth Engine PRODUCT_IDs carry the baseline: two versions of one date are still one pass
    ee = ["S2A_MSIL2A_20190105T164701_N0211_R126_T15RWP_20190105T200000",
          "S2A_MSIL2A_20190105T164701_N0500_R126_T15RWP_20230601T000000"]
    assert P.dedupe(ee) == ee[1:]


def test_offset_and_int16():
    assert S.offset_for("05.11") == 1000 and S.offset_for("02.12") == 0
    out = E.to_int16(np.array([0, 999, 1500, 65535], dtype="uint16"), 1000)
    assert out.tolist() == [-1000, -1, 500, 32767]           # saturated value clips, does not wrap


def test_chunk_plan_covers_every_pixel_once():
    pix = pd.DataFrame({"row": [0, 5, 1030, 2047, 10979], "col": [0, 1500, 3, 2047, 10979]})
    plan = E.chunk_plan(pix, 1024)
    pos = np.concatenate([p for _, p, _, _ in plan])
    assert sorted(pos) == list(range(len(pix)))
    for w, p, lr, lc in plan:
        assert w.row_off % 2 == 0 and w.col_off % 2 == 0        # aligns with the 20 m grid
        assert (pix.row.values[p] == w.row_off + lr).all() and (lr < w.height).all()
        assert w.width % 2 == 0 and w.height % 2 == 0
    # windows hug the pixels: the chunk holding only (10979, 10979) is a single 20 m pixel
    last = [w for w, *_ in plan if w.row_off >= 10240][0]
    assert (last.row_off, last.col_off, last.width, last.height) == (10978, 10978, 2, 2)


class FakeSource:
    """Stands in for an image source: a 2 x 2 window of 10 m pixels, read from 20 m SCL and 1800 elsewhere."""
    scl20 = {(0, 0): 4, (0, 1): 0}     # 20 m SCL: field 1's pixel is clear, field 2's has no data

    def read_pass(self, row, plan, vals, pool):
        for w, pos, lr, lc in plan:
            for b in vals:
                if b == "SCL":
                    vals[b][pos] = [self.scl20[(r // 2, c // 2)] for r, c in zip(lr, lc)]
                else:
                    vals[b][pos] = 1800

    def offset(self, row):
        return 1000


def test_extract_pass_counts():
    pix = pd.DataFrame({"pixel_id": [1, 2, 3, 4], "field_id": [1, 1, 2, 2],
                        "row": [0, 0, 0, 1], "col": [0, 1, 2, 3]})
    row = pd.Series({"pass_id": "S2B_X", "tile_group": "15RWP"})
    cfg = {"bands": ["B04", "B05"], "bands_10m": ["B04"], "clear_classes": [4, 5, 6, 7]}
    store, pf = E.extract_pass(row, pix, E.chunk_plan(pix, 1024), cfg, None, FakeSource())
    # pixels 1-2 share 20 m pixel (0,0) -> clear; pixels 3-4 share (0,1) -> no data, so not stored
    assert store.pixel_id.tolist() == [1, 2] and (store.B04 == 800).all()
    assert pf.field_id.tolist() == [1] and pf.clear_pixel_count.tolist() == [2] and pf.clear_share.tolist() == [1.0]
