---
type: brief
status: done (phase finished 2026-12-13)
tags: [brief, preprocessing, module-a]
---

# Brief: research, checks and preprocessing, up to the point of model building

Three unattended stages (user, 2026-11-13), each ending with a stop and a short report so the user can decide before the next one starts. Claude works alone inside a stage, tests and checks everything, and never builds a model. After stage 3 the user reviews the dossier (section 7).

| Stage | Sections | Stops with |
|---|---|---|
| 1. Verify and test | 4.1, 4.2 | a report in chat and in `docs/research/spikes/S03_imagery.md`: findings, and a recommendation for the years, season window and class list (4.3), for the user to confirm |
| 2. Build the data | 4.3 (as confirmed), 4.4, 4.5 | a report of what was extracted, what is missing and anything unexpected |
| 3. Prepare for training | 4.6 to 4.9 | the dossier |

Read first: `CLAUDE.md`, `docs/STATUS.md`, the last entries of `docs/LOG.md`, then this file. Read on demand: `docs/research/` (dataset notes, S01, S02), `docs/design/` (requirements, hypotheses, design questions).

## 1. Decisions already made (user, 2026-11-13)

- **Product framing:** a field monitoring system. Fields are already marked; the system reads satellite pixels inside them and reports crop, health and yield. CSB plays the role of the mill's marked fields and is also the answer key (crop per year).
- **Study area:** Iberia parish plus **Pointe Coupee** parish. Chosen by Claude from the CSB file (2023): 5,578 fields, 3,107 cane (56 %), with soybeans (1,427), pasture, corn and rice, about 83 km from Iberia and not adjacent. Iberia is 75 % cane with mostly fallow as the other class, so Pointe Coupee adds the crop mix a multi-class model needs and a real spatial test. If a check shows Pointe Coupee is unsuitable (for example too few clear images), pick another parish by the same reasoning and record why.
- **Task:** multi-class crop type per field. Propose the class list from the data (for example cane, soybeans, fallow, rice, corn, pasture, aquaculture, other) with counts per parish and year; rare classes merge into "other" by a rule stated before looking at results.
- **Field representation:** B (pixel sets, PSE-TAE / L-TAE family) is the main approach, with attention pooling as the planned improvement; A (per-field statistics) is the reference for Random Forest and LightGBM. Store data so that C (all pixels) and E (pixel-level) remain possible later.
- **Models are not built in this run.** No training of any model, including baselines.

## 2. Rules for this run (they override CLAUDE.md rule 10 for this phase only)

- **No git and no GitHub at all.** No commits, branches, pushes, PRs or issues. The user makes a single commit when the phase ends. Do not touch the open PR #36 or the current branch.
- **Never block on the user inside a stage.** When something is ambiguous, choose the sensible default, record it under "Assumptions" in the dossier, and continue.
- **When a step is blocked** (network refused, source down, permission denied, licence unclear): do not work around it. Log it in the timeline, skip to the next task, and list it in the dossier under "Blocked".
- **Disk:** at most 50 GB of new data. Never store whole Sentinel-2 scenes; read windows and keep per-field data only. Report disk use in the dossier.
- **Honesty:** never invent numbers, sources, licences or API behaviour. Every figure in the dossier names the file or output that produced it. Every literature claim is checked at the source in this run or marked "not verified".
- **Thresholds before results:** every check states its pass rule before it is run, as in S01 and S02.
- **Resumable:** every long step is chunked, skips finished chunks on re-run, and logs progress, so a new session told "continue the brief" picks up where the last one stopped. Keep `docs/STATUS.md` current enough for that.
- **Environment:** the existing `agrimon-spikes` conda environment may be extended; record every added package and re-export the pinned lock file.
- **Obsidian:** notes in `docs/` carry frontmatter, relative links, ASCII diagrams.

## 3. Trace (so the user can audit every step)

Write `docs/timeline/preprocessing.md` while working, not at the end. One line per meaningful step with a time and a type: `STEP`, `DECISION` (with the reason and the alternative), `RESULT` (with the number and the file it came from), `TURN` (changed direction, and why), `DEAD END`, `FIX` (own mistake corrected), `ASSUMPTION`, `BLOCKED`. Append a session entry to `docs/LOG.md` at each stopping point.

## 4. Work, in order

