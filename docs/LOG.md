---
type: log
status: living
tags: [log]
---

# LOG

Claude's running log of the project, newest entry at the bottom. Each entry: what was done, decisions and why, numbers, problems, next. Sessions before kit v2 are in the archived [lab notebook](archive/kit-v1/lab_notebook/) and [HANDOFF](archive/kit-v1/HANDOFF.md).

## Before kit v2 (2026-10-10 to 2026-11-10), summary

- **2026-10-10:** kit v1 imported; foundation guides; CI and hook fixes; project vision recorded (Stage 1 on good open data, Stage 2 Pakistan).
- **2026-10-27:** kit audit and re-plan from a product spec. Dataset round 1. **Decision (user): US stack, Louisiana** (CSB boundaries + CDL labels). CDL sugarcane accuracy recorded (producer's 94.1–97.2 %, user's 94.8–96.4 %).
- **2026-10-28 to 2026-11-06:** spike environment pinned. S01 (CSB fields, Iberia): 206,389 field polygons in Louisiana; 4,213 cane fields in Iberia 2023 (threshold ≥ 1,000); median cane field 11.5 acres ≈ 465 Sentinel-2 pixels. S02 (CDL labels): a typical cane field is 94.9 % cane pixels (threshold ≥ 90 %). Existing-systems review, requirements register, briefings B01–B03.
- **2026-11-06 to 2026-11-10:** mid-semester deck built (16 slides, https://claude.ai/artifact/N6e6SsWzupuPcMasPJ46eX), speaker notes, cue cards, full-text literature reading.

## 2026-11-11 · final deck changes

- Deck edits (user-directed): use-case diagram lost its external actors; Datasets slide moved after Method; slide 5 mockup now shows real Iberia fields; three non-functional requirements added as chips; slide 3 problem statement made concrete; final review fixed three typos and a leftover note. Slide 13 baseline changed to Random Forest by the user.
- White-background copy of the deck made: https://claude.ai/artifact/1ggypDcMBre3ofJZwRtuwA. The user chose the coloured deck.
- Regenerated one-page cue cards and wrote a full English speaker script (`docs/presentations/`).
- Problem found: slide 13 speaker notes still say LightGBM while the slide says Random Forest. Not fixed in the deck.

## 2026-11-12 · presentation given; kit v2

- **Presentation:** given; on 2026-11-12 the user reported that it went well. Panel questions and feedback not recorded yet.
- **Decision (user): kit v2.** Reason: kit v1 was too complex for a solo project. Claude keeps this log; teaching, summaries and defence prep happen only on request; git becomes one branch and one PR per milestone.
- **Done:**
  - Removed all kit v1 slash commands (9) and subagents (3); kit v1 is kept at git tag `kit-v1`.
  - GitHub slimmed: kept CI, a 3-line PR template and bug/task issue templates; removed CodeQL, labeler, Pages, release, Dependabot, CODEOWNERS, the PR-title check and the bootstrap script. Labels 29 → 5. Closed finished issues #6, #7, #9, #10, #30; #11–#13 stay open.
  - GitHub settings: `main` protected (PR required, no force push, no deletion); merge commits only; branches auto-delete after merge.
  - Branches: deleted those already merged; folded `docs/presentation-final-touches` and `docs/srs-draft` into `chore/kit-v2`.
  - Docs restructured into `research/`, `design/`, `presentations/`, `learning/` and `archive/kit-v1/` (73 files moved with git mv, all links rewritten and checked). Old team-policy and onboarding files archived.
  - New short CLAUDE.md, five-line STATUS and this LOG. Old versions kept as `archive/kit-v1/CLAUDE_v1.md` and `STATUS_v1.md`.
- **Problems:** the first push of `chore/kit-v2` was refused (token lacked the `workflow` scope); the user re-authenticated and it went through. Merging PR #35 was then blocked: an older GitHub ruleset `protect-main` (from kit v1's bootstrap script) required linear history, which forbids merge commits. Fixed by removing that one rule and limiting the ruleset to merge commits; the ruleset still blocks deletion and force pushes, and requires a PR and a passing `ci` check. The classic branch protection added earlier today duplicated the ruleset and was removed.
- **Decision (user), after the merge of PR #35:** learning is entirely the user's responsibility. No lessons, reminders or milestone pointers; teach only when asked. CLAUDE.md rule 11 rewritten (branch `chore/kit-v2-rules`).
- **Next (written before the merge):** user merges PR #35. Then decide the new kit's commands and helpers, the build timeline (layers 1 + 2 or 1 + 2 + 3) and the milestone pointer; then Stage 1 preprocessing.

## 2026-11-12 · v1/v2 split tried and undone

- Tried splitting into a frozen `agrimon-v1` (tag `kit-v1`) and a fresh `agrimon-v2` repo, and moved `data/` and `papers/` into v2. **Decision (user):** undo it and keep working in this single `agrimon` repo. `data/` (19 GB) and `papers/` moved back. Kit v1 stays available at git tag `kit-v1` (on GitHub) and in `docs/archive/kit-v1/`.

## 2026-11-13 · preprocessing brief, stage 1 (stopped part-way)

- **Decisions (user):** the product is a field monitoring system for already-marked fields; study area Iberia plus one more parish; multi-class; pixel sets (approach B) as the main model input; work in three unattended stages with a stop after each; no git or GitHub until the phase ends (one commit then).
- **Decision (Claude):** second parish is Pointe Coupee (3,107 cane fields of 5,578, real crop mix, about 83 km from Iberia).
- **Done:** brief written (`docs/BRIEF_phase_preprocessing.md`); papers checked (PSE-TAE, TempCNN, L-TAE, attention pooling); SCL scan of every Sentinel-2 pass 2018 to 2025 for all 11,210 fields; band read and offset test. Details and numbers in `docs/timeline/preprocessing.md`.
- **Findings that change the plan:** NASS stopped parish-level sugarcane estimates from the 2019 crop year, so Module C has state-level yields only for the Sentinel-2 years. The NUST Pakistan dataset has field averages only (7 monthly composites), no pixels. 2023 narrowly fails the gap rule P3. The cost rule P4 fails for whole-window reads (about 37 h at 1.2 MB/s). Baseline 04.00 and later need 1000 subtracted.
- **Next:** see STATUS. No model has been built and git was not used.

## 2026-11-13 · stage 1 finished

- S03 done: P1 and P2 pass for all years; P3 fails narrowly for 2023; P4 fails for eight years (about 37 h, download-limited) and passes for five. Offset of 1000 confirmed for baseline 04.00 and later. NDVI curves of 563 sample fields match the cane calendar and separate the classes. Report: `docs/research/spikes/S03_imagery.md`; literature notes: `docs/research/literature_round2.md`.
- Proposed to the user: all eight years, 2023 flagged and kept out of validation, calendar-year window, eight classes.
- Open: early-season evaluation methods and foundation-model candidates (literature); disk measured in stage 2. No model built, git not used.

## 2026-11-14 · stage 2 opened and paused; toy pipeline walkthrough

- **Decision (user):** agreed with all four stage 1 proposals. Stage 2 started, then paused by the user before any pipeline code, to understand the data flow first.
- **Done:** stage 1 findings explained in chat; toy walkthrough notebook built and run (`notebooks/walkthrough/`, toy data in `data/toy/`, 5 MB). pytest added to the environment; ruff install failed and is open.
- **Numbers:** toy store 65,302 pixel rows in 1.4 MB; one toy soybean field has 25 % label purity.
- **Next:** user reads the notebook and confirms or changes the design; then stage 2 proper (field table, `src/agrimon/`, extraction). Git not used.

## 2026-11-14 · search for better-marked fields; JECAM inspected

- **Why:** the user saw in the toy notebook that CSB outlines do not match visible fields (confirmed: no alignment error, CSB is built from 30 m CDL) and asked for a properly ground-marked dataset.
- **Found (search only):** French RPG incl. La Reunion, Jolivot et al. 2021 (JECAM), AgriFieldNet India (rasters of field ids, one image per chip, test labels withheld), GloCAB, CIRAD Reunion 2017.
- **Checked with data:** JECAM Brazil downloaded (7 MB) and a toy notebook built (`notebooks/walkthrough/jecam_walkthrough.ipynb`). Sao Paulo has 904 different field shapes, 179 ever sugarcane, 2014 to 2017, revisited up to 16 times with a label per visit. Outlines and labels are clearly better than CSB; the set is small and old (29 Sentinel-2 passes in 2017).
- **Open (user):** stay with Louisiana CSB as the main dataset, and whether to use JECAM as an external check. Stage 2 still paused. Git not used.

## 2026-11-15 · storage design settled; extraction backend test (S04)

- **Decisions (user):** store every in-field pixel on every pass with its cloud class (no cloud filtering at extraction; all cloud, edge and purity choices move to loading time). Skip Earth Engine for extraction; extract locally from Planetary Computer. Proposed next by the user: run the full extraction on the lab PC (space, fast internet).
- **Proposed (Claude, not yet agreed):** tables as Parquet files queried with DuckDB, no database server; `pass_fields.kept` replaced by `clear_share`.
- **S04 test, tile 15RWP, 2024** (`notebooks/exploration/s04_*.py`, output `data/interim/s04/`): 695 fields, 457,386 in-field pixels, 63 passes; 11 min, 2.1 GB downloaded (about 3.2 MB/s), 584 MB Parquet for 28.8 M rows (about 20 bytes per row). One DNS error, recovered on retry. Earth Engine side written but not run (no registered project; user chose to skip it).
- **Extrapolation (assumes the other tiles are as dense as 15RWP, unchecked):** all fields 2018 to 2025 about 5 billion rows, about 29 h, 340 GB downloaded, 95 GB stored.
- **Next:** decide how the lab PC run works; build the pipeline in `src/agrimon/` and test it on the 15RWP year first. Git not used.

## 2026-11-15 · extraction pipeline built

- **Decision (user):** build the whole pipeline here; the user runs it on the lab PC (SSH, Ubuntu, several TB). Inspect it end to end on a few polygons first.
- **Built:** `src/agrimon/` (config, fields, tiles, pixel_index, passes, extract, report), `configs/extraction.yaml` and `extraction_sample.yaml`, `tests/test_pipeline.py` (7 tests, pass), `pyproject.toml`, runbook `docs/run_extraction_lab_pc.md`, notebook `notebooks/walkthrough/pipeline_sample.ipynb`. Lock file re-exported (now includes pytest; proper `@EXPLICIT` format); pyyaml and pytest added to the environment spec.
- **Design details:** CSB 1825 has one outline per field for all years, so outlines are stored once (`field_outlines`) and labels per year (`fields`): a change from the tables document, which had the outline per field-year. Reads use 1024-pixel chunks shrunk to the box around the field pixels (COG blocks are 512 px at 10 m and 20 m), so the 20 m grid stays aligned. Values: int32 minus offset, clipped to int16 (saturated 65535 no longer wraps).
- **Sample run (8 fields, 2018 and 2024, all three tiles):** 397 passes, 0 failures, 0 retries, 888,177 rows, about 22 min. Shrinking the read windows cut download for the 2 sparse 15RWP fields from about 45 to about 14 MB per pass (machine-wide counter; overcounts with 2 passes in parallel).
- **Check:** for 15RWP 2024 the pipeline output equals the S04 test exactly: same pixels and edge distances, all 159,579 rows identical in all 10 bands and SCL. Median clear B04 is 492 (2018, baseline 02.12) and 558 to 629 (2024, after removing 1000), so the offset handling looks right.
- **Seen in the sample:** field 10062 is CDL "corn" in 2024 but woody wetlands 2018 to 2020; mean NDVI curves of clear pixels still have dips (haze the SCL misses).
- **Not yet built:** label purity from CDL rasters, spatial blocks, splits, the loader. Git not used.

## 2026-11-26 · decision: use Claude's pipeline

- **Decision (user):** the extraction pipeline in `src/agrimon/` (built 2026-11-15) is used as is; the user will not write their own version. Next: the full extraction on the lab PC (`docs/run_extraction_lab_pc.md`). Git still not used; nothing changed in the code since 2026-11-16.

## 2026-11-27 · lab PC set up; image source switched to Earth Engine; full run started

- **Lab PC** (`talha@172.30.33.30`, Ubuntu 26.04, 8 cores, 30 GB RAM, 849 GB free): Miniforge and the exact environment installed, 7 tests pass. Internet only through the university proxy `172.30.10.10:3128` (user-provided), kept in `~/agrimon/proxy.sh`.
- **Problem:** the Planetary Computer timing run finished no pass in 10 min. Measured from campus (lab PC via proxy, and laptop on campus Wi-Fi): Microsoft storage about 0.27 to 0.45 MB/s even with 32 parallel requests, Amazon (Earth Search) about 0.07 MB/s, but Cloudflare 12 to 18 MB/s and Google storage 7.5 MB/s. So the campus international route to Microsoft and Amazon is the bottleneck, not the lab PC.
- **Decision (user):** switch the image source to Earth Engine (project `crypto-isotope-428317-t3`, noncommercial). New `src/agrimon/sources.py` (Planetary Computer and Earth Engine readers behind one interface); Earth Engine reads `COPERNICUS/S2_SR_HARMONIZED` with `computePixels` on the tile's own 10 m grid. Config inheritance made recursive; pass dedupe handles the baseline part of Earth Engine product ids.
- **Check, 8 sample fields, Earth Engine vs Planetary Computer:** where both hold the same processing of a date (81 dates), 99.2 % of rows are identical in all 10 bands and SCL; every remaining row is a very dark pixel where Planetary Computer is negative and Earth Engine is clamped to 0. 313 dates differ because Earth Engine stores another processing (2018 is ESA's 2023 reprocessing, baseline 05.00; some 2024 dates are regenerated products). Earth Engine also lists passes of a second orbit (R026) that clips tiles 15RWP and 15RXQ; most hold no field pixels.
- **Trade-offs recorded:** newer 2018 processing (+), extra dates (+), negative reflectances lost on very dark pixels (−), noncommercial terms (−).
- **Lab PC numbers:** Earth Engine about 30 MB/s; timing run 15RWP 2024 in 2.7 min (138 passes, 64 with field pixels, 28.8 M rows, 583 MB). Full run (3 tiles, 2018 to 2025) started 02:07; estimate about 7 h and about 95 GB.

## 2026-11-27 · model ladder for Module A decided (H-04)

- **Request (user):** research the papers and decide the baseline and models.
- **Read:** Pelletier et al. 2019 and Garnot et al. 2020 (full text, `papers/`), BreizhCrops (Russwurm et al. 2020, results table via ar5iv), web search on LightGBM/XGBoost for Sentinel-2 crop types.
- **Decision (Claude, on the user's request):** Random Forest + LightGBM on approach A (baselines), TempCNN on field-mean series (first deep model), PSE-TAE on pixel sets (main model); macro and per-class F1 reported. H-04 revised to provisional with the numbers.
- **Correction:** `literature_round2.md` misread Garnot's 48.9 mIoU as a plain mean+std baseline; it is MS+TAE (deep). Random Forest on mean+std is 32.5 mIoU. Fixed.

## 2026-11-27 · full extraction finished on the lab PC

- **Result:** all 2,908 Earth Engine images for 3 tiles (15RWP, 15RXP, 15RXQ), 2018 to 2025, done. 0 failures; 22 Earth Engine 503 replies, all recovered by the client's own retry. Ran 02:04 to 05:20 (about 3 h 16 min), well under the 7 h estimate.
- **Size:** about 5.19 billion rows (`pixel_store`), 104.7 GB on disk (98 GiB by `du`); lab PC disk 748 GB still free. 11,210 fields, 9,155,433 in-field pixels, 0 fields without a pixel.
- **Per tile (rows per year, roughly):** 15RWP about 29 to 36 M (138 to 166 images/year); 15RXP about 320 to 406 M (65 to 80 images/year; one orbit only); 15RXQ about 234 to 280 M (138 to 168 images/year). 2025 has the most images in every tile.
- **Log noise, not errors:** about 5,000 "connection pool is full" warnings (16 threads share a pool of 10 connections; connections are discarded and reopened, no data lost). Worth fixing by sizing the pool to `threads` if the run is ever repeated.
- **Not yet checked:** the content of the stored data beyond counts (label purity, clear-pixel shares per class, sanity plots). Data stays on the lab PC under `~/agrimon/data/processed/v1`; nothing committed.
- **Next:** label purity from CDL, the DuckDB loader, sanity checks, spatial blocks and splits.

## 2026-11-27 · pipeline handbook

- **Request (user):** one up-to-date document merging the earlier "Data Pipeline" and "Data Tables" pages, covering every table, the schema and why, and every problem solved while building the pipeline.
- **Done:** `docs/learning/pipeline_handbook.html` (also published as a private artifact). Numbers taken from the finished tables on the lab PC.
- **New observations while writing it:** 1,194 of 2,908 images hold no field pixel (mostly orbit R026); read windows cover 12 % of tile 15RXP per image, about a third of each window is field pixels; 42 fields have no pixel 20 m inside; the 5 images with processing version 99.05 are all Sentinel-2C, 10 and 13 Dec 2024 (not investigated); the progress screen's retry count misses the Earth Engine client's own 22 retries.

## 2026-12-12 · literature round 3 and the baseline experiment protocol

- **Decisions (user):** this semester delivers baselines only; deep models come after. Baseline set: majority class, phenology rule, logistic regression, Random Forest, LightGBM, optional pixel Random Forest with a field vote. "Last year's label" was proposed and declined. The user asked for a literature check of the experiment design before any build.
- **Done:** [literature_round3.md](research/literature_round3.md), covering spatial validation, accuracy assessment, label noise, sugarcane and calibration (all citations checked; most read at abstract level only, which is marked). [experiment_protocol.md](design/experiment_protocol.md): research questions RQ1–RQ9, cleaning C1–C8, 10 km block folds, experiments E1–E8. H-03, H-04 and H-24 updated. New branch `build/training-data`.
- **Problems found in the earlier plan and fixed in the protocol:**
  - purity filtering of the test set would flatter scores, so tests are reported on all, clean, and by purity band;
  - coverage is now reported;
  - fold-to-fold uncertainty with a block bootstrap replaces seeds on a single split;
  - an independent check against NASS and Di Tommaso was added;
  - calibration (R-F-02) was added;
  - error analysis was added.
- **Data facts (lab PC):**
  - Earth Engine has CDL for 1997–2025.
  - 61.7 % of field-years keep last year's class.
  - Classes differ by parish: corn 11 field-years in Iberia against 1,609 in Pointe Coupee, which limits the parish swap.
  - Label similarity falls from 0.65 (< 0.5 km) to about 0.50 from 7.5 km, so 10 km blocks were chosen (43 blocks).
  - Median clear dates per field-year are 30–43 (lowest 2023); none has fewer than 10.
  - 2024 has unusual pasture and other counts.
- **Open:** the user's decisions on multi-class or binary, the cut-offs, pixel Random Forest and protocol approval; whether annual NASS parish acreage exists (needs a Quick Stats key); the Di Tommaso licence; reading Roberts, Karasiak and Olofsson in full.
- **Next:** on approval, label purity from Earth Engine CDL, then blocks and folds, the loader, and E1.
- **Later the same day:**
  - The user chose to keep working in this one chat until the end of the semester.
  - The chat has been summarised three times (2026-11-14, 2026-11-26, 2026-12-12), so explanations that existed only in the chat were saved from the transcript:
    - [project_explained.md](learning/project_explained.md): the current start-to-finish explanation, with the papers behind each choice;
    - [chat_answers.md](learning/chat_answers.md): 16 earlier answers, word for word, each with a "Status now" note on what has changed since. Topics: tool list, build order, roadmap, Earth Engine models, the model choice, tiles, the worked 481-column example, why 105 GB, data size per model, the declined extra baselines, the gap analysis.

## 2026-12-13 · protocol approved

- **Decisions (user):** train on 8 classes and also report cane vs non-cane (DQ-14 closed); 20 m edge; purity and clear-share cut-offs proposed from plots, approved before use; the pixel Random Forest is **required**, not optional; protocol approved as written, including E4. Recorded in [experiment_protocol.md](design/experiment_protocol.md) section 11.
- **Checked:** the lab PC is reachable, the v1 store is in place, 746 GB free, and the Earth Engine credentials are still there (needed for purity).
- **Presentation:** a separate session built the deck on its own branch `docs/presentation`. Slides for preprocessing and baseline results are added once scores exist.
- **Next:** label purity.
- **Label purity built and run (C1):**
  - Code: `src/agrimon/purity.py`, with 3 unit tests. It gets CDL codes at every 10 m pixel centre through Earth Engine on the tile grid.
  - **Found:** CDL is 30 m for 2018–2023 and 10 m for 2024–2025.
  - **Checked:** Earth Engine and the local 2023 GeoTIFF agree at 6,724/6,724 sample pixels. CSB's label equals the field's majority CDL code in 99.24 % of field-years.
  - **Run:** lab PC, about 100 s; `cdl_pixels/` is 332 MB and `field_purity.parquet` 2.6 MB, both next to v1.
  - **Results:** median inner purity ranges from 0.87 (pasture) to 0.99 (sugarcane), and inner pixels are much purer than all pixels. Proposed cut-off: inner class purity ≥ 0.7, which keeps 72–96 % per class and 708 rice field-years.
  - Details: [label_purity.md](research/label_purity.md). **Waiting on the user's cut-off decision.**
- **User:** purity cut-off 0.7 on inner purity, approved.
- **C7 odd images:** the 5 Sentinel-2C `N9905` images read 1–12 % brighter than the same-day, same-orbit Sentinel-2A image. **Dropped** (no date lost). See [cleaning_checks.md](research/cleaning_checks.md).
- **C2 crop sequences:** 16.1 % of middle years are one-year switches. Most are the cane cycle: cane → fallow → cane (5,519) and cane → soybeans → cane (2,976), with high purity. The suspicious ones are rare and mostly below 0.7 purity. **Nothing removed;** a flag is kept for E7.
- **Blocks and folds:** `src/agrimon/splits.py`, with a unit test; 43 blocks of 10 km in 5 folds, and a 5 km version (123 blocks) for E8. Rice cannot be balanced at 10 km (two blocks hold 58 % of it), so per-class F1 is reported on pooled out-of-fold predictions. See [splits.md](research/splits.md).
- **Protocol additions (user, via the side chat, confirmed here):**
  - **Loader settings:** slot mask columns; slot length (10 or 5 days), gap mode (filled or NaN) and season window (Jan–Dec or Mar–Feb).
  - **E8 variants:** a three-way slot comparison chosen on the inner folds, and a Mar–Feb window without 2025.
  - **Models:** time-feature ablation for Random Forest and LightGBM; MiniRocket (aeon 1.7.0, BSD-3-Clause per PyPI); DTW left out.
  - **E2:** leave-one-year-out.
  - **Scoring:** macro F1 without `other`; one primary comparison named in advance (the tree model chosen on the inner folds, against the phenology rule and logistic regression), with everything else labelled exploratory.
  - **E7:** field-size bands and an under-2-ha test (1,617 fields; only 27 under 1 ha).
  - **Model features:** data-quality measures are kept out of the model features (they encode tile, orbit and year).
  - Recorded in the protocol, H-03, H-04 and H-20.
- **Packages:** DuckDB 2.0.1 (MIT), LightGBM 4.7.0 (MIT) and aeon 1.7.0 (BSD-3) installed on both machines and pinned in `environment-spikes.yml`. LightGBM had been missing on both.
- **Loader built and run:** `src/agrimon/loader.py`, `src/agrimon/features.py` and `configs/features.yaml`, with tests (17 passing).
  - Stage 1 (DuckDB, lab PC, about 12 min) gave 3.41 M field-dates. The first run ran out of memory on 15RXQ 2023 (DuckDB's median keeps every value of a group); fixed with batches of 20 images.
  - Stage 2 gave 89,680 field-years × (481 values + 37 masks): **coverage 100 %, 82,990 training rows.**
- **Checks** ([loader_checks.md](research/loader_checks.md)):
  - **Class curves:** NDVI per class looks right (cane green April–October with a harvest drop, rice flooded in April).
  - **Clear share:** NDVI error falls steadily as clear share rises, and is bad below 0.3. Cut-offs of 0.3–0.7 cost at most 1–3 slots. Proposed 0.5; **waiting for the user.**
  - **Feature similarity:** levels off at 7.5–10 km, so the 10 km blocks are confirmed.
  - **C8:** removes nothing (minimum 11 real slots).
- **User:** minimum clear share 0.5 (E8 tests 0.3 and 0.7).
- **Training code:**
  - `src/agrimon/train.py`: 5 outer folds; inner fold (k + 1) mod 5 for tuning; 20 seeded configurations; refit on 4 folds; every test row predicted.
  - `src/agrimon/evaluate.py`: macro F1 (with and without `other`), cane F1, accuracy per field and by acres, and block-bootstrap intervals with paired differences.
  - `src/agrimon/pixels.py`: 20 inner pixels per field, slot features per pixel-year.
  - Also MiniRocket (aeon) with ridge, and `notebooks/results/e1_report.py`.
  - 22 tests; smoke-tested on a synthetic table.
- **Implementation choices, recorded in the protocol:**
  - Random Forest tunes with 200 trees (final 500).
  - The pixel Random Forest uses 20 % row subsampling per tree and 100-tree tuning fits.
  - MiniRocket "probabilities" are a softmax of ridge scores, not calibrated, so E5 covers Random Forest and LightGBM only.
- **E1 running on the lab PC** (started 20:43):
  - majority and the phenology rule are done (inner macro F1 0.28–0.33 for the rule);
  - LightGBM is slow (about 2 min per tuning configuration), so the full queue is expected to take most of the night;
  - the queue (`~/agrimon/queue_e1.sh`) then runs RF/LightGBM + time features, MiniRocket, the pixel export, the pixel Random Forest and the E1 report.
- **E1 progress (2026-12-13 evening):**
  - **Runs split across two machines** (user's suggestion): the lab PC runs LightGBM (raw, + time features), the pixel export and the pixel Random Forest; the laptop (Ryzen 7 5800H, 16 threads) runs logistic regression, Random Forest (raw, + time features) and MiniRocket. Same pinned versions, folds and seeds on both; each run records its host.
  - **LightGBM fix:** the first search was far too slow (learning rate down to 0.02, up to 3,000 rounds × 8 classes). Narrowed to learning rate 0.05–0.2, at most 1,500 rounds, 127 leaves, patience 50 (`f5a02a5`); it now takes about 30–80 s per configuration.
  - **Finished:** majority, phenology rule, LightGBM raw (67 min, lab); logistic regression (47 min), Random Forest raw (22 min), Random Forest + time features (35 min), MiniRocket (60 min) (laptop).
  - **Still running on the lab PC:** LightGBM + time features, then the pixel export and the pixel Random Forest.
  - Predictions: laptop `data/results/e1_*` (lab runs copied as they finish) and lab `~/agrimon/data/results/`. Not committed.
- **GPU:** the baselines need none; all run on CPU. The laptop's NVIDIA driver is not loading (no `/proc/driver/nvidia`), which matters only for the deep models, planned on a lab GPU.
- **Publication (discussed):** the baselines alone are not new. A possible paper is an honest-evaluation study of sugarcane mapping (E2–E6), later with Louisiana → Pakistan transfer. This is to be decided on the E1–E8 numbers.

## 2026-12-14 · E1 results

- **Runs:** all 9 baselines finished; the pixel Random Forest took 267 min on the lab PC. The block bootstrap was rewritten to use per-block confusion matrices (the same definitions, tested against direct scoring), so the report takes 2 min instead of about an hour.
- **Results** ([e1_results.md](research/e1_results.md)): macro F1 on spatial blocks, all test rows:
  - majority 0.096, phenology rule 0.301;
  - logistic regression 0.725, MiniRocket 0.735;
  - Random Forest 0.752 (+ time features 0.755), pixel Random Forest 0.763;
  - **LightGBM 0.768** (+ time features 0.772).
  - Cane F1 is 0.966–0.972 for every machine-learning model.
- **Primary comparison (named in advance):** LightGBM was chosen on the inner folds (0.809 against Random Forest 0.786). LightGBM − phenology rule +0.467 [+0.431, +0.489]; LightGBM − logistic regression +0.043 [+0.031, +0.056]. **Both real.**
- **Exploratory:**
  - time features do not help distinguishably (+0.004 and +0.003);
  - the pixel Random Forest beats the field Random Forest (+0.011, real);
  - LightGBM beats Random Forest (+0.016, real);
  - MiniRocket is level with logistic regression.
- **Error patterns:**
  - rice is confused with aquaculture (222 of 942);
  - `other` is confused with all classes;
  - accuracy is 0.95 on field-years with purity ≥ 0.8 and 0.42 below 0.6.
- **Expectations 1–2 were confirmed,** except that corn is not a weak class (0.91).
- **Next:** E5, E4, E8, then E2, E3 and E7 with LightGBM.
- **Training handbook** (user request): `docs/learning/training_handbook.html`, also a private artifact. It explains how E1 was run: data preparation, nested block cross-validation, tuning, class weights, metrics, block bootstrap and paired differences, the run itself, each model's inner workings, and the results. Each idea is worked by hand on a made-up step-counter example, then shown on our data.
  - The user chose worked numbers first, an everyday example, and repo + artifact.
  - Fixed while writing: the rice ↔ aquaculture rotation in `e1_results.md` was stated without a count. It is now verified from the labels: 146 rice field-years are followed by aquaculture, 128 aquaculture field-years by rice.
- **E2–E8 code** (plan approved by the user; all training on the lab PC, by the user's choice, so the laptop is not loaded):
  - `train.py`: split modes `blocks` (E1), `random` (E4), `years`, `years_blocks` and `loyo` (E2), and `parish` (E3).
    - Each turn has its own test set, tuning pair and final training set.
    - LOYO tunes on the next year; parish tunes on the training parish's fold-0 blocks; E2a tunes on 2023.
  - Also new: `--purity-min`, `--folds-file`, and the `raw_nomask` feature set (the run without the masks).
  - Every run now saves `inner_predictions.parquet`, the best configuration's predictions on the tuning fold, which E5 needs.
  - New `calibrate.py`: Brier score, ECE, reliability table, isotonic maps fitted on inner predictions.
  - New `tests/test_train.py`: no test row may reach training or tuning, for every split mode. New `tests/test_calibrate.py`. 38 tests pass.
  - **Smoke test:** majority and phenology ran in every mode. The phenology rerun reproduces E1's predictions exactly (100 %).
- **Lab queue** `~/agrimon/queue_e2e8.sh`, started 16:09 lab time; log in `queue_e2e8.out` and `data/results/train.log`. Order:
  - E4;
  - E3;
  - E5, a rerun of E1 Random Forest and LightGBM that also saves inner predictions;
  - E2 a/b/c;
  - E8: purity 0.6/0.8, 5 km blocks, no masks, clear share 0.3/0.7, slots (10-day gaps, 5-day gaps), March–February window, edges 10/30 m.
  - Estimated at about a day.
- **E7 done** ([e7_errors.md](research/e7_errors.md)), LightGBM E1 predictions:
  - Purity is the strongest factor (accuracy 0.42 → 0.96).
  - Small fields are harder even with clean labels. Under 2 ha: macro F1 0.649 [0.604, 0.686], cane F1 0.905.
  - Largest confusion: cane → soybeans (1,015).
  - Changed labels are only a little harder (0.889 against 0.915), so the model reads the current season.
  - 2025 is best (0.937).
- **E5, before calibration** (E1 predictions): LightGBM ECE 0.038 and Brier 0.145, overconfident (in the 0.9–1.0 bin, mean confidence 0.99, accuracy 0.97). Random Forest ECE 0.042 and Brier 0.159, underconfident (the 0.5–0.6 bin is right 65 % of the time). Isotonic calibration follows once the E5 rerun is done.
- **New way of working** (user, 2026-12-14). The user felt they had lost track of what the project is doing and why. Two changes, both asked for by the user:
  1. Before each new step, Claude gives a short "what and why" in plain words and waits for the go-ahead. This is now in CLAUDE.md.
  2. A new one-page [project_map.md](project_map.md): how all the parts connect, a status per part, and why each experiment exists. It is refreshed at every session end (also in CLAUDE.md).
- `tools/lab_progress.py`: a live terminal screen for the lab queue.
- **Working kit updated** (user: "update our entire project working kit, everything"; a what-and-why was given first and approved):
  - `CLAUDE.md`: Stage 1 data facts, current phase, machine roles (laptop never trains; lab PC SSH, rsync sync, detached queues, stop by PID), new folders in the repo map.
  - `STATUS.md` rewritten: current state, branches and missing PRs, disk on both machines (lab 101 GB processed, 743 GB free; laptop 19 GB raw). The study area is now decided (Iberia and Pointe Coupee, 2018–2025).
  - `hypothesis_register.md`: evidence from E1, E7 and the extraction added to 13 rows.
    - Validated: H-14 (streaming extraction) and H-18 (pinned environment).
    - Rejected for Stage 1: H-02 and H-10. Earth Engine replaced Planetary Computer for practical reasons; the commercial-use risk is noted.
    - Provisional: H-01, H-10b, H-11, H-13.
  - `design_questions.md`: 13 questions marked answered with links, 2 marked researching.
  - Finished docs marked done: the preprocessing brief, the preprocessing timeline, literature round 3.
  - `project_explained.md`: new Part 0b, "Where we are now".
  - New `README.md` for GitHub. Licence claims checked: CSB and CDL from their metadata. Sentinel-2 and Earth Engine have **no licence note yet**, and the README says so.
  - Memory: machine roles updated.

## 2026-12-15 · queue finished, run audit, live progress screen

- **E2–E8 queue finished** on the lab PC (2026-12-15 14:22 lab time), no errors. Every run was copied to the laptop. Timings are in `queue_e2e8.out`; the longest run was E8 LightGBM with 5-day slots (155 min).
- **Run audit** (user asked whether the lab training can be trusted; checks A and B approved). [run_audit.md](research/run_audit.md), `tools/audit_runs.py`:
  - code on laptop and lab PC identical (checksums of 18 source files and 2 configs);
  - every E1–E8 run passes: probabilities, each field-year predicted once, test sets exact, no test row or block in training, clean tuning rows, 20 settings per turn with the best kept;
  - E5 reproduces E1 exactly (Random Forest laptop vs lab PC; LightGBM lab vs lab): 89,680 of 89,680 identical;
  - the audit was tested on six planted faults first. Its first version missed two (numpy `False` vs Python `False`), and the fix then showed exact probability ties in Random Forest runs (2–20 rows per run), which are harmless;
  - 3,370 scikit-learn `UserWarning`s, all in one refit step (purity 0.6, fold 4), about global settings this project never changes.
  - Not covered: seed variance (one seed per model so far).
- **Code version in run.json** (B): `code_sha256` over the code and configs, plus `git_commit` and `git_dirty` where available. Synced to the lab PC after the queue finished. 39 tests pass.
- **Protocol fix:** the phenology rule uses 6 features (season length is the sixth), as in the code (`3abec93`). Found by the presentation session.
- **Presentation session:** learning deck finished, 117 slides in 14 lessons (branch `docs/presentation`; its LOG entries will conflict with this branch's at the end of the file; keep both).
- **Question from the user, answered:** do we assume one crop per field? Yes, one label per field-year; purity measures how often that breaks (inner pixels: 77 % of field-years ≥ 0.9 one class, 7 % below 0.7; 280 field-years have a CDL double-crop code as majority and are "other"). Offered to add it to the hypothesis register.
- **Live progress screen:** `tools/lab_progress.py` now streams the training log over one open SSH connection, snapshots every 10 s and redraws every second. Uncommitted: `setting_progress` is left for the user to write.
- **Next:** results notes (E4, E3, E5 with isotonic calibration, E2, E8), each after a what-and-why; optional 3-seed rerun.

## 2026-12-17 · training screen and baseline notebook for the supervisor

- **Request (user):** show the supervisor all the training done so far, without retraining.
- `tools/show_runs.py`: a progress screen that plays back all 35 recorded runs in about a minute (labelled as a playback on screen), then prints a table of every run: what differs, machine, runtime, macro F1, cane F1. `--table` skips the playback. Total: 35 runs, 3,233 model fits, 31 h 55 min of training.
- `notebooks/training/baseline_training.ipynb`: training data, folds, training code, the original log and scores of every run, and the E1–E5 and E8 charts. It loads saved records and trains nothing. Rebuild with `notebooks/training/build_notebook.py`; helpers in `records.py`.
- **First-pass results now visible there** (notes still to write): E2, E3, E4, E8 against E1 on shared field-years, and E5 after isotonic calibration (ECE: Random Forest 0.042 → 0.014, LightGBM 0.038 → 0.012).
- **Correction:** feature importance is part of E1 in the protocol and has not been run, so E1 is not fully finished.
- **Decision (user):** no 3-seed rerun.
- **Showcase notebooks (user request, for the supervisor):** `notebooks/showcase/`, run on the lab PC against the full stored data, outputs saved inside; they only read stored data:
  - `1_pipeline.ipynb`: each pipeline step with its code, real output, the original run log, and one field rebuilt from its pixels;
  - `2_stored_data.ipynb`: folders, sizes, every table's head and description, one row read back, EDA;
  - `3_preprocessing.ipynb`: the seven preparation steps on example field 2663, then the full training table. Preparing the field live gives exactly the stored row (481 values, largest difference 0).
  - Text sources `src_*.txt`; rebuild on the lab PC with `python notebooks/showcase/build.py`.
