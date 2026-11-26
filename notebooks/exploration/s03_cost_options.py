"""S03 part 4: cost of extraction with one window per parish and tile, skipping passes with almost no clear field."""
import time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, rasterio
import planetary_computer as pc
import s03_common as c
from s03_scl_scan import GDAL
from s03_band_test import window, B10, B20

fields = c.load_fields(); cat = c.catalog(); boxes = c.tile_boxes(cat, fields)
fields["tile"] = c.assign_tiles(fields, boxes)
d = pd.read_parquet(c.OUT / "scl_dedup.parquet")
d["year"] = d.datetime.dt.year
# share of a group's fields that are clear in each pass; a pass is kept if at least 5 % of them are
grp = d.groupby(["CNTY", "tile", "year", "item"]).clear80.mean().rename("share").reset_index()
grp["keep"] = grp.share >= 0.05
print(grp.groupby(["CNTY", "tile", "year"]).agg(passes=("item", "size"), kept=("keep", "sum")).unstack("year").kept.to_string())
rows = []
for (cnty, tile), sub in fields.groupby(["CNTY", "tile"]):
    w10, w20 = window(sub, boxes[tile], 10), window(sub, boxes[tile], 20)
    g = grp[(grp.CNTY == cnty) & (grp.tile == tile) & (grp.year == 2025) & (grp.share > 0.9)]
    item = next(cat.search(collections=["sentinel-2-l2a"], ids=[g.item.iloc[0]]).items())
    def read(b):
        with rasterio.Env(**GDAL), rasterio.open(pc.sign(item.assets[b].href)) as src:
            return src.read(1, window=w10 if b in B10 else w20).nbytes
    t0 = time.time()
    with ThreadPoolExecutor(10) as ex: raw = sum(ex.map(read, B10 + B20))
    kept = grp[(grp.CNTY == cnty) & (grp.tile == tile)].keep.sum()
    rows.append(dict(parish=cnty, tile=tile, fields=len(sub), window10=f"{w10.width}x{w10.height}", raw_MB=round(raw / 1e6),
                     seconds=round(time.time() - t0, 1), kept_passes_8y=int(kept)))
    print(rows[-1], flush=True)
r = pd.DataFrame(rows); r["hours_8y"] = (r.seconds * r.kept_passes_8y / 3600).round(1)
r.to_csv(c.OUT / "cost_options.csv", index=False); print(r.to_string()); print("total hours, 8 years:", r.hours_8y.sum())
