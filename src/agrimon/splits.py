"""Spatial blocks and cross-validation folds for Module A (experiment protocol, section 3).

Each field goes to the square block (default 10 km) that holds its centroid; all 8 years of a field share
its block, so a field never appears in both training and test. Whole blocks are grouped into K folds so
that every fold holds a similar share of every class. Block size evidence: label similarity between fields
falls with distance and levels off from about 7.5 km (docs/research/literature_round3.md, section 6).

The fold file is saved once and reused by every model and every cleaning variant, so all models see
identical folds. Inner (tuning) fold for outer test fold k: fold (k + 1) mod K.

Run: python -m agrimon.splits   (writes splits/blocks_<size>km.parquet next to the v1 tables)
"""
import argparse
import logging
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from agrimon import config

log = logging.getLogger("agrimon.splits")


def block_of(x, y, size_m):
    """Block id 'col_row' of the size_m x size_m square (UTM metres, grid anchored at 0) holding (x, y)."""
    return (pd.Series(np.floor(x / size_m).astype(int)).astype(str) + "_"
            + pd.Series(np.floor(y / size_m).astype(int)).astype(str)).values


def imbalance(counts, folds, k):
    """Largest relative deviation of any (fold, class) count from its target (class total / k).

    counts: blocks x classes array of field-year counts; folds: fold of each block. Rare classes weigh as
    much as common ones because each deviation is divided by that class's target.
    """
    target = counts.sum(0) / k
    per_fold = np.stack([counts[folds == f].sum(0) for f in range(k)])
    return float(np.max(np.abs(per_fold - target) / np.maximum(target, 1)))


def assign_folds(counts, k=5, seed=0, tries=500):
    """Fold per block: greedy class-balanced assignment, best of `tries` randomised orders.

    Each try visits blocks largest first, with a random jitter so that tries differ, and puts each block in
    the fold where the summed squared relative deviation from the per-class target grows least.
    """
    rng = np.random.default_rng(seed)
    target = np.maximum(counts.sum(0) / k, 1)
    size = counts.sum(1)
    best, best_score = None, np.inf
    for _ in range(tries):
        order = np.argsort(-(size * rng.uniform(0.7, 1.3, len(size))))
        acc = np.zeros((k, counts.shape[1]))
        folds = np.empty(len(size), dtype=int)
        for b in order:
            cost = (((acc + counts[b]) / target - 1) ** 2).sum(1) - ((acc / target - 1) ** 2).sum(1)
            f = int(np.argmin(cost))
            folds[b] = f
            acc[f] += counts[b]
        score = imbalance(counts, folds, k)
        if score < best_score:
            best, best_score = folds.copy(), score
    return best, best_score


def make(outlines, labels, size_m=10000, k=5, seed=0):
    """Per field: block id, block size and fold. labels: fields rows (field_id, crop_class) for all years."""
    c = outlines.geometry.centroid
    f = pd.DataFrame({"field_id": outlines.field_id.values, "block_id": block_of(c.x.values, c.y.values, size_m)})
    lab = labels.merge(f, on="field_id")
    counts_df = pd.crosstab(lab.block_id, lab.crop_class.astype(str))
    folds, score = assign_folds(counts_df.values.astype(float), k, seed)
    f["fold"] = f.block_id.map(dict(zip(counts_df.index, folds))).astype("int8")
    f["block_m"] = np.int32(size_m)
    log.info("%d m blocks: %d blocks, %d folds, worst relative class deviation %.3f",
             size_m, len(counts_df), k, score)
    return f, score


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/extraction.yaml")
    ap.add_argument("--sizes-km", type=int, nargs="*", default=[10, 5])
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    config.fix_proj()
    cfg = config.load(a.config)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    out = Path(cfg["out_dir"])
    outlines = gpd.read_parquet(out / "field_outlines.parquet")
    labels = pd.read_parquet(out / "fields.parquet", columns=["field_id", "year", "crop_class"])
    (out / "splits").mkdir(exist_ok=True)
    for km in a.sizes_km:
        f, _ = make(outlines, labels, km * 1000, a.k, a.seed)
        f.to_parquet(out / "splits" / f"blocks_{km}km.parquet", index=False)


if __name__ == "__main__":
    main()
