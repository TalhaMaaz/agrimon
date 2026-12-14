---
type: design
status: approved (2026-12-13)
tags: [module-a, experiments, protocol, baselines]
---
	
# Module A experiment protocol: baselines (semester 1)

Draft 2026-12-12, approved by the user 2026-12-13 (decisions in section 11). It defines what the baseline experiments test, on which data, how they are scored, and what would count as an answer. It is written before any model is trained, so the results cannot shape the questions. Evidence for each choice is in [literature round 3](../research/literature_round3.md). Deep models come after this semester and get their own section later; they will use the same data, splits and metrics.

Items marked **(provisional)** are proposals to be confirmed by a check described in the text.

## 1. Research questions

| ID | Question | Answered by |
|---|---|---|
| RQ1 | How well can open Sentinel-2 time series classify crop type, and sugarcane in particular, on Louisiana fields, compared with no-skill and rule-based floors? | E1 |
| RQ2 | How much do the model families differ (rule, linear, Random Forest, boosted trees)? Are the differences larger than the uncertainty? | E1 |
| RQ3 | Does performance hold in years the model has not seen? | E2 |
| RQ4 | Does it hold in a region the model has not seen (parish to parish)? This is the rehearsal for Stage 2. | E3 |
| RQ5 | How much would a random (non-spatial) split overstate performance on this data? | E4 |
| RQ6 | Are the predicted confidence values trustworthy (R-F-02)? | E5 |
| RQ7 | Do the predictions agree with sources independent of CDL? | E6 |
| RQ8 | Where and why does the model fail? | E7 |
| RQ9 | Do the conclusions depend on the cleaning choices? | E8 |

## 2. Data

**Source:** extraction v1 on the lab PC, `~/agrimon/data/processed/v1`: 11,210 fields, 89,680 field-years (2018–2025), 5.19 billion pixel rows. Details are in the [pipeline handbook](../learning/pipeline_handbook.html).

**Classes (decided 2026-12-13: multi-class):** train on 8 classes (sugarcane, soybeans, fallow, pasture, aquaculture, corn, rice, other). Report the 8-class results and cane vs non-cane, made by merging the 7 non-cane predictions.

**Season:** a label covers one calendar year, January–December. In Louisiana, cane is planted in August–September and harvested from about October to early January (literature round 3, section 4), so the calendar window holds the growth and most of the harvest. This is a stated assumption (H-20). It is tested by an E8 variant with a March–February window (added 2026-12-13): January slots of a calendar year show the previous season's harvest. That variant leaves out 2025, because January–February 2026 was not extracted.

### 2.1 Cleaning (training data)

Applied in the loader, in this order. Each step records how many field-years it removes, per class.

| # | Step | Rule | Status |
|---|---|---|---|
| C1 | Label purity | share of the field's pixels whose CDL code (Earth Engine `USDA/NASS/CDL`, the field's year) equals its label; drop below the cut-off | inner class purity ≥ 0.7 (user, 2026-12-13; all-pixel purity where a field has no inner pixel; [label_purity.md](../research/label_purity.md)) |
| C2 | Crop-sequence flag | flag one-year switches and 1-year cane runs | nothing removed; flag kept for E7 ([cleaning_checks.md](../research/cleaning_checks.md)) |
| C3 | Edge | keep pixels at least 20 m inside the field; fields with no such pixel fall back to 10 m (42 fields) | 20 m (decided 2026-12-13) |
| C4 | Clouds | keep pixels with SCL 4–7 | fixed |
| C5 | Impossible values | drop pixels with any band ≤ 0 or > 10,000 | fixed |
| C6 | Mostly cloudy dates | drop a field's date if its clear share is below the minimum | 0.5 (user, 2026-12-13; E8 tests 0.3 and 0.7; [loader_checks.md](../research/loader_checks.md)) |
| C7 | Odd images | the 5 Sentinel-2C images with processing version 99.05 | dropped: 1–12 % brighter than the same-day Sentinel-2A image ([cleaning_checks.md](../research/cleaning_checks.md)) |
| C8 | Too few real observations | drop field-years with too few 10-day slots holding a real observation | nothing removed: minimum 11 real slots, 1st percentile 20 ([loader_checks.md](../research/loader_checks.md)) |

**Training** uses cleaned field-years only. **Testing** is reported three ways (section 5.3), because removing hard fields from the test set would flatter the score.

### 2.2 Features (approach A)

