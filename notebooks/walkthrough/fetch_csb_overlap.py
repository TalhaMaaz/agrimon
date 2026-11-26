"""Cut small Sentinel-2 windows over six random 3 km boxes (three per parish) to check how CSB outlines sit on the images.

For each box: red, green, blue and near-infrared (10 m) on two mostly clear dates of 2023, one in late spring
and one in the harvest season, when neighbouring fields differ most.
Output (data/toy_csb_overlap/, never committed):
  boxes.gpkg                     the six boxes (UTM 15N)
  fields.gpkg                    CSB fields touching the boxes, original columns, EPSG:5070
  s2/<box>_<season>/B02.tif ...  the image windows, raw values
  images.csv                     which pass each window came from
Run from the repo root:  python notebooks/walkthrough/fetch_csb_overlap.py
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import planetary_computer as pc
import pystac_client
import rasterio
from rasterio.windows import Window
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/toy_csb_overlap"
SIZE = 3000                                                   # box side in metres
TILES = {"15RXQ": (600000, 3500040), "15RXP": (600000, 3400020), "15RWP": (499980, 3400020)}   # tile top-left corners, UTM 15N
SEASONS = {"spring": ("2023-04-15", "2023-06-30"), "harvest": ("2023-10-01", "2023-11-30")}
GDAL = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2")

csb = gpd.read_parquet(ROOT / "data/interim/csb/csb1825_louisiana.parquet")
csb = csb[csb.CNTY.isin(["Iberia", "Pointe Coupee"])].sort_values("CSBID").reset_index(drop=True)
csb["fid"] = np.arange(1, len(csb) + 1)                       # same ids as the S03 scan
utm = csb.to_crs(32615)
tiles = pd.read_parquet(ROOT / "data/interim/s03/fields_tiles.parquet").set_index("fid").tile
scl = pd.read_parquet(ROOT / "data/interim/s03/scl_dedup.parquet", columns=["item", "datetime", "fid", "clear80"])

# ---- six boxes: centred on randomly drawn fields (fixed seed), three per parish, each holding at least 25 fields
rng = np.random.default_rng(7)
boxes = []
for parish in ["Iberia", "Pointe Coupee"]:
    sub = utm[utm.CNTY == parish]; got = 0
    while got < 3:
        c = sub.geometry.iloc[rng.integers(len(sub))].centroid
        x0, y0 = (c.x - SIZE / 2) // 20 * 20, (c.y - SIZE / 2) // 20 * 20          # snapped to the 20 m grid
        b = box(x0, y0, x0 + SIZE, y0 + SIZE)
        inside = sub[sub.geometry.intersects(b)]
        if len(inside) >= 25 and not any(b.intersects(o["geometry"]) for o in boxes):
            got += 1
            boxes.append(dict(name=f"{parish.split()[0].lower()}{got}", parish=parish, geometry=b,
                              tile=tiles[inside.fid].value_counts().index[0], fids=list(inside.fid)))
bx = gpd.GeoDataFrame(boxes, crs=32615)
OUT.mkdir(parents=True, exist_ok=True)
bx.drop(columns="fids").to_file(OUT / "boxes.gpkg", driver="GPKG")
keep = sorted({f for b in boxes for f in b["fids"]})
csb[csb.fid.isin(keep)].to_file(OUT / "fields.gpkg", driver="GPKG")
print("boxes:", [(b["name"], b["tile"], len(b["fids"])) for b in boxes])

# ---- per box and season: the pass where most of the box's fields are clear
cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
rows = []
for b in boxes:
    s = scl[scl.fid.isin(b["fids"]) & scl.item.str.contains("T" + b["tile"])]
    for season, (lo, hi) in SEASONS.items():
        share = s[(s.datetime >= lo) & (s.datetime <= hi)].groupby("item").clear80.sum() / len(b["fids"])
        iid = share.idxmax()
        item = next(cat.search(collections=["sentinel-2-l2a"], ids=[iid]).items())
        x0, y0, x1, y1 = b["geometry"].bounds; tx, ty = TILES[b["tile"]]
        win = Window(int((x0 - tx) // 10), int((ty - y1) // 10), SIZE // 10, SIZE // 10)
        d = OUT / "s2" / f"{b['name']}_{season}"; d.mkdir(parents=True, exist_ok=True)
        for band in ["B02", "B03", "B04", "B08"]:
            with rasterio.Env(**GDAL), rasterio.open(pc.sign(item.assets[band].href)) as src:
                prof = dict(driver="GTiff", dtype="uint16", count=1, crs=src.crs, width=SIZE // 10, height=SIZE // 10,
                            transform=src.window_transform(win), compress="deflate")
                data = src.read(1, window=win)
            with rasterio.open(d / f"{band}.tif", "w", **prof) as dst:
                dst.write(data, 1)
        rows.append(dict(box=b["name"], season=season, item=iid, date=item.datetime.date(), share_clear=round(float(share.max()), 2),
                         baseline=item.properties["s2:processing_baseline"]))
        print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(OUT / "images.csv", index=False)
