"""Module A baselines: spatial-block cross-validation with tuning on an inner fold (protocol 3.2, 4, 6).

For each outer test fold k (5 folds of 10 km blocks):
  1. inner fold = (k + 1) mod 5; tuning trains on the other 3 folds and scores macro F1 on the inner fold;
  2. the best configuration is refitted on all 4 non-test folds;
  3. it predicts every field-year of fold k that has features (test rows are not purity-filtered).
Training and tuning rows are the clean ones (train_ok: purity >= 0.7). The test fold is never used for
any choice. Each model gets the same tuning budget (20 random configurations, seeded).

Run on the lab PC:  python -m agrimon.train --models rf lgbm --features raw
Output: data/results/<run>/ with predictions.parquet (one row per test field-year, with class
probabilities), tuning.csv and run.json.
"""
import argparse
import json
import logging
import os
import re
import socket
import time
from pathlib import Path

import numpy as np
import pandas as pd

from agrimon import config
from agrimon import features as FT
from agrimon.evaluate import CLASSES

log = logging.getLogger("agrimon.train")
N_CONFIGS = 20


# ---------------------------------------------------------------- feature sets

def feature_matrix(t, kind):
    """Model input columns: 'raw' = slot values + real-slot masks; 'raw+tf' = raw + time features;
    'phenology' = the 6 NDVI phenology measures; 'series' = (rows, 13, slots) array for MiniRocket."""
    vals = [c for c in t.columns if re.search(r"_s\d\d$", c) and not c.startswith("real_")]
    masks = [c for c in t.columns if c.startswith("real_s")]
    if kind == "raw":
        return t[vals + masks].to_numpy("float32")
    if kind == "raw+tf":
        return np.hstack([t[vals + masks].to_numpy("float32"), FT.time_features(t).to_numpy("float32")])
    if kind == "phenology":
        return FT.phenology(t).to_numpy("float32")
    if kind == "series":
        from agrimon.loader import FEATURES
        return np.stack([FT.series(t, f) for f in FEATURES], axis=1)
    raise ValueError(kind)


# ---------------------------------------------------------------- models

class MiniRocketRidge:
    """MiniRocket features (aeon) on per-channel standardised series, then a ridge classifier.

    Channels are standardised with the training rows' mean and spread, because bands (0-10000) and indices
    (-1-1) differ in scale. Balanced class weights as for the other models.
    """

    def __init__(self, alpha=1.0, seed=0):
        self.alpha, self.seed = alpha, seed

    def _scale(self, X):
        return ((X - self.mu) / self.sd).astype("float32")

    def fit(self, X, y):
        from aeon.transformations.collection.convolution_based import MiniRocket
        from sklearn.linear_model import RidgeClassifier
        from sklearn.preprocessing import StandardScaler
        self.mu, self.sd = X.mean((0, 2), keepdims=True), X.std((0, 2), keepdims=True) + 1e-6
        self.mr = MiniRocket(random_state=self.seed).fit(self._scale(X))
        Z = self.mr.transform(self._scale(X))
        self.sc = StandardScaler().fit(Z)
        self.clf = RidgeClassifier(alpha=self.alpha, class_weight="balanced").fit(self.sc.transform(Z), y)
        self.classes_ = self.clf.classes_
        return self

    def decision(self, X):
        return self.clf.decision_function(self.sc.transform(self.mr.transform(self._scale(X))))

    def predict(self, X):
        return self.classes_[self.decision(X).argmax(1)]

    def predict_proba(self, X):
        d = self.decision(X)                                   # softmax of ridge scores: a ranking, not calibrated
        e = np.exp(d - d.max(1, keepdims=True))
        return e / e.sum(1, keepdims=True)


def sample_config(name, rng):
    """One random configuration for model `name`."""
    if name == "logreg":
        return {"C": float(10 ** rng.uniform(-3, 2))}
    if name == "rf":
        return {"min_samples_leaf": int(rng.choice([1, 2, 5, 10, 20])), "max_depth": rng.choice([None, 20, 30, 40])}
    if name == "lgbm":
        # learning rate 0.05-0.2: lower rates needed thousands of rounds x 8 classes per fit (too slow on 8 cores)
        return {"num_leaves": int(rng.integers(15, 128)), "learning_rate": float(10 ** rng.uniform(-1.3, -0.7)),
                "min_child_samples": int(rng.integers(10, 201))}
    if name == "minirocket":
        return {"alpha": float(10 ** rng.uniform(-1, 4))}
    return {}


