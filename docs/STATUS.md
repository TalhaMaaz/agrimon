---
type: status
status: living
tags: [status]
---

# STATUS

Updated 2026-12-13 · laptop (Photon)

- **Now:** label purity done ([research/label_purity.md](research/label_purity.md)); waiting for the user's cut-off choice (proposed: inner purity ≥ 0.7). Then blocks and folds, and the loader.
- **Done last:** literature round 3 on experiment design; full extraction on the lab PC (2026-11-27, 5.19 billion rows, 104.7 GB); pipeline handbook.
- **Next:** crop-sequence counts (C2) and the odd images (C7), then blocks and folds (10 km), the loader with the clear-share plots, and E1. Lab PC disk: v1 104.7 GB + cdl_pixels 0.3 GB.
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
