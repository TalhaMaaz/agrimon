"""Loader: the pixel store -> the Module A feature table (experiment protocol, sections 2.1-2.2).

Two stages, so that the cheap choices can change without re-reading 105 GB:

1. field_dates (lab PC, DuckDB over the Parquet store): one row per field and image, the median of each
   band over the field's clean pixels. Clean = inside the edge limit (C3), clear SCL (C4), no impossible
   value (C5), not from a dropped image (C7). Output: features/field_dates_e<edge>/<tile>_<year>.parquet.
2. slots (laptop or lab PC, pandas): dates with too little clear field (C6) are skipped, three indices are
   added, dates go into fixed slots of the season window, several dates in one slot take their median,
   and empty slots are filled by a straight line between real slots or left empty. One row per field-year:
   value columns <feature>_sNN, mask columns real_sNN (1 = a real observation), labels, purity, fold.

Indices are computed from a date's band medians:
- NDVI = (B08 - B04) / (B08 + B04)         vegetation
- NDWI = (B03 - B08) / (B03 + B08)         open water (McFeeters 1996): flooded rice, aquaculture
- NDRE = (B8A - B05) / (B8A + B05)         red edge, chlorophyll; both bands are 20 m
Reflectance is stored x10000 (int16), so the medians are on that scale too.

Run stage 1 on the lab PC:  python -m agrimon.loader dates
Run stage 2:                python -m agrimon.loader slots [--set slot_days=5 gaps=nan ...]
"""
import argparse
import json
import logging
import time
from pathlib import Path

import numpy as np
import pandas as pd

from agrimon import config

log = logging.getLogger("agrimon.loader")
BANDS = ["B02", "B03", "B04", "B05", "B06", "B07", "B08", "B8A", "B11", "B12"]
INDICES = ["NDVI", "NDWI", "NDRE"]
FEATURES = BANDS + INDICES


def read_parts(folder):
    """Concatenate the Parquet files of a partitioned table, reading each file on its own.

    Reading the folder as one dataset fails: tile_group is both a column and a partition key with
    different types (string against dictionary).
    """
    files = sorted(Path(folder).rglob("*.parquet"))
    return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)


# ---------------------------------------------------------------- stage 1: pixels -> field dates

def edge_limit(pix, edge_m, fallback_m):
    """Per field, the edge distance its pixels must reach: edge_m, or fallback_m if no pixel reaches edge_m,
    or 0 if none reaches fallback_m either (then all its pixels are used)."""
    deepest = pix.groupby("field_id").metres_from_edge.max()
    lim = np.where(deepest >= edge_m, edge_m, np.where(deepest >= fallback_m, fallback_m, 0))
    return pd.Series(lim, index=deepest.index, name="edge_limit")


def selected_pixels(pix, edge_m, fallback_m):
    """pixel_index rows (pixel_id, field_id, tile_group) that pass the edge rule C3."""
    lim = edge_limit(pix, edge_m, fallback_m)
    keep = pix.metres_from_edge.values >= lim.reindex(pix.field_id).values
    return pix.loc[keep, ["pixel_id", "field_id", "tile_group"]].reset_index(drop=True)


def dates_sql(files, drop_passes, clear, rmax):
    """DuckDB query: band medians per (image, field) over clean pixels of the registered table `sel`."""
    meds = ", ".join(f"median({b})::FLOAT AS {b}" for b in BANDS)
    lo = " AND ".join(f"{b} > 0" for b in BANDS)
    hi = " AND ".join(f"{b} <= {rmax}" for b in BANDS)
    drop = ", ".join(f"'{p}'" for p in drop_passes) or "''"
    flist = ", ".join(f"'{f}'" for f in files)
    return f"""
        SELECT s.pass_id, p.field_id, count(*)::INTEGER AS n_pixels_used, {meds}
        FROM read_parquet([{flist}], hive_partitioning = false) s
        JOIN sel p USING (pixel_id)
        WHERE s.cloud_class IN ({", ".join(map(str, clear))})
          AND {lo} AND {hi}
          AND s.pass_id NOT IN ({drop})
        GROUP BY s.pass_id, p.field_id"""


