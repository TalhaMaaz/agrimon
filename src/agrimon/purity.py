"""Label purity: how much of each field CDL agrees with the field's label, per year (cleaning step C1).

CSB gives each field the CDL crop that covered most of it, but "most" can be 40 %. Purity measures how
mixed a field is: the share of its pixels whose CDL code agrees with the field's label. It does not show
whether CDL itself is right (see docs/design/experiment_protocol.md, C1, and H-24).

How the CDL code of a pixel is found: Earth Engine computePixels on the tile's own UTM 10 m grid, the grid
of pixel_index. Earth Engine's default resampling is nearest neighbour, so each 10 m pixel gets the code
of the CDL cell that contains its centre. One method covers both CDL resolutions: 30 m for 2018-2023 and
10 m for 2024-2025 (checked in USDA/NASS/CDL on 2026-12-13). Only the windows around field pixels are
requested, never whole CDL rasters.

Outputs, written next to the v1 tables (which stay unchanged):
- cdl_pixels/tile_group=<t>/year=<y>.parquet: pixel_id, cdl_code (uint8) for every pixel_index pixel.
  These are also the parts that make the run resumable.
- field_purity.parquet: one row per field-year (see purity_table).

Run on the lab PC (Earth Engine needs the proxy):  source ~/agrimon/proxy.sh && python -m agrimon.purity
Earth Engine is used under its noncommercial terms (university work only).
"""
import argparse
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from agrimon import config
from agrimon.extract import chunk_plan
from agrimon.fields import code_to_class
from agrimon.sources import retry

log = logging.getLogger("agrimon.purity")
CDL = "USDA/NASS/CDL"


def fetch_codes(ee, year, x0, y1, pix, plan, pool, crs):
    """CDL code (uint8, 0 = no data) of `year` at every pixel of one tile's pixel index.

    x0, y1: the tile grid's top-left corner in metres; plan: extract.chunk_plan(pix, ...).
    """
    image = ee.Image(f"{CDL}/{year}").select("cropland").unmask(0).toUint8()
    out = np.zeros(len(pix), dtype="uint8")

    def one(win, lr, lc):
        grid = {"dimensions": {"width": int(win.width), "height": int(win.height)},
                "affineTransform": {"scaleX": 10, "shearX": 0, "translateX": x0 + win.col_off * 10,
                                    "shearY": 0, "scaleY": -10, "translateY": y1 - win.row_off * 10},
                "crsCode": crs}
        a = retry(lambda: ee.data.computePixels({"expression": image, "fileFormat": "NUMPY_NDARRAY",
                                                  "grid": grid}), f"CDL {year} {win}")
        return a["cropland"][lr, lc]

    jobs = [(pos, pool.submit(one, w, lr, lc)) for w, pos, lr, lc in plan]
    for pos, fut in jobs:
        out[pos] = fut.result()
    return out


