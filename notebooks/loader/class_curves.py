"""Sanity check of the feature table: median NDVI curve per class (training rows, all years).

Does cane look like cane (long green season, drop at harvest)? Run on the lab PC after the slots stage.
Writes docs/research/figures/ndvi_curves_by_class.png.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
V1 = ROOT / "data/processed/v1"
INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"
ORDER = ["sugarcane", "soybeans", "fallow", "corn", "rice", "pasture", "aquaculture", "other"]


def main():
    t = pd.read_parquet(V1 / "features/slots_e20_c50_d10_fill_jan.parquet")
    t = t[t.train_ok]
    cols = [f"NDVI_s{s:02d}" for s in range(1, 38)]
    fig, axes = plt.subplots(2, 4, figsize=(11, 4.8), sharex=True, sharey=True)
    x = np.arange(1, 38) * 10 - 5
    for ax, c in zip(axes.flat, ORDER):
        v = t.loc[t.crop_class == c, cols].to_numpy()
        q = np.percentile(v, [25, 50, 75], axis=0)
        ax.fill_between(x, q[0], q[2], color="#9dc8f7", linewidth=0)
        ax.plot(x, q[1], color="#1757ac", linewidth=2)
        ax.set_title(f"{c} ({len(v):,})", color=INK, fontsize=9.5, loc="left")
        ax.grid(color=GRID)
        ax.set_axisbelow(True)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.tick_params(length=0, colors=INK2, labelsize=8)
        ax.set_xticks([15, 105, 196, 288], ["Jan", "Apr", "Jul", "Oct"])
    fig.suptitle("NDVI by 10-day slot: median (line) and 25th–75th percentile (band), training rows 2018–2025",
                 color=INK, fontsize=10.5, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(ROOT / "docs/research/figures/ndvi_curves_by_class.png", dpi=160, facecolor="white")


if __name__ == "__main__":
    main()
