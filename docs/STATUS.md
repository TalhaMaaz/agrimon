---
type: status
status: living
tags: [status]
---

# STATUS

Updated 2026-12-13 · laptop (Photon)

- **Now:** E1: 7 of 9 baselines finished. The lab PC is still running LightGBM + time features, then the pixel export and the pixel Random Forest (`~/agrimon/queue_e1.sh`, log `data/results/train.log`, `QUEUE_DONE` in `queue_e1.out`). Laptop runs are done; predictions are in laptop `data/results/e1_*`.
- **Done last:** literature round 3 on experiment design; full extraction on the lab PC (2026-11-27, 5.19 billion rows, 104.7 GB); pipeline handbook.
- **Next:** copy the remaining lab runs to the laptop, run `notebooks/results/e1_report.py`, write `docs/research/e1_results.md`; then E4, E5, E2, E3, E7, E8. Open: NASS Quick Stats key (user) for E6; laptop NVIDIA driver (only for deep models).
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