def make_model(name, cfg, seed, tuning=False):
    """An unfitted model. Random Forest uses 200 trees while tuning and 500 for the final fit (cost)."""
    if name == "majority":
        from sklearn.dummy import DummyClassifier
        return DummyClassifier(strategy="most_frequent")
    if name == "phenology":
        from sklearn.tree import DecisionTreeClassifier
        return DecisionTreeClassifier(max_depth=3, class_weight="balanced", random_state=seed)
    if name == "logreg":
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
        return make_pipeline(StandardScaler(), LogisticRegression(C=cfg["C"], class_weight="balanced",
                                                                  max_iter=1000, random_state=seed))
    if name == "rf":
        from sklearn.ensemble import RandomForestClassifier
        return RandomForestClassifier(n_estimators=200 if tuning else 500, max_features="sqrt",
                                      class_weight="balanced", n_jobs=-1, random_state=seed, **cfg)
    if name == "lgbm":
        import lightgbm as lgb
        return lgb.LGBMClassifier(n_estimators=cfg.get("n_estimators", 1500), class_weight="balanced",
                                  subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=seed,
                                  n_jobs=8, verbose=-1, **{k: v for k, v in cfg.items() if k != "n_estimators"})
    if name == "minirocket":
        return MiniRocketRidge(alpha=cfg["alpha"], seed=seed)
    raise ValueError(name)


def fit(name, model, X, y, Xval=None, yval=None):
    """Fit; LightGBM stops early on the validation rows when they are given."""
    if name == "lgbm" and Xval is not None:
        import lightgbm as lgb
        model.fit(X, y, eval_set=[(Xval, yval)], callbacks=[lgb.early_stopping(50, verbose=False)])
    else:
        model.fit(X, y)
    return model


# ---------------------------------------------------------------- cross-validation

def run_cv(t, name, kind, seed=0, k=5):
    """Pooled out-of-fold predictions and the tuning log of one model on one feature set."""
    from sklearn.metrics import f1_score
    X = feature_matrix(t, kind)
    y = t.crop_class.astype(str).values
    fold, ok = t.fold.values, t.train_ok.values
    preds, tuning = [], []
    for f in range(k):
        inner = (f + 1) % k
        tr_in = ok & (fold != f) & (fold != inner)
        val = ok & (fold == inner)
        rng = np.random.default_rng(seed * 100 + f)
        configs = [sample_config(name, rng) for _ in range(N_CONFIGS)] if name in ("logreg", "rf", "lgbm", "minirocket") else [{}]
        best, best_score = None, -1.0
        for i, c in enumerate(configs):
            t0 = time.time()
            m = fit(name, make_model(name, c, seed, tuning=True), X[tr_in], y[tr_in], X[val], y[val])
            s = f1_score(y[val], m.predict(X[val]), labels=CLASSES, average="macro", zero_division=0)
            if name == "lgbm":
                c = {**c, "n_estimators": int(m.best_iteration_ or m.n_estimators)}
            tuning.append({"fold": f, "config": json.dumps(c, default=str), "inner_macro_f1": s, "seconds": time.time() - t0})
            log.info("%s fold %d config %d/%d: inner macro F1 %.3f, %.0f s", name, f, i + 1, len(configs), s, time.time() - t0)
            if s > best_score:
                best, best_score = c, s
        tr = ok & (fold != f)
        m = fit(name, make_model(name, best, seed), X[tr], y[tr])
        te = (fold == f) & t.has_features.values
        proba = m.predict_proba(X[te])
        p = t.loc[te, ["field_id", "year", "fold", "block_id", "parish", "tile_group", "area_acres", "purity",
                       "crop_class", "one_year_switch", "short_cane_run", "n_real"]].rename(columns={"crop_class": "y"})
        p["pred"] = m.predict(X[te])
        for j, c in enumerate(m.classes_):
            p[f"p_{c}"] = proba[:, j].astype("float32")
        p["inner_macro_f1"] = best_score
        preds.append(p)
        log.info("%s/%s fold %d: inner macro F1 %.3f with %s", name, kind, f, best_score, best)
    return pd.concat(preds, ignore_index=True), pd.DataFrame(tuning)


