---
type: status
status: living
tags: [status]
---

# STATUS

Updated 2026-12-14 · laptop (Photon)

- **Now:** E1 done ([research/e1_results.md](research/e1_results.md)) and E7 done ([research/e7_errors.md](research/e7_errors.md)). E5 'before' numbers are in the LOG. The E2–E8 queue runs on the lab PC (`~/agrimon/queue_e2e8.sh`, log `queue_e2e8.out`; started 2026-12-14 16:09 lab time, about a day). The laptop is not used for training (user, 2026-12-14).
- **Done last:** literature round 3 on experiment design; full extraction on the lab PC (2026-11-27, 5.19 billion rows, 104.7 GB); pipeline handbook.
- **Next:** as each queue step finishes: copy `e2_*/e3_*/e4_*/e5_*/e8_*` runs to the laptop, write a results note per experiment (E4, E3, E5 with isotonic calibration, E2, E8), then a draft PR for `build/training-data`. Open: NASS key (user) for E6.
- **Waiting on:** replies from SUPARCO and NUST (Pakistani field boundaries for Stage 2).
- **Branch:** `build/training-data` (from `build/preprocessing`, which has no PR yet).

## Decided recently

- Study area and years for Stage 1: **Iberia and Pointe Coupee parishes, 2018–2025** (user, 2026-12-14; already used by all data and experiments).

## Open decisions (user)

- Code licence (MIT or Apache-2.0), needed before the first code milestone.
- Confirm that the company's 8 lakh digitised acres include JDW's 4.5 lakh (speaker notes, slide 8).

## Disk

Lab PC (2026-11-27): `data/processed/v1` 104.7 GB; 748 GB free.

Laptop (2026-11-06): `data/raw/csb` 3.76 GB zip + 5.4 GB unzipped; `data/raw/cdl` 2.06 GB zip + 7.9 GB unzipped; `data/interim` under 0.2 GB; conda environment 2.3 GB.

Previous, longer STATUS: [archive/kit-v1/STATUS_v1.md](archive/kit-v1/STATUS_v1.md).
