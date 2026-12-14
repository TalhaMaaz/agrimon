---
type: status
status: living
tags: [status]
---

# STATUS

Updated 2026-12-14 · laptop (Photon). Everything on one page: [project_map.md](project_map.md).

- **Now:** Module A experiments.
  - **Done:** E1 ([research/e1_results.md](research/e1_results.md)): LightGBM is best, macro F1 0.768, cane F1 0.971. E7 ([research/e7_errors.md](research/e7_errors.md)): mixed labels and small fields fail most. E5 "before calibration" numbers are in the LOG.
  - **Running** on the lab PC: the E2–E8 queue (`~/agrimon/queue_e2e8.sh`, log `queue_e2e8.out`; started 2026-12-14 16:09 lab time, about a day). Watch it from the laptop with `python tools/lab_progress.py`.
  - The laptop does not train (user, 2026-12-14).
- **Done last:**
  - split modes for E2–E4, calibration code, and the E7 report (`1d69a86`);
  - training handbook (`docs/learning/training_handbook.html`);
  - project map;
  - new working rule: a plain "what and why" before each step;
  - working kit updated (CLAUDE.md, hypothesis register, design questions, README).
- **Next:** as queue steps finish:
  - copy the `e2_*`, `e3_*`, `e4_*`, `e5_*` and `e8_*` runs to the laptop;
  - write one results note per experiment (E4, E3, E5 with isotonic calibration, E2, E8);
  - then open draft PRs. Each step starts with a "what and why" for the user.
- **Waiting on:**
  - the user: a NASS Quick Stats key for E6;
  - SUPARCO and NUST: Pakistani field boundaries for Stage 2.
- **Branches:**
  - `build/training-data` (current), cut from `build/preprocessing`. Neither has a PR yet; both are due.
  - `docs/presentation`: the presentation session, in the worktree `../agrimon-presentation`.
  - `chore/kit-v2-rules`: draft PR #36, waiting on the user.

## Decided recently

- Study area and years for Stage 1: **Iberia and Pointe Coupee parishes, 2018–2025** (user, 2026-12-14; already used by all data and experiments).
- Primary model for E2, E3 and E7: LightGBM. It was chosen on inner-fold scores, as named in advance (2026-12-14).

## Open decisions (user)

- Code licence (MIT or Apache-2.0), needed before the first code milestone PR.
- Confirm that the company's 8 lakh digitised acres include JDW's 4.5 lakh (speaker notes, slide 8).

## Disk

- **Lab PC (2026-12-14):** `data/processed/v1` 101 GB (pixel store, tables, field dates, pixel slots); `data/results` 16 MB; 743 GB free.
- **Laptop (2026-12-14):** `data/raw` 19 GB (CSB and CDL downloads); `data/interim` 0.7 GB; `data/processed` 0.2 GB (feature table, purity table); `data/results` 33 MB; conda environment about 2.3 GB.

Previous, longer STATUS: [archive/kit-v1/STATUS_v1.md](archive/kit-v1/STATUS_v1.md).