Per field-year:
- For each date, the median of each band over the field's clean pixels, plus NDVI, NDWI and one red-edge index (13 numbers).
- These go onto 37 ten-day slots (slot 37 is 5–6 days). A slot with several dates takes their median; empty slots are filled by straight-line interpolation between the nearest real slots, or by the nearest real slot at the start or end of the year.
- A count of real slots is kept for C8 and for error analysis.
- A mask column per slot, `real_sNN` (1 = the slot has a real observation, 0 = filled in), so models can tell measured values from filled ones (added 2026-12-13).

Main setting: 37 × 13 = 481 value columns plus 37 mask columns. The table has at most 89,680 rows, about 190 MB as float32.

**Loader settings (added 2026-12-13).** The slot table is built from one saved intermediate table (one row per field and date), so these can change without re-reading the pixel store:
- slot length: 10 days (main) or 5 days (73 slots);
- gaps: filled (main) or left empty (NaN; LightGBM handles empty values);
- season window: January–December (main) or March–February.

**Time features (added 2026-12-13, for the ablation in section 4)**, computed from the filled 10-day slots:
- slot-to-slot differences and the largest drop;
- phenology: peak slot and value, green-up and senescence slots at NDVI 0.5, season length;
- whole-year statistics: mean, maximum, spread, percentiles, area under the curve;
- monthly means;
- band ratios at the peak (e.g. SWIR/NIR, red-edge).

Data-quality measures (real-slot count, clear share per month) are **not** model features. They describe clouds, orbits and years, not crops, so a model could learn where and when instead of what. They are used in error analysis (E7) only.

**Phenology features** for the rule baseline, computed from the slot NDVI:
- the number of slots with NDVI above 0.6;
- the slot of peak NDVI and the peak value;
- the first slot of green-up (NDVI ≥ 0.5);
- the last slot before the drop (NDVI ≥ 0.5);
- the season length between them (0 if NDVI never reaches 0.5).

## 3. Splits

### 3.1 Spatial blocks (provisional: 10 km)

A square grid in UTM metres; each field takes the block its centroid falls in. All 8 years of a field share its block.

Evidence for the size:
- **Label similarity falls with distance and levels off from about 7.5 km** (literature round 3, section 6). A 10 km block puts most near neighbours of a field in the same block.
- **10 km gives 43 blocks with fields.** That is enough for 5 folds of about 8–9 blocks each.
- **Rare classes are spread across many 10 km blocks** (rice in 19, corn in 15 in 2023), so every fold can contain them.

As built (2026-12-13, [splits.md](../research/splits.md)): 43 blocks in 5 folds; every class is in every fold, but rice is concentrated (two blocks hold 58 % of it), so per-class F1 is reported on pooled out-of-fold predictions.

Feature check done (2026-12-13, [loader_checks.md](../research/loader_checks.md)): feature similarity levels off at 7.5–10 km, like label similarity, so 10 km stands with no gap.

The check as planned: once features exist, measure how similarity of the features (not the labels) falls with distance. If it reaches clearly beyond 10 km, use 20 km blocks (17 blocks) or a gap between training and test blocks. E8 also compares 5 km and 10 km blocks.

### 3.2 Folds

- **Outer:** 5 folds of blocks, assigned so each fold has a similar share of every class. A greedy search over block assignments with a fixed seed; the assignment is saved and reused by every model, so all models see identical folds.
- **Inner (tuning):** within the 4 training folds, one fold of blocks is held out for tuning and for LightGBM's early stopping. The outer test fold is never used for any choice.

## 4. Models (baselines)

All models get the same rows and the same folds.

| Model | Input | Settings |
|---|---|---|
| Majority class | none | always predicts the most frequent training class |
| Phenology rule | 6 phenology features | a decision tree of depth at most 3: a readable rule, fitted on training data |
| Logistic regression | 481 features, standardised on training data | L2 penalty, balanced class weights; regularisation strength tuned |
| Random Forest | 481 features + 37 slot masks | 500 trees, √features per split, balanced class weights; leaf size and depth tuned (with 200 trees while tuning, to save time) |
| LightGBM | 481 features | balanced class weights; leaves, learning rate and minimum leaf data tuned; early stopping on the inner fold |
| Random Forest + time features | raw slots + time features (2.2) | as Random Forest |
| LightGBM + time features | raw slots + time features (2.2) | as LightGBM |
| MiniRocket | the 13 slot series (filled 10-day) | random convolution features + a linear classifier (Dempster, Schmidt & Webb, KDD 2021; DOI to verify), package `aeon` 1.7.0 (BSD-3-Clause, pinned); the bridge to TempCNN |
| Pixel Random Forest with a field vote (required, decided 2026-12-13) | 20 sampled clean pixels per field-year, 481 features each | Random Forest as above, but each tree sees a random 20 % of the pixel rows and tuning fits use 100 trees (about 20× more rows than field-years); the same pixels are used in every year; the field's prediction is the majority vote of its pixels, scored at field level |

