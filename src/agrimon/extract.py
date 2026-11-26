"""Extraction pipeline: build the field and pixel tables, then store every in-field pixel of every pass.

Output (cfg out_dir), matching the five-table design:
  field_outlines.parquet   one outline per field (GeoParquet, UTM 15N) + tile_group
  fields.parquet           one row per field and year: CDL code, class, pixel counts
  tiles.parquet            tile extents
  pixel_index.parquet      pixel_id, tile_group, field_id, row, col, metres_from_edge
  passes/tile_group=T/year=Y.parquet                     the passes found (manifest)
  pixel_store/tile_group=T/year=Y/<pass_id>.parquet      pixel_id, 10 bands (int16), cloud_class (SCL)
  pass_fields/tile_group=T/year=Y/<pass_id>.parquet      per field: valid and clear pixel counts, clear_share
  runs.csv, failures.csv, extract.log                    timing, bytes, failures

Nothing is filtered for clouds: every in-field pixel with data (SCL > 0) is stored. Reads only the
1024 x 1024 chunks of the 10 m grid that contain field pixels, never whole scenes (rule 7). Resumable:
a pass whose pixel_store file exists is skipped; files are written to a temporary name and renamed.

Usage: python -m agrimon.extract [--config configs/extraction.yaml] [--tiles 15RWP] [--years 2024] [--index-only]
"""
import argparse
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from agrimon import config

config.fix_proj()
import planetary_computer as pc  # noqa: E402  (after fix_proj, so GDAL finds the right PROJ database)
import pystac_client  # noqa: E402
import rasterio  # noqa: E402

from agrimon import fields as F, passes as P, pixel_index as PI, tiles as T  # noqa: E402

log = logging.getLogger("agrimon.extract")
GDAL = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2",
            GDAL_HTTP_TIMEOUT="60", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES")
TILE_PX = 10980          # a Sentinel-2 tile is 10980 x 10980 pixels at 10 m


