---
type: research
status: decided (cut-off 0.7, user 2026-12-13)
tags: [module-a, labels, cleaning, purity]
---

# Label purity: results and the cut-off decision

Run 2026-12-13 on the lab PC. This is cleaning step C1 of the [experiment protocol](../design/experiment_protocol.md). The code is `src/agrimon/purity.py`, the figures come from `notebooks/purity/purity_report.py`, and the outputs are `cdl_pixels/` (332 MB) and `field_purity.parquet` (2.6 MB), stored next to the v1 tables on the lab PC.

## Method

- **Lookup.** For every pixel in `pixel_index` (9,155,433) and every year 2018–2025, Earth Engine (`USDA/NASS/CDL`, band `cropland`) returns the CDL code at the pixel's centre. The codes are fetched on the tile's own 10 m grid with nearest neighbour, so each pixel gets the CDL cell that contains its centre.
- **CDL resolution.** CDL is 30 m for 2018–2023 and **10 m for 2024–2025**. We checked the Earth Engine projections on 2026-12-13; the 2024 grid origin differs from the earlier one.
- **Purity** is the share of a field's pixels whose CDL agrees with the field's label. It is computed:
  - over all pixels, and over inner pixels (20 m or more from the edge);
  - by code and by class. These differ only for `other`, which groups many CDL codes.
- **Run.** It took about 70 s of downloads plus 30 s for the table. There were no failures and no no-data pixels.

## Checks

- **Lookup against an independent path.** On the 8 sample fields, Earth Engine's 2023 codes match the local 2023 CDL GeoTIFF (read with rasterio after reprojecting the pixel centres) at **6,724 of 6,724 pixels**.
- **Pixel counts.** The three tiles hold 457,386 + 5,105,428 + 3,592,619 = 9,155,433 pixels, the same as `pixel_index`.
- **Label = majority.** CSB's label equals the most common CDL code among a field's pixels in **99.24 %** of field-years. The remaining 0.76 % are fields where our 10 m pixel-centre count and CSB's own method disagree, probably near-ties. Their share is not checked yet.
- **Unit tests:** `tests/test_purity.py`, 3 tests (all against inner purity, the `other` class, and fields with no inner pixel).

## Results (observations)

![Field-years kept per class by cut-off](figures/purity_kept.png)

![Inner purity per class](figures/purity_by_class.png)

**Median purity per class** (all pixels / inner pixels):

| Class | Field-years | Median, all pixels | Median, inner | 10th percentile, inner |
|---|---|---|---|---|
| sugarcane | 55,605 | 0.929 | 0.989 | 0.857 |
| soybeans | 14,069 | 0.872 | 0.961 | 0.678 |
| fallow | 8,962 | 0.822 | 0.950 | 0.695 |
| other | 3,502 | 0.820 | 0.903 | 0.571 |
| pasture | 3,221 | 0.793 | 0.870 | 0.469 |
| aquaculture | 1,759 | 0.810 | 0.926 | 0.579 |
| corn | 1,620 | 0.881 | 0.968 | 0.790 |
| rice | 942 | 0.781 | 0.888 | 0.527 |

**Field-years kept, by cut-off on inner purity** (class purity):

| Class | All | ≥ 0.6 | ≥ 0.7 | ≥ 0.8 | ≥ 0.9 |
|---|---|---|---|---|---|
| sugarcane | 55,605 | 54,320 (98 %) | 53,445 (96 %) | 51,735 (93 %) | 47,443 (85 %) |
| soybeans | 14,069 | 13,124 (93 %) | 12,480 (89 %) | 11,527 (82 %) | 9,683 (69 %) |
| fallow | 8,962 | 8,432 (94 %) | 7,997 (89 %) | 7,281 (81 %) | 5,880 (66 %) |
| other | 3,502 | 3,091 (88 %) | 2,782 (79 %) | 2,348 (67 %) | 1,768 (50 %) |
| pasture | 3,221 | 2,631 (82 %) | 2,310 (72 %) | 1,922 (60 %) | 1,489 (46 %) |
| aquaculture | 1,759 | 1,563 (89 %) | 1,442 (82 %) | 1,266 (72 %) | 976 (55 %) |
| corn | 1,620 | 1,562 (96 %) | 1,523 (94 %) | 1,434 (89 %) | 1,240 (77 %) |
| rice | 942 | 798 (85 %) | 708 (75 %) | 599 (64 %) | 446 (47 %) |

Further observations:
- **Inner pixels are much purer than all pixels.** Sugarcane's median rises from 0.93 to 0.99 and fallow's from 0.82 to 0.95. Most mixing is at field edges, as the 20 m edge rule assumed.
- **No inner pixel:** 336 field-years (42 fields × 8 years) have no inner pixel.
- **Pasture is least pure, and varies by year:** inner median 0.74 in 2023 against 0.93 in 2024.
- **2024 and 2025 are a little purer for most classes.** This is consistent with CDL moving to 10 m, but not proven.
- **`other` fields:** median inner purity is 0.80 by code and 0.90 by class. These fields mix several non-crop covers.

## Interpretation and proposal

- **Use inner purity.** The models train on inner pixels (protocol C3), so inner purity measures the labels of the pixels the model actually sees. For the 336 field-years with no inner pixel, use the all-pixel purity, matching the 10 m fallback in C3.
- **Proposed cut-off: inner class purity ≥ 0.7.** It keeps 89–96 % of the four largest classes and 72–82 % of rice, pasture, aquaculture and other, leaving rice at 708 field-years.
  - At 0.8, rice falls to 599 and pasture to 60 %.
  - At 0.9, half of the rare classes go.
- **E8 tests the choice.** It reruns Random Forest at 0.6 and 0.8, so we can show the results do not hinge on 0.7.
- **Test sets are not filtered** (protocol 5.3). Purity is used to report results by purity band.

**Decision (user, 2026-12-13):** inner class purity ≥ 0.7 (all-pixel purity for field-years with no inner pixel).