**Ladder (user, 2026-12-13):** majority → phenology rule → logistic regression → Random Forest / LightGBM on raw slots → Random Forest / LightGBM + time features → MiniRocket, plus the pixel Random Forest with a vote. DTW nearest-neighbour was considered and left out: it is slow on 90,000 field-years and overlaps the phenology rule and MiniRocket.

**Time-feature ablation:** Random Forest and LightGBM each run on raw slots and on raw slots + time features, with the same folds, judged by macro F1 on the spatial blocks (exploratory, see 5.2).

**Tuning budget:** the same for every tuned model, 20 random configurations scored by inner-fold macro F1.

**Seeds:** fixed and recorded.

**"Last year's label"** was considered as an extra floor and left out by the user's choice (2026-12-12). E7 reports changed and unchanged field-years separately, which shows much of the same thing.

## 5. Scoring

### 5.1 Metrics

| Metric | Why |
|---|---|
| Macro F1 (8 classes) | **primary**: every class counts equally |
| Macro F1 without `other` (7 classes) | `other` is a mixed non-crop class; reported next to the 8-class value |
| Per-class F1, precision, recall; confusion matrix | where the errors are |
| Cane vs non-cane F1 | the product's headline (R-F-02) |
| Overall accuracy, per field and area-weighted (by acres) | comparability with the literature; acres matter to mills (Olofsson et al. 2014) |
| Coverage | share of field-years that receive a prediction after cleaning |

### 5.2 Uncertainty and model comparison

- **Each metric:** mean and spread over the 5 outer folds. A 95 % interval comes from a block bootstrap: resampling whole test blocks, 1,000 times, with a fixed seed.
- **One primary comparison, named in advance (2026-12-13):** macro F1 on the spatial blocks (E1), the primary tree model against the phenology rule and against logistic regression. The primary tree model is whichever of Random Forest and LightGBM (raw slots) has the higher **inner-fold** macro F1, so it is chosen without test data. All other comparisons, ablations and E8 variants are **exploratory** and labelled so.
- **Comparing models:** take the paired difference in macro F1 on the same folds, with a block-bootstrap interval. A difference counts as real when the interval excludes 0. McNemar's test (Foody 2004) is reported only as a secondary check, because test fields are spatially correlated and the test assumes independence.

### 5.3 What the test set contains

| View | Test field-years | Purpose |
|---|---|---|
| All | every field-year in the test fold that has features | what a real map faces |
| Clean | those passing purity C1 | comparable with literature that cleans its test set |
| By purity band | all, split into purity bands (e.g. < 0.6, 0.6–0.8, ≥ 0.8) | how label mixing affects the score |

## 6. Experiments

