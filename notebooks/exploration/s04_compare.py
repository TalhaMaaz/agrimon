"""S04 comparison: do backends A (Planetary Computer) and B (Earth Engine) give the same rows and values,
and what does each cost in time and bytes? Writes s04/compare.json and prints a summary.
"""
import json, glob
import numpy as np, pandas as pd
import s04_common as s
from s04_extract_gee import EE_BANDS

pi = pd.read_parquet(s.OUT / "pixel_index.parquet")
sub, box, _ = s.test_fields(); x0, _, _, y1 = box

# --- A: one Parquet per pass; pixel_id is the row of pixel_index; pass key = acquisition date
a = []
for f in sorted(glob.glob(str(s.OUT / "pc/*.parquet"))):
    d = pd.read_parquet(f); d["date"] = f.split("MSIL2A_")[1][:8]; a.append(d)
a = pd.concat(a)
runs_a = pd.read_csv(s.OUT / "pc_runs.csv")

# --- B: monthly CSVs; EE system:index = <acquisition>_<datatake>_T<tile>
b = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(str(s.OUT / "gee/*.csv"))))
b["date"] = b["pass"].str[:8]
# pixel centre or corner? decide from the remainder, then map to tile row/col and our pixel_id
fx = ((b.x - x0) % 10).mode()[0]
b["col"] = ((b.x - x0 - fx) // 10).astype(int); b["row"] = ((y1 - b.y - (10 - fx if fx else 0)) // 10).astype(int)
b = b.merge(pi[["pixel_id", "row", "col", "fid"]].rename(columns={"fid": "fid_ours"}), on=["row", "col"], how="left")
b = b.rename(columns=dict(zip(EE_BANDS, s.BANDS)))

res = {"x_remainder_m": float(fx),
       "A": {"passes": int(a.date.nunique()), "rows": len(a), "seconds": float(runs_a.seconds.sum()),
             "mb_received": float(runs_a.mb_received.sum()), "parquet_mb": float(runs_a.file_mb.sum())},
       "B": {"passes": int(b.date.nunique()), "rows": len(b),
             "rows_not_in_our_index": int(b.pixel_id.isna().sum()),
             "fid_disagree": int((b.fid != b.fid_ours).sum())}}
gt = s.OUT / "gee_tasks.csv"; gd = s.OUT / "gee_download.csv"
if gt.exists():
    t = pd.read_csv(gt)
    res["B"]["ee_wall_minutes_first_submit_to_last_done"] = round((t.updated.max() - t.created.min()) / 6e4, 1)
    res["B"]["eecu_seconds"] = float(t.eecu_seconds.sum())
if gd.exists():
    g = pd.read_csv(gd); res["B"]["csv_mb"] = float(g.mb.sum()); res["B"]["download_seconds"] = float(g.seconds.sum())

# pixels only one backend has (per date)
ka = set(zip(a.date, a.pixel_id)); kb = set(zip(b.date, b.pixel_id.dropna().astype(int)))
res["only_A"], res["only_B"] = len(ka - kb), len(kb - ka)
res["dates_only_A"] = sorted(set(a.date) - set(b.date)); res["dates_only_B"] = sorted(set(b.date) - set(a.date))
# value agreement on common rows
m = a.merge(b.dropna(subset=["pixel_id"]).astype({"pixel_id": "int32"}), on=["date", "pixel_id"], suffixes=("_a", "_b"))
res["common_rows"] = len(m)
res["equal_share"] = {c: round(float((m[c + "_a"] == m[c + "_b"]).mean()), 4) for c in s.BANDS + ["SCL"]}
res["median_abs_diff"] = {c: float((m[c + "_a"] - m[c + "_b"]).abs().median()) for c in s.BANDS}
json.dump(res, open(s.OUT / "compare.json", "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))
