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

## 2026-12-12 · end-of-semester pipeline presentation

- **Request (user, via the main chat):** an end-of-semester presentation of the data pipeline, explained one step at a time, in the mid-semester deck's look.
- **Done:**
  - first a Manim animation in 13 clips (`notebooks/animation/`, committed). After two rounds of review the user found the pipeline still unclear;
  - then a native claude.ai Slides deck with click-by-click builds, 14 slides, following one example field ("field 7") through three sources, six steps, the schema and the planned preprocessing;
  - then a compact 7-slide copy at the user's request (sources, steps 1–3 and steps 4–6 each on one slide; the schema and the read-back sentence on one slide). The 14-slide deck stays as the full version.
  - Figures with real geometry: `notebooks/presentation/build_figures.py`. Deck sources: `notebooks/presentation/deck/` and `deck_compact/`. Links and the table-name mapping: [README](presentations/end_semester/README.md).
- **User decisions on content:** no dataset, place or service names on slides; no label check anywhere; no "example rows" tags (the example rows are illustrative, consistent across slides, and listed in the README); the schema as an ER diagram with PK/FK and crow's-foot notation; one sentence read back from four tables; no model table and no planned blocks on the overview.
- **Real numbers on slides:** 11,210 fields, 8 years, 89,680 labels, 9,155,433 pixels, 2,908 images, 5,193,065,026 rows, 104.7 GB, 3 h 16 min, 0 failures, 12 % of the largest image read, 362 pixels in the example field (field 616 in the data).
- **Problems:** Playwright is not installed, so slides were checked in a local browser preview instead; the click builds themselves were not checked. The laptop's NVIDIA driver fails (`nvidia-smi`), so Manim rendered on the CPU.
- **Next:** the deck continues from its last slide once preprocessing is done and the baselines have scores.

## 2026-12-14 · learning course deck: pipeline to baselines

- **Request (user, side session from the main chat):** before the board deck, a long, detailed deck for the user's own understanding, from the pipeline to the baselines, so the user could rebuild the project alone. Correction after the first plan: no "where it lives in the code"; teach it as a case study, keeping only ideas, techniques and design thinking.
- **Done:** a claude.ai Slides deck, 117 slides in 14 lessons (https://claude.ai/artifact/EASysXE81krAKcQnZjvHDg); source in `notebooks/presentation/course/`. Each lesson runs problem → idea → application → "Remember"; "Think first" slides reveal answers on a click; speaker notes carry the narration. Details in the [presentation README](presentations/end_semester/README.md).
- **Checks:** every slide measured inside the 1920 × 1080 safe area in a local preview; numbers checked against `label_purity.md`, `loader_checks.md`, `splits.md`, `e1_results.md`, `e7_errors.md`, the protocol, the LOG and the code before publishing.
- **Corrected while checking:**
  - "several terabytes" for whole images became explicit arithmetic (120 M pixels × 10 bands × 2 bytes × 2,908 ≈ 7 TB, before compression);
  - the purity cut-off figure was replaced by a table of the real kept shares at 0.7, 0.8 and 0.9.
- **Found, not fixed:** the protocol (sections 2.2 and 4) says the phenology rule uses 5 features; `features.phenology` and `train.py` use 6 (the slides say 6).
- **Not checked:** the click-by-click reveals in Present mode (the built-in browser is not signed in to claude.ai), as with the earlier decks.
- **Next:** add E2–E8 results to lessons 9 and 12–14 as their notes are written; then the short board deck, with the key limits kept as backup slides.
