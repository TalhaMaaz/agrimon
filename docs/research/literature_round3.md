---
type: research
status: done (used for the experiment protocol)
tags: [literature, experiment-design, validation, module-a]
---

# Literature round 3: how to run and judge the Module A experiments

Written 2026-12-12 for the [experiment protocol](../design/experiment_protocol.md). Round 2 ([literature_round2.md](literature_round2.md)) chose the models; this round covers how to evaluate them.

**How deeply each source was read.** Every citation below was checked against a bibliographic record (journal, volume, pages, DOI where given). "Read in part" means the PDF in `papers/` was read for the sections cited. "Abstract level" means only the abstract, the publisher record and search summaries were seen. Claims from abstract-level sources are kept to what the abstract states. Read those sources in full before quoting details in the thesis.

## 1. Splitting data that has structure in space and time

| Source | Read | What it says (as far as read) | What it means for us |
|---|---|---|---|
| Roberts et al. 2017, "Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure", *Ecography* 40(8):913–929, DOI 10.1111/ecog.02881 | abstract level | Blocked cross-validation was nearly always more appropriate than random cross-validation for predicting to new data. They recommend blocking whenever dependence structures exist, even if residuals show no correlation. They warn that blocking can restrict the range of predictor values seen in training. | Main reference for spatial block splits (H-03). Our fields are clustered and repeat over 8 years, so both space and the field's identity need blocking. |
| Karasiak et al. 2022, "Spatial dependence between training and test sets: another pitfall of classification accuracy assessment in remote sensing", *Machine Learning* 111(7):2715–2740 | abstract level | Ignoring spatial dependence between training and test sets overestimates generalisation. Spatially separated validation matched the real map quality; non-spatial cross-validation overestimated it. An earlier study by the same group (*Remote Sensing* 2019) reported optimistic bias of up to 0.4 overall accuracy. | A remote-sensing classification source for the same point. It supports running one random-split model to show the size of the gap on our data. |
| Ploton et al. 2020, "Spatial validation reveals poor predictive performance of large-scale ecological mapping models", *Nature Communications* 11:4540, DOI 10.1038/s41467-020-18321-y | abstract level | A biomass model that looked good under random validation had almost no predictive power under spatial validation. | A strong illustration for the thesis of why the split matters. |
| Wadoux et al. 2021, "Spatial cross-validation is not the right way to evaluate map accuracy", *Ecological Modelling* 457:109692 | abstract level | Argues that spatial cross-validation has no theoretical basis for estimating the accuracy of a map over a region. Recommends probability sampling with design-based inference. Contested in later literature. | The counterpoint, cited for balance. It concerns map accuracy over the *same* region. Our question is how well the model works on *new* areas and years, which is what blocking estimates. We also have labels for every field (a census), so each held-out block is scored on all its fields, not a sample. |
| Meyer & Pebesma 2021, "Predicting into unknown space? Estimating the area of applicability of spatial prediction models", *Methods in Ecology and Evolution* 12(9):1620–1633 (preprint arXiv 2005.07939) | abstract level | Defines an "area of applicability": where predictor values are similar enough to the training data that the cross-validation error still holds. It uses a dissimilarity index in predictor space and reports the area next to predictions. | Not needed for this semester's baselines. Relevant later for the parish swap and for Stage 2 (is Pakistan inside the area where a Louisiana model applies?). |

## 2. Assessing accuracy and comparing classifiers

