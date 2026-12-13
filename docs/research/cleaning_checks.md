---
type: research
status: done
tags: [module-a, cleaning, labels, sentinel-2c]
---

# Cleaning checks C2 (crop sequences) and C7 (odd images)

Run 2026-12-13 on the v1 store. These are steps C2 and C7 of the [experiment protocol](../design/experiment_protocol.md). Label purity (C1) is in [label_purity.md](label_purity.md).

## C7: the five Sentinel-2C images with processing version 99.05

**What they are:** `N9905` products of Sentinel-2C from 10 and 13 December 2024, on tiles 15RWP, 15RXP and 15RXQ. The other 2,903 images have versions 02.12–05.11.

**Check:** on 10 December 2024, Sentinel-2A imaged the same tiles from the same orbit (R126) with operational processing (05.11). On pixels clear in both images, the median ratio of the 99.05 image to the Sentinel-2A image was:

| Tile | Common clear pixels | Ratio range over the 10 bands |
|---|---|---|
| 15RWP | 69,268 | 1.05–1.12 |
| 15RXP | 170,077 | 1.01–1.06 |
| 15RXQ | 1,465,984 | 1.03–1.06 |

Comparisons with other dates differ by much more, because the surface and the atmosphere change between dates. Only the same-day pair isolates the processing.

**Observation:** the 99.05 images read 1–12 % brighter than the same-day operational image, in every band. The two 13 December images have **0 clear pixels** on our fields.

**Decision (protocol rule "drop them if abnormal"):** drop all five. No date is lost, because the same-day Sentinel-2A image covers 10 December. The likely cause is an early Sentinel-2C calibration, but that is not verified.

## C2: crop sequences

**Question:** are one-year switches in a field's labels (X → Y → X) label errors?

**Counts** (middle years 2019–2024, 67,260 field-years): 10,858 such switches (16.1 %). The most common, with the purity of the middle year (inner, all-pixel where no inner pixel):

| Outer → middle → outer | Count | Median purity of middle year | Share of middle years below 0.7 |
|---|---|---|---|
| sugarcane → fallow → sugarcane | 5,519 | 0.951 | 7.5 % |
| sugarcane → soybeans → sugarcane | 2,976 | 0.948 | 8.3 % |
| soybeans → corn → soybeans | 502 | 0.973 | 4.2 % |
| corn → soybeans → corn | 285 | 0.987 | 4.6 % |
| soybeans → other → soybeans | 223 | 0.870 | 15.7 % |
| soybeans → sugarcane → soybeans | 145 | 0.921 | 23.4 % |
| aquaculture → other → aquaculture | 131 | 0.918 | 18.3 % |
| sugarcane → other → sugarcane | 109 | 0.816 | 27.5 % |
| sugarcane → pasture → sugarcane | 80 | 0.621 | 65.0 % |
| soybeans → fallow → soybeans | 54 | 0.702 | 50.0 % |

For comparison, 7.7 % of all middle-year field-years are below 0.7 (median 0.98).

**Cane runs.** Lengths of unbroken cane runs that start and end inside 2018–2025, in years: 1: 469, 2: 633, 3: 2,045, 4: 1,680, 5: 540, 6: 123.

**Interpretation:**
- **The two largest patterns are the cane cycle, not errors.** Cane → fallow → cane is the fallow-and-replant year, with high purity (0.95). Cane → soybeans → cane fits soybeans grown in the fallow year; that practice is plausible but not yet checked against an LSU AgCenter source.
- **Cane runs of 3–4 years dominate,** as expected from a plant-cane crop plus 2–3 ratoons.
- **The suspicious patterns are rare, and most have low purity:** cane → pasture → cane (65 % below 0.7) and soybeans → fallow → soybeans (50 %). The 0.7 purity cut-off (C1) already removes most of them.

**Decision:** C2 removes nothing. A sequence rule would mostly remove real fallow years. Each field-year gets a `one_year_switch` flag instead, and so do 1-year cane runs. The flags are used in error analysis (E7).
