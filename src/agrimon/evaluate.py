"""Scores for Module A predictions (experiment protocol, section 5).

All functions take a predictions table with one row per test field-year: y (true class), pred, block_id,
area_acres, purity, and optionally fold. Every field-year is predicted once, by the model whose outer
training folds did not contain its block (pooled out-of-fold predictions).

- metrics(): macro F1 over the 8 classes, macro F1 without 'other', cane vs non-cane F1, overall accuracy
  per field and weighted by acres, and per-class F1/precision/recall.
- block_bootstrap(): 95 % intervals by resampling whole spatial blocks (test fields are spatially
  correlated, so resampling single fields would make the intervals too narrow).
- paired_difference(): the macro F1 difference of two models on the same rows, with a block-bootstrap
  interval from the same resamples; a difference counts as real if the interval excludes 0.
"""
import itertools

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, precision_recall_fscore_support

CLASSES = ["sugarcane", "soybeans", "fallow", "pasture", "aquaculture", "corn", "rice", "other"]
CANE = "sugarcane"


def metrics(p):
    """Headline scores and per-class scores of one predictions table."""
    y, yhat = p.y.astype(str).values, p.pred.astype(str).values
    no_other = [c for c in CLASSES if c != "other"]
    out = {
        "n": len(p),
        "macro_f1": f1_score(y, yhat, labels=CLASSES, average="macro", zero_division=0),
        "macro_f1_no_other": f1_score(y, yhat, labels=no_other, average="macro", zero_division=0),
        "cane_f1": f1_score(y == CANE, yhat == CANE, zero_division=0),
        "accuracy": float((y == yhat).mean()),
        "accuracy_acres": float(np.average(y == yhat, weights=p.area_acres.values)),
    }
    prec, rec, f1, sup = precision_recall_fscore_support(y, yhat, labels=CLASSES, zero_division=0)
    for i, c in enumerate(CLASSES):
        out.update({f"f1_{c}": f1[i], f"precision_{c}": prec[i], f"recall_{c}": rec[i], f"support_{c}": int(sup[i])})
    return out


def views(p, purity_min=0.7, bands=(0.6, 0.8)):
    """The test views of protocol 5.3: all, clean (purity >= purity_min) and purity bands."""
    v = {"all": p, "clean": p[p.purity >= purity_min]}
    edges = [-np.inf, *bands, np.inf]
    for lo, hi in itertools.pairwise(edges):
        v[f"purity_{lo:g}_{hi:g}"] = p[(p.purity >= lo) & (p.purity < hi)]
    return v


def _block_resamples(blocks, n_boot, seed):
    """Row indices of n_boot resamples, each drawing whole blocks with replacement."""
    rng = np.random.default_rng(seed)
    ub, inv = np.unique(blocks, return_inverse=True)
    rows = [np.nonzero(inv == b)[0] for b in range(len(ub))]
    for _ in range(n_boot):
        pick = rng.integers(0, len(ub), len(ub))
        yield np.concatenate([rows[b] for b in pick])


def block_bootstrap(p, keys=("macro_f1", "macro_f1_no_other", "cane_f1", "accuracy"), n_boot=1000, seed=0):
    """Point value and 95 % block-bootstrap interval of each key."""
    point = metrics(p)
    draws = {k: [] for k in keys}
    for idx in _block_resamples(p.block_id.values, n_boot, seed):
        m = metrics(p.iloc[idx])
        for k in keys:
            draws[k].append(m[k])
    return {k: (point[k], *np.percentile(draws[k], [2.5, 97.5])) for k in keys}


def paired_difference(pa, pb, key="macro_f1", n_boot=1000, seed=0):
    """key(A) - key(B) on the rows both tables share, with a 95 % block-bootstrap interval."""
    m = pa.merge(pb[["field_id", "year", "pred"]], on=["field_id", "year"], suffixes=("", "_b"))
    a, b = m.drop(columns="pred_b"), m.drop(columns="pred").rename(columns={"pred_b": "pred"})
    diffs = [metrics(a.iloc[i])[key] - metrics(b.iloc[i])[key] for i in _block_resamples(m.block_id.values, n_boot, seed)]
    return metrics(a)[key] - metrics(b)[key], *np.percentile(diffs, [2.5, 97.5])


def per_fold(p):
    """Headline scores per outer fold, and their mean and standard deviation."""
    rows = {f: {k: v for k, v in metrics(g).items() if not k.startswith(("f1_", "precision_", "recall_", "support_"))}
            for f, g in p.groupby("fold")}
    t = pd.DataFrame(rows).T
    return t, t.mean(), t.std()
