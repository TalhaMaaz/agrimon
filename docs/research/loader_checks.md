---
type: research
status: done (minimum clear share 0.5, user 2026-12-13)
tags: [module-a, loader, cleaning, validation]
---

# Loader: as built, and its checks

Built and run 2026-12-13. The code is `src/agrimon/loader.py` (settings in `configs/features.yaml`) and `src/agrimon/features.py`. Protocol sections 2.1, 2.2 and 3.1: [experiment_protocol.md](../design/experiment_protocol.md).

## What it does

```
 pixel store (5.19 bn rows, 105 GB)
   │  stage 1, lab PC, DuckDB, ~12 min:
   │  inner pixels (C3: 20 m, fallback 10 m) · clear SCL 4-7 (C4) · 0 < band <= 10000 (C5) · 5 odd images out (C7)
   ▼
 field_dates_e20: one row per field and image, band medians        3,407,981 rows
   │  stage 2, ~1 min:
   │  dates with clear share < 0.5 out (C6) · NDVI, NDWI, NDRE · 10-day slots · gaps filled · mask columns
   ▼
 slots_e20_c50_d10_fill_jan: one row per field-year                89,680 rows × (481 values + 37 masks)
   + labels, purity, fold, C2 flags, train_ok (purity >= 0.7)      82,990 training rows
```

- **Stage 1** selected 6,273,733 of 9,155,433 pixels (68.5 %) by the edge rule.
- **Memory fix.** The first run ran out of memory on 15RXQ 2023: DuckDB's median keeps every value of a group. Images are now read in batches of 20. Results are unchanged, because a group is one image and one field.
- **Indices** are computed from a date's band medians:
  - NDVI = (B08 − B04)/(B08 + B04);
  - NDWI = (B03 − B08)/(B03 + B08), after McFeeters (1996);
  - NDRE = (B8A − B05)/(B8A + B05).

## Removal and coverage (main setting)

| Step | Effect |
|---|---|
| C3 edge | 68.5 % of pixels kept |
| C6 clear share ≥ 0.5 | 363,878 of 3,407,981 field-dates removed (10.7 %) |
| C7 odd images | 5 images removed |
| C8 too few real slots | **nothing removed**: the minimum is 11 real slots of 37, the 1st percentile 20, the median 26 |
| Coverage | **all 89,680 field-years have features** |
| C1 purity < 0.7 (training only) | 6,690 field-years not used for training |

Training rows per class: sugarcane 53,668; soybeans 12,515; fallow 8,030; other 2,784; pasture 2,311; corn 1,527; aquaculture 1,447; rice 708.

## Check 1: do the curves look like the crops?

![NDVI by slot per class](figures/ndvi_curves_by_class.png)

**Observation:**
- **Sugarcane** greens up from April, stays near 0.78 from July to September, and drops from October to December. That is its long season and the harvest.
- **Soybeans** peak sharply in June–July; **corn** earlier, in May–June.
- **Rice** dips below 0 in April: flooded fields.
- **Pasture** stays green all year; **fallow** stays low until a late rise.
- **Aquaculture** and **other** spread widely.

**Interpretation:** the features carry the expected crop calendars, so the loader is doing what it should.

## Check 2: minimum clear share (C6), decided 0.5 (user, 2026-12-13)

![NDVI deviation by clear share](figures/clear_share_ndvi_deviation.png)

**What was measured:** for each field-date, the difference between its NDVI and the same field's NDVI on the nearest very clear date (clear share ≥ 0.9, a different day within 10 days). Real change over a few days is part of this, so even very clear dates differ by 0.031 (median).

| Clear share | Field-dates | Median NDVI difference | 90th percentile |
|---|---|---|---|
| 0.0–0.1 | 74,531 | 0.113 | 0.405 |
| 0.2–0.3 | 59,974 | 0.076 | 0.298 |
| 0.4–0.5 | 56,417 | 0.064 | 0.256 |
| 0.5–0.6 | 57,026 | 0.060 | 0.236 |
| 0.7–0.8 | 66,306 | 0.053 | 0.212 |
| 0.9–1.0 | 2,407,720 | 0.031 | 0.121 |

What each cut-off costs, in real 10-day slots per field-year:

| Minimum clear share | Median | 1st percentile | Minimum |
|---|---|---|---|
| none | 28 | 22 | 15 |
| 0.3 | 26 | 21 | 15 |
| 0.5 | 26 | 20 | 11 |
| 0.7 | 25 | 19 | 10 |

**Observation:**
- The error falls steadily as clear share rises. There is no sharp step.
- Below about 0.3, the 90th-percentile error is 0.30–0.41, which is badly distorted.
- Any cut-off from 0.3 to 0.7 costs at most 1–3 real slots at the median.

**Proposal: keep 0.5.** It removes the worst dates at almost no cost in coverage. 0.7 is a little cleaner and costs one more slot. E8 runs 0.3 and 0.7 as well, so the choice is tested either way.

## Check 3: block size on the features (protocol 3.1, before E1)

![Feature difference by distance](figures/feature_similarity_distance.png)

**What was measured:** for 3 M random pairs of fields in 2023, the difference between their 481 standardised slot features, by the distance between the fields. A ratio of 1 is the difference of a random pair.

**Observation:**
- Fields under 0.5 km apart differ by only 0.73 of a random pair.
- The ratio rises steeply to 0.95 at 3–5 km, then flattens: 0.98 at 7.5–10 km, and 0.98–0.99 up to 20 km.
- Beyond 20 km it rises again (1.04 at 25–30 km). That is the difference between regions; the two parishes are about 60 km apart.

**Interpretation:**
- Feature similarity levels off at about the same distance as label similarity (7.5–10 km). So **10 km blocks stand**, with no gap needed.
- The rise beyond 20 km is a regional gradient, which is what the parish swap (E3) tests.
