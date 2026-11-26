"""Where the Sentinel-2 pixels come from: Planetary Computer or Earth Engine.

Both sources give the same thing for one pass and one read window: the 10 bands and SCL at the field
pixels, on the tile's own 10 m grid (20 m bands repeated 2x2, i.e. nearest neighbour). Everything else in
the pipeline is source-independent.

- Planetary Computer: cloud-optimized GeoTIFFs read band by band with GDAL; raw values, so the 1000
  offset of processing baseline >= 04.00 is removed here.
- Earth Engine (COPERNICUS/S2_SR_HARMONIZED): one computePixels request per window returns all 11 bands;
  the 'harmonized' collection has already shifted baseline >= 04.00 values by -1000. Chosen 2026-11-27
  because the campus link to Google is fast (about 7.5 MB/s) and to Microsoft/Amazon storage slow
  (0.07 to 0.45 MB/s). Noncommercial use only (university work).
"""
import logging
import time

import numpy as np
import pandas as pd
import planetary_computer as pc
import rasterio

from agrimon import passes as P

log = logging.getLogger("agrimon.sources")
GDAL = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2",
            GDAL_HTTP_TIMEOUT="60", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES")
EE_NAMES = {"B02": "B2", "B03": "B3", "B04": "B4", "B05": "B5", "B06": "B6", "B07": "B7", "B08": "B8",
            "B8A": "B8A", "B11": "B11", "B12": "B12", "SCL": "SCL"}


def offset_for(baseline):
    """Reflectance offset in raw L2A values: 1000 for processing baseline 04.00 and later, else 0."""
    return 1000 if float(baseline) >= 4.0 else 0


def retry(fn, what, tries=4):
    """Call fn(); on error wait 5, 10, 15 s and try again; the last error is raised (the pass then fails)."""
    for attempt in range(tries):
        try:
            return fn()
        except Exception as e:
            if attempt == tries - 1:
                raise
            log.warning("read retry %d %s: %s", attempt + 1, what, repr(e)[:150])
            time.sleep(5 * (attempt + 1))


class PlanetaryComputer:
    """Sentinel-2 L2A from Microsoft Planetary Computer (STAC + COGs)."""

    def __init__(self, cfg, catalog):
        self.cfg, self.catalog, self.items = cfg, catalog, {}

    def list_passes(self, tile, year, bbox_lonlat):
        items, df = P.list_passes(self.catalog, self.cfg["collection"], tile, year, bbox_lonlat)
        self.items.update(items)
        df["source_id"] = df.pass_id
        return df

    def load_passes(self, df):
        """Re-attach STAC items to a saved pass list (resumed run)."""
        self.items.update({i.id: i for i in self.catalog.search(collections=[self.cfg["collection"]],
                                                                 ids=list(df.source_id)).items()})

    def offset(self, row):
        return offset_for(row.processing_version)

    def _band(self, href, win, lr, lc, half):
        if half:                                          # same window on the 20 m grid (offsets are even)
            win = rasterio.windows.Window(win.col_off // 2, win.row_off // 2, -(-win.width // 2), -(-win.height // 2))
            lr, lc = lr // 2, lc // 2

        def read():
            with rasterio.Env(**GDAL), rasterio.open(pc.sign(href)) as src:
                return src.read(1, window=win)[lr, lc]
        return retry(read, href.rsplit("/", 1)[-1])

    def read_pass(self, row, plan, vals, pool):
        """Fill vals[band][positions] for every chunk of the plan; one HTTP read per chunk and band."""
        item = self.items[row.source_id]
        jobs = {(i, b): pool.submit(self._band, item.assets[b].href, w, lr, lc, b not in self.cfg["bands_10m"])
                for i, (w, pos, lr, lc) in enumerate(plan) for b in vals}
        for (i, b), fut in jobs.items():
            vals[b][plan[i][1]] = fut.result()


class EarthEngine:
    """Sentinel-2 L2A (harmonized) from Google Earth Engine, pixels fetched with computePixels."""

    COLL = "COPERNICUS/S2_SR_HARMONIZED"

    def __init__(self, cfg, boxes):
        import ee
        self.ee, self.cfg = ee, cfg
        ee.Initialize(project=cfg["ee_project"])
        self.boxes = boxes.set_index("tile_group")

    def list_passes(self, tile, year, bbox_lonlat=None):
        ee = self.ee
        ic = (ee.ImageCollection(self.COLL).filter(ee.Filter.eq("MGRS_TILE", tile))
              .filterDate(f"{year}-01-01", f"{year + 1}-01-01"))
        cols = ["system:index", "PRODUCT_ID", "PROCESSING_BASELINE", "SPACECRAFT_NAME", "system:time_start"]
        rows = ic.reduceColumns(ee.Reducer.toList(len(cols)), cols).get("list").getInfo()
        df = pd.DataFrame(rows, columns=["source_id", "pass_id", "processing_version", "platform", "t"])
        df = df[df.pass_id.isin(P.dedupe(df.pass_id))]
        df["tile_group"], df["year"] = tile, year
        df["date"] = pd.to_datetime(df.t, unit="ms").dt.normalize()
        return df[["pass_id", "tile_group", "date", "year", "processing_version", "platform", "source_id"]] \
            .sort_values("pass_id").reset_index(drop=True)

    def load_passes(self, df):
        pass

    def offset(self, row):
        return 0                                          # the harmonized collection is already shifted

    def _chunk(self, image, x0, y1, win, lr, lc, names):
        ee = self.ee
        grid = {"dimensions": {"width": int(win.width), "height": int(win.height)},
                "affineTransform": {"scaleX": 10, "shearX": 0, "translateX": x0 + win.col_off * 10,
                                    "shearY": 0, "scaleY": -10, "translateY": y1 - win.row_off * 10},
                "crsCode": self.cfg["crs"]}

        def read():
            a = ee.data.computePixels({"expression": image, "fileFormat": "NUMPY_NDARRAY", "grid": grid})
            return {b: a[EE_NAMES[b]][lr, lc] for b in names}
        return retry(read, f"{win}")

    def read_pass(self, row, plan, vals, pool):
        """One computePixels request per chunk returns all bands on the tile's 10 m grid.

        Resampling is Earth Engine's default (nearest neighbour), so 20 m bands come out repeated 2x2,
        as in the Planetary Computer reader. Masked pixels (outside the swath) are unmasked to 0 = no data.
        """
        ee = self.ee
        names = list(vals)
        image = ee.Image(f"{self.COLL}/{row.source_id}").select([EE_NAMES[b] for b in names]).unmask(0)
        t = self.boxes.loc[row.tile_group]
        jobs = [(pos, pool.submit(self._chunk, image, t.x0, t.y1, w, lr, lc, names)) for w, pos, lr, lc in plan]
        for pos, fut in jobs:
            got = fut.result()
            for b in names:
                vals[b][pos] = got[b]


def make(cfg, catalog, boxes):
    """The source named in cfg['source'] (default: planetary_computer)."""
    if cfg.get("source", "planetary_computer") == "earth_engine":
        return EarthEngine(cfg, boxes)
    return PlanetaryComputer(cfg, catalog)