| ID | Question | Design | Models | Answer looks like |
|---|---|---|---|---|
| **E1** | RQ1, RQ2 | 5-fold spatial block cross-validation, all years | all baselines | macro F1 and cane F1 with intervals; the order of models and whether the gaps are real |
| **E2** | RQ3 | (a) **same fields, future years:** train 2018–2023 on all blocks, test 2024–2025 (the product case: a mill's own fields next season); (b) **new blocks and future years:** train 2018–2023 on 4 folds, test 2024–2025 on the held-out fold; (c) **leave one year out** (added 2026-12-13): train on 7 years, test the 8th, for every year | Random Forest, LightGBM (+ logistic regression) | the drop from E1, if any. 2024–2025 are confounded: CDL moved from 30 m to 10 m, Sentinel-2C joined (2025) and 2024 has unusual class counts, so (a) and (b) are read against (c), the scores of the other years. |
| **E3** | RQ4 | train on Iberia, test on Pointe Coupee, and the reverse | Random Forest, LightGBM (+ logistic regression) | cane vs non-cane F1, plus per-class F1 only for classes with at least 100 training and 100 test field-years. Corn has 11 field-years in Iberia, so corn cannot be learned from Iberia; this is reported as a limit, not a failure. |
| **E4** | RQ5 | the same Random Forest with a random field-year split, against E1's block split | Random Forest | the size of the overestimate on our data (Karasiak et al. 2022; Ploton et al. 2020) |
| **E5** | RQ6 | reliability plot, Brier score and expected calibration error on the outer folds; if poorly calibrated, isotonic calibration fitted on the inner fold | Random Forest, LightGBM | whether "80 % sure" is right about 80 % of the time, before and after calibration |
| **E6** | RQ7 | (a) predicted sugarcane acres per parish and year against NASS harvested acres (availability to verify; at least the 2022 Census of Agriculture); (b) agreement with the Di Tommaso et al. 2024 stable-sugarcane map 2019–2022 (licence to check) | best model | agreement with sources independent of CDL; still not ground truth |
| **E7** | RQ8 | break E1 errors down by: class; field size; purity band; real-slot count; year (2023 cloudiest); tile; parish; changed against unchanged label from the year before; one-year switches (C2); fields with only edge pixels. Field size is reported in bands, plus a test on fields under 2 ha only (1,617 fields, 12,936 field-years; added 2026-12-13 for Stage 2, where Punjab fields are small; only 27 fields here are under 1 ha, which is stated as a limit) | best model | a short list of failure types with counts |
| **E8** | RQ9 | change one setting at a time: purity cut-off (lower and higher), edge distance (10, 20, 30 m), minimum clear share (0.3, 0.5, 0.7), block size (5 against 10 km). Added 2026-12-13, with LightGBM: slots 10-day filled (main) against 10-day with gaps against 5-day with gaps, one change per step, with the main setting chosen on the **inner** folds; and a March–February season window (H-20, without 2025) | Random Forest (LightGBM for the slot and window variants) | whether E1's conclusions survive. Small changes mean the results do not hinge on one arbitrary number. |

**Feature importance (part of E1):** permutation importance on the outer folds, grouped by month and by band, for Random Forest and LightGBM. It answers which months and bands carry the decision, and is a sanity check that cane is recognised by its long season.

**Optional, if time:**
- E9: early-season accuracy, using slots up to the end of June, August and October (Random Forest; related work Rußwurm et al. 2023).

## 7. Expected results, written down in advance

These are guesses recorded so they can be checked honestly, not targets:
1. Random Forest and LightGBM clearly beat logistic regression; all three beat the phenology rule, and it beats the majority class on macro F1.
2. Cane vs non-cane F1 is high (the literature commonly reports over 0.8–0.9). Macro F1 is much lower, pulled down by rice, corn, pasture and other.
3. E4's random split scores higher than E1's block split.
4. E3's parish swap scores lower than E1, most of all for classes that are rare in the training parish.
5. Random Forest probabilities are not well calibrated before calibration (Niculescu-Mizil & Caruana 2005).

## 8. Reproducibility and reporting

- **Recorded for every run:** a config file (data version, cleaning settings, fold file, model, settings, seed), the git commit, and the results appended to a results table. Experiment tracking with MLflow is optional.
- **Saved artefacts (local, never committed):** the fold assignment, the cleaned feature table (with its loader version), and the per-field predictions with probabilities, which the map (R-F-03) and E5–E7 need.
- **The thesis tables:**
  - E1 results with intervals;
  - the removal table from cleaning;
  - E2–E4 against E1;
  - the calibration plot;
  - the E7 failure types;
  - the E8 sensitivity table.

## 9. Not in this protocol

- Deep models: next semester, same data, splits and metrics.
- Modules B and C.
- Area of applicability (Meyer & Pebesma 2021): later, for the parish swap and Stage 2.

## 10. Order of work

```
 1  label purity (C1) from Earth Engine CDL  ──►  plots for the cut-off (user decides)
 2  crop-sequence counts (C2), odd images (C7)
 3  blocks + folds (3.1, 3.2), saved
 4  loader: cleaning C3–C8 + features (2.2)  ──►  feature similarity check (3.1), before E1
 4b pixel sample export for the pixel Random Forest (20 clean pixels per field-year)
 5  E1, then E4, E5, E2, E3, E7, E8          ──►  results table, LOG
 6  E6 when the NASS and Di Tommaso data are confirmed
```

## 11. Decisions (user, 2026-12-13)

1. Classes: train on 8 classes; report 8-class results and cane vs non-cane.
2. Edge 20 m. Purity and clear-share cut-offs are proposed from plots and approved by the user before use.
3. Pixel Random Forest: required (not optional).
4. Protocol approved as written, including E4 and E5–E8.
5. Purity cut-off: inner class purity ≥ 0.7.
6. Added via the side chat and confirmed by the user here: slot mask columns; slot length, gap mode and season window as loader settings with E8 variants; time-feature ablation; MiniRocket; leave-one-year-out; macro F1 without `other`; one named primary comparison; field-size bands and an under-2-ha test; data-quality measures kept out of the model.
7. Primary tree model: chosen on the inner folds (Claude's proposal, since the user did not name one).
8. Still open: NASS Quick Stats needs a free API key from the user if annual parish acreage is wanted for E6(a).