| Source | Read | What it says | What it means for us |
|---|---|---|---|
| Olofsson et al. 2014, "Good practices for estimating area and assessing accuracy of land change", *Remote Sensing of Environment* 148:42–57, DOI 10.1016/j.rse.2014.02.015 | abstract level | Recommends probability sampling, error matrices in area proportions, confidence intervals for accuracy and area, assessing errors in the reference labels, and documenting departures from good practice. | (1) Report confidence intervals, not only point values. (2) Report an area-weighted version of accuracy next to the per-field one, because mills care about acres. (3) State openly that our reference labels (CDL) have their own errors. |
| Foody 2004, "Thematic map comparison: evaluating the statistical significance of differences in classification accuracy", *Photogrammetric Engineering and Remote Sensing* 70(5):627–633 | abstract level | Accuracy comparisons should be statistically rigorous. Tests differ for related and independent samples. The paper is associated with promoting the McNemar test. | Comparing models needs a test, not just two numbers. Our test fields are spatially correlated, which breaks the independence McNemar's test assumes. So the protocol compares models with a block bootstrap of the score difference. McNemar is reported only as a secondary check. |
| Niculescu-Mizil & Caruana 2005, "Predicting good probabilities with supervised learning", *ICML* 2005:625–632, DOI 10.1145/1102351.1102430 | abstract level | Random forests and boosted trees give poorly calibrated probabilities as they come out of training, and among the best after calibration (Platt scaling or isotonic regression). | Requirement R-F-02 asks for a confidence value per field. We must check calibration (reliability plot) and calibrate on validation data if needed. |

## 3. Label noise

| Source | Read | What it says | What it means for us |
|---|---|---|---|
| Pelletier et al. 2017, "Effect of training class label noise on classification performances for land cover mapping with satellite image time series", *Remote Sensing* 9(2):173, DOI 10.3390/rs9020173 | abstract level | Random forest was robust to random and systematic label noise at low levels (up to roughly 25–30 % random noise) and more robust than SVM. Cross-validation results are themselves affected by label noise. | (1) Training on CDL labels with moderate noise is reasonable for Random Forest. (2) Scoring the test set against noisy labels biases the score, so test results are reported on all fields and on clean fields (by purity band). |

## 4. Sugarcane and our labels

| Source | Read | What it says | What it means for us |
|---|---|---|---|
| Di Tommaso et al. 2024, "Mapping sugarcane globally at 10 m resolution using GEDI and Sentinel-2", *Earth System Science Data* 16:4931–4947, DOI 10.5194/essd-16-4931-2024 (paper CC BY 4.0; data at Zenodo DOI 10.5281/zenodo.10871164) | read in part (validation sections) | Cites CDL metadata: precision and recall for sugarcane, 2019–2022, exceed 93 % in Louisiana (72 % in Texas, 94 % in Florida). Their map is a 4-year "stable sugarcane" product for 2019–2022. Against CDL (sugarcane in at least 2 of 4 years), US F1 is 0.84 (precision 0.85, recall 0.82). They also validate against government area statistics. US county-level statistics come from NASS Quick Stats (they used 2018). | (1) More support for CDL quality in Louisiana (H-24). (2) An independent map to compare with, but only as a 2019–2022 multi-year product, not per year. The dataset licence on Zenodo is still to be checked. (3) Comparing with government area statistics is accepted practice; we do the same with NASS. |
| Som-ard et al. 2021, "Remote sensing applications in sugarcane cultivation: a review", *Remote Sensing* 13(20):4040, DOI 10.3390/rs13204040 | read in part (sections 2 and 5.1) | Across 52 sugarcane mapping papers, almost all methods reached over 80 % overall accuracy, sometimes 90 %. Random Forest is the most common method. Accuracy falls with imperfect cloud masks, class confusion and uncertain training data. Transfer to other places and seasons "remains an unsolved issue". | High overall accuracy is normal in this field, so our results must be judged on harder measures: macro F1, the parish swap and the held-out years. Transfer is the open problem, which matches our Stage 2 story. |
| Muqaddas et al. 2024, "A comprehensive deep learning approach for harvest ready sugarcane pixel classification in Punjab, Pakistan using Sentinel-2 multispectral imagery", *Remote Sensing Applications: Society and Environment* 35:101225 | read in part (abstract, setup) | F1 was about 0.99 when training and test pixels came from the same districts, and 0.9 (best model, LSTM) when testing on separate districts. | A Pakistani example of the gap between same-area and new-area scores. It supports reporting the parish swap separately. |
| Louisiana crop calendar: American Sugar Cane League pages, a Taylor & Francis handbook chapter, LSU AgCenter (found by web search 2026-12-12) | search summaries only | Planting in August–September. Harvest from late September or October to late December or early January. One planting gives the plant-cane crop plus 2–3 ratoon crops, then fallow and replanting. | The calendar-year window (January–December) contains the main growth and most of the harvest. Some harvests fall in January of the next year. Confirm the dates from an LSU AgCenter production guide before the thesis. |

