"""Pixel sample for the pixel Random Forest baseline (experiment protocol, section 4).

The field-level baselines see one row per field-year (band medians over the field). The pixel Random
Forest instead learns from single pixels that carry their field's label, then lets each field's pixels vote.
It answers whether summarising per field beats classifying pixels.

- 20 pixels per field are drawn once (seed 0) from the pixels that pass the edge rule (C3), and the same
  pixels are used in every year. Fields with fewer such pixels give all they have.
- Each pixel gets the same cleaning as the field medians (C4, C5, C6 on the field's clear share, C7) and the
  same slot features (10-day slots, gaps filled, mask columns), built per pixel instead of per field.

Run on the lab PC:  python -m agrimon.pixels
Output: features/pixel_slots_e20_n20/<tile>_<year>.parquet, one row per pixel-year with field_id.
"""
import argparse
import logging
import time
from pathlib import Path

import numpy as np
import pandas as pd

from agrimon import config
from agrimon import loader as L

log = logging.getLogger("agrimon.pixels")


def sample_pixels(pix, edge_m, fallback_m, n=20, seed=0):
    """Up to n edge-rule pixels per field (pixel_id, field_id, tile_group), drawn with a fixed seed."""
    sel = L.selected_pixels(pix, edge_m, fallback_m)
    rng = np.random.default_rng(seed)
    sel = sel.assign(r=rng.random(len(sel))).sort_values(["field_id", "r"])
    return sel[sel.groupby("field_id").cumcount() < n].drop(columns="r").reset_index(drop=True)


def pixel_sql(files, drop_passes, clear, rmax):
    """DuckDB query: clean observations of the registered pixel sample `sel` (no aggregation)."""
    lo = " AND ".join(f"{b} > 0" for b in L.BANDS)
    hi = " AND ".join(f"{b} <= {rmax}" for b in L.BANDS)
    drop = ", ".join(f"'{p}'" for p in drop_passes) or "''"
    flist = ", ".join(f"'{f}'" for f in files)
    return f"""
        SELECT s.pass_id, s.pixel_id, p.field_id, {", ".join(f"s.{b}::FLOAT AS {b}" for b in L.BANDS)}
        FROM read_parquet([{flist}], hive_partitioning = false) s
        JOIN sel p USING (pixel_id)
        WHERE s.cloud_class IN ({", ".join(map(str, clear))}) AND {lo} AND {hi}
          AND s.pass_id NOT IN ({drop})"""


def run(cfg, n=20, threads=8, batch=40):
    """Pixel slot rows for every tile-year not yet done (resumable)."""
    import duckdb
    out = Path(cfg["out_dir"])
    pix = pd.read_parquet(out / "pixel_index.parquet")
    sel = sample_pixels(pix, cfg["edge_m"], cfg["edge_fallback_m"], n)
    passes = L.read_parts(out / "passes")
    drop = passes.loc[passes.processing_version.astype(str).isin(cfg["drop_processing"]), "pass_id"].tolist()
    dates = passes[["pass_id", "date"]]
    dest = out / "features" / f"pixel_slots_e{cfg['edge_m']}_n{n}"
    dest.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET threads = {threads}; SET memory_limit = '20GB'")
    log.info("%d pixels sampled from %d fields", len(sel), sel.field_id.nunique())
    for tile in sorted(sel.tile_group.unique()):
        con.register("sel", sel.loc[sel.tile_group == tile, ["pixel_id", "field_id"]])
        for y in cfg["years"]:
            f = dest / f"{tile}_{y}.parquet"
            if f.exists():
                continue
            t0 = time.time()
            files = sorted(str(p) for p in (out / f"pixel_store/tile_group={tile}/year={y}").glob("*.parquet"))
            pdates = pd.concat([con.execute(pixel_sql(files[i:i + batch], drop, cfg["clear_classes"],
                                                      cfg["reflectance_max"])).df()
                                for i in range(0, len(files), batch)], ignore_index=True)
            pf = pd.concat([pd.read_parquet(p, columns=["pass_id", "field_id", "clear_share"]) for p in
                            (out / f"pass_fields/tile_group={tile}/year={y}").glob("*.parquet")], ignore_index=True)
            pdates = pdates.merge(pf, on=["pass_id", "field_id"]).merge(dates, on="pass_id")
            pdates = L.add_indices(pdates[pdates.clear_share >= cfg["min_clear_share"]])
            pdates["season"], pdates["slot"] = L.slot_of(pdates.date, cfg["slot_days"], "jan")
            pdates = pdates[pdates.season == y]
            owner = pdates[["pixel_id", "field_id"]].drop_duplicates().set_index("pixel_id").field_id
            slots = L.to_slots(pdates.drop(columns="field_id").rename(columns={"pixel_id": "field_id"}),
                               cfg["slot_days"], "fill").rename(columns={"field_id": "pixel_id"})
            slots.insert(1, "field_id", owner.reindex(slots.pixel_id).values)
            slots.to_parquet(f.with_suffix(".tmp"), index=False)
            f.with_suffix(".tmp").rename(f)
            log.info("%s %d: %d pixel-dates -> %d pixel-years, %.0f s", tile, y, len(pdates), len(slots), time.time() - t0)
        con.unregister("sel")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/features.yaml")
    ap.add_argument("--n", type=int, default=20)
    a = ap.parse_args(argv)
    config.fix_proj()
    cfg = config.load(a.config)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler(Path(cfg["out_dir"]) / "pixels.log")])
    run(cfg, a.n)


if __name__ == "__main__":
    main()
