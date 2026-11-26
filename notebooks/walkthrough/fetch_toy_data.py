"""Cut a tiny, untouched sample of the raw data for the pipeline walkthrough notebook.

Output (data/toy/raw/, never committed), each in the same form as its source:
  csb/csb_toy.gpkg          19 CSB field polygons, all original columns, original CRS (EPSG:5070)
  cdl/cdl_2023_toy.tif      the 2023 Cropland Data Layer raster over those fields (30 m, EPSG:5070)
  sentinel2/<pass>/B02.tif  ... one small GeoTIFF per band per satellite pass, raw values,
                            native resolution (10 m or 20 m), plus SCL.tif (the scene classification)
  sentinel2/passes.csv      the list of passes with date and processing baseline

Only a 1.8 km window is read from each Sentinel-2 file; no whole scene is downloaded.
Run from the repo root:  python notebooks/walkthrough/fetch_toy_data.py
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import pandas as pd
import planetary_computer as pc
import pystac_client
import rasterio
from rasterio.windows import Window, from_bounds
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/toy/raw"
YEAR, TILE = 2023, "15RXQ"
TILE_X0, TILE_Y1 = 600000.0, 3500040.0          # top-left corner of tile 15RXQ in UTM 15N (from the files)
BOX = (626570.75, 3399833.12, 628170.75, 3401433.12)  # 1.6 km box in Pointe Coupee, UTM 15N, chosen for its crop mix
BANDS = ["B02", "B03", "B04", "B05", "B06", "B07", "B08", "B8A", "B11", "B12", "SCL"]
GDAL = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2")

# ---- 1. CSB: the fields that lie wholly inside the box, exactly as stored (all columns, EPSG:5070)
csb = gpd.read_parquet(ROOT / "data/interim/csb/csb1825_louisiana.parquet")   # Louisiana rows of the national CSB file
csb = csb[csb.CNTY == "Pointe Coupee"]
toy = csb[csb.to_crs(32615).geometry.within(box(*BOX)).values]
(OUT / "csb").mkdir(parents=True, exist_ok=True)
toy.to_file(OUT / "csb/csb_toy.gpkg", driver="GPKG")
print("CSB fields:", len(toy))

# ---- 2. CDL 2023: crop of the national raster, native grid
b = toy.total_bounds
(OUT / "cdl").mkdir(exist_ok=True)
with rasterio.open(ROOT / "data/raw/cdl/2023_30m_cdls.tif") as src:
    win = from_bounds(b[0] - 90, b[1] - 90, b[2] + 90, b[3] + 90, src.transform).round_offsets().round_lengths()
    prof = src.profile | dict(width=int(win.width), height=int(win.height), transform=src.window_transform(win),
                              compress="deflate", tiled=False, blockxsize=None, blockysize=None)
    prof = {k: v for k, v in prof.items() if v is not None}
    with rasterio.open(OUT / "cdl/cdl_2023_toy.tif", "w", **prof) as dst:
        dst.write(src.read(1, window=win), 1)
print("CDL crop:", int(win.width), "x", int(win.height))

# ---- 3. Sentinel-2: every 4th pass of the year, a 1.8 km window per band
ub = toy.to_crs(32615).total_bounds
# window in the tile's 20 m grid (so the 10 m and 20 m crops line up), with a 100 m margin
c0 = int((ub[0] - 100 - TILE_X0) // 20); r0 = int((TILE_Y1 - ub[3] - 100) // 20)
c1 = int(-((ub[2] + 100 - TILE_X0) // -20)); r1 = int(-((TILE_Y1 - ub[1] + 100) // -20))
w20 = Window(c0, r0, c1 - c0, r1 - r0)
w10 = Window(2 * c0, 2 * r0, 2 * (c1 - c0), 2 * (r1 - r0))

cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
items = [i for i in cat.search(collections=["sentinel-2-l2a"], bbox=list(toy.to_crs(4326).total_bounds),
                               datetime=f"{YEAR}-01-01/{YEAR}-12-31").items() if i.properties["s2:mgrs_tile"] == TILE]
# the same acquisition can be listed twice (reprocessed); keep the newest processing
newest = {}
for it in items:
    p = it.id.split("_")                     # ..._<acquisition>_R126_T15RXQ_<processing time>
    if p[2] not in newest or p[5] > newest[p[2]].id.split("_")[5]:
        newest[p[2]] = it
items = [newest[k] for k in sorted(newest)][::4]
print("passes:", len(items))


def save(item, band):
    out = OUT / "sentinel2" / item.id / f"{band}.tif"
    if out.exists():
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.Env(**GDAL), rasterio.open(pc.sign(item.assets[band].href)) as src:
        win = w10 if src.res[0] == 10 else w20
        prof = dict(driver="GTiff", dtype=src.dtypes[0], count=1, crs=src.crs, width=int(win.width),
                    height=int(win.height), transform=src.window_transform(win), compress="deflate")
        data = src.read(1, window=win)
    with rasterio.open(out, "w", **prof) as dst:
        dst.write(data, 1)


with ThreadPoolExecutor(8) as ex:
    list(ex.map(lambda a: save(*a), [(i, b) for i in items for b in BANDS]))
pd.DataFrame([dict(item=i.id, datetime=i.datetime.replace(tzinfo=None), baseline=i.properties["s2:processing_baseline"],
                   cloud_cover_scene=i.properties.get("eo:cloud_cover")) for i in items]
             ).to_csv(OUT / "sentinel2/passes.csv", index=False)
print("done")
