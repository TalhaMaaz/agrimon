"""E7 report: where and why the primary model (LightGBM, E1 predictions) fails (protocol section 6, E7).

Breaks the pooled out-of-fold E1 predictions down by: class (recall), field size (with a test on fields under
2 ha), purity band, real-slot count, year, tile, parish, label changed against the year before, one-year
switches (C2), and fields with only edge pixels (no pixel 20 m inside). Per group: field-years, accuracy,
macro F1 (groups of a few hundred rows give unstable macro F1; accuracy is the steadier number) and cane F1.

Run on the laptop (reads data/results and data/processed/v1):  python notebooks/results/e7_errors.py [model]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from agrimon import evaluate as EV

ROOT = Path(__file__).resolve().parents[2]
RES, PROC = ROOT / "data/results", ROOT / "data/processed/v1"
HA = 2.4710538                     # acres per hectare


def md(df, digits=3):
    df = df.round(digits).reset_index()
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    return head + "\n" + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False))


def table(p, by):
    """Scores per group of `by` (a column name or a Series aligned with p)."""
    g = p.groupby(by, observed=True)
    return pd.DataFrame({"field_years": g.size(),
                         "accuracy": g.apply(lambda d: (d.y == d.pred).mean()),
                         "macro_f1": g.apply(lambda d: EV.metrics(d)["macro_f1"]),
                         "cane_f1": g.apply(lambda d: EV.metrics(d)["cane_f1"])})


def main(model="lgbm"):
    p = pd.read_parquet(RES / f"e1_{model}_raw_slots_e20_c50_d10_fill_jan/predictions.parquet")
    p["y"], p["pred"] = p.y.astype(str), p.pred.astype(str)
    labels = pd.read_parquet(PROC / "features/slots_e20_c50_d10_fill_jan.parquet",
                             columns=["field_id", "year", "crop_class"]).sort_values(["field_id", "year"])
    labels["prev"] = labels.groupby("field_id").crop_class.shift(1).fillna("none").astype(str)  # 2018: none
    p = p.merge(labels[["field_id", "year", "prev"]], on=["field_id", "year"], how="left")
    pur = pd.read_parquet(PROC / "field_purity.parquet", columns=["field_id", "year", "n_inner"])
    p = p.merge(pur, on=["field_id", "year"], how="left")
    ha = p.area_acres / HA

    print(f"# E7 error breakdown: {model}, E1 pooled out-of-fold predictions ({len(p):,} field-years)\n")
    m = EV.metrics(p)
    rec = pd.DataFrame({c: {"field_years": m[f"support_{c}"], "recall": m[f"recall_{c}"],
                            "precision": m[f"precision_{c}"], "f1": m[f"f1_{c}"]} for c in EV.CLASSES}).T
    print("## By class\n\n" + md(rec) + "\n")
    cm = pd.crosstab(p.y, p.pred).reindex(index=EV.CLASSES, columns=EV.CLASSES, fill_value=0)
    off = cm.where(~np.eye(len(EV.CLASSES), dtype=bool)).stack().sort_values(ascending=False).head(10)
    print("## Ten largest confusions (true → predicted)\n\n" +
          md(off.rename("field_years").to_frame().rename_axis(["true", "predicted"]), 0) + "\n")
    bands = {
        "Field size (ha)": pd.cut(ha, [0, 1, 2, 5, 10, 20, np.inf], right=False,
                                  labels=["< 1", "1–2", "2–5", "5–10", "10–20", "≥ 20"]),
        "Purity": pd.cut(p.purity, [-np.inf, 0.6, 0.7, 0.8, 0.9, np.inf], right=False,
                         labels=["< 0.6", "0.6–0.7", "0.7–0.8", "0.8–0.9", "≥ 0.9"]),
        "Real slots (of 37)": pd.cut(p.n_real, [0, 16, 21, 26, 31, 38], right=False,
                                     labels=["≤ 15", "16–20", "21–25", "26–30", "31–37"]),
        "Year": p.year, "Tile": p.tile_group, "Parish": p.parish,
        "Label vs the year before": np.select([p.prev == "none", p.prev == p.y], ["first year", "unchanged"], "changed"),
        "One-year switch (C2)": np.where(p.one_year_switch, "switch year", "other"),
        "Pixels used": np.where(p.n_inner == 0, "edge pixels only", "inner pixels"),
    }
    for name, by in bands.items():
        by = by.rename(name) if isinstance(by, pd.Series) else pd.Series(by, index=p.index, name=name)  # keeps band order
        print(f"## By {name.lower()}\n\n" + md(table(p, by)) + "\n")
    # Small fields are also less pure (more edge mixing); repeat the size bands on purity >= 0.9 only
    hi = p.purity >= 0.9
    print("## By field size, purity ≥ 0.9 only\n\n" + md(table(p[hi], bands["Field size (ha)"][hi].rename("Field size (ha)"))) + "\n")
    small = p[ha < 2]
    sm = EV.block_bootstrap(small, keys=("macro_f1", "cane_f1", "accuracy"))
    print(f"## Fields under 2 ha ({len(small):,} field-years, {small.field_id.nunique():,} fields)\n")
    for k, v in sm.items():
        print(f"- {k}: {v[0]:.3f} [{v[1]:.3f}, {v[2]:.3f}]")
    print(f"- under 1 ha: {(ha < 1).sum()} field-years ({p.field_id[ha < 1].nunique()} fields)")


if __name__ == "__main__":
    main(*sys.argv[1:])
