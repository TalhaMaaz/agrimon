"""S03 part 1: scan the SCL (scene classification) layer of every Sentinel-2 pass, 2018-2025, for all study fields.

Reads only the 20 m SCL window over the fields of each tile (a few MB per pass), never a whole scene.
Output: one Parquet per tile and year with, per pass and field, the number of valid and clear SCL pixels.
Resumable: a tile-year whose file exists is skipped.  Usage: python s03_scl_scan.py [first_year last_year]
"""
import sys, time, logging
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, rasterio
import planetary_computer as pc
from rasterio.features import rasterize
import s03_common as c

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                    handlers=[logging.FileHandler(c.OUT / "scl_scan.log"), logging.StreamHandler()])
log = logging.getLogger("scl")
GDAL = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2",
            CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES")


def field_grid(fields, box, res=20):
    """Window (in the tile's 20 m grid) covering the fields, and a raster of field ids on it (pixel-centre rule)."""
    x0, y0, x1, y1 = box
    tile_tf = rasterio.transform.from_origin(x0, y1, res, res)
    fb = fields.total_bounds
    # whole-pixel window: floor the offsets, ceil the far edge (rasterio's rounding API differs between versions)
    c0, r0 = int((fb[0] - x0) // res), int((y1 - fb[3]) // res)
    c1, r1 = int(-((fb[2] - x0) // -res)), int(-((y1 - fb[1]) // -res))
    win = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)
    tf = rasterio.windows.transform(win, tile_tf)
    ids = rasterize(zip(fields.geometry, fields.fid), out_shape=(int(win.height), int(win.width)),
                    transform=tf, fill=0, dtype="int32", all_touched=False)
    return win, ids


def read_item(item, win, ids, nmax):
    """Valid and clear SCL pixel counts per field for one pass. Returns None if the read fails."""
    try:
        with rasterio.Env(**GDAL), rasterio.open(pc.sign(item.assets["SCL"].href)) as src:
            scl = src.read(1, window=win)
    except Exception as e:                                   # logged and counted, never silently dropped
        log.warning("FAILED %s %s", item.id, repr(e)[:200]); return None
    m = ids > 0
    f, s = ids[m], scl[m]
    valid = np.bincount(f[s > 0], minlength=nmax + 1)
    clear = np.bincount(f[np.isin(s, c.CLEAR)], minlength=nmax + 1)
    keep = np.nonzero(valid)[0]
    return pd.DataFrame({"item": item.id, "datetime": item.datetime.replace(tzinfo=None), "fid": keep.astype("int32"),
                         "n_valid": valid[keep].astype("int32"), "n_clear": clear[keep].astype("int32"),
                         "baseline": item.properties.get("s2:processing_baseline"),
                         "orbit": item.properties.get("sat:relative_orbit")})


def main(y0=2018, y1=2025):
    fields = c.load_fields(); cat = c.catalog(); boxes = c.tile_boxes(cat, fields)
    fields["tile"] = c.assign_tiles(fields, boxes)
    fields[["fid", "CSBID", "CNTY", "tile"]].to_parquet(c.OUT / "fields_tiles.parquet")
    nmax = int(fields.fid.max())
    for tile, sub in fields.groupby("tile"):
        win, ids = field_grid(sub, boxes[tile])
        npx = np.bincount(ids[ids > 0], minlength=nmax + 1)
        pd.DataFrame({"fid": np.nonzero(npx)[0], "n_px20": npx[npx > 0]}).to_parquet(c.OUT / f"npx20_{tile}.parquet")
        log.info("tile %s fields %d window %dx%d fields with no 20 m pixel %d", tile, len(sub), win.width, win.height,
                 len(sub) - (npx > 0).sum())
        for year in range(y0, y1 + 1):
            out = c.OUT / f"scl_{tile}_{year}.parquet"
            if out.exists(): continue
            t0 = time.time()
            b = sub.to_crs(4326).total_bounds
            items = [i for i in cat.search(collections=["sentinel-2-l2a"], bbox=list(b),
                                           datetime=f"{year}-01-01/{year}-12-31").items()
                     if i.properties["s2:mgrs_tile"] == tile]
            with ThreadPoolExecutor(8) as ex:
                res = list(ex.map(lambda i: read_item(i, win, ids, nmax), items))
            ok = [r for r in res if r is not None]
            df = pd.concat(ok) if ok else pd.DataFrame()
            df.attrs = {}
            df.to_parquet(out)
            log.info("tile %s %d: items %d failed %d rows %d in %.0f s", tile, year, len(items), len(res) - len(ok), len(df), time.time() - t0)


if __name__ == "__main__":
    a = [int(x) for x in sys.argv[1:3]]
    main(*a) if a else main()
