"""Split modes of agrimon.train: no test row may reach training or tuning, and test sets cover what they should."""
import numpy as np
import pandas as pd
import pytest

from agrimon import train as TR


@pytest.fixture
def table():
    rng = np.random.default_rng(0)
    n = 400
    return pd.DataFrame({"fold": rng.integers(0, 5, n), "year": rng.integers(2018, 2026, n),
                         "parish": rng.choice(["Iberia", "Pointe Coupee"], n)})


@pytest.mark.parametrize("split", TR.SPLITS)
def test_no_test_row_in_training_or_tuning(table, split):
    for tr in TR.turns(table, split):
        assert not (tr["test"] & (tr["train"] | tr["tune_train"] | tr["val"])).any()
        assert not (tr["tune_train"] & tr["val"]).any()
        assert ((tr["tune_train"] | tr["val"]) <= tr["train"]).all()   # tuning uses only final-training rows
        assert tr["test"].any() and tr["val"].any() and tr["tune_train"].any()


@pytest.mark.parametrize("split", ["blocks", "random", "loyo", "parish"])
def test_every_row_tested_once(table, split):
    count = sum(tr["test"].astype(int) for tr in TR.turns(table, split))
    assert (count == 1).all()


def test_future_years_only_tested(table):
    for split in ("years", "years_blocks"):
        for tr in TR.turns(table, split):
            assert (table.year[tr["test"]] >= 2024).all()
            assert (table.year[tr["train"]] < 2024).all()


def test_blocks_inner_fold_rule(table):
    for k, tr in enumerate(TR.turns(table, "blocks")):
        assert set(table.fold[tr["test"]]) == {k}
        assert set(table.fold[tr["val"]]) == {(k + 1) % 5}


def test_code_version_is_stable():
    a, b = TR.code_version(), TR.code_version()
    assert a == b
    assert len(a["code_sha256"]) == 16 and int(a["code_sha256"], 16) >= 0
