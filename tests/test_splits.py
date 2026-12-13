"""Unit tests for spatial blocks and folds (no network)."""
import numpy as np

from agrimon import splits as SP


def test_blocks_and_balanced_folds():
    assert list(SP.block_of(np.array([9999.0, 10000.0]), np.array([0.0, 25000.0]), 10000)) == ["0_0", "1_2"]
    # 10 blocks: class A in all, rare class B in 5 of them; 5 folds must each get one B block
    counts = np.array([[10, 1]] * 5 + [[10, 0]] * 5, dtype=float)
    folds, score = SP.assign_folds(counts, k=5, seed=0, tries=50)
    per_fold_b = [counts[folds == f, 1].sum() for f in range(5)]
    assert per_fold_b == [1, 1, 1, 1, 1] and score == 0.0
