"""Figures and tables for choosing the label-purity cut-off (protocol step C1).

Reads field_purity.parquet and fields.parquet (copied from the lab PC's data/processed/v1) and writes:
- docs/research/figures/purity_kept.png: share of field-years kept per class at each cut-off, for
  purity over all pixels and over inner pixels (>= 20 m from the edge);
- docs/research/figures/purity_by_class.png: the spread of inner purity per class;
- the Markdown tables printed to stdout, pasted into docs/research/label_purity.md.

Usage: python notebooks/purity/purity_report.py <folder with the two parquet files>
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "docs/research/figures"
CUTS = [0.5, 0.6, 0.7, 0.8, 0.9]
# Sequential blue ramp (dataviz reference palette, steps 100 -> 700); text inks for a white surface.
BLUES = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"


def md(df):
    """A DataFrame as a Markdown table (no tabulate dependency in the pinned environment)."""
    df = df.reset_index()
    cols = [" ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in df.columns]
    fmt = lambda v: f"{v:,}" if isinstance(v, (int, np.integer)) else str(v)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(fmt(v) for v in row) + " |" for row in df.itertuples(index=False)]
    return "\n".join(lines)


def load(d):
    """Field-years with their label, class and purity columns."""
    p = pd.read_parquet(Path(d) / "field_purity.parquet")
    f = pd.read_parquet(Path(d) / "fields.parquet")[["field_id", "year", "parish", "crop_class", "crop_code"]]
    t = f.merge(p, on=["field_id", "year"], how="left")
    t["crop_class"] = t.crop_class.astype(str)
    return t


def kept_table(t, col):
    """Field-years kept per class at each cut-off (a field-year with NaN purity counts as removed)."""
    rows = {c: [(g[col] >= x).sum() for x in CUTS] for c, g in t.groupby("crop_class")}
    k = pd.DataFrame(rows, index=CUTS).T
    k.insert(0, "all", t.crop_class.value_counts())
    return k.sort_values("all", ascending=False)


def heatmaps(t):
    cmap = LinearSegmentedColormap.from_list("blues", BLUES)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    for ax, col, title in zip(axes, ["purity_class", "purity_class_inner"],
                              ["Purity over all pixels", "Purity over inner pixels (≥ 20 m from edge)"]):
        k = kept_table(t, col)
        share = k[CUTS].div(k["all"], axis=0)
        ax.imshow(share.values, cmap=cmap, vmin=0, vmax=1, aspect="auto")
        for i in range(share.shape[0]):
            for j in range(share.shape[1]):
                v = share.values[i, j]
                ax.text(j, i, f"{v:.0%}\n{k[CUTS].values[i, j]:,}", ha="center", va="center", fontsize=7.5,
                        color="white" if v > 0.6 else INK)
        ax.set_xticks(range(len(CUTS)), [f"≥ {c}" for c in CUTS], color=INK2, fontsize=9)
        ax.set_yticks(range(len(k)), [f"{c} ({n:,})" for c, n in k["all"].items()], color=INK, fontsize=9)
        ax.set_title(title, color=INK, fontsize=10, loc="left")
        ax.set_xlabel("purity cut-off", color=INK2, fontsize=9)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    fig.suptitle("Share (and number) of field-years kept per class, by purity cut-off", color=INK,
                 fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(FIG / "purity_kept.png", dpi=160, facecolor="white")


def boxes(t):
    order = t.crop_class.value_counts().index[::-1]
    data = [t.loc[t.crop_class == c, "purity_class_inner"].dropna().values for c in order]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    bp = ax.boxplot(data, vert=False, widths=0.5, whis=(5, 95), showfliers=False, patch_artist=True,
                    medianprops={"color": "white", "linewidth": 2})
    for b in bp["boxes"]:
        b.set(facecolor=BLUES[4], edgecolor=BLUES[4])
    for k in ("whiskers", "caps"):
        for ln in bp[k]:
            ln.set(color=BLUES[5], linewidth=1.5)
    ax.set_yticks(range(1, len(order) + 1), order, color=INK, fontsize=9)
    ax.set_xlim(0, 1)
    ax.set_xlabel("inner purity (box: 25th–75th percentile, line: median, whiskers: 5th–95th)",
                  color=INK2, fontsize=8.5)
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, colors=INK2)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("Inner purity per class, all field-years 2018–2025", color=INK, fontsize=10, loc="left")
    fig.tight_layout()
    fig.savefig(FIG / "purity_by_class.png", dpi=160, facecolor="white")


def main(d):
    FIG.mkdir(parents=True, exist_ok=True)
    t = load(d)
    print("field-years", len(t), "| no purity row", int(t.purity_code.isna().sum()),
          "| no inner pixels", int(t.purity_class_inner.isna().sum()))
    print("CSB label == CDL majority code:", round(float((t.crop_code == t.cdl_majority_code).mean()), 4))
    q = t.groupby("crop_class")[["purity_class", "purity_class_inner"]].quantile([0.1, 0.25, 0.5]).unstack()
    print("\n## Purity quantiles per class\n")
    print(md(q.round(3)))
    for col in ("purity_class", "purity_class_inner"):
        print(f"\n## Field-years kept by cut-off ({col})\n")
        print(md(kept_table(t, col)))
    print("\n## Median inner purity by year\n")
    print(md(t.pivot_table(index="crop_class", columns="year", values="purity_class_inner", aggfunc="median")
          .round(3)))
    print("\n## 'other' field-years: code purity against class purity (inner, median)\n")
    o = t[t.crop_class == "other"]
    print(round(float(o.purity_code_inner.median()), 3), round(float(o.purity_class_inner.median()), 3))
    heatmaps(t)
    boxes(t)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / "data/processed/v1")
