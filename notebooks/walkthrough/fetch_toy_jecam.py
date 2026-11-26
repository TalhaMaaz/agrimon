"""Cut a tiny, untouched sample of the JECAM in situ dataset (Jolivot et al. 2021) and matching Sentinel-2 images.

Source of the polygons: CIRAD GeoServer layer TETIS:BD_JECAM_CIRAD_2023 (CC BY 4.0, DOI 10.18167/DVN1/P7OLAP).
`data/toy_jecam/raw/jecam_brazil.geojson` (all Brazilian records, 7 MB) must exist; it is fetched with:
  curl -G "https://geode.cirad.fr/geoserver/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=TETIS:BD_JECAM_CIRAD_2023&outputFormat=application/json" \
       --data-urlencode "CQL_FILTER=Country='Brazil'" -o data/toy_jecam/raw/jecam_brazil.geojson

Output (data/toy_jecam/raw/, never committed):
  jecam_toy.geojson         every survey record of the fields inside one 6 km box near Botucatu, as served (WGS84)
  sentinel2/<pass>/B02.tif  ... one small GeoTIFF per band per pass of 2017, raw values, native resolution
  sentinel2/passes.csv      the passes with date and processing baseline
Run from the repo root:  python notebooks/walkthrough/fetch_toy_jecam.py
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import pandas as pd
import planetary_computer as pc
import pystac_client
import rasterio
from rasterio.windows import Window
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/toy_jecam/raw"
UTM = 32722                                           # UTM zone 22 South, the zone of the Sao Paulo site
BOX = (727526, 7440726, 733526, 7446726)              # 6 km box (UTM 22S) chosen for its mix of cane and other covers
YEAR, STEP = 2017, 2                                  # imagery year; keep every 2nd pass
BANDS = ["B02", "B03", "B04", "B05", "B06", "B07", "B08", "B8A", "B11", "B12", "SCL"]
GDAL = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2")

# ---- 1. polygons: every record whose shape lies wholly inside the box (a field has one record per survey visit)
g = gpd.read_file(OUT / "jecam_brazil.geojson")
toy = g[g.to_crs(UTM).geometry.within(box(*BOX)).values]
toy.to_file(OUT / "jecam_toy.geojson", driver="GeoJSON")
print("records:", len(toy), "| unique shapes:", toy.geometry.to_wkb().nunique())

# ---- 2. Sentinel-2 passes of the year over the box
cat = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
items = list(cat.search(collections=["sentinel-2-l2a"], bbox=list(toy.total_bounds), datetime=f"{YEAR}-01-01/{YEAR}-12-31").items())
print("items found:", len(items), "| tiles:", sorted({i.properties["s2:mgrs_tile"] for i in items}))
tile = pd.Series([i.properties["s2:mgrs_tile"] for i in items]).value_counts().index[0]     # the tile with most passes
newest = {}
for it in (i for i in items if i.properties["s2:mgrs_tile"] == tile):
    p = it.id.split("_")                              # keep the newest processing of each acquisition
    if p[2] not in newest or p[5] > newest[p[2]].id.split("_")[5]:
        newest[p[2]] = it
items = [newest[k] for k in sorted(newest)][::STEP]
print("tile", tile, "| passes kept:", len(items))


def save(item, band):
    out = OUT / "sentinel2" / item.id / f"{band}.tif"
    if out.exists():
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.Env(**GDAL), rasterio.open(pc.sign(item.assets[band].href)) as src:
        ub = toy.to_crs(src.crs).total_bounds
        x0, y1 = src.transform.c, src.transform.f     # top-left corner of the tile
        # window snapped to the 20 m grid, with a 100 m margin
        c0 = int((ub[0] - 100 - x0) // 20); r0 = int((y1 - ub[3] - 100) // 20)
        c1 = int(-((ub[2] + 100 - x0) // -20)); r1 = int(-((y1 - ub[1] + 100) // -20))
        k = 2 if src.res[0] == 10 else 1
        win = Window(k * c0, k * r0, k * (c1 - c0), k * (r1 - r0))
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
