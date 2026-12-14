"""Unit tests for scoring and the training helpers (no network, made-up tables)."""
import numpy as np
import pandas as pd

from agrimon import evaluate as EV
from agrimon import loader as L
from agrimon import train as TR


def preds(y, pred, blocks):
    n = len(y)
    return pd.DataFrame({"field_id": range(n), "year": 2023, "y": y, "pred": pred, "block_id": blocks,
                         "area_acres": [1.0] * n, "purity": [0.9] * n, "fold": [0] * n})


def test_metrics_cane_and_no_other():
    p = preds(["sugarcane", "sugarcane", "rice", "other"], ["sugarcane", "rice", "rice", "sugarcane"], list("abcd"))
    m = EV.metrics(p)
    assert np.isclose(m["cane_f1"], 2 * 0.5 * 0.5 / 1.0)        # precision 1/2, recall 1/2
    assert m["accuracy"] == 0.5 and m["f1_other"] == 0.0
    # 'other' is excluded from macro_f1_no_other, so it is higher than the 8-class value
    assert m["macro_f1_no_other"] > m["macro_f1"]


def test_block_bootstrap_and_paired_difference():
    y = ["sugarcane"] * 6 + ["rice"] * 6
    blocks = list("aabbccddeeff")
    good, bad = preds(y, y, blocks), preds(y, ["sugarcane"] * 12, blocks)
    ci = EV.block_bootstrap(good, n_boot=50)
    assert ci["accuracy"] == (1.0, 1.0, 1.0)
    d, lo, _hi = EV.paired_difference(good, bad, n_boot=50)
    assert d > 0 and lo > 0


def test_feature_matrix_shapes():
    t = pd.DataFrame({f"{f}_s{s:02d}": np.random.default_rng(0).random(4) for f in L.FEATURES for s in range(1, 38)})
    for s in range(1, 38):
        t[f"real_s{s:02d}"] = 1
    assert TR.feature_matrix(t, "raw").shape == (4, 481 + 37)
    assert TR.feature_matrix(t, "series").shape == (4, 13, 37)
    assert TR.feature_matrix(t, "phenology").shape == (4, 6)
    assert TR.feature_matrix(t, "raw+tf").shape[1] > 481 + 37 + 300


def test_confusion_scores_match_metrics():
    rng = np.random.default_rng(3)
    y = rng.choice(EV.CLASSES, 300)
    pred = np.where(rng.random(300) < 0.7, y, rng.choice(EV.CLASSES, 300))
    p = preds(list(y), list(pred), list(rng.choice(list("abcdefgh"), 300)))
    cm = EV.block_confusion(p, np.unique(p.block_id)).sum(0)
    s, m = EV.scores_from_confusion(cm), EV.metrics(p)
    for k in ("macro_f1", "macro_f1_no_other", "cane_f1", "accuracy"):
        assert np.isclose(s[k], m[k]), k
