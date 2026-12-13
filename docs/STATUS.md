---
type: status
status: living
tags: [status]
---

# STATUS

Updated 2026-12-13 · laptop (Photon)

- **Now:** E1: 8 of 9 baselines done; the pixel Random Forest is running on the lab PC (fold 1 took about 55 min, so it should finish about 05:00 lab time on 2026-12-14). The interim E1 report on 8 models is in laptop `data/results/e1_report_interim.md`.
- **Done last:** literature round 3 on experiment design; full extraction on the lab PC (2026-11-27, 5.19 billion rows, 104.7 GB); pipeline handbook.
- **Next (user: start 2026-12-14, when both PCs are free):** (1) copy the pixel Random Forest run, run the full E1 report, write `docs/research/e1_results.md`, E5 calibration; (2) add split modes to `train.py` (random for E4, year and parish for E2/E3) and options for purity cut-off and fold file; (3) laptop: E4 + E8 variants (clear share 0.3/0.7, purity 0.6/0.8, 5 km blocks, slots 10-day NaN / 5-day NaN with LightGBM, Mar–Feb window), built from a copy of `field_dates_e20`; (4) lab: E8 edge variants 10/30 m (stage 1 rerun); (5) E2, E3, E7 with the primary model from E1. Open: NASS key (user) for E6.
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
