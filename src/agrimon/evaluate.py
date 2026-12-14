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


def block_confusion(p, blocks):
    """Confusion matrices per block (len(blocks) x 8 x 8; rows = true class, columns = prediction)."""
    k = {c: i for i, c in enumerate(CLASSES)}
    b = pd.Index(blocks).get_indexer(p.block_id)
    cm = np.zeros((len(blocks), len(CLASSES), len(CLASSES)), dtype=np.int64)
    np.add.at(cm, (b, p.y.astype(str).map(k).values, p.pred.astype(str).map(k).values), 1)
    return cm


def scores_from_confusion(cm):
    """Headline scores from confusion matrices (..., 8, 8); same definitions as metrics()."""
    tp = np.diagonal(cm, axis1=-2, axis2=-1).astype(float)
    fp, fn = cm.sum(-2) - tp, cm.sum(-1) - tp
    den = 2 * tp + fp + fn
    f1 = np.divide(2 * tp, den, out=np.zeros_like(tp), where=den > 0)   # 0 for a class with no rows (zero_division=0)
    other = CLASSES.index("other")
    return {"macro_f1": f1.mean(-1), "macro_f1_no_other": np.delete(f1, other, -1).mean(-1),
            "cane_f1": f1[..., CLASSES.index(CANE)],
            "accuracy": tp.sum(-1) / cm.sum((-2, -1))}


def _resample_weights(n_blocks, n_boot, seed):
    """How often each block is drawn in each of n_boot resamples of whole blocks with replacement."""
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, n_blocks, (n_boot, n_blocks))
    w = np.zeros((n_boot, n_blocks), dtype=np.int64)
    np.add.at(w, (np.arange(n_boot)[:, None], pick), 1)
    return w


def block_bootstrap(p, keys=("macro_f1", "macro_f1_no_other", "cane_f1", "accuracy"), n_boot=1000, seed=0):
    """Point value and 95 % block-bootstrap interval of each key.

    A resample of whole blocks is the sum of those blocks' confusion matrices, so each resample costs one
    matrix product instead of rescoring tens of thousands of rows (cane F1 here is the sugarcane class F1,
    which equals cane vs non-cane F1)."""
    point = metrics(p)
    blocks = np.unique(p.block_id)
    cm = block_confusion(p, blocks)
    boot = np.einsum("rb,bij->rij", _resample_weights(len(blocks), n_boot, seed), cm)
    s = scores_from_confusion(boot)
    return {k: (point[k], *np.percentile(s[k], [2.5, 97.5])) for k in keys}


def paired_difference(pa, pb, key="macro_f1", n_boot=1000, seed=0):
    """key(A) - key(B) on the rows both tables share, with a 95 % block-bootstrap interval (same resamples)."""
    m = pa.merge(pb[["field_id", "year", "pred"]], on=["field_id", "year"], suffixes=("", "_b"))
    a, b = m.drop(columns="pred_b"), m.drop(columns="pred").rename(columns={"pred_b": "pred"})
    blocks = np.unique(m.block_id)
    w = _resample_weights(len(blocks), n_boot, seed)
    sa = scores_from_confusion(np.einsum("rb,bij->rij", w, block_confusion(a, blocks)))[key]
    sb = scores_from_confusion(np.einsum("rb,bij->rij", w, block_confusion(b, blocks)))[key]
    return metrics(a)[key] - metrics(b)[key], *np.percentile(sa - sb, [2.5, 97.5])


def per_fold(p):
    """Headline scores per outer fold, and their mean and standard deviation."""
    rows = {f: {k: v for k, v in metrics(g).items() if not k.startswith(("f1_", "precision_", "recall_", "support_"))}
            for f, g in p.groupby("fold")}
    t = pd.DataFrame(rows).T
    return t, t.mean(), t.std()