def run_cv_pixels(t, px, seed=0, k=5, max_samples=0.2):
    """Pixel Random Forest: trained on single pixels carrying their field's label, then each test field-year
    takes the majority vote of its pixels (probabilities: the mean over its pixels).

    Same folds, clean rows, inner-fold tuning and budget (20 configurations) as the field-level Random Forest.
    Each tree sees a random 20 % of the pixel rows (max_samples), and tuning fits use 100 trees, because
    there are about 20 times more rows than field-years; inner-fold scores are field-level (after the vote).
    """
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import f1_score
    meta = t[["field_id", "year", "fold", "train_ok", "has_features", "crop_class"]]
    px = px.merge(meta, on=["field_id", "year"], how="inner")
    X = feature_matrix(px, "raw")
    y = px.crop_class.astype(str).values
    fold, ok = px.fold.values, px.train_ok.values
    fy = px[["field_id", "year"]]

    def vote(m, rows):
        proba = m.predict_proba(X[rows])
        d = pd.DataFrame(proba, columns=m.classes_)
        d[["field_id", "year"]] = fy[rows].values
        mean = d.groupby(["field_id", "year"]).mean()
        votes = (pd.Series(m.classes_[proba.argmax(1)]).groupby([d.field_id, d.year]).agg(lambda v: v.value_counts().index[0]))
        return mean, votes.rename("pred")

    preds, tuning = [], []
    for f in range(k):
        inner = (f + 1) % k
        tr_in, val = ok & (fold != f) & (fold != inner), ok & (fold == inner)
        yv = px[val].groupby(["field_id", "year"]).crop_class.first().astype(str)
        rng = np.random.default_rng(seed * 100 + f)
        best, best_score = None, -1.0
        for _ in range(N_CONFIGS):
            c = sample_config("rf", rng)
            t0 = time.time()
            m = RandomForestClassifier(n_estimators=100, max_features="sqrt", class_weight="balanced", n_jobs=-1,
                                       random_state=seed, max_samples=max_samples, **c).fit(X[tr_in], y[tr_in])
            _, votes = vote(m, val)
            sc = f1_score(yv, votes.reindex(yv.index), labels=CLASSES, average="macro", zero_division=0)
            tuning.append({"fold": f, "config": json.dumps(c, default=str), "inner_macro_f1": sc, "seconds": time.time() - t0})
            if sc > best_score:
                best, best_score = c, sc
        tr = ok & (fold != f)
        m = RandomForestClassifier(n_estimators=500, max_features="sqrt", class_weight="balanced", n_jobs=-1,
                                   random_state=seed, max_samples=max_samples, **best).fit(X[tr], y[tr])
        te = (fold == f) & px.has_features.values
        mean, votes = vote(m, te)
        p = t.set_index(["field_id", "year"]).loc[votes.index, ["fold", "block_id", "parish", "tile_group", "area_acres",
                                                                 "purity", "crop_class", "one_year_switch",
                                                                 "short_cane_run", "n_real"]].rename(columns={"crop_class": "y"})
        p["pred"] = votes.values
        for c in m.classes_:
            p[f"p_{c}"] = mean[c].values.astype("float32")
        p["inner_macro_f1"] = best_score
        preds.append(p.reset_index())
        log.info("pixel_rf fold %d: inner macro F1 %.3f with %s", f, best_score, best)
    return pd.concat(preds, ignore_index=True), pd.DataFrame(tuning)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/features.yaml")
    ap.add_argument("--table", default="slots_e20_c50_d10_fill_jan")
    ap.add_argument("--models", nargs="+", default=["majority", "phenology", "logreg", "rf", "lgbm"])
    ap.add_argument("--features", default="raw")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--tag", default="e1")
    a = ap.parse_args(argv)
    config.fix_proj()
    cfg = config.load(a.config)
    out = Path(cfg["out_dir"]).parent.parent / "results"     # data/results: local, never committed
    out.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler(out / "train.log")])
    t = pd.read_parquet(Path(cfg["out_dir"]) / "features" / f"{a.table}.parquet")
    for name in a.models:
        kind = {"phenology": "phenology", "minirocket": "series", "pixel_rf": "pixels"}.get(name, a.features)
        run = out / f"{a.tag}_{name}_{kind.replace('+', '_')}_{a.table}"
        if (run / "predictions.parquet").exists():
            log.info("%s exists, skipped", run.name)
            continue
        t0 = time.time()
        if name == "pixel_rf":
            px = pd.concat([pd.read_parquet(f) for f in sorted(
                (Path(cfg["out_dir"]) / "features" / "pixel_slots_e20_n20").glob("*.parquet"))], ignore_index=True)
            px = px.rename(columns={"season": "year"}) if "season" in px.columns else px
            preds, tuning = run_cv_pixels(t, px, a.seed)
        else:
            preds, tuning = run_cv(t, name, kind, a.seed)
        run.mkdir(parents=True, exist_ok=True)
        preds.to_parquet(run / "predictions.parquet", index=False)
        tuning.to_csv(run / "tuning.csv", index=False)
        (run / "run.json").write_text(json.dumps({"model": name, "features": kind, "table": a.table, "seed": a.seed,
                                                  "host": socket.gethostname(), "cpus": os.cpu_count(),
                                                  "minutes": round((time.time() - t0) / 60, 1)}, indent=1))
        log.info("%s done in %.1f min", run.name, (time.time() - t0) / 60)


if __name__ == "__main__":
    main()