## 5. In-season classification (for later)

| Source | Read | What it says | What it means for us |
|---|---|---|---|
| Rußwurm et al. 2023, "End-to-end learned early classification of time series for in-season crop type mapping", *ISPRS Journal of Photogrammetry and Remote Sensing* 196:445–456, DOI 10.1016/j.isprsjprs.2022.12.016 | abstract level | ELECTS: a deep classifier with a second output that decides when enough of the season has been seen to classify early. | Reference for the optional early-season experiment (DQ-17) and the deep-model stage. Not needed for the baselines. |

## 6. Data facts gathered for the protocol (lab PC, 2026-12-12)

These are observations from `data/processed/v1`. Interpretation is in the protocol.

- **Earth Engine CDL:** `USDA/NASS/CDL` lists images for every year 1997–2025 (checked with the API). Label purity can be computed without downloading CDL rasters.
- **NASS parish statistics:** Census of Agriculture parish tables exist for census years (2017, 2022). Whether annual parish estimates exist for 2018–2025 is **not yet verified**. Di Tommaso et al. used county data for 2018 from Quick Stats. Checking needs Quick Stats; its API needs a free key (a user action).
- **Classes differ by parish:** corn has 11 field-years in Iberia and 1,609 in Pointe Coupee. Soybeans have 1,433 and 12,636. Fallow has 7,418 and 1,544.
- **Year to year:** 61.7 % of field-years have the same class as the year before. Sugarcane stays sugarcane 76 % of the time; fallow becomes sugarcane 88 % of the time.
- **Over 8 years:** only 481 of 11,210 fields keep one class throughout; 7,849 have two.
- **Label similarity with distance (2023):**

```
 distance between fields   share of pairs with the same class
   0   - 0.5 km            0.65
   0.5 - 1   km            0.60
   1   - 2   km            0.57
   2   - 3   km            0.55
   3   - 5   km            0.54
   5   - 7.5 km            0.52
   7.5 - 10  km            0.50
  10   - 15  km            0.51
  15   - 20  km            0.52
  20   - 30  km            0.47     (random pair, whole area: 0.46)
```

  Similarity falls steeply up to about 5 km and levels off near 0.50 from about 7.5 km. These are labels only. Similarity of the *imagery* (soil, weather) may reach further, which is checked once features exist.
- **Block counts:**

| Block size | Blocks with fields | Fields per block (median, max) | Blocks containing rice / corn (2023) |
|---|---|---|---|
| 2 km | 527 | 19, 69 | 38 / 72 |
| 5 km | 123 | 72, 353 | 26 / 31 |
| 10 km | 43 | 203, 1,016 | 19 / 15 |
| 20 km | 17 | 385, 1,834 | 12 / 8 |

- **Distance to the nearest field:** median 180 m (10th to 90th percentile: 105–312 m).
- **Clear dates per field-year** (at least half the field clear): median 30–43 depending on year and tile. 2023 is lowest (30–31) and 2025 highest (40–43, with Sentinel-2C). No field-year has fewer than 10. Tile 15RXP has as many clear dates as the others despite half the images: most extra images of the other tiles (orbit R026) hold no field pixels.
- **Odd class counts in 2024:** pasture (685) and other (695) are about double other years, and rice drops (51). This could be a real change or a change in CDL. It is noted for error analysis.

## 7. Gaps left

- Read Roberts 2017, Karasiak 2022 and Olofsson 2014 in full before writing the thesis methods chapter.
- Verify the crop calendar from an LSU AgCenter guide.
- Check the Zenodo licence of the Di Tommaso dataset.
- Find out whether annual NASS parish acreage exists for 2018–2025.
- Feature (not label) autocorrelation, once the loader exists.
