"""Block-size check on the features (protocol 3.1): how far does similarity of the imagery reach?

The 10 km block size came from label similarity (literature_round3.md, section 6). Leakage between blocks
depends on the features too (soil, weather, farm practice), so this measures, for pairs of fields in the
same year, the distance between their standardised slot features against the distance between the fields.
If feature distance keeps rising well beyond 10 km, blocks should be larger or separated by a gap.

Run on the lab PC after the loader's slots stage:  python notebooks/loader/feature_similarity.py
"""
import re
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
V1 = ROOT / "data/processed/v1"
FIG = ROOT / "docs/research/figures"
BINS_KM = [0, 0.5, 1, 2, 3, 5, 7.5, 10, 12.5, 15, 20, 25, 30]
BLUE, INK, INK2, GRID = "#2370cd", "#191919", "#666666", "#e5e5e5"


def main(year=2023, pairs=3_000_000, seed=0):
    t = pd.read_parquet(V1 / "features/slots_e20_c50_d10_fill_jan.parquet")
    t = t[(t.year == year) & t.has_features]
    cols = [c for c in t.columns if re.search(r"_s\d\d$", c) and not c.startswith("real_")]
    x = t[cols].to_numpy("float64")
    x = (x - x.mean(0)) / x.std(0)                         # standardise every column
    o = gpd.read_parquet(V1 / "field_outlines.parquet").set_index("field_id").geometry.centroid
    xy = np.c_[o.reindex(t.field_id).x.values, o.reindex(t.field_id).y.values]
    rng = np.random.default_rng(seed)
    i, j = rng.integers(0, len(t), pairs), rng.integers(0, len(t), pairs)
    keep = i != j
    i, j = i[keep], j[keep]
    geo = np.hypot(*(xy[i] - xy[j]).T) / 1000
    feat = np.sqrt(((x[i] - x[j]) ** 2).mean(1))          # RMS difference over standardised columns
    base = feat.mean()
    d = pd.DataFrame({"km": pd.cut(geo, BINS_KM), "feat": feat})
    tab = d.groupby("km", observed=True).feat.agg(pairs="size", mean="mean")
    tab["ratio_to_random"] = tab["mean"] / base
    print(f"year {year}, {len(t)} field-years, {len(cols)} columns, random-pair mean {base:.3f}")
    print(tab.round(3).to_string())
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    mids = [(b.left + b.right) / 2 for b in tab.index]
    ax.plot(mids, tab.ratio_to_random, color=BLUE, linewidth=2, marker="o", markersize=5)
    ax.axhline(1, color=INK2, linewidth=1, linestyle="--")
    ax.axvline(10, color=INK2, linewidth=1, linestyle=":")
    ax.text(10.3, ax.get_ylim()[0] + 0.01, "10 km blocks", color=INK2, fontsize=8.5)
    ax.set_xlabel("distance between the two fields (km)", color=INK2, fontsize=9)
    ax.set_ylabel("feature difference / random pair", color=INK2, fontsize=9)
    ax.set_title(f"Feature difference between field pairs by distance ({year})", color=INK, fontsize=10, loc="left")
    ax.grid(color=GRID)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, colors=INK2)
    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "feature_similarity_distance.png", dpi=160, facecolor="white")


if __name__ == "__main__":
    main()
