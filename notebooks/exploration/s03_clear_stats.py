"""S03 part 2: clear-date statistics per field, parish and year from the SCL scan; scores pass rules P1-P3."""
import glob
import numpy as np, pandas as pd
import s03_common as c

d = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(str(c.OUT / "scl_15*.parquet")))], ignore_index=True)
ft = pd.read_parquet(c.OUT / "fields_tiles.parquet")
npx = pd.concat([pd.read_parquet(f) for f in glob.glob(str(c.OUT / "npx20_*.parquet"))])
d = d.merge(ft[["fid", "CNTY", "tile"]], on="fid")
d = d[d.item.str.split("_").str[4].str[1:] == d.tile]            # keep each field's primary tile only
# the same acquisition can exist twice (reprocessed with a newer baseline): keep the newest processing
d["acq"] = d.item.str.split("_").str[2]
d["proc"] = d.item.str.split("_").str[5]
newest = d.groupby(["tile", "acq"]).proc.transform("max")
dup_items = d.loc[d.proc != newest, "item"].nunique()
d = d[d.proc == newest].merge(npx, on="fid")
d["year"] = d.datetime.dt.year; d["doy"] = d.datetime.dt.day_of_year
d["frac"] = d.n_clear / d.n_px20
d["clear80"] = d.frac >= 0.8; d["clear50"] = d.frac >= 0.5
d.to_parquet(c.OUT / "scl_dedup.parquet")
print("duplicate (older-baseline) items dropped:", dup_items)

per = d.groupby(["CNTY", "year", "fid"]).agg(passes=("item", "size"), clear80=("clear80", "sum"), clear50=("clear50", "sum")).reset_index()

def longest_gap(g, lo=60, hi=304):
    """Longest run of days without a clear date between 1 March (doy 60) and 31 October (doy 304)."""
    x = np.sort(g[(g >= lo) & (g <= hi)])
    return int(np.diff(np.concatenate([[lo], x, [hi]])).max())

gaps = d[d.clear80].groupby(["CNTY", "year", "fid"]).doy.apply(lambda s: longest_gap(s.values)).rename("gap").reset_index()
per = per.merge(gaps, on=["CNTY", "year", "fid"], how="left").fillna({"gap": 244})
per.to_parquet(c.OUT / "clear_per_field_year.parquet")
q = lambda p: (lambda s: s.quantile(p))
tab = per.groupby(["CNTY", "year"]).agg(passes=("passes", "median"), clear80_med=("clear80", "median"), clear80_p10=("clear80", q(.10)),
                                         clear50_med=("clear50", "median"), gap_med=("gap", "median"), gap_p90=("gap", q(.90)))
tab["P2"] = (tab.clear80_med >= 20) & (tab.clear80_p10 >= 12)
tab["P3"] = (tab.gap_med <= 45) & (tab.gap_p90 <= 75)
pd.set_option("display.width", 200); print(tab.round(1).to_string())
tab.to_csv(c.OUT / "clear_summary.csv")
mon = d[d.clear80].assign(mo=d.datetime.dt.month).groupby(["CNTY", "year", "mo", "fid"]).size().groupby(["CNTY", "year", "mo"]).mean().unstack().round(1)
cnt = d.groupby(["CNTY", "year"]).fid.nunique()
print("mean clear dates per field that had any clear date, by month:\n", mon.to_string())
