"""S03 part 3: time and size of reading the 10 reflectance bands for whole field windows; baseline offset check."""
import time, json
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, rasterio
import planetary_computer as pc
import s03_common as c
from s03_scl_scan import GDAL

B10, B20 = ["B02", "B03", "B04", "B08"], ["B05", "B06", "B07", "B8A", "B11", "B12"]
fields = c.load_fields(); cat = c.catalog(); boxes = c.tile_boxes(cat, fields)
fields["tile"] = c.assign_tiles(fields, boxes)
d = pd.read_parquet(c.OUT / "scl_dedup.parquet")
share = d.groupby(["tile", "item"]).clear80.mean()          # share of the tile's fields that are clear in each pass

def window(sub, box, res):
    x0, y0, x1, y1 = box; fb = sub.total_bounds
    c0, r0 = int((fb[0] - x0) // res), int((y1 - fb[3]) // res)
    c1, r1 = int(-((fb[2] - x0) // -res)), int(-((y1 - fb[1]) // -res))
    return rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)

def read(item, band, win):
    with rasterio.Env(**GDAL), rasterio.open(pc.sign(item.assets[band].href)) as src:
        return band, src.read(1, window=win), src.tags(), src.profile.get("compress"), src.offsets, src.scales

rows = []
if __name__ != "__main__": fields = fields.iloc[:0]
for tile, sub in fields.groupby("tile"):
    w10, w20 = window(sub, boxes[tile], 10), window(sub, boxes[tile], 20)
    # three mostly-clear passes: one before the 2022 baseline change, two after
    picks = []
    for lo, hi in [("2019-06-01", "2019-10-31"), ("2023-06-01", "2023-10-31"), ("2025-06-01", "2025-10-31")]:
        s = share[tile]; ids = [i for i in s[s > 0.9].index if lo.replace("-", "") <= i.split("_")[2][:8] <= hi.replace("-", "")]
        picks.append(ids[0])
    for iid in picks:
        item = next(cat.search(collections=["sentinel-2-l2a"], ids=[iid]).items())
        t0 = time.time()
        with ThreadPoolExecutor(10) as ex:
            res = list(ex.map(lambda b: read(item, b, w10 if b in B10 else w20), B10 + B20))
        dt = time.time() - t0
        raw = sum(a.nbytes for _, a, *_ in res)
        b4 = dict((b, a) for b, a, *_ in res)["B04"]; b8 = dict((b, a) for b, a, *_ in res)["B08"]
        v = b4[b4 > 0]
        rows.append(dict(tile=tile, item=iid, baseline=item.properties["s2:processing_baseline"], seconds=round(dt, 1),
                         window10=f"{w10.width}x{w10.height}", raw_MB=round(raw / 1e6), b04_min=int(v.min()), b04_p1=int(np.percentile(v, 1)),
                         b04_median=int(np.median(v)), b08_median=int(np.median(b8[b8 > 0])), dtype=str(b4.dtype),
                         offset=res[0][4], scale=res[0][5], tags=json.dumps({k: res[0][2][k] for k in list(res[0][2])[:6]})))
        print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(c.OUT / "band_test.csv", index=False)
