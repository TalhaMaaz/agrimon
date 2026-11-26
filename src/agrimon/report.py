"""Progress and sanity report of an extraction run.

Usage: python -m agrimon.report [--config configs/extraction.yaml]
Per tile and year: passes found, passes done, passes failed and not yet redone, rows stored, disk used,
mean seconds and MB per pass. Also: fields without any pixel, and the total disk use of out_dir.
"""
import argparse
from pathlib import Path

import pandas as pd

from agrimon import config


def du(path: Path):
    """Total size in GB of all files under path."""
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / 1e9


def main(argv=None):
    ap = argparse.ArgumentParser(description="extraction progress report")
    ap.add_argument("--config", default="configs/extraction.yaml")
    cfg = config.load(ap.parse_args(argv).config)
    out = cfg["out_dir"]
    if not (out / "pixel_index.parquet").exists():
        print("no pixel index yet: the run has not finished its first step")
        return
    pix = pd.read_parquet(out / "pixel_index.parquet", columns=["tile_group", "field_id"])
    fields = pd.read_parquet(out / "fields.parquet", columns=["field_id", "year", "pixel_count"])
    print(f"fields {fields.field_id.nunique()}, of which without a pixel {int((fields.pixel_count == 0).sum() / len(cfg['years']))}; "
          f"pixels {len(pix):,} in tiles {sorted(pix.tile_group.unique())}")
    rows = []
    for tile in sorted(pix.tile_group.unique()):
        for year in cfg["years"]:
            man = out / f"passes/tile_group={tile}/year={year}.parquet"
            found = len(pd.read_parquet(man)) if man.exists() else None
            d = out / f"pixel_store/tile_group={tile}/year={year}"
            done = list(d.glob("*.parquet")) if d.exists() else []
            rows.append(dict(tile=tile, year=year, found=found, done=len(done),
                             gb=round(sum(f.stat().st_size for f in done) / 1e9, 2)))
    t = pd.DataFrame(rows).astype({"found": "Int64"})
    if (out / "runs.csv").exists():
        r = pd.read_csv(out / "runs.csv").drop_duplicates("pass_id", keep="last")
        g = r.groupby(["tile_group", "year"]).agg(rows=("rows", "sum"), s_per_pass=("seconds", "mean"),
                                                  mb_per_pass=("mb_received", "mean")).round(1).reset_index()
        t = t.merge(g.rename(columns={"tile_group": "tile"}), on=["tile", "year"], how="left")
    if (out / "failures.csv").exists():
        f = pd.read_csv(out / "failures.csv")
        done_ids = {p.stem for p in (out / "pixel_store").rglob("*.parquet")}
        open_f = f[~f.pass_id.isin(done_ids)].drop_duplicates("pass_id")
        t = t.merge(open_f.groupby(["tile_group", "year"]).size().rename("failed_open").reset_index()
                    .rename(columns={"tile_group": "tile"}), on=["tile", "year"], how="left")
    print(t.astype(object).where(t.notna(), "").to_string(index=False))
    print(f"passes done {int(t.done.sum())} of {int(pd.to_numeric(t.found).sum())} found so far; "
          f"disk used by {out.name}: {du(out):.1f} GB")


if __name__ == "__main__":
    main()