**4.1 Verify the plan against sources (literature round 2).** Read the papers (PDFs in `papers/` where present, otherwise the publisher page) and record findings in `docs/research/`:
- PSE-TAE and L-TAE (Garnot et al.): pixels sampled per field, whether the same pixels are kept across dates, normalisation, extra geometric features, input bands, reported results and compute. Availability and licence of reference code.
- Attention pooling for sets or bags (multiple-instance learning): the standard formulation and its use in remote sensing.
- TempCNN (Pelletier 2019): input format and settings.
- Early-season crop classification: how it is evaluated.
- Louisiana sugarcane calendar (planting, ratoon cycle, harvest) from an official source, to fix the season window per label year.
- CSB and CDL: release timing per year, and what `CDL20xx` means for a multi-year crop.
- NASS parish-level sugarcane yields (design question DQ-22): do they exist for both parishes, and for which years?
- Stage 2 data: the NUST Zenodo dataset (fields, crops, sugarcane counts, licence) and anything else usable for Pakistan.
- Remote-sensing foundation models that could run on a 6 GB GPU: candidates only, clearly marked as such.

**4.2 S03, the imagery check.** Sample about 200 fields across both parishes and several years. Source: Sentinel-2 L2A from Planetary Computer (STAC); fall back to Earth Search if blocked. Measure clear observations per field per season after SCL cloud masking, the longest gaps, extraction time per field-year, disk per field-year, band and resolution handling, and whether L2A covers the early years. State pass rules first. Write `docs/research/spikes/S03_imagery.md` with figures and a notebook in `notebooks/exploration/`.

**4.3 Decide the years.** From S03 and the label checks, fix the years used and the season window. Record the reasoning.

**4.4 Field table.** For both parishes and all chosen years: repair geometry, apply an inner buffer (test 10, 20 and 30 m against label purity and remaining pixel count), minimum clean pixel count, per-field purity from the CDL raster as in S02 (extend S02 to Pointe Coupee and to the other years), class label per year, spatial block ID. Save as Parquet with a data dictionary.

**4.5 Extraction pipeline.** Package code under `src/agrimon/` with tests. Per field and date: the 10 reflectance bands at 10 m, SCL mask, clear-pixel count. Store (a) per-field statistics per date (mean, median, standard deviation, selected percentiles) and (b) pixel-level series per field in a layout that supports sampling S pixels, all pixels, and pixel-level use. Chunked, resumable, logged, with a manifest of what was extracted. Run it for the full study set if S03 says time and disk allow; otherwise run the largest subset that fits and say exactly what is missing.

**4.6 Clean series and features.** Regular 10-day composites with gap flags for the A representation; raw dates plus validity masks for B. Vegetation indices (NDVI, EVI, NDMI, red edge). Normalisation statistics computed on training fields only.

**4.7 Splits.** Spatial blocks plus held-out years, frozen to files with seeds. Include a split that tests Pointe Coupee using a model trained on Iberia only, and the reverse. Check and report: no field or block in two sets, class counts per set, distance between train and test blocks.

**4.8 Sanity checks.** Mean NDVI and EVI curves per class, parish and year: does cane look like cane, and do classes separate? Outlier fields, label changes between years (cane rotation), fields with too few clear dates, class balance. Unit tests for the pipeline; a loader test that yields batches of the planned shape for A and B. Still no model training.

**4.9 Training plan (written, not run).** The exact model ladder, inputs, hyperparameter ranges, seeds, metrics (per-class and macro F1, calibration, early-season curve), the comparison of representations A and B (and what C and E would add), expected run times on the laptop GPU, and whether the GPU driver works (check `nvidia-smi`; if not, say what is needed).

## 5. Stop condition

Stop at the end of each stage (table at the top) and report. The phase ends when 4.1 to 4.9 are done or blocked and the dossier is written. Do not start model building. Do not use git.

## 6. Files this run produces

```
docs/timeline/preprocessing.md          step-by-step trace
docs/research/                          literature notes, S03 report, updated dataset notes
docs/design/dossier_pre_training.md     the review document (section 7)
docs/design/training_plan.md            the plan from 4.9
docs/STATUS.md, docs/LOG.md             kept current
src/agrimon/, tests/, configs/          pipeline code, tests, YAML configs
notebooks/exploration/                  S03 and sanity-check notebooks
data/                                   extracted data (never committed)
```

## 7. The dossier (`docs/design/dossier_pre_training.md`)

Written for the user to read alone and understand everything before building starts:
1. Summary in one page: what was done, what was found, what is ready.
2. Every decision, with the evidence and the alternative that was rejected.
3. What changed from the plan in this brief and in earlier chat, and why.
4. The data as built: counts per parish, year and class; purity; clear dates; disk; known flaws.
5. Assumptions made without the user, each one easy to reverse or not.
6. Blocked items and what unblocks them.
7. Open questions for the user, with a recommended answer for each.
8. The training plan in brief, and what the user should check before saying go.
9. A list of every file created or changed in this run, for the single commit.
