"""Audit finished training runs from their saved files only (no training, no model refits).

    PYTHONPATH=src python tools/audit_runs.py                 # every run in data/results
    PYTHONPATH=src python tools/audit_runs.py e5 e8           # only runs whose name starts with these tags

For each run folder (predictions.parquet + run.json) it rebuilds the run's turns from the feature table with
the same code (train.turns) and checks:
  probs     probabilities have no NaN, sum to 1, and the prediction is the most probable class
  once      no field-year is predicted twice
  testset   the predicted rows are exactly the turn's test rows that have features
  leak      no test row is a training row of its turn; for block splits, no 10 km (or 5 km) block is in both
  inner     tuning-fold rows are clean (purity >= cut-off) and never test rows of the same turn
  tuning    20 settings per turn, and the chosen one has the best inner score
It also recomputes the headline scores from the saved predictions, and compares reruns that should be
identical (E5 repeats E1's Random Forest and LightGBM with the same seed, on the lab PC).
Writes data/results/audit_report.md (local, never committed).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from agrimon import config
from agrimon.evaluate import metrics
from agrimon.train import code_version, turns

RESULTS = Path("data/results")
TUNED = {"logreg", "rf", "lgbm", "minirocket"}
N_CONFIGS = 20


def load_table(cfg, table, folds_file, cache={}):  # noqa: B006 (deliberate per-process cache)
    """The feature table as the run saw it (folds replaced when the run used a folds file)."""
    key = (table, folds_file)
    if key not in cache:
        path = Path(cfg["out_dir"]) / "features" / f"{table}.parquet"
        if not path.exists():
            cache[key] = None
        else:
            t = pd.read_parquet(path, columns=None)
            if folds_file:
                f = pd.read_parquet(Path(cfg["out_dir"]) / folds_file)[["field_id", "block_id", "fold"]]
                t = t.drop(columns=["block_id", "fold"]).merge(f, on="field_id", how="left")
            cache[key] = t
    return cache[key]


def keys(df):
    """(field_id, year) pairs as a set, for set comparisons between tables."""
    return set(zip(df.field_id.values, df.year.values, strict=True))


def audit(run, cfg):
    """Check one run folder; returns (name, info dict, list of (check, ok, detail))."""
    rj = json.loads((run / "run.json").read_text())
    p = pd.read_parquet(run / "predictions.parquet")
    split, model = rj.get("split", "blocks"), rj["model"]
    purity_min, seed = rj.get("purity_min", 0.7), rj.get("seed", 0)
    res = []

    # Keep the file's column order: it is model.classes_ (alphabetical), and training broke exact ties
    # (common in Random Forest vote shares) by taking the first of them in that order.
    pc = [c for c in p.columns if c.startswith("p_")]
    prob = p[pc].to_numpy("float64")
    argmax = np.array([c[2:] for c in pc])[prob.argmax(1)]
    top2 = np.sort(prob, 1)[:, -2:]
    ties = int((top2[:, 0] == top2[:, 1]).sum())
    ok_nan = not np.isnan(prob).any()
    ok_sum = np.abs(prob.sum(1) - 1).max() < 1e-3
    # pixel_rf predicts by majority vote of pixels, and its probabilities are pixel means, so they can disagree.
    agree = (argmax == p.pred.astype(str).values).mean()
    ok_arg = model == "pixel_rf" or agree == 1.0
    res.append(("probs", ok_nan and ok_sum and ok_arg,
                (f"NaN {not ok_nan}, max |sum-1| {np.abs(prob.sum(1) - 1).max():.1e}, pred = argmax {agree:.4f}, "
                f"{ties} exact ties for the top class")))

    dup = p.duplicated(["field_id", "year"]).sum()
    res.append(("once", dup == 0, f"{dup} duplicate field-years of {len(p):,}"))

    t = load_table(cfg, rj["table"], rj.get("folds_file"))
    if t is None:
        res.append(("testset", None, f"table {rj['table']} not on the laptop; skipped"))
        return run.name, rj, p, _plain(res)
    ok_rows = t.has_features.values & (t.purity.values >= purity_min)
    turn_col = "turn" if "turn" in p.columns else "fold"     # pixel_rf (E1 only) records folds, not turns
    trs = turns(t, split, 5, seed)
    test_ok, leak_rows, leak_blocks, shared_fields, n_test = True, 0, 0, 0, 0
    for n, tr in enumerate(trs):
        got = p[p[turn_col] == (tr["name"] if turn_col == "turn" else n)]
        want = t[tr["test"] & t.has_features.values]
        test_ok &= keys(got) == keys(want)
        n_test += len(want)
        train = t[ok_rows & tr["train"]]
        leak_rows += len(keys(want) & keys(train))
        shared_fields += len(set(want.field_id) & set(train.field_id))
        if split in ("blocks", "years_blocks") and "fold" in t:
            leak_blocks += len(set(want.block_id) & set(train.block_id))
    res.append(("testset", test_ok, f"{len(p):,} predicted rows = {n_test:,} expected test rows over {len(trs)} turns"))
    detail = f"{leak_rows} test rows in training"
    if split in ("blocks", "years_blocks"):
        detail += f", {leak_blocks} blocks in both"
    else:
        detail += (f"; by design of '{split}', {shared_fields:,} test fields also appear in training"
                   if split != "parish" else "; parishes are disjoint")
    res.append(("leak", leak_rows == 0 and leak_blocks == 0, detail))

    if (run / "inner_predictions.parquet").exists():
        ip = pd.read_parquet(run / "inner_predictions.parquet")
        bad_purity = int((ip.purity < purity_min).sum())
        overlap = 0
        for tr in trs:
            vi = ip[ip.turn == tr["name"]]
            overlap += len(keys(vi) & keys(t[tr["test"]]))
        res.append(("inner", bad_purity == 0 and overlap == 0,
                    f"{len(ip):,} rows, {bad_purity} below purity {purity_min}, {overlap} also test rows"))

    if model in TUNED and (run / "tuning.csv").exists():
        tu = pd.read_csv(run / "tuning.csv")
        by = "turn" if "turn" in tu.columns else "fold"
        counts = tu.groupby(by).size()
        best = tu.groupby(by).inner_macro_f1.max()
        chosen = p.groupby(turn_col).inner_macro_f1.first()
        match = np.allclose(best.sort_index().values, chosen.sort_index().values)
        res.append(("tuning", bool((counts == N_CONFIGS).all()) and match,
                    f"settings per turn {sorted(set(counts))}, chosen = best {match}"))
    return run.name, rj, p, _plain(res)


def _plain(res):
    """Check results with plain Python bools. numpy comparisons give numpy bools, and `np.False_ is False`
    is False, so without this a failed check would slip past the report's `ok is False` test."""
    return [(c, None if ok is None else bool(ok), d) for c, ok, d in res]


