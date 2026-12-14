---
type: research
status: done (E1)
tags: [module-a, results, baselines, e1]
---

# E1 results: baselines on spatial-block cross-validation

Run 2026-12-13/14. The lab PC ran majority, phenology, LightGBM (raw and + time features) and the pixel Random Forest; the laptop ran logistic regression, Random Forest (raw and + time features) and MiniRocket. Both use the same pinned versions, folds and seeds. The design is in [experiment_protocol.md](../design/experiment_protocol.md): E1, section 5. The report script is `notebooks/results/e1_report.py`.

**Setup:**
- 89,680 field-years in 5 outer folds of 10 km blocks.
- Tuning on an inner fold (20 configurations per tuned model). Training on clean rows only (purity ≥ 0.7, 82,990 rows).
- **Every field-year is predicted once**, by a model that never saw its block. Test rows are not filtered.
- Intervals are 95 % block bootstraps (1,000 resamples of the 43 blocks).
- **What "accuracy" means here:** agreement with the CDL-based labels, not ground truth (H-24; independent check in E6).

## Scores

![E1 macro F1](figures/e1_macro_f1.png)

| Model | Macro F1, all test rows | Macro F1, clean rows | Macro F1 without `other` | Cane F1 | Accuracy |
|---|---|---|---|---|---|
| Majority class | 0.096 [0.089, 0.100] | 0.098 | 0.109 | 0.765 | 0.620 |
| Phenology rule | 0.301 [0.282, 0.314] | 0.311 | 0.329 | 0.810 | 0.556 |
| Logistic regression | 0.725 [0.685, 0.747] | 0.768 | 0.768 | 0.966 | 0.884 |
| MiniRocket | 0.735 [0.694, 0.759] | 0.781 | 0.778 | 0.968 | 0.889 |
| Random Forest | 0.752 [0.709, 0.776] | 0.802 | 0.791 | 0.968 | 0.896 |
| Random Forest + time features | 0.755 [0.712, 0.780] | 0.805 | 0.793 | 0.968 | 0.897 |
| Pixel Random Forest | 0.763 [0.717, 0.788] | 0.815 | 0.798 | 0.970 | 0.902 |
| **LightGBM** | **0.768 [0.727, 0.791]** | 0.819 | 0.806 | 0.971 | 0.904 |
| LightGBM + time features | 0.772 [0.729, 0.797] | 0.821 | 0.808 | 0.972 | 0.906 |

Per fold, LightGBM's macro F1 is 0.752 ± 0.046 (mean ± sd over the 5 folds). The folds differ a lot, mainly because rice and corn are concentrated in a few blocks ([splits.md](splits.md)).

**Why the intervals overlap but differences can still be real.** Each interval shows how much a model's score would change with a different set of blocks, and that uncertainty is shared by all models. The paired comparisons below resample the same blocks for both models, which removes the shared part. So they can detect a small but consistent gap that the separate intervals hide.

## Primary comparison (named in advance, protocol 5.2)

The primary tree model is the one with the higher mean inner-fold macro F1: **LightGBM** (0.809) against Random Forest (0.786). It was chosen without test data.

| Comparison (macro F1) | Difference [95 % block-bootstrap interval] | Verdict |
|---|---|---|
| LightGBM − phenology rule | **+0.467 [+0.431, +0.489]** | real |
| LightGBM − logistic regression | **+0.043 [+0.031, +0.056]** | real |

## Exploratory comparisons (not the primary test)

| Comparison | Macro F1 difference | Cane F1 difference |
|---|---|---|
| LightGBM − Random Forest | +0.016 [+0.011, +0.023] real | +0.003 real |
| Random Forest − logistic regression | +0.027 [+0.012, +0.042] real | +0.002 real |
| Pixel Random Forest − Random Forest | +0.011 [+0.005, +0.015] real | +0.002 real |
| LightGBM + time features − LightGBM | +0.004 [−0.001, +0.008] not distinguishable | +0.001 real |
| Random Forest + time features − Random Forest | +0.003 [−0.004, +0.010] not distinguishable | not distinguishable |
| MiniRocket − logistic regression | +0.010 [−0.003, +0.024] not distinguishable | +0.002 real |
| MiniRocket − Random Forest | −0.017 [−0.023, −0.009] real | not distinguishable |

## Per class (pooled, all test rows)

