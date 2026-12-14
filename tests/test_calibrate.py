import numpy as np

from agrimon import calibrate as CA


def test_perfect_and_worst_brier():
    Y = np.eye(8)[[0, 1, 2]]
    assert CA.brier(Y, Y) == 0
    assert np.isclose(CA.brier(np.roll(Y, 1, axis=1), Y), 2.0)


def test_ece_zero_when_confidence_matches_accuracy():
    # 10 rows at confidence 0.8, 8 of them right -> ECE 0
    P = np.full((10, 8), 0.2 / 7)
    P[:, 0] = 0.8
    Y = np.zeros((10, 8))
    Y[:8, 0] = 1
    Y[8:, 1] = 1
    assert np.isclose(CA.ece(P, Y), 0.0)


def test_isotonic_fixes_overconfidence():
    rng = np.random.default_rng(0)
    n = 4000
    P = np.full((n, 8), 0.01 / 7)
    P[:, 0] = 0.99                          # always 99 % sure of class 0 ...
    right = rng.random(n) < 0.6              # ... but right only 60 % of the time
    Y = np.zeros((n, 8))
    Y[right, 0] = 1
    Y[~right, 1] = 1
    Q = CA.apply_isotonic(CA.fit_isotonic(P, Y), P)
    assert CA.ece(P, Y) > 0.3 and CA.ece(Q, Y) < 0.05
    assert np.allclose(Q.sum(1), 1)
