---
type: status
status: living
tags: [status]
---

# STATUS

Updated 2026-12-13 · laptop (Photon)

- **Now:** loader built and run; feature table ready (89,680 field-years, 82,990 training rows). Waiting for the user's OK on minimum clear share 0.5 ([research/loader_checks.md](research/loader_checks.md)). Then the pixel sample export and E1.
- **Done last:** literature round 3 on experiment design; full extraction on the lab PC (2026-11-27, 5.19 billion rows, 104.7 GB); pipeline handbook.
- **Next:** pixel sample export (pixel Random Forest), the training/evaluation code (folds, tuning, block bootstrap), then E1. Lab PC disk: v1 104.7 GB + cdl_pixels 0.3 GB + features about 0.4 GB.
- **Waiting on:** replies from SUPARCO and NUST (Pakistani field boundaries for Stage 2).
- **Branch:** `build/training-data` (from `build/preprocessing`, which has no PR yet).

## Open decisions (user)

- Exact study area and years for Stage 1 (Iberia parish checked so far).
- Code licence (MIT or Apache-2.0), needed before the first code milestone.
- Confirm that the company's 8 lakh digitised acres include JDW's 4.5 lakh (speaker notes, slide 8).

## Disk

Lab PC (2026-11-27): `data/processed/v1` 104.7 GB; 748 GB free.

Laptop (2026-11-06): `data/raw/csb` 3.76 GB zip + 5.4 GB unzipped; `data/raw/cdl` 2.06 GB zip + 7.9 GB unzipped; `data/interim` under 0.2 GB; conda environment 2.3 GB.

Previous, longer STATUS: [archive/kit-v1/STATUS_v1.md](archive/kit-v1/STATUS_v1.md).