| Class | Phenology rule | Logistic regression | Random Forest | LightGBM | LightGBM + time features | Pixel Random Forest |
|---|---|---|---|---|---|---|
| sugarcane | 0.810 | 0.966 | 0.968 | 0.971 | 0.972 | 0.970 |
| corn | 0.386 | 0.878 | 0.900 | 0.913 | 0.910 | 0.902 |
| fallow | 0.709 | 0.858 | 0.863 | 0.874 | 0.872 | 0.868 |
| soybeans | 0.000 | 0.843 | 0.849 | 0.868 | 0.870 | 0.864 |
| aquaculture | 0.000 | 0.657 | 0.674 | 0.691 | 0.689 | 0.685 |
| pasture | 0.342 | 0.647 | 0.664 | 0.690 | 0.692 | 0.667 |
| rice | 0.055 | 0.529 | 0.617 | 0.634 | 0.652 | 0.631 |
| other | 0.107 | 0.427 | 0.484 | 0.507 | 0.520 | 0.517 |

LightGBM confusion matrix (rows: CDL label; columns: prediction):

| | sugarcane | soybeans | fallow | pasture | aquaculture | corn | rice | other |
|---|---|---|---|---|---|---|---|---|
| sugarcane | 53,102 | 1,015 | 600 | 488 | 12 | 11 | 23 | 354 |
| soybeans | 348 | 12,257 | 394 | 406 | 79 | 49 | 29 | 507 |
| fallow | 116 | 256 | 7,909 | 130 | 111 | 1 | 22 | 417 |
| pasture | 107 | 132 | 62 | 2,556 | 14 | 14 | 2 | 334 |
| aquaculture | 3 | 13 | 10 | 31 | 1,374 | 0 | 58 | 270 |
| corn | 17 | 77 | 6 | 25 | 2 | 1,450 | 1 | 42 |
| rice | 27 | 44 | 3 | 21 | 222 | 2 | 525 | 98 |
| other | 90 | 378 | 143 | 530 | 401 | 31 | 55 | 1,874 |

## Score by label purity (LightGBM, protocol 5.3)

| Test rows | Field-years | Macro F1 | Accuracy |
|---|---|---|---|
| purity < 0.6 | 3,841 | 0.388 | 0.416 |
| purity 0.6–0.8 | 7,456 | 0.614 | 0.686 |
| purity ≥ 0.8 | 78,383 | 0.842 | 0.948 |
| all | 89,680 | 0.768 | 0.904 |
| clean (≥ 0.7) | 82,990 | 0.819 | 0.936 |

## Observations

1. **Machine learning is clearly needed.** LightGBM beats the hand-made phenology rule by 0.47 macro F1. The rule separates cane reasonably (F1 0.81) but cannot tell soybeans, aquaculture or rice apart.
2. **The tree models beat the linear model.** LightGBM is ahead of logistic regression by 0.043 and of Random Forest by 0.016. All three gaps are real.
3. **Sugarcane is easy; macro F1 is limited by the rare, mixed classes.** All machine-learning models reach 0.966–0.972 cane F1, while macro F1 tops out at 0.77. The hard classes are `other` (0.51), rice (0.63), pasture (0.69) and aquaculture (0.69).
4. **Rice is mostly confused with aquaculture** (222 of 942 rice field-years). That fits the farming: both are flooded fields, and the labels show rotations between them (146 rice field-years are followed by aquaculture the next year, 128 aquaculture field-years by rice). **`Other` is confused with everything**, as expected for a mixed non-crop class; without it, macro F1 rises to 0.81.
5. **Time features add almost nothing** to the raw slots: +0.004 macro F1 for LightGBM and +0.003 for Random Forest, neither distinguishable from zero. The trees already find the season shape in the 481 slot values.
6. **Pixels with a vote beat field medians a little** for Random Forest (+0.011, real), but still trail LightGBM on field medians.
7. **MiniRocket is not better than the trees here.** It is level with logistic regression on macro F1 and below Random Forest.
8. **Label purity drives the score strongly.** LightGBM agrees with the label on 95 % of field-years with purity ≥ 0.8, but on only 42 % of those below 0.6. Some of these "errors" are probably the model being right about a mixed field whose CDL label covers only part of it. That cannot be separated without ground truth (E6 gives partial evidence).

## Against the expectations written in advance (protocol 7)

| Expectation | Result |
|---|---|
| 1. Random Forest and LightGBM clearly beat logistic regression; all beat the phenology rule; the rule beats majority on macro F1 | **Confirmed** (+0.027 and +0.043; 0.30 against 0.10) |
| 2. Cane F1 high (0.8–0.9 or more); macro F1 much lower, pulled down by rice, corn, pasture, other | **Mostly confirmed:** cane 0.97, macro 0.77; rice, pasture and other are low, but **corn is not** (0.91) |
| 3. A random split scores higher than blocks (E4) | to test |
| 4. The parish swap scores lower (E3) | to test |
| 5. Random Forest probabilities are poorly calibrated before calibration (E5) | to test |

## Next

- **E5:** calibration of LightGBM and Random Forest, from the saved probabilities.
- **E4:** random split.
- **E8:** sensitivity variants.
- **E2, E3, E7:** with LightGBM as the primary model.
