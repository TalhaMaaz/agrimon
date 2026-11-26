"""S03 part 5: NDVI curves for a sample of fields (one 6 x 6 km block per parish), 2022 and 2023.

Checks that the labels and the season window make sense before the full extraction is built.
Reads B04, B08 (10 m) and SCL (20 m) windows only. Fields are shrunk by 10 m; baseline >= 04.00 gets -1000.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, rasterio
import planetary_computer as pc
from rasterio.features import rasterize
from shapely.geometry import box
import s03_common as c
from s03_scl_scan import GDAL

YEARS = [int(a) for a in sys.argv[1:]] or [2022, 2023]
BLOCK = 6000   # metres
fields = c.load_fields(); cat = c.catalog(); boxes = c.tile_boxes(cat, fields)
fields["tile"] = c.assign_tiles(fields, boxes)
d = pd.read_parquet(c.OUT / "scl_dedup.parquet"); d["year"] = d.datetime.dt.year
out = []
for cnty, tile in [("Iberia", "15RXP"), ("Pointe Coupee", "15RXQ")]:
    sub = fields[(fields.CNTY == cnty) & (fields.tile == tile)]
    cx, cy = sub.geometry.centroid.x.median(), sub.geometry.centroid.y.median()
    x0, y0, x1, y1 = boxes[tile]
    # snap the block to the 20 m grid so the 10 m and 20 m windows line up
    bx0 = x0 + ((cx - BLOCK / 2 - x0) // 20) * 20; by1 = y1 - ((y1 - cy - BLOCK / 2) // 20) * 20
    blk = box(bx0, by1 - BLOCK, bx0 + BLOCK, by1)
    samp = sub[sub.geometry.within(blk)].copy()
    samp["geometry"] = samp.geometry.buffer(-10); samp = samp[~samp.geometry.is_empty]
    n = BLOCK // 10
    tf = rasterio.transform.from_origin(bx0, by1, 10, 10)
    ids = rasterize(zip(samp.geometry, samp.fid), out_shape=(n, n), transform=tf, fill=0, dtype="int32")
    w10 = rasterio.windows.Window(int((bx0 - x0) // 10), int((y1 - by1) // 10), n, n)
    w20 = rasterio.windows.Window(w10.col_off // 2, w10.row_off // 2, n // 2, n // 2)
    npx = np.bincount(ids.ravel(), minlength=fields.fid.max() + 1)
    print(cnty, tile, "sample fields", len(samp), "with pixels", (npx[samp.fid] > 0).sum(), flush=True)
    items_ids = d[(d.CNTY == cnty) & (d.tile == tile) & d.year.isin(YEARS)].item.unique()
    items = list(cat.search(collections=["sentinel-2-l2a"], ids=list(items_ids)).items())

    def one(item):
        try:
            with rasterio.Env(**GDAL):
                a = {}
                for b, w in (("B04", w10), ("B08", w10), ("SCL", w20)):
                    with rasterio.open(pc.sign(item.assets[b].href)) as src: a[b] = src.read(1, window=w)
        except Exception as e:
            print("FAILED", item.id, repr(e)[:120], flush=True); return None
        off = 1000 if float(item.properties["s2:processing_baseline"]) >= 4.0 else 0
        scl = np.repeat(np.repeat(a["SCL"], 2, 0), 2, 1)                 # nearest neighbour to 10 m
        ok = (ids > 0) & np.isin(scl, c.CLEAR) & (a["B04"] > 0) & (a["B08"] > 0)
        red = a["B04"].astype("float32") - off; nir = a["B08"].astype("float32") - off
        ndvi = (nir - red) / np.maximum(nir + red, 1)
        df = pd.DataFrame({"fid": ids[ok], "ndvi": ndvi[ok]})
        g = df.groupby("fid").ndvi.agg(["median", "size"]).reset_index()
        g["frac"] = g["size"] / npx[g.fid]
        g["datetime"] = item.datetime.replace(tzinfo=None); g["item"] = item.id
        return g

    with ThreadPoolExecutor(8) as ex: res = [r for r in ex.map(one, items) if r is not None]
    r = pd.concat(res).merge(samp[["fid", "CNTY"] + [f"CDL{y}" for y in range(2018, 2026)]], on="fid")
    out.append(r); print(cnty, "passes read", len(res), "of", len(items), flush=True)
pd.concat(out).to_parquet(c.OUT / f"ndvi_sample_{'_'.join(map(str, YEARS))}.parquet")