def run_dates(cfg, threads=8, memory="20GB", batch=20):
    """Stage 1 for every tile-year not yet done (resumable: a part is written only when complete)."""
    import duckdb
    out = Path(cfg["out_dir"])
    pix = pd.read_parquet(out / "pixel_index.parquet")
    sel = selected_pixels(pix, cfg["edge_m"], cfg["edge_fallback_m"])
    passes = read_parts(out / "passes")
    drop = passes.loc[passes.processing_version.astype(str).isin(cfg["drop_processing"]), "pass_id"].tolist()
    dest = out / "features" / f"field_dates_e{cfg['edge_m']}"
    dest.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET threads = {threads}; SET memory_limit = '{memory}'")
    log.info("edge %d m: %d of %d pixels selected; %d images dropped (C7)", cfg["edge_m"], len(sel), len(pix), len(drop))
    for tile in sorted(sel.tile_group.unique()):
        con.register("sel", sel.loc[sel.tile_group == tile, ["pixel_id", "field_id"]])
        for y in cfg["years"]:
            f = dest / f"{tile}_{y}.parquet"
            if f.exists():
                continue
            files = sorted(str(p) for p in (out / f"pixel_store/tile_group={tile}/year={y}").glob("*.parquet"))
            t0 = time.time()
            # Medians must hold every value of a group in memory, so files go in small batches. Each file is
            # one image and groups are (image, field), so no group spans two batches.
            df = pd.concat([con.execute(dates_sql(files[i:i + batch], drop, cfg["clear_classes"],
                                                  cfg["reflectance_max"])).df()
                            for i in range(0, len(files), batch)], ignore_index=True)
            df.to_parquet(f.with_suffix(".tmp"), index=False)
            f.with_suffix(".tmp").rename(f)
            log.info("%s %d: %d images, %d field-dates, %.0f s", tile, y, len(files), len(df), time.time() - t0)
        con.unregister("sel")


# ---------------------------------------------------------------- stage 2: field dates -> slots

def add_indices(df):
    """NDVI, NDWI and NDRE from band medians (float32; NaN where a denominator is 0)."""
    def nd(a, b):
        a, b = df[a].astype("float32"), df[b].astype("float32")
        return ((a - b) / (a + b).replace(0, np.nan)).astype("float32")
    return df.assign(NDVI=nd("B08", "B04"), NDWI=nd("B03", "B08"), NDRE=nd("B8A", "B05"))