def purity_table(pix, codes, labels, classes, inner_m=20):
    """Purity per field-year from per-pixel CDL codes.

    pix: pixel_index rows (pixel_id, field_id, metres_from_edge); codes: DataFrame pixel_id, year, cdl_code;
    labels: fields rows (field_id, year, crop_code, crop_class); classes: the config's class mapping.

    Returns one row per field-year with:
    - n_pixels, n_inner: pixels in the field, and those at least `inner_m` metres from its edge;
    - purity_code: share of pixels whose CDL code equals the field's CDL code;
    - purity_class: share whose CDL class equals the field's class. It differs from purity_code only for
      'other' (many CDL codes map to it), so an 'other' field of woodland and water counts as pure here;
    - purity_code_inner, purity_class_inner: the same over inner pixels (NaN if the field has none);
    - cdl_majority_code, cdl_majority_share: the most common CDL code in the field and its share. CSB's
      label should be this code; a mismatch shows where our pixel-centre lookup and CSB disagree.
    """
    d = codes.merge(pix[["pixel_id", "field_id", "metres_from_edge"]], on="pixel_id", how="inner")
    d = d.merge(labels[["field_id", "year", "crop_code", "crop_class"]], on=["field_id", "year"], how="inner")
    d["inner"] = d.metres_from_edge >= inner_m
    d["ok_code"] = d.cdl_code.astype("int16") == d.crop_code
    d["ok_class"] = code_to_class(d.cdl_code.astype("int16"), classes) == d.crop_class.astype(str).values
    for k in ("code", "class"):
        d[f"ok_{k}_inner"] = d[f"ok_{k}"].where(d.inner)          # NaN outside the inner zone
    g = d.groupby(["field_id", "year"])
    out = g.agg(n_pixels=("pixel_id", "size"), n_inner=("inner", "sum"),
                purity_code=("ok_code", "mean"), purity_class=("ok_class", "mean"),
                purity_code_inner=("ok_code_inner", "mean"),
                purity_class_inner=("ok_class_inner", "mean")).reset_index()
    top = (d.groupby(["field_id", "year", "cdl_code"]).size().rename("n").reset_index()
           .sort_values(["field_id", "year", "n", "cdl_code"], ascending=[True, True, False, True])
           .drop_duplicates(["field_id", "year"]))
    out = out.merge(top, on=["field_id", "year"], how="left")
    out["cdl_majority_code"] = out.pop("cdl_code").astype("int16")
    out["cdl_majority_share"] = out.pop("n") / out.n_pixels
    out["n_inner"] = out.n_inner.astype("int32")
    return out


def run(cfg, years=None, threads=8):
    """Fetch CDL codes for every tile-year not yet done, then write field_purity.parquet."""
    import ee
    ee.Initialize(project=cfg["ee_project"])
    out_dir = Path(cfg["out_dir"])
    pix = pd.read_parquet(out_dir / "pixel_index.parquet")
    tiles = pd.read_parquet(out_dir / "tiles.parquet").set_index("tile_group")
    years = years or cfg["years"]
    parts = out_dir / "cdl_pixels"
    with ThreadPoolExecutor(threads) as pool:
        for tile, tp in pix.groupby("tile_group", sort=True):
            tp = tp.reset_index(drop=True)
            plan = chunk_plan(tp, cfg["chunk_px"])
            t = tiles.loc[tile]
            for y in years:
                f = parts / f"tile_group={tile}" / f"year={y}.parquet"
                if f.exists():
                    continue
                t0 = time.time()
                codes = fetch_codes(ee, y, t.x0, t.y1, tp, plan, pool, cfg["crs"])
                f.parent.mkdir(parents=True, exist_ok=True)
                pd.DataFrame({"pixel_id": tp.pixel_id.values, "cdl_code": codes}).to_parquet(f.with_suffix(".tmp"))
                f.with_suffix(".tmp").rename(f)              # a part exists only once complete
                log.info("%s %d: %d pixels, %d chunks, %.0f s, no-data %.4f", tile, y, len(tp), len(plan),
                         time.time() - t0, float((codes == 0).mean()))
    codes = pd.concat([pd.read_parquet(f).assign(year=np.int16(f.stem.split("=")[1]))
                       for f in sorted(parts.glob("tile_group=*/year=*.parquet"))
                       if int(f.stem.split("=")[1]) in years], ignore_index=True)
    labels = pd.read_parquet(out_dir / "fields.parquet")
    table = purity_table(pix, codes, labels, cfg["classes"])
    table.to_parquet(out_dir / "field_purity.parquet", index=False)
    log.info("field_purity: %d field-years, median purity_code %.3f", len(table), table.purity_code.median())
    return table


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/extraction.yaml")
    ap.add_argument("--years", type=int, nargs="*")
    ap.add_argument("--threads", type=int, default=8)
    a = ap.parse_args(argv)
    config.fix_proj()
    cfg = config.load(a.config)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(),
                                  logging.FileHandler(Path(cfg["out_dir"]) / "purity.log")])
    run(cfg, a.years, a.threads)


if __name__ == "__main__":
    main()