def main(tags):
    config.fix_proj()
    cfg = config.load("configs/features.yaml")
    runs = sorted(d for d in RESULTS.iterdir() if (d / "predictions.parquet").exists() and (d / "run.json").exists()
                  and (not tags or d.name.split("_")[0] in tags))
    lines = ["# Run audit", "", "| run | split | host | code | n | macro F1 | cane F1 | checks |",
             "|---|---|---|---|---|---|---|---|"]
    details, preds, failed = [], {}, 0
    for run in runs:
        name, rj, p, res = audit(run, cfg)
        preds[name] = p
        m = metrics(p)
        bad = [c for c, ok, _ in res if ok is False]
        failed += len(bad)
        mark = "all pass" if not bad else "FAIL: " + ", ".join(bad)
        lines.append(f"| {name} | {rj.get('split', 'blocks')} | {rj.get('host', '?')[:12]} | {rj.get('code_sha256', 'not recorded')} | {m['n']:,} | "
                     f"{m['macro_f1']:.3f} | {m['cane_f1']:.3f} | {mark} |")
        details += [f"## {name}", ""] + [f"- {'PASS' if ok else ('skip' if ok is None else 'FAIL')} {c}: {d}"
                                         for c, ok, d in res] + [""]
        print(f"{name}: {mark}", flush=True)

    lines += ["", "## Reruns that should be identical (same code, data and seed)", ""]
    for model in ("rf", "lgbm"):
        a, b = (f"e1_{model}_raw_slots_e20_c50_d10_fill_jan", f"e5_{model}_raw_slots_e20_c50_d10_fill_jan")
        if a in preds and b in preds:
            j = preds[a].merge(preds[b], on=["field_id", "year"], suffixes=("_a", "_b"))
            pc = [c for c in preds[a].columns if c.startswith("p_")]
            diff = np.abs(j[[f"{c}_a" for c in pc]].to_numpy() - j[[f"{c}_b" for c in pc]].to_numpy()).max()
            same = (j.pred_a == j.pred_b).mean()
            ha = json.loads((RESULTS / a / "run.json").read_text()).get("host", "?")
            hb = json.loads((RESULTS / b / "run.json").read_text()).get("host", "?")
            lines.append(f"- {model}: E1 ({ha}) vs E5 ({hb}): {len(j):,} shared rows, same prediction "
                         f"{same:.4%}, largest probability difference {diff:.2e}")
    lines += ["", (f"Code on this machine now: {code_version()['code_sha256']} (runs from before 2026-12-15 did not "
              "record theirs).")]
    report = "\n".join(lines + ["", f"Failed checks: {failed}", ""] + details)
    (RESULTS / "audit_report.md").write_text(report)
    print("\n".join(lines[-4:]))
    print(f"Failed checks: {failed}; report in {RESULTS / 'audit_report.md'}")


if __name__ == "__main__":
    main(sys.argv[1:])