def write(df, path):
    """Atomic Parquet write: a crash never leaves a half-written file that looks finished."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.rename(path)


# ---------------------------------------------------------------- tables that do not depend on imagery
def build_index(cfg, catalog):
    """Field outlines, labels, tiles and the pixel index. Skipped if pixel_index.parquet already exists."""
    out = cfg["out_dir"]
    if (out / "pixel_index.parquet").exists():
        return
    outlines = F.load_outlines(cfg)
    boxes = T.tile_boxes(catalog, outlines, cfg["collection"])
    outlines["tile_group"] = T.assign(outlines, boxes)
    lost = (outlines.tile_group == "").sum()
    log.info("fields %d, tiles %s, fields in no tile %d", len(outlines), list(boxes.tile_group), lost)
    parts, start = [], 1
    for t in boxes.itertuples():
        sub = outlines[outlines.tile_group == t.tile_group]
        if sub.empty:
            continue
        pi = PI.build(sub, t.x0, t.y1)
        pi.insert(0, "pixel_id", np.arange(start, start + len(pi), dtype="int32"))
        pi.insert(1, "tile_group", t.tile_group)
        start += len(pi)
        parts.append(pi)
    pix = pd.concat(parts, ignore_index=True)
    counts = pix.groupby("field_id").agg(pixel_count=("pixel_id", "size"),
                                         pixels_20m_inside=("metres_from_edge", lambda m: int((m >= 20).sum())))
    labels = F.label_table(outlines, cfg).merge(outlines[["field_id", "tile_group"]], on="field_id")
    labels = labels.merge(counts, on="field_id", how="left").fillna({"pixel_count": 0, "pixels_20m_inside": 0})
    labels = labels.astype({"pixel_count": "int32", "pixels_20m_inside": "int32"})
    write(boxes, out / "tiles.parquet")
    outlines[["field_id", "csb_id", "parish", "area_acres", "tile_group", "geometry"]].to_parquet(out / "field_outlines.parquet")
    write(labels, out / "fields.parquet")
    write(pix, out / "pixel_index.parquet")          # written last: its presence means the index is complete
    log.info("pixel index: %d pixels; fields without a pixel %d", len(pix), int((counts.pixel_count == 0).sum())
             + len(outlines) - len(counts))


def chunk_plan(pix, chunk):
    """Split one tile's pixel index into read chunks.

    Pixels are grouped by `chunk` x `chunk` squares of the tile grid. Returns a list of (window10,
    positions, local_rows, local_cols): the 10 m window to read, the positions of its pixels in `pix`,
    and their row/col inside the window. Window offsets are even, so the same window at 20 m is window10
    halved and a 10 m pixel (r, c) lies in 20 m pixel (r // 2, c // 2).
    """
    rows, cols = pix.row.values, pix.col.values
    key = (rows // chunk) * 100 + cols // chunk
    plan = []
    for k in np.unique(key):
        pos = np.nonzero(key == k)[0]
        # shrink the window to the box around this chunk's field pixels (GDAL then fetches only the
        # file blocks it touches), with even offsets and sizes so it stays aligned to the 20 m grid
        r0, c0 = rows[pos].min() // 2 * 2, cols[pos].min() // 2 * 2
        r1, c1 = min(TILE_PX, (rows[pos].max() // 2 + 1) * 2), min(TILE_PX, (cols[pos].max() // 2 + 1) * 2)
        win = rasterio.windows.Window(int(c0), int(r0), int(c1 - c0), int(r1 - r0))
        plan.append((win, pos, rows[pos] - r0, cols[pos] - c0))
    return plan


def offset_for(baseline):
    """Reflectance offset to subtract: 1000 for processing baseline 04.00 and later, else 0."""
    return 1000 if float(baseline) >= 4.0 else 0


def to_int16(raw, offset):
    """Remove the offset in int32, then clip to int16 (saturated 65535 must not wrap to a negative)."""
    return np.clip(raw.astype("int32") - offset, -32768, 32767).astype("int16")


def read_values(href, win, lr, lc, half):
    """Values of one band at the chunk's field pixels (20 m bands: window and indices halved)."""
    if half:
        win = rasterio.windows.Window(win.col_off // 2, win.row_off // 2, -(-win.width // 2), -(-win.height // 2))
        lr, lc = lr // 2, lc // 2
    for attempt in range(4):
        try:
            with rasterio.Env(**GDAL), rasterio.open(pc.sign(href)) as src:
                return src.read(1, window=win)[lr, lc]
        except Exception as e:                       # retried with back-off; the pass fails after 4 tries
            if attempt == 3:
                raise
            log.warning("read retry %d %s: %s", attempt + 1, href.rsplit("/", 1)[-1], repr(e)[:120])
            time.sleep(5 * (attempt + 1))


def extract_pass(item, pix, plan, cfg, pool):
    """pixel_store rows and pass_fields rows for one pass of one tile."""
    names = cfg["bands"] + ["SCL"]
    jobs = {(i, b): pool.submit(read_values, item.assets[b].href, w, lr, lc, b not in cfg["bands_10m"])
            for i, (w, pos, lr, lc) in enumerate(plan) for b in names}
    n = len(pix)
    vals = {b: np.zeros(n, dtype="uint8" if b == "SCL" else "uint16") for b in names}
    for (i, b), fut in jobs.items():
        vals[b][plan[i][1]] = fut.result()
    off = offset_for(item.properties["s2:processing_baseline"])
    store = pd.DataFrame({"pass_id": item.id, "pixel_id": pix.pixel_id.values})
    for b in cfg["bands"]:
        store[b] = to_int16(vals[b], off)
    store["cloud_class"] = vals["SCL"]
    has_data = store.cloud_class.values > 0           # SCL 0 = no data (outside the swath)
    store = store[has_data]
    clear = np.isin(vals["SCL"], cfg["clear_classes"])
    pf = pd.DataFrame({"field_id": pix.field_id.values, "valid": has_data, "clear": clear})
    pf = pf.groupby("field_id").agg(pixel_count=("valid", "size"), valid_pixel_count=("valid", "sum"),
                                    clear_pixel_count=("clear", "sum")).reset_index()
    pf = pf[pf.valid_pixel_count > 0]
    pf.insert(0, "pass_id", item.id)
    pf["clear_share"] = (pf.clear_pixel_count / pf.pixel_count).astype("float32")
    return store.reset_index(drop=True), pf.astype({"valid_pixel_count": "int32", "clear_pixel_count": "int32",
                                                    "pixel_count": "int32"})


def net_bytes():
    """Bytes received on all non-loopback interfaces (Linux). Machine-wide: with passes_parallel > 1 the
    per-pass figure in runs.csv includes the other passes' traffic, so the sum over passes overcounts."""
    try:
        lines = open("/proc/net/dev").readlines()[2:]
    except OSError:
        return 0
    return sum(int(x.split(":", 1)[1].split()[0]) for x in lines if x.split(":", 1)[0].strip() != "lo")


def append_csv(row, path):
    pd.DataFrame([row]).to_csv(path, mode="a", header=not path.exists(), index=False)


def run_tile_year(cfg, catalog, tile, year, pix, outlines):
    """Extract all passes of one tile and year that are not done yet."""
    out = cfg["out_dir"]
    man = out / f"passes/tile_group={tile}/year={year}.parquet"
    if man.exists():
        passes = pd.read_parquet(man)
        found = list(catalog.search(collections=[cfg["collection"]], ids=list(passes.pass_id)).items())
        items = {i.id: i for i in found}
    else:
        bbox = outlines[outlines.tile_group == tile].to_crs(4326).total_bounds
        items, passes = P.list_passes(catalog, cfg["collection"], tile, year, bbox)
        write(passes, man)
    plan = chunk_plan(pix, cfg["chunk_px"])
    todo = [p for p in passes.pass_id if not (out / f"pixel_store/tile_group={tile}/year={year}/{p}.parquet").exists()]
    log.info("tile %s %d: passes %d, to do %d, chunks %d", tile, year, len(passes), len(todo), len(plan))
    pool = ThreadPoolExecutor(cfg["threads"])

    def one(pid):
        t0, b0 = time.time(), net_bytes()
        try:
            store, pf = extract_pass(items[pid], pix, plan, cfg, pool)
        except Exception as e:                        # recorded and left for the next run
            log.error("FAILED %s: %s", pid, repr(e)[:200])
            append_csv(dict(pass_id=pid, tile_group=tile, year=year, error=repr(e)[:300], when=pd.Timestamp.now()),
                       out / "failures.csv")
            return
        write(pf, out / f"pass_fields/tile_group={tile}/year={year}/{pid}.parquet")
        f = out / f"pixel_store/tile_group={tile}/year={year}/{pid}.parquet"
        write(store, f)                               # last: marks the pass as done
        row = dict(pass_id=pid, tile_group=tile, year=year, rows=len(store), seconds=round(time.time() - t0, 1),
                   mb_received=round((net_bytes() - b0) / 1e6, 1), file_mb=round(f.stat().st_size / 1e6, 2),
                   when=pd.Timestamp.now())
        append_csv(row, out / "runs.csv")
        log.info("%s rows %d %.1f s", pid, row["rows"], row["seconds"])

    with ThreadPoolExecutor(cfg["passes_parallel"]) as outer:
        list(outer.map(one, todo))
    pool.shutdown()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/extraction.yaml")
    ap.add_argument("--tiles", nargs="*")
    ap.add_argument("--years", nargs="*", type=int)
    ap.add_argument("--index-only", action="store_true")
    a = ap.parse_args(argv)
    cfg = config.load(a.config)
    out: Path = cfg["out_dir"]
    out.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler(out / "extract.log"), logging.StreamHandler()])
    catalog = pystac_client.Client.open(cfg["stac_url"])
    build_index(cfg, catalog)
    if a.index_only:
        return
    pix_all = pd.read_parquet(out / "pixel_index.parquet")
    outlines = gpd.read_parquet(out / "field_outlines.parquet")
    for tile in a.tiles or sorted(pix_all.tile_group.unique()):
        pix = pix_all[pix_all.tile_group == tile].reset_index(drop=True)
        for year in a.years or cfg["years"]:
            run_tile_year(cfg, catalog, tile, year, pix, outlines)
    log.info("done")


if __name__ == "__main__":
    main()
