"""E5 report: are the class probabilities trustworthy? (protocol section 6, E5)

Before calibration: reliability table, expected calibration error (ECE) and Brier score of the pooled
out-of-fold E1 predictions. After calibration (needs inner_predictions.parquet, written by runs from
2026-12-14 on): isotonic maps fitted per turn on that turn's inner-fold predictions, applied to the same
turn's test predictions. The model's predicted class can change after calibration, so macro F1 is shown too.

Run on the laptop:  python notebooks/results/e5_calibration.py [tag ...]   (default: e1 and e5)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from agrimon import calibrate as CA
from agrimon import evaluate as EV

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "data/results"
TABLE = "slots_e20_c50_d10_fill_jan"


def md(df, digits=3):
    df = df.round(digits).reset_index()
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    return head + "\n" + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in df.itertuples(index=False))


def scores(p, P):
    Y = CA.onehot(p)
    q = p.assign(pred=np.array(EV.CLASSES)[P.argmax(1)])
    return {"ECE": CA.ece(P, Y), "Brier": CA.brier(P, Y), "macro F1": EV.metrics(q)["macro_f1"]}


def main(tags=("e1", "e5")):
    rows, rel = {}, {}
    for tag in tags:
        for model in ("rf", "lgbm"):
            d = RES / f"{tag}_{model}_raw_{TABLE}"
            if not (d / "predictions.parquet").exists():
                continue
            p = pd.read_parquet(d / "predictions.parquet")
            P = CA.proba(p)
            rows[f"{tag} {model} raw"] = scores(p, P)
            rel[f"{tag} {model}"] = CA.reliability(P, CA.onehot(p))
            if (d / "inner_predictions.parquet").exists():
                inner = pd.read_parquet(d / "inner_predictions.parquet")
                Q = np.zeros_like(P)
                for turn, idx in p.groupby("turn").indices.items():
                    i = inner[inner.turn == turn]
                    Q[idx] = CA.apply_isotonic(CA.fit_isotonic(CA.proba(i), CA.onehot(i)), P[idx])
                rows[f"{tag} {model} isotonic"] = scores(p, Q)
                rel[f"{tag} {model} isotonic"] = CA.reliability(Q, CA.onehot(p))
    print("# E5 calibration\n\n## Scores (lower ECE and Brier = better)\n\n" + md(pd.DataFrame(rows).T) + "\n")
    for k, r in rel.items():
        print(f"## Reliability: {k}\n\n" + md(r) + "\n")


if __name__ == "__main__":
    main(tuple(sys.argv[1:]) or ("e1", "e5"))