def n_slots(slot_days):
    """Slots per season: 37 for 10 days (the last holds 5-6 days), 73 for 5 days."""
    return -(-365 // slot_days)


def slot_of(dates, slot_days, window):
    """Season year and slot (0-based) of each image date.

    window 'jan': the season of year Y is 1 January to 31 December of Y.
    window 'mar': the season of year Y is 1 March of Y to the end of February of Y + 1, so January and
    February dates belong to the previous year's season. A leap day goes into the last slot.
    """
    dates = pd.to_datetime(dates)
    if window == "jan":
        season = dates.dt.year.values
    elif window == "mar":
        season = np.where(dates.dt.month >= 3, dates.dt.year, dates.dt.year - 1)
    else:
        raise ValueError(f"unknown window {window!r}")
    start = pd.to_datetime(pd.Series(season).astype(str) + ("-01-01" if window == "jan" else "-03-01"))
    day = (dates.values - start.values).astype("timedelta64[D]").astype(int)
    slot = np.minimum(day // slot_days, n_slots(slot_days) - 1)
    return season, slot


def fill_linear(v):
    """Fill NaN along axis 1 by straight lines between the nearest real values on each side; before the
    first and after the last real value, the nearest real value. Rows without any real value stay NaN.
    Vectorised (same result as numpy.interp per row), because the pixel table has about 1.8 M rows."""
    n, S = v.shape
    ok = ~np.isnan(v)
    idx = np.broadcast_to(np.arange(S), (n, S))
    prev = np.maximum.accumulate(np.where(ok, idx, -1), axis=1)
    nxt = np.minimum.accumulate(np.where(ok, idx, S)[:, ::-1], axis=1)[:, ::-1]
    p, q = np.clip(prev, 0, S - 1), np.clip(nxt, 0, S - 1)
    vp, vq = np.take_along_axis(v, p, 1), np.take_along_axis(v, q, 1)
    w = np.where((prev >= 0) & (nxt < S), (idx - prev) / np.maximum(nxt - prev, 1), 0.0)
    out = np.where(prev < 0, vq, np.where(nxt >= S, vp, vp + w * (vq - vp)))
    return np.where(ok, v, out).astype(v.dtype)


def to_slots(fd, slot_days=10, gaps="fill"):
    """Wide slot table from field dates with columns field_id, season, slot and FEATURES.

    Several dates in one slot take their median. gaps='fill': empty slots get the straight line between the
    nearest real slots (the nearest real value before the first and after the last); gaps='nan': left empty.
    Returns one row per (field_id, season) with <feature>_sNN, real_sNN and n_real.
    """
    S = n_slots(slot_days)
    g = fd.groupby(["field_id", "season", "slot"])[FEATURES].median().reset_index()
    keys = g[["field_id", "season"]].drop_duplicates().reset_index(drop=True)
    g = g.merge(keys.reset_index().rename(columns={"index": "row"}), on=["field_id", "season"])
    cube = np.full((len(keys), S, len(FEATURES)), np.nan, dtype="float32")
    cube[g.row.values, g.slot.values, :] = g[FEATURES].values
    real = ~np.isnan(cube[:, :, FEATURES.index("NDVI")])
    if gaps == "fill":
        for j in range(len(FEATURES)):
            cube[:, :, j] = fill_linear(cube[:, :, j])
    elif gaps != "nan":
        raise ValueError(f"unknown gaps {gaps!r}")
    cols = {f"{f}_s{s + 1:02d}": cube[:, s, j] for j, f in enumerate(FEATURES) for s in range(S)}
    cols.update({f"real_s{s + 1:02d}": real[:, s].astype("int8") for s in range(S)})
    out = pd.concat([keys.rename(columns={"season": "year"}), pd.DataFrame(cols)], axis=1)
    out["n_real"] = real.sum(1).astype("int16")
    return out


def switch_flags(labels):
    """C2 flags per field-year: one_year_switch (X -> Y -> X with Y the middle year) and short_cane_run
    (a cane year with non-cane years on both sides). Years at the ends of the record are never flagged."""
    w = labels.pivot(index="field_id", columns="year", values="crop_class").astype(str)
    ys = list(w.columns)
    sw = pd.DataFrame(False, index=w.index, columns=ys)
    cane = pd.DataFrame(False, index=w.index, columns=ys)
    for i in range(1, len(ys) - 1):
        a, b, c = w[ys[i - 1]], w[ys[i]], w[ys[i + 1]]
        sw[ys[i]] = (a == c) & (b != a)
        cane[ys[i]] = (b == "sugarcane") & (a != "sugarcane") & (c != "sugarcane")
    f = sw.stack().rename("one_year_switch").to_frame().join(cane.stack().rename("short_cane_run"))
    return f.reset_index().rename(columns={"level_1": "year"}).astype({"year": "int16"})


def run_slots(cfg, name=None):
    """Stage 2: the feature table for the settings in cfg, plus a JSON report of what each step removed."""
    out = Path(cfg["out_dir"])
    fd = read_parts(out / "features" / f"field_dates_e{cfg['edge_m']}")
    report = {"field_dates_read": len(fd)}
    pf = read_parts(out / "pass_fields")[["pass_id", "field_id", "clear_share"]]
    passes = read_parts(out / "passes")[["pass_id", "date"]]
    fd = fd.merge(pf, on=["pass_id", "field_id"], how="left").merge(passes, on="pass_id", how="left")
    keep = fd.clear_share >= cfg["min_clear_share"]
    report["C6_field_dates_removed"] = int((~keep).sum())
    fd = add_indices(fd[keep].reset_index(drop=True))
    fd["season"], fd["slot"] = slot_of(fd.date, cfg["slot_days"], cfg["window"])
    fd = fd[fd.season.isin(cfg["years"])]
    if cfg["window"] == "mar":
        fd = fd[fd.season < max(cfg["years"])]     # the last season would need January-February of next year
    t = to_slots(fd, cfg["slot_days"], cfg["gaps"])
    labels = pd.read_parquet(out / "fields.parquet")
    meta = labels[["field_id", "year", "parish", "tile_group", "area_acres", "crop_code", "crop_class"]]
    pur = pd.read_parquet(out / "field_purity.parquet")
    pur["purity"] = pur.purity_class_inner.fillna(pur.purity_class)
    folds = pd.read_parquet(out / cfg["folds_file"])[["field_id", "block_id", "fold"]]
    t = (meta.merge(t, on=["field_id", "year"], how="left")
         .merge(pur[["field_id", "year", "purity", "n_inner"]], on=["field_id", "year"], how="left")
         .merge(folds, on="field_id", how="left")
         .merge(switch_flags(labels), on=["field_id", "year"], how="left"))
    if cfg["window"] == "mar":
        t = t[t.year < max(cfg["years"])]
    t["n_real"] = t.n_real.fillna(0).astype("int16")
    t["has_features"] = t.n_real > 0                     # coverage: no clean observation at all -> no prediction
    t["train_ok"] = t.has_features & (t.purity >= cfg["purity_min"])   # C1 applies to training rows only
    report.update({"field_years": len(t), "no_features": int((~t.has_features).sum()),
                   "C1_below_purity": int((t.purity < cfg["purity_min"]).sum()),
                   "train_ok_by_class": t[t.train_ok].crop_class.astype(str).value_counts().to_dict(),
                   "n_real_quantiles": t.n_real.quantile([0, 0.01, 0.05, 0.5]).to_dict(),
                   "settings": {k: cfg[k] for k in ("edge_m", "edge_fallback_m", "min_clear_share", "slot_days",
                                                    "gaps", "window", "purity_min", "folds_file")}})
    name = name or (f"e{cfg['edge_m']}_c{int(cfg['min_clear_share'] * 100)}_d{cfg['slot_days']}"
                    f"_{cfg['gaps']}_{cfg['window']}")
    dest = out / "features" / f"slots_{name}.parquet"
    t.to_parquet(dest, index=False)
    (out / "features" / f"slots_{name}.json").write_text(json.dumps(report, indent=1, default=str))
    log.info("%s: %d field-years, %d without features, %d train rows", dest.name, len(t),
             report["no_features"], int(t.train_ok.sum()))
    return t, report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("stage", choices=["dates", "slots"])
    ap.add_argument("--config", default="configs/features.yaml")
    ap.add_argument("--set", nargs="*", default=[], help="override settings, e.g. slot_days=5 gaps=nan")
    ap.add_argument("--threads", type=int, default=8)
    a = ap.parse_args(argv)
    config.fix_proj()
    cfg = config.load(a.config)
    for kv in a.set:
        k, v = kv.split("=", 1)
        cfg[k] = type(cfg[k])(v) if k in cfg and not isinstance(cfg[k], (list, dict)) else v
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(),
                                  logging.FileHandler(Path(cfg["out_dir"]) / "loader.log")])
    if a.stage == "dates":
        run_dates(cfg, a.threads)
    else:
        run_slots(cfg)


if __name__ == "__main__":
    main()
