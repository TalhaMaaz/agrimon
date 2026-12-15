---
type: research
status: done
tags: [module-a, experiments, audit, reproducibility]
---

# Audit of the training runs (2026-12-15)

**Question:** can the E1–E8 results produced so far be trusted, given that most ran once, on the lab PC,
with code copied there by rsync?

**Method:** `tools/audit_runs.py` reads each finished run's saved files (no training, no refits) and checks
them against the feature table, using the same split code (`train.turns`). Run on the laptop, 43 s.

## What was checked

| Check | Meaning |
|---|---|
| same code | SHA-256 of all 18 `src/agrimon/*.py` files and both configs: identical on laptop and lab PC |
| probs | no missing probabilities, each row sums to 1, the prediction is the most probable class |
| once | no field-year predicted twice |
| testset | the predicted rows are exactly each turn's test rows that have features |
| leak | no test row is a training row of its turn; for block splits, no block is on both sides |
| inner | tuning-fold rows are clean (purity ≥ cut-off) and never test rows of the same turn |
| tuning | 20 settings per turn, and the chosen setting has the best inner score |
| rerun | E5 repeats E1's Random Forest and LightGBM (same code, data, seed): predictions compared |

**The audit was tested on planted faults** before its results were believed: a duplicated row, a dropped
test row, a row in the wrong turn, a prediction that is not the most probable class, a missing probability,
and split code that trains on test rows. Each was caught. The first version missed two of them (numpy's
`False` is not Python's `False`), which was fixed before the run below.

## Observations

- **27 runs on the laptop, 0 failed checks** (E1: 9, E2: 9, E3: 3, E4: 1, E5: 2, E8: 3).
- **After the queue finished (2026-12-15 14:22 lab time), the audit ran on the lab PC**, where the E8 tables
  exist: 31 runs (the 5 E1 runs made there and all 26 queue runs), 0 failed checks. The lab PC's code
  hash then equalled the laptop's (`22668fb2a407be25`). So every E1–E8 run has passed.
- **The E1 scores recomputed from the saved predictions equal the E1 report**: for example LightGBM
  macro F1 0.768, Random Forest 0.752.
- **Reruns are exact:** E5 Random Forest (lab PC) against E1 Random Forest (laptop): 89,680 of 89,680 predictions
  identical, largest probability difference 0. E5 LightGBM against E1 LightGBM (both lab PC): the same.
  So the laptop and the lab PC give identical results, and a rerun with the same seed reproduces a run exactly.
- **Ties:** Random Forest runs have 2–20 field-years (of 22,420–89,680) where two classes have exactly the
  same probability. Training breaks such a tie by taking the first class in alphabetical order. Harmless.
- **Pixel Random Forest:** the prediction differs from the highest mean probability on 1.1 % of rows. This is
  by design: the prediction is the majority vote of pixels, the probability is the mean over pixels.
- **By design, not leaks:** in E2a (years) and E2c (leave one year out) the same fields appear in training
  (other years) and test. Those splits test new years, not new places. In E2c, 89,434 test fields also
  appear in training.
- **Log warnings:** 3,370 scikit-learn `UserWarning`s, all during one step (the final refit of the purity 0.6
  run, fold 4). The warning says global scikit-learn settings may not reach worker threads; this project
  never changes those settings. That run passes every check.

## What this does not cover

- **Seed variance.** Every model ran with seed 0. The rerun shows that results are reproducible, not that
  they are stable across seeds. A 3-seed rerun of E1 (Random Forest and LightGBM) on the lab PC would
  measure that (about 3 h, after the queue).
- **Code version of older runs.** Runs before 2026-12-15 did not record their code version. Since
  2026-12-15, `run.json` stores `code_sha256` (hash of the code and settings), plus `git_commit` and
  `git_dirty` where the folder is a git checkout. The lab PC gets this code after the E2–E8 queue
  finishes, so the queue's runs all use one code version.

## Reproduce

```
PYTHONPATH=src python tools/audit_runs.py            # all runs in data/results
PYTHONPATH=src python tools/audit_runs.py e8         # only E8 runs
```
