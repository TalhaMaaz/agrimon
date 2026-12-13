"""E1 report: scores of every finished e1 run, the primary comparison, per-class F1 and a confusion matrix.

Protocol 5 and 6: pooled out-of-fold predictions, 95 % block-bootstrap intervals (1,000 resamples of the
10 km blocks), per-fold mean and spread, and the one primary comparison named in advance: the tree model
(Random Forest or LightGBM, raw slots) with the higher mean inner-fold macro F1, against the phenology rule
and against logistic regression. Everything else is exploratory.

Run where data/results is (lab PC):  python notebooks/results/e1_report.py
Prints Markdown tables and writes docs/research/figures/e1_*.png.
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from agrimon import evaluate as EV

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "data/results"
FIG = ROOT / "docs/research/figures"
BLUE, BLUE_DARK, INK, INK2, GRID = "#2370cd", "#1757ac", "#191919", "#666666", "#e5e5e5"
ORDER = ["majority", "phenology", "logreg", "rf", "lgbm", "rf_tf", "lgbm_tf", "minirocket", "pixel_rf"]
NAMES = {"majority": "Majority class", "phenology": "Phenology rule", "logreg": "Logistic regression",
         "rf": "Random Forest", "lgbm": "LightGBM", "rf_tf": "Random Forest + time features",
         "lgbm_tf": "LightGBM + time features", "minirocket": "MiniRocket", "pixel_rf": "Pixel Random Forest"}


def md(df, digits=3):
    """DataFrame as a Markdown table."""
    df = df.round(digits).reset_index()
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    return head + "\n" + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False))


def load_runs(tag="e1"):
    """{short name: predictions} for every finished run of the main table."""
    runs = {}
    for d in sorted(RES.glob(f"{tag}_*_slots_e20_c50_d10_fill_jan")):
        info = json.loads((d / "run.json").read_text())
        key = info["model"] + ("_tf" if info["features"] == "raw+tf" else "")
        runs[key] = pd.read_parquet(d / "predictions.parquet")
    return {k: runs[k] for k in ORDER if k in runs}


def fmt(v):
    return f"{v[0]:.3f} [{v[1]:.3f}, {v[2]:.3f}]"


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    runs = load_runs()
    rows, ci_all = {}, {}
    for k, p in runs.items():
        b = EV.block_bootstrap(p)
        c = EV.block_bootstrap(EV.views(p)["clean"], keys=("macro_f1",))
        _, mean, sd = EV.per_fold(p)
        ci_all[k] = b
        rows[NAMES[k]] = {"macro F1 (all)": fmt(b["macro_f1"]), "macro F1 (clean)": fmt(c["macro_f1"]),
                          "macro F1 without other": fmt(b["macro_f1_no_other"]), "cane F1": fmt(b["cane_f1"]),
                          "accuracy": fmt(b["accuracy"]),
                          "fold mean ± sd": f"{mean['macro_f1']:.3f} ± {sd['macro_f1']:.3f}",
                          "inner F1 (tuning)": f"{p.groupby('fold').inner_macro_f1.first().mean():.3f}"}
    print("## E1 scores (pooled out-of-fold, 95 % block-bootstrap intervals)\n")
    print(md(pd.DataFrame(rows).T))

    trees = {k: runs[k].groupby("fold").inner_macro_f1.first().mean() for k in ("rf", "lgbm") if k in runs}
    if trees and "phenology" in runs and "logreg" in runs:
        primary = max(trees, key=trees.get)
        print(f"\n## Primary comparison (named in advance)\n\nPrimary tree model by mean inner-fold macro F1: "
              f"**{NAMES[primary]}** ({', '.join(f'{NAMES[k]} {v:.3f}' for k, v in trees.items())}).\n")
        for other in ("phenology", "logreg"):
            d = EV.paired_difference(runs[primary], runs[other])
            print(f"- {NAMES[primary]} − {NAMES[other]}: macro F1 difference {d[0]:+.3f} "
                  f"[{d[1]:+.3f}, {d[2]:+.3f}] → {'real' if d[1] > 0 or d[2] < 0 else 'not distinguishable'}")
        print("\n(All other comparisons are exploratory.)")
        p = runs[primary]
        cm = pd.crosstab(p.y.astype(str), p.pred.astype(str)).reindex(index=EV.CLASSES, columns=EV.CLASSES, fill_value=0)
        print(f"\n## Confusion matrix, {NAMES[primary]} (rows: CDL label, columns: prediction)\n")
        print(md(cm, 0))

    per_class = pd.DataFrame({NAMES[k]: {c: EV.metrics(p)[f"f1_{c}"] for c in EV.CLASSES} for k, p in runs.items()})
    print("\n## Per-class F1 (pooled out-of-fold, all test rows)\n")
    print(md(per_class))

    fig, ax = plt.subplots(figsize=(7.5, 0.45 * len(ci_all) + 1.2))
    ks = list(ci_all)[::-1]
    for i, k in enumerate(ks):
        v = ci_all[k]["macro_f1"]
        ax.plot([v[1], v[2]], [i, i], color=BLUE, linewidth=2)
        ax.plot(v[0], i, "o", color=BLUE_DARK, markersize=8)
        ax.text(v[2] + 0.01, i, f"{v[0]:.3f}", va="center", color=INK, fontsize=8.5)
    ax.set_yticks(range(len(ks)), [NAMES[k] for k in ks], color=INK, fontsize=9)
    ax.set_xlim(0, 1)
    ax.set_xlabel("macro F1, 8 classes (dot: pooled value; line: 95 % block-bootstrap interval)", color=INK2, fontsize=8.5)
    ax.set_title("E1: spatial-block cross-validation, 10 km blocks, 5 folds", color=INK, fontsize=10, loc="left")
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, colors=INK2)
    fig.tight_layout()
    fig.savefig(FIG / "e1_macro_f1.png", dpi=160, facecolor="white")


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
