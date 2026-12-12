---
type: status
status: living
tags: [status]
---

# STATUS

Updated 2026-12-12 · laptop (Photon)

- **Now:** baseline experiment protocol drafted ([design/experiment_protocol.md](design/experiment_protocol.md)), waiting for the user's approval and decisions (multi-class or binary, cut-offs, pixel Random Forest). This semester: baselines only.
- **Done last:** literature round 3 on experiment design; full extraction on the lab PC (2026-11-27, 5.19 billion rows, 104.7 GB); pipeline handbook.
- **Next:** label purity from Earth Engine CDL, then blocks and folds (10 km), the loader, and experiment E1.
- **Waiting on:** replies from SUPARCO and NUST (Pakistani field boundaries for Stage 2).
- **Branch:** `build/training-data` (from `build/preprocessing`, which has no PR yet).

## Open decisions (user)

- Exact study area and years for Stage 1 (Iberia parish checked so far).
- Crop task: binary cane vs non-cane, or multi-class shown as cane vs non-cane (DQ-14).
- Code licence (MIT or Apache-2.0), needed before the first code milestone.
- Confirm that the company's 8 lakh digitised acres include JDW's 4.5 lakh (speaker notes, slide 8).

## Disk

Lab PC (2026-11-27): `data/processed/v1` 104.7 GB; 748 GB free.

Laptop (2026-11-06): `data/raw/csb` 3.76 GB zip + 5.4 GB unzipped; `data/raw/cdl` 2.06 GB zip + 7.9 GB unzipped; `data/interim` under 0.2 GB; conda environment 2.3 GB.

Previous, longer STATUS: [archive/kit-v1/STATUS_v1.md](archive/kit-v1/STATUS_v1.md).
