---
type: map
status: living
tags: [map, status, overview]
---

# Project map

All of AgriMon on one page: what the parts are, how they connect, and where each part stands. Updated at the end of every session. For today's details, see [STATUS.md](STATUS.md); for the history, see [LOG.md](LOG.md).

Updated 2026-12-15.

## The goal in one line

A sugar mill should be able to open a map and see **which fields are sugarcane** (Module A), **how healthy they are now** (Module B) and, roughly, **how much they will yield** (Module C). Stage 1 builds this on open Louisiana data; Stage 2 adapts it to Pakistan.

## How the parts connect

```
 OPEN DATA (USA)                 PIPELINE (lab PC)                MODULE A: crop type              PRODUCT
 ───────────────                 ─────────────────                ───────────────────              ───────
 CSB field boundaries ──┐
                        ├──► 11,210 fields ──┐
 CDL crop labels ───────┘   (Iberia + Pointe │
        │                    Coupee)         ├──► pixel store ──► feature table ──► models ──────► web map
        │                                    │    5.19 bn rows    89,680 rows       E1: LightGBM    (replay old
 Sentinel-2 images ──────────────────────────┘    104.7 GB        × 518 numbers     is best         fields)
 2018–2025                                                              │                │
        │                                                               │                ▼
        │                                         checks: purity, ──────┘          tests E2–E8:
        │                                         clouds, edges                    next year? new place?
        │                                                                          honest? trustworthy?
        │                                                                          where does it fail?
        │
        └──────────────────────────────────────────────────────► MODULE B: crop health ──► health layer
                                                                  (cane curve against       on the map
 NASS statistics (E6) ─── independent check of cane area          the expected cycle)
                                                                  MODULE C: yield (short note)

 STAGE 2: the same chain on Pakistani data (waiting on SUPARCO and NUST)
```

## Where each part stands

| Part | What it is | Status | Read more |
|---|---|---|---|
| Study area and data | Iberia and Pointe Coupee parishes, 2018–2025, 8 crop classes | ✅ decided (Louisiana 2026-10-27; parishes and years confirmed 2026-12-14) | [dataset_catalogue.md](research/dataset_catalogue.md) |
| Pipeline | fields, satellite pixels and labels stored on the lab PC | ✅ done 2026-11-27 | [pipeline_handbook.html](learning/pipeline_handbook.html) |
| Cleaning checks | label purity, cloud cover, field edges, odd images, crop sequences | ✅ done | [label_purity.md](research/label_purity.md), [cleaning_checks.md](research/cleaning_checks.md), [loader_checks.md](research/loader_checks.md) |
| Spatial folds | 10 km blocks, 5 folds, so tests use unseen areas | ✅ done | [splits.md](research/splits.md) |
| Experiment plan | the questions, tests and comparisons, fixed in advance | ✅ approved 2026-12-13 | [experiment_protocol.md](design/experiment_protocol.md) |
| **E1** baselines | which simple model is best? | ✅ LightGBM: macro F1 0.768, cane F1 0.971 | [e1_results.md](research/e1_results.md), [training_handbook.html](learning/training_handbook.html) |
| **E7** errors | where does it fail? | ✅ small fields and mixed labels | [e7_errors.md](research/e7_errors.md) |
| **E4** random split | would a lazy test overstate the score? | ✅ trained, audited; note to write | [run_audit.md](research/run_audit.md) |
| **E3** parish swap | does it work in a new place? (Pakistan rehearsal) | ✅ trained, audited; note to write | [run_audit.md](research/run_audit.md) |
| **E5** calibration | can its "90 % sure" be trusted? | ✅ rerun trained, audited; isotonic step to run | [LOG.md](LOG.md) |
| **E2** new years | does it work next season? | ✅ trained, audited; note to write | [run_audit.md](research/run_audit.md) |
| **E8** sensitivity | do results survive other cleaning choices? | ✅ trained, audited; note to write | [run_audit.md](research/run_audit.md) |
| **E6** NASS check | does predicted cane area match official statistics? | ⛔ needs the user's NASS Quick Stats key | – |
| Deep models | can a neural network beat LightGBM? | 🔜 next semester, lab GPU | – |
| Web map (Module A) | predictions on a map, replaying old fields | 🔜 after E2–E8 | [product_spec.md](design/product_spec.md) |
| Module B: health | is a cane field behind its expected cycle? | 🔜 after the map | [SRS.md](design/SRS.md) |
| Module C: yield | a model or a feasibility note | 🔜 low priority | – |
| Stage 2: Pakistan | the same chain on Pakistani data | ⛔ waiting on SUPARCO and NUST | [pakistan_playbook.md](research/pakistan_playbook.md) |

✅ done · ⏳ running or queued · 🔜 later · ⛔ blocked

## Why the experiments exist

Each experiment answers one question an examiner or a paying mill would ask:

```
E1  Does it work, and which simple model is best?        → the yardstick for everything later
E4  Is the score honest, or inflated by neighbours?      → trust in every other number
E2  Will it work next season?                            → what a mill actually needs
E3  Will it work somewhere new?                          → rehearsal for Pakistan
E5  Can its confidence be trusted?                       → the map and Module B use confidence
E6  Does it agree with official statistics?              → the only check not based on CDL labels
E7  Where does it fail?                                  → small fields: the warning for Pakistan
E8  Do the results depend on arbitrary settings?         → the numbers are not luck
```

## Machines

```
laptop (Photon)  code, tests, reports, write-ups    no training (user, 2026-12-14)
lab PC           pixel store (105 GB), all training  watch it with: python tools/lab_progress.py
lab GPU PCs      deep models, next semester          on request
```
