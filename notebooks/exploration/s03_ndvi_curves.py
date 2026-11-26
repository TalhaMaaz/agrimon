"""S03 part 6: NDVI curves per class from the sample (s03_ndvi_sample.py); writes the S03 figure."""
import pandas as pd, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import s03_common as c
r = pd.read_parquet(c.OUT / "ndvi_sample_2022_2023.parquet").rename(columns={"median": "ndvi"})
r = r[r.frac >= 0.8].copy(); r["year"] = r.datetime.dt.year; r["mo"] = r.datetime.dt.month; r["doy"] = r.datetime.dt.day_of_year
names = {45: "sugarcane", 5: "soybeans", 61: "fallow", 176: "pasture", 92: "aquaculture", 1: "corn", 3: "rice"}
r["code"] = np.where(r.year == 2022, r.CDL2022, r.CDL2023); r["cls"] = r.code.map(names).fillna("other")
pd.set_option("display.width", 220)
print("clear observations per field-year, median:", r.groupby(["fid", "year"]).size().median())
print(r.groupby(["cls", "year", "mo"]).ndvi.median().unstack().round(2).to_string())
cane = r[r.cls == "sugarcane"].copy(); cane["prev"] = np.where(cane.year == 2022, cane.CDL2021, cane.CDL2022)
cane["kind"] = np.where(cane.prev == 45, "cane after cane", np.where(cane.prev == 61, "cane after fallow", "cane after other"))
print(cane.drop_duplicates(["fid", "year"]).kind.value_counts().to_dict()); print(cane.groupby(["kind", "mo"]).ndvi.median().unstack().round(2).to_string())
f = r[(r.cls == "fallow") & (r.year == 2022)].copy(); f["next"] = np.where(f.CDL2023 == 45, "fallow then cane", "fallow then other")
print(f.drop_duplicates("fid").next.value_counts().to_dict()); print(f.groupby(["next", "mo"]).ndvi.median().unstack().round(2).to_string())
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
cols = {"sugarcane": "#2e7d32", "soybeans": "#1f6fb0", "fallow": "#b08a2a", "pasture": "#8a968e", "corn": "#c8742a", "aquaculture": "#14a0a0"}
for a, y in zip(ax, [2022, 2023]):
    for k, col in cols.items():
        s = r[(r.cls == k) & (r.year == y)]
        if s.fid.nunique() < 8: continue
        g = s.assign(w=(s.doy // 10) * 10 + 5).groupby("w").ndvi
        m = g.median(); a.fill_between(m.index, g.quantile(.25), g.quantile(.75), color=col, alpha=.15)
        a.plot(m.index, m.values, color=col, lw=2, label=f"{k} (n={s.fid.nunique()})")
    a.set_title(f"{y}: median NDVI per class, 10-day bins"); a.set_xlabel("day of year"); a.legend(fontsize=8, loc="lower center", ncol=2); a.grid(alpha=.3)
ax[0].set_ylabel("NDVI (field median of clear pixels)")
fig.tight_layout(); fig.savefig(c.ROOT / "docs/research/spikes/figures/S03_ndvi_curves.png", dpi=130)
