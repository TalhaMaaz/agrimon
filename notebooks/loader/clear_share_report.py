"""Evidence for the minimum clear share (protocol step C6), from the stage 1 field-date table.

Two questions:
1. Do partly clear dates give distorted values? For each field-date, compare its NDVI with the field's
   NDVI on the nearest very clear other date (clear share >= 0.9, within 10 days, not the same day). The spread of that
   difference, by clear-share band, shows from where on partly clear dates become noisy.
2. What does each cut-off cost? Real 10-day slots per field-year at minimum clear share 0.3, 0.5, 0.7.

Run on the lab PC (reads data/processed/v1): python notebooks/loader/clear_share_report.py
Writes docs/research/figures/clear_share_*.png (copy back to the laptop) and prints the tables.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from agrimon import loader as L

ROOT = Path(__file__).resolve().parents[2]
V1 = ROOT / "data/processed/v1"
FIG = ROOT / "docs/research/figures"
BLUE, BLUE_DARK, INK, INK2, GRID = "#2370cd", "#1757ac", "#191919", "#666666", "#e5e5e5"
BANDS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.01]


def load():
    fd = L.read_parts(V1 / "features/field_dates_e20")
    pf = L.read_parts(V1 / "pass_fields")[["pass_id", "field_id", "clear_share"]]
    ps = L.read_parts(V1 / "passes")[["pass_id", "date"]]
    fd = L.add_indices(fd.merge(pf, on=["pass_id", "field_id"]).merge(ps, on="pass_id"))
    fd["date"] = pd.to_datetime(fd.date)
    return fd


def ndvi_deviation(fd):
    """|NDVI - median NDVI of the same field on very clear dates within 10 days| per field-date."""
    ref = fd.loc[fd.clear_share >= 0.9, ["field_id", "pass_id", "date", "NDVI"]]
    a = fd[["field_id", "pass_id", "date", "NDVI", "clear_share"]]
    m = pd.merge_asof(a.sort_values("date"), ref.sort_values("date").rename(columns={"pass_id": "ref_pass",
                      "NDVI": "ref", "date": "ref_date"}), left_on="date", right_on="ref_date", by="field_id",
                      direction="nearest", tolerance=pd.Timedelta(days=10), allow_exact_matches=False)
    m = m[m.ref.notna() & (m.ref_pass != m.pass_id)]
    m["dev"] = (m.NDVI - m.ref).abs()
    m["band"] = pd.cut(m.clear_share, BANDS, right=False)
    return m


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    fd = load()
    print("field-dates", len(fd))
    m = ndvi_deviation(fd)
    t = m.groupby("band", observed=True).dev.agg(n="size", median="median", p90=lambda x: x.quantile(0.9))
    print("\n## |NDVI difference| from the nearest very clear date of the same field (within 10 days)\n")
    print(t.round(3).to_string())
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    x = np.arange(len(t))
    ax.bar(x, t["p90"], width=0.6, color=BLUE, label="90th percentile")
    ax.bar(x, t["median"], width=0.6, color=BLUE_DARK, label="median")
    ax.set_xticks(x, [f"{b.left:.1f}–{min(b.right, 1):.1f}" for b in t.index], color=INK2, fontsize=8.5)
    ax.set_xlabel("clear share of the field on that date", color=INK2, fontsize=9)
    ax.set_ylabel("|NDVI difference|", color=INK2, fontsize=9)
    ax.set_title("How far a date's NDVI is from the same field's nearest very clear date", color=INK,
                 fontsize=10, loc="left")
    ax.legend(frameon=False, fontsize=8.5)
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, colors=INK2)
    fig.tight_layout()
    fig.savefig(FIG / "clear_share_ndvi_deviation.png", dpi=160, facecolor="white")

    print("\n## Real 10-day slots per field-year, by minimum clear share\n")
    fd["season"], fd["slot"] = L.slot_of(fd.date, 10, "jan")
    rows = {}
    for c in (0.0, 0.3, 0.5, 0.7):
        n = fd[fd.clear_share >= c].groupby(["field_id", "season"]).slot.nunique()
        n = n.reindex(pd.MultiIndex.from_product([fd.field_id.unique(), sorted(fd.season.unique())]), fill_value=0)
        rows[c] = {"median": n.median(), "p05": n.quantile(0.05), "p01": n.quantile(0.01), "min": n.min(),
                   "under_10": int((n < 10).sum()), "zero": int((n == 0).sum())}
    print(pd.DataFrame(rows).T.to_string())


if __name__ == "__main__":
    main()
