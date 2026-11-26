---
type: spike
status: done
tags: [spike, sentinel-2, imagery, module-a]
phase: preprocessing
---

# S03: Sentinel-2 imagery check (Iberia and Pointe Coupee, 2018 to 2025)

Run on 2026-11-13 under [the preprocessing brief](../../BRIEF_phase_preprocessing.md), stage 1. Trace: [timeline](../../timeline/preprocessing.md). Scripts: `notebooks/exploration/s03_*.py`. Outputs: `data/interim/s03/`.

## Question

Is there enough clear Sentinel-2 imagery over the study fields, in every year, to build per-field time series, and can the laptop extract it in reasonable time?

## Pass rules (set before any imagery was read)

A "clear date" for a field is a pass where at least 80 % of its 20 m scene-classification (SCL) pixels are clear (classes 4, 5, 6, 7).

| Rule | Statement |
|---|---|
| P1 coverage | Every month of 2018 to 2025 has L2A items for all three tiles |
| P2 clear dates | In every parish and year: median field has at least 20 clear dates, and 90 % of fields at least 12 |
| P3 gaps | Between 1 March and 31 October: median field's longest gap between clear dates at most 45 days, and 90 % of fields at most 75 days |
| P4 cost | Full extraction (11,210 fields, chosen years, 10 bands) needs at most 24 hours on the laptop and at most 50 GB |

Years failing P1 to P3 are dropped rather than the rule relaxed.

## Method

1. **Fields and tiles.** 11,210 CSB fields (Iberia 5,632; Pointe Coupee 5,578). Both parishes are in UTM zone 15N and need three tiles. Each field got one primary tile, the one that contains it whole (tiles overlap by about 10 km).
2. **SCL scan.** For every pass of 2018 to 2025, the 20 m SCL window over the fields was read (a few MB each) and clear pixels counted per field. 1,909 items, none failed, about 55 s per year.
3. **Duplicates.** The same acquisition can appear twice, reprocessed with a newer baseline. The newest processing was kept (247 older items dropped).
4. **Band test.** All 10 reflectance bands were read for whole field windows on a few dates to measure time and size, and to check the processing-baseline offset.
5. **NDVI sample.** For 563 fields (one 6 x 6 km block per parish, fields shrunk by 10 m), red, near-infrared and SCL were read for every pass of 2022 and 2023.

## Observations

**Coverage.** One relative orbit (R126) covers the area: a pass every 5 days, 63 to 80 per year.

| Fields per primary tile | 15RWP | 15RXP | 15RXQ |
|---|---|---|---|
| Iberia | 695 | 4,937 | |
| Pointe Coupee | | 2,395 | 3,183 |

**Clear dates and gaps** (`data/interim/s03/clear_summary.csv`):

| Parish | Year | Passes | Clear dates, median | Clear dates, 10th pct | Longest gap Mar to Oct, median (days) | Gap, 90th pct | P2 | P3 |
|---|---|---|---|---|---|---|---|---|
| Iberia | 2018 | 68 | 32 | 28 | 30 | 55 | pass | pass |
| Iberia | 2019 | 71 | 35 | 31 | 35 | 45 | pass | pass |
| Iberia | 2020 | 72 | 34 | 30 | 25 | 40 | pass | pass |
| Iberia | 2021 | 68 | 30 | 26 | 25 | 39 | pass | pass |
| Iberia | 2022 | 73 | 34 | 31 | 35 | 60 | pass | pass |
| Iberia | 2023 | 67 | 28 | 24 | 47.5 | 60 | pass | **fail** |
| Iberia | 2024 | 63 | 29 | 25 | 45 | 50 | pass | pass |
| Iberia | 2025 | 80 | 37 | 33 | 35 | 45 | pass | pass |
| Pointe Coupee | 2018 | 69 | 34 | 29 | 25 | 40 | pass | pass |
| Pointe Coupee | 2019 | 71 | 35 | 30 | 30 | 40 | pass | pass |
| Pointe Coupee | 2020 | 72 | 38 | 33 | 26 | 28 | pass | pass |
| Pointe Coupee | 2021 | 68 | 30 | 25 | 25 | 39 | pass | pass |
| Pointe Coupee | 2022 | 72 | 32 | 28 | 35 | 50 | pass | pass |
| Pointe Coupee | 2023 | 68 | 30 | 27 | 50 | 60 | pass | **fail** |
| Pointe Coupee | 2024 | 64 | 29 | 26 | 40 | 65 | pass | pass |
| Pointe Coupee | 2025 | 80 | 38 | 34 | 25 | 35 | pass | pass |

