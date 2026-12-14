"""Calibration of class probabilities (experiment E5, protocol section 6).

A model is calibrated if, among the field-years it gives probability 0.8, about 80 % are right.
- reliability(): the predicted-class probability (confidence) in 10 bins against the share correct.
- ece(): expected calibration error, the bin-size-weighted gap between confidence and share correct.
- brier(): mean squared distance between the probability vector and the true class (0 = perfect, lower
  is better), over all 8 classes.
- Isotonic calibration: per class, a step function mapping raw probability to observed frequency, fitted
  one-against-rest on the inner-fold predictions (never on test rows), then the 8 calibrated values are
  rescaled to sum to 1. The inner-fold model was trained on 3 folds and the test model on 4, so the fitted
  map is an approximation; for LightGBM the inner fold also served for early stopping.
"""
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

from agrimon.evaluate import CLASSES


def proba(p):
    """(rows x 8) probability array in CLASSES order (a class the model never saw gets 0)."""
    return np.stack([p[f"p_{c}"].to_numpy("float64") if f"p_{c}" in p else np.zeros(len(p)) for c in CLASSES], 1)


def onehot(p):
    """(rows x 8) indicator of the true class."""
    return (p.y.astype(str).to_numpy()[:, None] == np.array(CLASSES)[None, :]).astype(float)


def brier(P, Y):
    """Multiclass Brier score: mean over rows of the summed squared differences."""
    return float(((P - Y) ** 2).sum(1).mean())


def reliability(P, Y, bins=10):
    """Per confidence bin: rows, mean confidence and share correct (predicted class = highest probability)."""
    conf, correct = P.max(1), Y[np.arange(len(Y)), P.argmax(1)] == 1
    b = np.minimum((conf * bins).astype(int), bins - 1)
    t = pd.DataFrame({"bin": b, "conf": conf, "correct": correct})
    out = t.groupby("bin").agg(n=("conf", "size"), confidence=("conf", "mean"), accuracy=("correct", "mean"))
    out.index = [f"{i / bins:.1f}-{(i + 1) / bins:.1f}" for i in out.index]
    return out


def ece(P, Y, bins=10):
    """Expected calibration error: sum over bins of (bin share of rows) x |confidence - share correct|."""
    r = reliability(P, Y, bins)
    return float((r.n / r.n.sum() * (r.confidence - r.accuracy).abs()).sum())


def fit_isotonic(P_inner, Y_inner):
    """One isotonic map per class, fitted on inner-fold predictions."""
    return [IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip").fit(P_inner[:, j], Y_inner[:, j])
            for j in range(P_inner.shape[1])]


def apply_isotonic(maps, P):
    """Calibrated probabilities, rescaled to sum to 1 (rows where every map gives 0 keep the raw values)."""
    Q = np.stack([m.predict(P[:, j]) for j, m in enumerate(maps)], 1)
    s = Q.sum(1, keepdims=True)
    return np.where(s > 0, Q / np.where(s > 0, s, 1), P)
