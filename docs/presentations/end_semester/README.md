---
type: presentation
status: draft
tags: [presentation, end-of-semester, animation, pipeline]
---

# End-of-semester presentation: the pipeline animation

The data pipeline is presented as a 14-slide deck with click-by-click builds: each click reveals the next part of a slide, and the step strip at the top right slides along between steps. One example field (field 7) is followed through every slide.

- **Full deck, 14 slides (private, claude.ai):** https://claude.ai/artifact/MZDML8ncmVFd44g1HbwCBk
- **Compact deck, 7 slides (private, claude.ai):** https://claude.ai/artifact/KCGHN47zXPtnzb57GouusX. Same story with the sources, steps 1–3, steps 4–6, and schema + sentence each merged onto one slide; source in `notebooks/presentation/deck_compact/project/`.
- **Deck source:** `notebooks/presentation/deck/project/` (a copy of the deck's files); figures from `notebooks/presentation/build_figures.py` into `media/deck/` (not in git).
- **Speaker notes:** in English, in each slide's notes.

The Manim clips below came first (two rounds of user review on 2026-12-12) and were replaced by the deck at the user's request; their code stays in `notebooks/animation/`.

Design rule (user, 2026-12-12): the clips explain **how the pipeline is built**, not the dataset. No place, dataset or service names appear on screen. Table rows are simple example rows, and table names are simplified (mapping below).

- **Code:** `notebooks/animation/`:
  - `pipeline.py`: the 13 scenes;
  - `theme.py`: the old deck's colours and fonts;
  - `facts.py`: every number, with its source;
  - `prep_data.py`: collects the real geometry and dates drawn on screen;
  - `render.sh`: renders and post-processes the clips.
- **Rendered clips:** `media/clips/` (not in git; run `notebooks/animation/render.sh` to rebuild).
- **Environment:** `environment-animation.yml` and `.lock.txt`, plus ffmpeg and the fonts Inter and Space Grotesk.

## Learning course deck (for the user's own understanding)

Built 2026-12-14 at the user's request, before the board deck: a long teaching deck that explains the whole project from the pipeline to the baselines, as a case study taught by a teacher. It is for study, not for the board.

- **Deck, 117 slides in 14 lessons (private, claude.ai):** https://claude.ai/artifact/EASysXE81krAKcQnZjvHDg
- **Source:** `notebooks/presentation/course/project/` (`deck.json`, `deck.css`, one file per slide); images by blob id in `notebooks/presentation/course/blobs.json`.
- **Shape:** Part A (lessons 1–3: problem, remote sensing, data), Part B (4–8: pipeline, storage, data facts, cleaning, feature table), Part C (9–14: testing, models, scoring, E1, E7 and E5, stress tests). Each lesson: problem → idea → how we applied it → a "Remember" slide; "Think first" questions reveal their answer on a click; the speaker notes hold the teacher's narration.
- **Left out on purpose (user, 2026-12-14):** code, file and module names, download speeds, crash-and-retry engineering and tool versions.
- **Numbers:** every number comes from the research notes, the protocol, the LOG or the code; illustrations and worked examples are labelled as such on the slide.
- **To update:** E2, E3, E4, E6, E8 and the calibrated E5 results go into lessons 9, 12, 13 and 14 when their results notes exist.

## What comes next in the deck

The user's plan (2026-12-12): the deck continues from its last slide (the planned preprocessing) once preprocessing is done and the baselines have scores. New slides then cover preprocessing as built and the baseline results. Until then, the compact deck ends at the preprocessing slide.

## What is real and what is an example

- **Real, from the pipeline (sources in `facts.py`):**
  - the counts: 11,210 fields; 8 years; 89,680 field-years; 201 repaired outlines; 9,155,433 pixels; 2,908 images; 5,193,065,026 rows; 104.7 GB; 3 h 16 min; 0 failures;
  - the read share (12 %), the 16 parallel requests and 2 images at a time;
  - the three checks: 159,579 identical rows, 99.2 % agreement, 7 tests.
- **Real, but drawn without labels:**
  - the field outlines in the maps (clips 1, 2 and 6);
  - the field and its 362 pixels in clip 8;
  - the image dates in clips 3 and 9 (one tile, one year);
  - the field locations inside the image in clip 10.
- **Examples (written for teaching; at the user's request, not tagged on screen):**
  - every table row;
  - the pixel values in clip 3;
  - the crop-map grid and the label check in clip 4;
  - the walk-through in clip 12.
- **Planned, from the protocol draft** (`docs/design/experiment_protocol.md`, awaiting approval), in clip 13:
  - the 20 m edge cut-off (recommended);
  - the 37 ten-day slots;
  - the 13 numbers per date;
  - the 10 km blocks (provisional) and 5 folds.

  The season curve in clip 13 is an illustration.

## Table names on screen and in the code

| On screen | In the code (`data/processed/v1/`) | One row is |
|---|---|---|
| `fields` | `field_outlines` | one field |
| `labels` | `fields` | one field in one year |
| `tiles` | `tiles` | one satellite tile |
| `pixels` | `pixel_index` | one 10 m pixel inside a field |
| `images` | `passes` | one image (pass) |
| `observations` | `pixel_store` | one pixel on one image |
| `image_fields` | `pass_fields` | one field on one image |

On screen, columns are simplified too: `tile` for `tile_group`, `edge_m` for `metres_from_edge`, `cloud` for `cloud_class`, `version` for `processing_version`, and light names (blue, green, red, nir) for the band codes (B02, B03, B04, B08).

## The clips, and what to say

| # | Clip | Say |
|---|---|---|
| 1 | The data pipeline | Three sources go in, one schema of seven tables comes out. It covers 11,210 fields over 8 years. |
| 2 | Source 1: field outlines | Every field is stored once as an outline. For each year it carries the crop code planted in that field; those codes are our labels. |
| 3 | Source 2: satellite images | An image is a stack of layers, one per colour of light. A pixel is 10 m × 10 m of ground: one number per layer plus a cloud flag. A new image arrives every few days. |
| 4 | Source 3: crop maps | A crop code for every square, one map per year. We use it later only to check each field's label. It is never fed to a model. |
| 5 | Overview | The six built steps, the schema, and the planned preprocessing. The strip at the bottom of the next slides shows where we are. |
| 6 | Step 1: clean | Repair 201 outlines that cross themselves. Move every outline into the satellite's coordinate system, so it lines up with the pixel grid. |
| 7 | Step 2: labels | Eight code columns become eight rows: one row per field and year, 89,680 training examples. |
| 8 | Step 3: pixel index | A pixel belongs to a field if its centre is inside the outline. We store its distance to the edge and choose the cut-off later. Built once and reused for every image: 9.16 million pixels. |
| 9 | Step 4: image list | List every image. When a date was processed twice, keep the newest version: 2,908 images. |
| 10 | Step 5: fetch | Request only the windows that hold fields (12 % of the biggest image), with 16 requests in flight. 20 m layers are split onto the 10 m grid, and values become small integers. |
| 11 | Step 6: store | One file per image, in folders by tile and year. Each file is written whole and then renamed, so a crash never leaves half a file, and a restart skips finished images. 5.19 billion rows, 104.7 GB, 3 h 16 min, 0 failures. |
| 12 | Schema and checks | Seven tables in a star: one big table and six small ones, joined by keys. One example row is read back to its meaning. Three checks show the data is right. |
| 13 | Next: preprocessing (planned) | Label check, clear pixels only, edge cut-off, drop cloudy dates. Then per-date medians plus three indices onto 37 ten-day slots, with gaps filled. Then a split by spatial blocks. The cut-offs are still to be decided. |

**Timing:** about 3 minutes if every clip plays to the end. The 13 slides are above the 10–12 rule for the whole deck; clips 5 and 6 are the candidates to cut.