No field in Iberia had a clear date in February 2019.

**Processing baseline.** Baselines run from 02.12 (2018) to 05.11 (2025). In the files, the red band's 1st percentile is about 100 to 270 for baseline 02.12 and about 1,070 to 1,190 for baseline 05.x; the files' offset and scale tags are 0 and 1 (`band_test.csv`).

**Cost** (`cost_options.csv`; download rate measured at about 1.2 MB/s):

| Window | Size at 10 m | Raw per date | Seconds per date | Passes worth reading, 8 years | Hours, 8 years |
|---|---|---|---|---|---|
| Iberia in 15RWP | 776 x 2,608 | 22 MB | 9.5 | 380 | 1.0 |
| Iberia in 15RXP | 4,110 x 3,571 | 161 MB | 125 | 402 | 14.0 |
| Pointe Coupee in 15RXP | 3,986 x 2,206 | 97 MB | 81 | 397 | 8.9 |
| Pointe Coupee in 15RXQ | 4,510 x 3,762 | 187 MB | 118 | 405 | 13.3 |
| **Total** | | | | | **37.2** |

"Worth reading" means at least 5 % of the group's fields are clear in that pass. Read times varied by a factor of up to three between runs of the same window.

**NDVI sample** (median of field medians, by month; 2022):

| Class | Jan | Mar | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|
| sugarcane | 0.21 | 0.21 | 0.48 | 0.68 | 0.78 | 0.81 | 0.79 | 0.65 | 0.30 | 0.25 |
| soybeans | 0.23 | 0.22 | 0.36 | 0.68 | 0.73 | 0.54 | 0.18 | 0.18 | 0.25 | 0.31 |
| fallow | 0.22 | 0.23 | 0.19 | 0.17 | 0.18 | 0.24 | 0.21 | 0.21 | 0.25 | 0.29 |
| pasture | 0.46 | 0.55 | 0.69 | 0.71 | 0.73 | 0.76 | 0.61 | 0.51 | 0.48 | 0.47 |

- Sample fields had a median of 31 clear observations per year.
- 54 of the 55 fields labelled fallow in 2022 were labelled sugarcane in 2023.
- Cane after fallow and cane after cane have the same curve from January to October in this sample.

![NDVI curves](figures/S03_ndvi_curves.png)

## Interpretation

- **P1 and P2 pass for all years. P3 passes for seven years and fails narrowly for 2023** (median gap 47.5 and 50 days against 45). 2023 is the only year with the S02 purity check.
- **The offset is real and unhandled by the source:** values from baseline 04.00 onward need 1000 subtracted. Without it, NDVI from 2022 onward would be biased.
- **P4 fails as tested for eight years** (about 37 h against 24 h). The limit is the download rate, not the laptop. About 4.7 hours per year, so five years fit inside 24 hours. Smaller windows and skipping cloudy passes are already included in the 37 hours.
- **The calendar year works as the season window.** Cane greens up from April, peaks July to September and is cut October to December; by December it is back at winter level. The classes separate clearly in time: soybeans collapse in August to September while cane stays green, fallow stays flat.
- **Fallow is part of the cane rotation,** so "fallow" in a cane parish mostly means "cane next year". That matters for how the class is read, and for health monitoring later.
- **Disk (estimate, not measured):** the fields hold about 9.2 million 10 m pixels before the inner buffer. All pixels, 10 bands, about 33 clear dates, 8 years is about 48 GB uncompressed; the buffer and compression should bring it well under the 50 GB cap. To be measured in stage 2.

## Decisions for the user

1. **Years.** Recommendation: extract all eight (2018 to 2025), accepting about 37 hours spread over two or three resumable runs, because imagery is slow to fetch and cheap to keep. Alternative: five years inside the 24-hour rule.
2. **2023.** By the rule it fails P3. Recommendation: extract it, flag it as "sparser", and keep it out of validation; use it only as an extra, harder test year.
3. **Season window.** Calendar year of the label.
4. **Classes.** Sugarcane, soybeans, fallow, pasture (grass and hay), aquaculture, corn, rice, other. Rule: a class is kept if it has at least 1 % of the 89,680 field-years; woody wetlands (1.0 %) is not a crop and goes to "other".
