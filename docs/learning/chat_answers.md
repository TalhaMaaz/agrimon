---
type: learning
status: archive
tags: [chat-archive, explanations]
---

# Earlier chat answers (archive)

Answers from the long project chat, copied word for word on 2026-12-12 so that a chat summary cannot lose them. Each one has the date, the question and a **Status now** note saying what has changed since. Where an answer and a later document disagree, the later document wins: [experiment_protocol.md](../design/experiment_protocol.md), [STATUS.md](../STATUS.md), and [project_explained.md](project_explained.md) for the current overview. Questions and offers at the end of an answer were part of the conversation at the time.

## Contents

1. 2026-11-15: Which GIS, software and machine-learning tools could AgriMon use?
2. 2026-11-15: Why that build order, and what is each tool for?
3. 2026-11-16: How could the pipeline work be divided into 4-5 weeks for the attendance sheet?
4. 2026-11-16: What happens after the data pipeline has run?
5. 2026-11-26: Which models can run in Google Earth Engine?
6. 2026-11-26: What were the baseline models, and how were they chosen?
7. 2026-11-26: Research the papers and decide the baseline models
8. 2026-11-26: What are tiles?
9. 2026-11-26: Why not train Random Forest and the other models in Earth Engine?
10. 2026-12-12: Where were we, and the four steps (purity, blocks and splits, loader, baselines) in detail
11. 2026-12-12: Which baselines this semester, how are they trained, and what cleaning happens?
12. 2026-12-12: An example of the data the baseline models receive
13. 2026-12-12: If models get such a small table, why download so much data?
14. 2026-12-12: How much data does each model take? (with extra models)
15. 2026-12-12: Did we miss any baselines?
16. 2026-12-12: Is the experimentation correct and complete? Was a literature review done?

---

## 1. Which GIS, software and machine-learning tools could AgriMon use?

*2026-11-15.* **Status now:** Imagery now comes from Earth Engine, not Planetary Computer (changed 2026-11-26 after the network tests). MLflow became optional on 2026-12-12. The rest is still a menu, not a commitment; no tool-stack page was made.

This is the full list of tools that have a **real job** in AgriMon. Each is marked:
- **Core:** the standard choice for that job, worth using.
- **Good:** adds real value; use it if time allows.
- **Stretch:** an experiment or extra, nice for the thesis but optional.

The "already" column marks what's in the project now.

### 1. GIS and remote-sensing libraries (Python)

| Tool | Job in AgriMon | Already | Level |
|---|---|---|---|
| GDAL/OGR, PROJ | The engine under almost every geo tool: file formats, map projections | ✓ | Core |
| rasterio | Read image windows, rasterize field outlines | ✓ | Core |
| shapely, geopandas, pyproj, pyogrio | Field outlines: repair, project, measure, read and write | ✓ | Core |
| pystac-client, planetary-computer | Find and sign Sentinel-2 images | ✓ | Core |
| xarray, rioxarray | Image time series as labelled arrays | installed | Core |
| odc-stac or stackstac, dask | Build data cubes (time × y × x) for Module B area maps, larger than memory | odc-stac installed | Core |
| exactextract | Field statistics that weight pixels cut by the outline, a check on our pixel-centre rule | | Good |
| xarray-spatial | Raster analysis on cubes (slope, zonal stats, focal filters) | | Stretch |
| scikit-image | Image filters and segmentation, e.g. drawing field outlines from images | | Stretch |
| H3 (hexagon grid) | Summarise health by hexagon for a sugar mill dashboard ("this area is stressed") | | Good |
| leafmap / geemap / folium / lonboard | Maps inside notebooks; lonboard can draw millions of points | folium ✓ | Good |

### 2. Data formats and standards

| Format | Job | Already | Level |
|---|---|---|---|
| GeoParquet / Parquet | Field tables, pixel store | ✓ | Core |
| Cloud-optimized GeoTIFF | Our output maps (crop map, NDVI, health) | read only | Core |
| STAC | A catalogue of our own outputs | read only | Core |
| Zarr | Data cubes for Module B area maps | | Good |
| Vector tiles / PMTiles | Fast field maps in the browser; PMTiles is one file, no server needed | | Good |
| GeoJSON / FlatGeobuf | Data exchange, small exports | ✓ | Core |
| OGC services (WMS, WFS, OGC API) | Standard map services that QGIS and other GIS tools can connect to | used for JECAM | Good |

### 3. Databases and geo servers

| Tool | Job | Level |
|---|---|---|
| **PostGIS** | The app's database: fields, predictions, health history, spatial queries | Core |
| **DuckDB + spatial extension** | SQL on the Parquet store: loader, analysis | Core |
| pgSTAC + stac-fastapi | Host our STAC catalogue in PostGIS with an API | Good |
| **TiTiler** | Serve our maps (cloud-optimized images) as tiles to the web map | Core |
| Martin or pg_tileserv | Turn PostGIS fields into vector tiles for the web map | Core |
| pg_featureserv | Fields as an OGC API, for GIS clients | Stretch |
| GeoServer | The classic map server (WMS/WFS) | Stretch: overlaps with Martin and TiTiler, pick one approach |

### 4. Desktop and cloud GIS

| Tool | Job | Level |
|---|---|---|
| **QGIS** | Inspect fields over imagery, check outputs, make thesis maps, connect to PostGIS | Core |
| QGIS Semi-Automatic Classification plugin | A classic remote-sensing classifier to compare against | Stretch |
| **Earth Engine** (Python and Code Editor) | CDL purity for all years, Cloud Score+ comparison, quick looks (noncommercial only) | Core |

### 5. Data sources

| Data | Job | Level |
|---|---|---|
| Sentinel-2 L2A, CSB, CDL | Images, fields, labels | ✓ Core |
| **NASS Quick Stats API** | Yields for Module C | Core |
| **Weather**: NASA POWER, ERA5, Daymet or PRISM | Growing degree days and rainfall for Module B's "expected cycle" | Core |
| Sentinel-1 radar (Planetary Computer) | Sees through cloud; gap-filling experiment | Stretch |
| Landsat / HLS | More dates; HLS harmonises Landsat with Sentinel-2 | Stretch |
| Copernicus DEM | Terrain: drainage and low spots as health context | Good |
| SSURGO soils (US) / SoilGrids (worldwide) | Soil context for yield and health; SoilGrids also covers Pakistan | Good |
| ESA WorldCover / Dynamic World | Land-cover maps to cross-check CSB's non-crop fields | Good |
| MODIS NDVI | 20+ years of record: what a normal cane year looks like over the long run | Stretch |

### 6. Agritech methods

| Method | Job | Level |
|---|---|---|
| **Vegetation indices** (spyndex: NDVI, EVI, NDRE, NDWI, …) | Standard features | Core |
| **Curve smoothing** (Savitzky–Golay, Whittaker) and **phenology** (green-up, peak, harvest dates) | Clean curves; season measures for Module B | Core |
| **Growing degree days** | Compare crop growth by heat received, not date | Core |
| **Anomaly scores** (z-score against the expected cane curve) | The heart of Module B | Core |
| Field boundary detection: Fields of The World, segment-geospatial (SAM) | Draw our own field outlines. Matters for Pakistan, where no CSB exists | Good (Stage 2) |
| Cloud masks: s2cloudless, Cloud Score+ | Better than the standard cloud layer for haze | Good |

### 7. Machine learning

| Tool | Job | Level |
|---|---|---|
| **scikit-learn** | Random Forest baseline, metrics, calibration | Core |
| **LightGBM** (or XGBoost) | Strong baseline on field statistics (approach A) | Core |
| **PyTorch + PyTorch Lightning** | Deep models: TempCNN, pixel-set encoder with attention (PSE-TAE / L-TAE) | Core |
| **TorchGeo** | Standard geo datasets, samplers, pretrained weights | Core |
| Presto | A pretrained model for pixel time series, a close fit to our data | Stretch |
| Prithvi-EO-2.0 | A large pretrained image model (NASA/IBM) | Stretch |
| **Optuna** | Hyperparameter search | Good |
| **MLflow** (or Weights & Biases) | Experiment tracking | Core |
| **SHAP** | Which bands and dates the model relies on, an explainability chapter | Good |
| MAPIE (conformal prediction) | Prediction confidence: "cane, 95 % sure" | Good |
| ONNX | Export a model for fast serving in the API | Stretch |
| Kaggle / Colab | Free GPUs beyond the laptop | ✓ |

### 8. Software engineering

| Tool | Job | Level |
|---|---|---|
| Git, GitHub, GitHub Actions | Version control, CI | ✓ Core |
| **pytest** (+ hypothesis, coverage) | Tests, property tests, how much code the tests cover | pytest ✓, Core |
| ruff, pre-commit, mypy | Lint, automatic checks before commits, type checks | ruff in hooks, Core |
| conda/mamba lock files (or pixi / uv) | Reproducible environments | ✓ Core |
| **Docker + docker compose** | Run PostGIS, the API and the tile servers the same way everywhere | Core |
| Pydantic | Validate configs and API data | Good |
| Typer | Clean command-line tools (`agrimon extract …`) | Good |
| **DVC** | Version data and models | Core |
| **FastAPI** (+ SQLAlchemy / GeoAlchemy2, Alembic) | Backend API, database access, schema migrations | Core |
| Prefect (or a scheduled job) | Module B: check for new images daily and update health | Good |
| **React + TypeScript + MapLibre GL** (+ deck.gl) | The web app map | Core |
| Playwright | End-to-end tests of the web app | Stretch |
| MkDocs | Project documentation site | Good |
| papermill | Run notebooks as reproducible reports | Stretch |
| SSH, tmux, rsync | Lab PC runs | ✓ |

### Skip, and why

| Tool | Reason |
|---|---|
| Spark, Sedona | Built for clusters; DuckDB covers our 100 GB |
| Kubernetes, Airflow | Built for teams and many services; Docker Compose and Prefect are enough |
| BigQuery, Snowflake | Paid cloud data warehouses; no need |
| ArcGIS | Paid; QGIS does the same job and is open |

**The honest trade-off:** that's about 60 tools. All the Core ones plus a few Good ones is already a very strong FYP. Each Stretch item should be a deliberate experiment with a question, not just an install. And you've said you'll understand everything built, so every tool costs learning time on top of build time.

My suggested order:
1. DuckDB loader
2. PostGIS and QGIS
3. Earth Engine purity
4. Machine-learning baselines with MLflow
5. Module B: weather data, phenology and anomaly scores
6. The app: FastAPI, MapLibre, TiTiler, Martin, Docker

Want this saved as a tool-stack page in `docs/design/`, so we can tick items off as they're used?

---

## 2. Why that build order, and what is each tool for?

*2026-11-15.* **Status now:** For Module A, the order is now set by the experiment protocol (2026-12-12): label purity, then blocks and folds, then the loader, then E1. PostGIS and QGIS are not in this semester's plan. Earth Engine CDL was checked on 2026-12-12 and has every year from 1997 to 2025.

The order follows one rule: **each step needs the output of the one before it.** Data flows from the stored pixels, to labels you can trust, to models, to health monitoring, to the app people see. Two smaller reasons decided ties:
- **Risky things go first.** If something is going to break the plan, better to find out early.
- **Work that doesn't need the lab PC run comes early,** so you aren't waiting while it runs.

```
pixel store (lab PC) ──► 1 loader ──► 4 models ──► 5 health ──► 6 app
                    ▲              ▲
     2 PostGIS + QGIS (look at the data)
     3 Earth Engine purity (trustworthy labels)
```

### Step 1: DuckDB loader

**Tool:** DuckDB, with SQL on the Parquet folders.

**What it does in AgriMon:** turns the pixel store into what models eat:
- applies the loading-time choices: clear threshold, edge distance, purity, season window;
- builds approach A (field statistics per date) and approach B (64 sampled pixels per field);
- uses the cloud classes stored with each pixel to filter clouds.

**Why first:** without the loader, the 100 GB on the lab PC is just a pile of rows. Every later step reads data through it. It can also be built and tested now on the 8-field sample while the lab PC run is still going.

### Step 2: PostGIS + QGIS

**Tools:** PostGIS, a database that understands maps, running in Docker. QGIS, a desktop map program.

**What they do:**
- PostGIS holds the field outlines, labels and later the predictions and health scores. It answers questions like "which cane fields within 5 km of this mill are stressed?"
- QGIS shows those fields on a map over the satellite image. That's where you check things by eye: is this outline sensible, is this "corn" field really woodland? The thesis maps get made there too.

**Why second:** before training anything, you should look at the data. Problems like field 10062 (woodland labelled corn) are seen on a map, not in a table. PostGIS is also the database the app will use, so setting it up now means it grows with the project instead of arriving at the end.

### Step 3: Earth Engine for label purity

**Tool:** Earth Engine, which hosts CDL for every year.

**What it does:** for each field and year, the share of its pixels that CDL calls the same crop as the field's label. That's the purity score. Fields with low purity are mixed or mislabelled and get filtered out, or at least flagged.

**Why third, before models:** a model trained on wrong labels learns the wrong thing, and you can't tell afterwards whether a poor score comes from the model or the labels. Only 2023 CDL is on disk, and Earth Engine avoids downloading 8 large national rasters. It's the riskiest dependency (a new account, the noncommercial terms), so it should be sorted early.

### Step 4: Model baselines + MLflow

**Tools:**
- scikit-learn (Random Forest) and LightGBM, on approach A;
- PyTorch with TempCNN and the pixel-set models, on approach B;
- MLflow, to record each run's settings and scores.

**What they do:** Module A, the first deliverable: crop type per field. Simple models first set the score to beat; the deep models then have to earn their complexity. MLflow keeps every run traceable for the thesis: what data, which settings, what score.

**Why fourth:** it needs steps 1 and 3, the loader and trustworthy labels. It's also where the main thesis result comes from, so it must come before the app.

### Step 5: Module B, health monitoring

**Tools:**
- weather data (NASA POWER or ERA5) for growing degree days;
- curve smoothing and phenology: green-up, peak and harvest dates;
- anomaly scores;
- xarray and odc-stac for health maps over a whole area.

**What they do:**
- Build the "expected cane cycle": what healthy cane looks like at each stage, measured by heat received rather than calendar date, because a cold spring delays everything.
- Then score each field on each new image: on track, behind, or abnormal. That's Module B, the part you care about most.

**Why fifth:** it needs to know which fields are cane, which comes from Module A or the labels. The expected cycle is learned from clean cane fields, which needs purity from step 3. And the weather data and phenology methods first need a short design of their own.

### Step 6: The app

**Tools:**
- FastAPI, the backend serving fields and scores;
- React and MapLibre, the web map;
- Martin, which serves the fields from PostGIS as map tiles;
- TiTiler, which serves NDVI and health maps as image tiles;
- Docker Compose, which starts all of them with one command;
- later, Prefect to fetch new images daily.

**What they do:** the demo. A map of the fields coloured by crop and by health, clickable for each field's curve, replayed over an old season (the must-have) or live (the stretch goal).

**Why last:** an app with nothing to show is an empty shell. It depends on everything above it, and its design is easier once you know what the models and health scores actually produce. Building it earlier would mean building it twice.

### Alongside, not as steps

- **DVC** starts with step 1, so every model links to the exact data it was trained on.
- **pytest, ruff and CI** run on all code from now on.
- **Stretch experiments** (radar, foundation models, SHAP, conformal prediction) only after step 4 works, because each one is "does X beat our baseline?" and needs that baseline first.

The one place you could reorder is **step 2 before step 1**. If you'd rather see the data on a map before writing the loader, that works just as well; nothing else depends on which goes first.

---

## 3. How could the pipeline work be divided into 4-5 weeks for the attendance sheet?

*2026-11-16.* **Status now:** Planning for the attendance sheet only. The extraction itself used Earth Engine (not Planetary Computer) and finished on 2026-11-27. What was actually done and when is recorded in LOG.md.

Here's a 5-week split, starting this week. Each week has a one-line entry for the attendance sheet, plus the tasks and deliverable behind it, in case your supervisor asks.

### Week 1 (16–22 Nov): Study and design

**Sheet:** *Studied the structure of the input datasets (USDA CSB, CDL, Sentinel-2 L2A) and designed the preprocessing pipeline and its data model.*

- How CSB, CDL and Sentinel-2 are organised: columns, map projections, bands, the cloud layer (SCL), the processing-version offset.
- Design the five tables: what each row is, its keys and columns, and why.
- Write down the key rules: pixel-centre rule, one tile per field, store all in-field pixels, filtering at loading time.
- **Deliverable:** a design document with the table diagram.

### Week 2 (23–29 Nov): Field and label tables

**Sheet:** *Implemented the field table: loading, cleaning and repair of CSB field boundaries, reprojection to UTM, and crop label mapping from CDL codes to 8 classes.*

- Load CSB, keep the two parishes, drop and rename columns.
- Repair broken shapes and convert to UTM 15N.
- Build the per-year label table with the class mapping.
- Unit tests.
- **Deliverable:** `field_outlines` and `fields` tables, with tests.

### Week 3 (30 Nov–6 Dec): Tiles, pixel index, pass catalogue

**Sheet:** *Implemented Sentinel-2 tile assignment, the pixel index (rasterization of fields onto the 10 m tile grid, distance to field edge) and the catalogue of satellite passes via STAC.*

- Choose each field's tile.
- Rasterize fields onto the tile grid; compute distance to the edge.
- Query Planetary Computer for every pass from 2018 to 2025; keep the newest version of each date.
- Unit tests on toy polygons.
- **Deliverable:** `tiles`, `pixel_index` and `passes` tables.

### Week 4 (7–13 Dec): Extraction

**Sheet:** *Implemented the extraction module: windowed reads of cloud-optimized Sentinel-2 images, 20 m to 10 m alignment, reflectance offset correction, cloud classes and clear-pixel counts; chunked, parallel and resumable. Validated on a sample of fields.*

- Read only the image blocks around the fields.
- Line the 20 m bands up with the 10 m grid; remove the offset; store values and cloud classes.
- Produce the `pass_fields` counts.
- Make it parallel, resumable and logged; add tests.
- Run on a few fields and check the output against the reference test (S04).
- **Deliverable:** working extraction plus a sample-run notebook.

### Week 5 (14–20 Dec): Lab PC deployment and full run

**Sheet:** *Deployed the pipeline on the lab PC, ran the full extraction for 2018–2025 (2 parishes, about 11,200 fields), and quality-checked the output.*

- Rebuild the environment and write the runbook.
- Do a timing run and tune the speed settings.
- Start the full run unattended.
- Quality checks: row counts, missing passes, failures, disk use.
- Record the results.
- **Deliverable:** the full dataset (about 100 GB) and a short results report.

**Notes:**
- Week 5 includes about 1–2 days of unattended running, so it has slack for re-runs.
- If a week runs over, week 4 is the most likely, since extraction is the hardest part.
- The sheet entries describe your work. Since you're now writing it yourself, I'd act as reviewer: you bring your design or code each week, and I check it.

---

## 4. What happens after the data pipeline has run?

*2026-11-16.* **Status now:** Still the overall roadmap for Modules B, C, the app and Stage 2. For Module A it is replaced by the experiment protocol (2026-12-12): baselines only this semester, deep models after it, 5-fold spatial block cross-validation, and the experiments E1-E8.

After the extraction finishes, the work moves from "we have the data" to "we have a result", then to the product. In order:

### 1. Make the data trustworthy (about 1–2 weeks)

- **Label purity.** For each field and year, the share of its pixels that CDL agrees with. Needs CDL for every year, which Earth Engine can provide.
- **Edge filter test.** Compare 10, 20 and 30 m inward against purity and pixels remaining, and pick one with evidence.
- **Sanity checks.**
  - NDVI curves per class, parish and year: does cane look like cane?
  - Odd fields: the woodland-labelled-as-corn kind, and fields with too few clear dates.
  - Class balance.
- **Spatial blocks and splits,** frozen to files:
  - blocks of land kept apart between training and testing;
  - held-out years, with 2023 kept out of validation;
  - Iberia → Pointe Coupee and the reverse.

These close stage 2 of the brief.

### 2. Loader and training plan (about 1 week)

- **Loader (DuckDB).** Applies the loading-time choices and produces:
  - approach A: field statistics per date on a 10-day grid;
  - approach B: 64 sampled pixels × dates × 10 bands, with a mask.

  A test checks the shapes of what it produces.
- **Training plan, written before training.** It fixes:
  - which models, in what order;
  - settings ranges and seeds;
  - metrics: per-class F1, macro F1, calibration, early-season curve.

  Writing it first means results can't quietly change the rules.

### 3. Module A: crop type classification, the first deliverable (about 3–4 weeks)

1. **Baselines** on approach A: Random Forest and LightGBM. These set the score to beat.
2. **Deep models** on approach B: TempCNN, then the pixel-set encoder with attention (PSE-TAE / L-TAE). On the laptop GPU or Kaggle.
3. **Evaluation:**
   - per class and per parish;
   - in years the model never saw;
   - Iberia → Pointe Coupee;
   - **early season**: how early in the year it can tell cane apart.
4. **Optional experiments,** each with one question: radar for cloudy years, a pretrained model (Presto), SHAP to show what the model relies on.

### 4. Module B: crop health against the cane cycle (about 3–4 weeks; the part you care about)

- Design first. It's the least defined module, so it needs a short plan before code.
- **Expected cane curve.** Built from clean cane fields: what healthy cane looks like through the season, by calendar date and by growing degree days from weather data.
- **Smoothing and phenology** for each field: green-up, peak and harvest dates.
- **Health score per field per new image:** on track, behind, or abnormal, with a z-score against the expected curve.
- **Checking it without our own ground truth:** cases we can explain, such as late planting, harvest timing and known weather events. Be honest in the thesis about what this can and can't prove.

### 5. Module C: yield (about 1 week, low priority)

- A short feasibility note, or a simple model at state level. NASS stopped publishing parish-level cane yields after 2019, so that's all there is.

### 6. Demo app (about 2–3 weeks)

- **PostGIS** holds fields, predictions and health history.
- **FastAPI** is the backend.
- **MapLibre** draws the web map, with **Martin** serving field tiles and **TiTiler** serving NDVI maps.
- **Docker Compose** starts it all with one command.
- **Must:** replay an old season: fields coloured by crop and by health, click a field to see its curve.
- **Stretch:** live mode, which fetches new images (rerun extraction with 2026) and updates the scores.

### 7. Stage 2: Pakistan (end of the FYP, depends on data)

- Use whatever SUPARCO or NUST provide. No field outlines means detecting fields from the images first (Fields of The World or SAM).
- Run the same pipeline with a new config, then test how well the Louisiana models transfer.

### 8. Thesis and viva (running alongside, heavy at the end)

- Each step above leaves notes and figures. Write as you go: the data and method chapter after step 2, results after step 3.

**Realistic total:** about 12–16 weeks after the pipeline for steps 1–6, plus Stage 2 and the thesis. Module A is the safe core result. Module B is where your project stands out. The app is what makes the demo convincing.

---

## 5. Which models can run in Google Earth Engine?

*2026-11-26.* **Status now:** Still valid. An Earth Engine Random Forest cross-check is not part of the protocol.

Earth Engine has a fixed set of built-in models, mostly classic machine learning. You can't train your own deep models inside it.

### Built-in supervised classifiers (`ee.Classifier`)

| Model | Name in Earth Engine | Fit for AgriMon |
|---|---|---|
| **Random Forest** | `smileRandomForest` | ✓ Your planned baseline; also reports which inputs matter |
| **Gradient boosted trees** | `smileGradientTreeBoost` | ✓ The nearest thing to LightGBM |
| Single decision tree (CART) | `smileCart` | Simple baseline, easy to explain |
| Support vector machine | `libsvm` | Classic remote-sensing comparison |
| Naive Bayes | `smileNaiveBayes` | Weak, but a very simple reference |
| Minimum distance | `minimumDistance` | Textbook remote-sensing classifier |
| Maxent | `amnhMaxent` | Meant for species presence data; not useful here |

They all work the same way: train on sampled points or field statistics, call `.classify()` on an image or a table, then check with a confusion matrix (`errorMatrix`).

### Unsupervised (`ee.Clusterer`)

k-means (`wekaKMeans`, `wekaXMeans`, `wekaCascadeKMeans`), LVQ and Cobweb. Useful for exploring: do cane fields fall into their own cluster without labels?

### Regression and time series (useful for Module B)

| Tool | Use |
|---|---|
| `ee.Reducer.linearRegression` / `ridgeRegression` | Fit harmonic (sine and cosine) curves to NDVI over the season: a smooth "expected curve" per field |
| **CCDC** (`ee.Algorithms.TemporalSegmentation.Ccdc`) | Fits a curve to each pixel's history and flags breaks: harvest, replanting, sudden damage |
| **LandTrendr** (`…TemporalSegmentation.LandTrendr`) | Finds trend segments over years; built for yearly change rather than within-season change |

### Not possible inside Earth Engine

- **Training deep models** (TempCNN, PSE-TAE/L-TAE, transformers, foundation models). Earth Engine can only *call* a deep model already hosted on Google's Vertex AI (`ee.Model.fromVertexAi`), and Vertex AI is a paid Google Cloud service.
- **LightGBM or XGBoost** themselves; gradient boosted trees is the stand-in.
- **Full control over training:** no custom loss, no GPUs, and training data is limited by Earth Engine's memory quotas.

### How it fits AgriMon

- **Main models:** train them locally (laptop, Kaggle, lab PC) on the data now being extracted. That's where Random Forest, LightGBM and the deep models live.
- **Earth Engine is good for:**
  1. a quick **Random Forest / gradient boosting cross-check** on field statistics, a second opinion on your local baseline;
  2. **Module B exploration**: harmonic fits and CCDC on cane fields to see what a "normal" season curve and its breaks look like;
  3. **label purity** from CDL, as planned.
- Usage stays under the noncommercial terms (university work only).

Want me to set up a small notebook trying Random Forest and gradient boosting in Earth Engine on the 8 sample fields? Or wait until the full extraction has finished?

---

## 6. What were the baseline models, and how were they chosen?

*2026-11-26.* **Status now:** Replaced the same day by the next answer (the papers were read and the models decided), and later by the 2026-12-12 baseline set.

The honest answer: **the baselines were never formally chosen with evidence.** They're still an open decision, and the records disagree.

### What the records say

| Where | What it says | Date / source |
|---|---|---|
| Hypothesis register, **H-04** | "LightGBM baseline, then TempCNN and attention models, is the right model ladder". Status **hypothesis**; evidence: Pelletier et al. 2019 and Garnot et al. 2020, marked "to be read" | Inherited from the starting kit (kit v1), not tested |
| Mid-semester deck, tech stack table | "LightGBM baseline → TempCNN / attention models", justified as "the standard model ladder in crop-classification literature" | Deck notes |
| Deck, slide 13 | **Random Forest**. You changed it from LightGBM yourself | 11 Nov 2026 (LOG) |
| Preprocessing brief | Approach A (field statistics) is "the reference for Random Forest and LightGBM" | 13 Nov 2026 |
| STATUS, open decisions | "the deck says Random Forest; the hypothesis register still says LightGBM (H-04). Run both or pick one." | Still open |

### Where the idea came from

- **The "ladder":** start with a simple, fast model on field statistics, then move up to deep models on pixel time series. This is the usual structure in crop-classification papers. It was written into the starting kit as a hypothesis; nobody tested it for our data.
- **Why Random Forest:** it's the most common classic baseline in remote-sensing crop mapping. Your edit to slide 13 was a choice; no reason was recorded.
- **Why LightGBM:** gradient-boosted trees are usually stronger than Random Forest on tabular features. That's general machine-learning experience, not a finding for our data.
- **One piece of real evidence, from literature round 2:** in a paper we read, a plain mean-and-standard-deviation baseline scored close to the pixel-set encoder (48.9 against 50.9 mIoU). So a simple field-statistics baseline is a strong reference, and the deep models have to *show* a gain. That supports having a serious baseline; it doesn't decide between Random Forest and LightGBM.
- **What's still unread:** Pelletier 2019 and Garnot 2020 are marked "to be read" in H-04. So the ladder's evidence hasn't been checked, by me or by you.

### My recommendation: run both

They train on exactly the same input, approach A, in minutes on a laptop CPU, so comparing them costs almost nothing. For the defence:
- Random Forest is the established remote-sensing baseline, the one examiners expect.
- LightGBM is the stronger tabular model, the realistic bar the deep models must beat.

To make it defensible, I'd do three things:
1. Check H-04's two papers for what they actually compared and found.
2. Rewrite H-04 as "RF and LightGBM on approach A, then TempCNN and PSE/L-TAE on approach B", with the evidence attached.
3. Record your decision in STATUS, which clears that open item.

Should I check the two papers and update H-04?

---

## 7. Research the papers and decide the baseline models

*2026-11-26.* **Status now:** Baselines extended on 2026-12-12 to: majority class, phenology rule, logistic regression, Random Forest, LightGBM, optional pixel Random Forest. LSTM and the Transformer, left out here, were added back to the after-semester ladder on 2026-12-12 (MLP, TempCNN, LSTM, Transformer, PSE-TAE). The test design is now the protocol's E1-E8.

I've decided the models, based on three papers. On the way I found and fixed a misreading in one of my own earlier notes.

### What the papers show

| Paper | Data | Random Forest | TempCNN | Best model |
|---|---|---|---|---|
| **Pelletier et al. 2019** (TempCNN) | Pixels, 13 classes, France | 90.0 % OA | **93.4 %** | TempCNN |
| **Garnot et al. 2020** (PSE-TAE) | 191,703 fields, 20 classes, one Sentinel-2 tile | 91.6 % OA, **32.5 mIoU** | 93.3 %, 47.5 mIoU | **PSE-TAE: 94.2 %, 50.9 mIoU** |
| **Rußwurm et al. 2020** (BreizhCrops) | 768,175 fields, 9 classes | 0.78 OA, 0.54 avg. acc. | 0.80, 0.57 | Transformer 0.81, 0.59 |

OA is overall accuracy. mIoU and average accuracy are scores that weight every class equally, so rare classes count as much as common ones.

**The pattern in all three:** Random Forest is only 1–3 points behind on overall accuracy, but far behind on rare classes. In Garnot it scores 32.5 against 50.9.

That matters for us. About 62 % of our field-years are sugarcane, while rice is about 1 % and corn about 2 %. A model can look good on overall accuracy while failing the small classes.

**My mistake:** my literature note said a "plain mean-and-standard-deviation baseline" scored 48.9, close to PSE-TAE's 50.9. That number is actually field statistics fed into a *deep* model. Random Forest on those same statistics scores 32.5. I've corrected the note.

**LightGBM:** I found no paper testing it on Sentinel-2 crop types. A few small studies show the related XGBoost matching or beating Random Forest. So using LightGBM rests on general machine-learning experience, and our own comparison will be the evidence.

### The decision: four models, in this order

| # | Model | Input | Role | Why |
|---|---|---|---|---|
| 1 | **Random Forest** | A: field statistics per date | Classic baseline | Used by all three papers, so our numbers can be compared with theirs. Settings as in Pelletier and BreizhCrops: 500 trees, √features per split |
| 2 | **LightGBM** | A | Strong baseline | Gradient boosting usually beats RF on tables; untested for this task, so our result answers that. Minutes on the CPU |
| 3 | **TempCNN** | A: field-mean time series | First deep model | Strong and simple in all three papers; small enough for your 6 GB GPU |
| 4 | **PSE-TAE** | B: 64 sampled pixels per field | **Main model** | Best in Garnot, especially on rare classes (+3.4 mIoU over TempCNN). It's what approach B was built for |

**Left out on purpose:** LSTM/RNN, InceptionTime, MS-ResNet, ConvLSTM and a plain Transformer. In BreizhCrops they all land within 1–2 points of TempCNN, so they'd add training time and thesis pages without a clear question. The Transformer can be an optional extra if time allows.

**How they're judged:**
- **Scores:** overall accuracy *plus* macro F1 and F1 for each class, since the papers show overall accuracy hides the rare-class gap.
- **Tests:** on separate blocks of land, on held-out years, and Iberia → Pointe Coupee.

**A bonus for Stage 2:** the Pakistani (NUST) data has only field statistics. Models 1–3 can use that, so they're the ones that can transfer.

### Recorded
- H-04 in the hypothesis register is rewritten with all these numbers, status **provisional** (supported by papers; our own results confirm or overturn it).
- The literature note is corrected; the open "Random Forest or LightGBM" item is removed from STATUS; the LOG is updated.
- Committed and pushed to `build/preprocessing`.

Sources:
- Pelletier et al. 2019 and Garnot et al. 2020: the PDFs in `papers/`
- [BreizhCrops (Rußwurm et al. 2020), arXiv](https://arxiv.org/pdf/1905.11893) / [ar5iv version](https://ar5iv.arxiv.org/html/1905.11893) / [ISPRS archives](https://isprs-archives.copernicus.org/articles/XLIII-B2-2020/1545/2020/)
- Gradient boosting vs RF on Sentinel-2 (search results, not read in full): [Cyprus University of Technology study](https://ktisis.cut.ac.cy/handle/20.500.14279/36374), [MDPI Remote Sensing 16(23):4548](https://mdpi.com/2072-4292/16/23/4548)

---

## 8. What are tiles?

*2026-11-26.* **Status now:** Still valid.

A **tile** is one fixed square piece of the Earth that Sentinel-2 images are cut into.

### Why tiles exist

As the satellite moves it records a long strip of the ground, about 290 km wide and thousands of km long. One file that size would be unusable, so ESA cuts every strip into **fixed squares of 110 × 110 km** and delivers each square as its own image. Those squares are the tiles.

The squares never move. The tile **15RXP** covers exactly the same ground in every image, from 2018 to today. So "15RXP, 5 May 2024" and "15RXP, 10 May 2024" are two photos of the same square, taken on different dates.

**Coding analogy:** the world map is a huge array, and tiles are fixed-size chunks of it with stable names. Each satellite pass fills in new values for some chunks.

### How a tile is named: `15RXP`

The names come from the military grid system (MGRS):

| Part | Meaning |
|---|---|
| **15** | UTM zone 15: a 6°-wide north–south band of the Earth. Louisiana is in zone 15 |
| **R** | Latitude band: an 8° east–west band (roughly 24° to 32° N here) |
| **XP** | Which 100 km square inside that zone and band |

### What's inside one tile image

- A grid of **10,980 × 10,980 pixels** at 10 m, or 5,490 × 5,490 at 20 m.
- One file per band (blue, green, red, near-infrared and so on), plus the cloud layer (SCL).
- The pixel grid is fixed. That's why our pixel index can say "row 4,120, col 7,305" and mean the same 10 m patch of ground on every date.

### Tiles in our project

```
          15RWQ                 15RXQ  ← north of Pointe Coupee
          15RWP   ← west        15RXP  ← both parishes, most fields
                      Iberia
```

Neighbouring tiles **overlap by about 10 km** at their edges, so a field near an edge appears in two tiles. To avoid downloading it twice, each field gets **one main tile**: one that contains it whole, with the most margin. That gives:

| Tile | Fields read from it |
|---|---|
| 15RXP | 7,332 (most of Iberia and part of Pointe Coupee) |
| 15RXQ | 3,183 (northern Pointe Coupee) |
| 15RWP | 695 (western edge of Iberia) |

That's also why the progress screen shows three bars: the pipeline works through one tile at a time, year by year. The bars differ in speed because 15RXP holds about 11 times more field pixels than 15RWP.

---

## 9. Why not train Random Forest and the other models in Earth Engine?

*2026-11-26.* **Status now:** Still valid.

We could, but for this project training locally is the better choice. The main reasons:

**1. A fair comparison needs all four models on the same data.**
The plan compares Random Forest, LightGBM, TempCNN and PSE-TAE. TempCNN and PSE-TAE can't be trained in Earth Engine at all. If RF trained in Earth Engine and the others locally, they'd see slightly different data, splits and features. Any difference in scores could then come from the setup, not the model. At the viva, "same data, same splits, same metrics" is much easier to defend.

**2. LightGBM isn't in Earth Engine.** Its closest equivalent (`smileGradientTreeBoost`) is a different implementation with fewer options.

**3. Less control in Earth Engine:**
- no proper settings search;
- limited class weighting, which matters with 62 % cane and 1 % rice;
- no SHAP explanations or calibration;
- spatial-block and held-out-year splits are awkward to build;
- training data is limited by Earth Engine's memory quotas.

Locally, scikit-learn and LightGBM give full control, and Random Forest trains in minutes on your laptop CPU.

**4. Reproducibility.** Our extracted data is frozen: the same input every time you rerun, and it can be versioned. Earth Engine collections are sometimes reprocessed, as we saw with 2018, so a rerun there might not give identical results.

**5. The data is already being extracted.** That was the expensive step. Training on it locally costs nothing extra; training in Earth Engine would mean rebuilding the features there.

**6. Long term:** Earth Engine is noncommercial for you. A future product can't depend on models that only exist inside it.

**Where Earth Engine *is* useful for models:**
- **Quick cross-check:** train its Random Forest on the same fields, as a sanity check on ours.
- **Whole-area maps:** apply a classifier to every pixel of a tile to get a wall-to-wall crop map for the demo, without downloading anything.
- **Module B exploration:** harmonic curve fits and CCDC to see what a normal cane season looks like.

In short: train and compare locally, where all models get identical treatment, and use Earth Engine for checks, maps and exploration.

---

## 10. Where were we, and the four steps (purity, blocks and splits, loader, baselines) in detail

*2026-12-12.* **Status now:** Partly replaced by the protocol written later that day. The block size is now measured (10 km proposed, 43 blocks). A 70/15/15 split became 5-fold cross-validation over blocks. CDL in Earth Engine is confirmed for 2018-2025. Roberts et al. 2017 was found (read at abstract level).

### Where we were

**How the data was pulled (27 November, lab PC)**
- **Fields:** the 11,210 fields in Iberia and Pointe Coupee came from CSB. Each field has one outline and a crop label for each year, 2018–2025.
- **Pixel index:** every 10 m pixel whose centre is inside a field was listed once: 9,155,433 pixels. Each pixel also records its distance to the field edge.
- **Images:** Earth Engine supplied every Sentinel-2 image of our 3 tiles for 2018–2025, 2,908 images in all. Only the windows around fields were read.
- **What was stored:** every in-field pixel on every image, with 10 bands and the cloud label, clouds included. Run time was 3 h 16 min, with 0 failures.

**What the data looks like now**
- **Size:** 5.19 billion rows, 104.7 GB, on the lab PC only.
- **Seven tables:** `field_outlines`, `fields` (one row per field-year), `tiles`, `pixel_index`, `passes`, `pass_fields` (how clear each field was on each image) and `pixel_store` (the measurements).
- **Labels are unbalanced:** sugarcane 62 % of field-years, soybeans 15.7 %, fallow 10 %, other 3.9 %, pasture 3.6 %, aquaculture 2 %, corn 1.8 %, rice 1.1 %.
- **Nothing filtered yet:** no cloud, edge or label choices have been applied. That was deliberate; they happen in the steps below.

The full detail is in the handbook, [docs/learning/pipeline_handbook.html](../learning/pipeline_handbook.html).

---

### 1. Label purity

**The problem.** Our labels come from CDL, USDA's 30 m crop map. CSB's label for a field is the crop that covered *most* of it that year. "Most" can mean 99 % or 40 %. A field labelled sugarcane that is really 45 % cane, 35 % soybean and 20 % road is a bad training example. Its pixels say "mixed", and the label says "cane".

**What purity is.** The share of a field's area where CDL agrees with the field's label, computed separately for each year.

Worked example:
- A field has 481 of our 10 m pixels, the median size. That is about 53 CDL cells, since one 30 m cell covers 9 of our pixels.
- Look up the CDL code at each of the 481 pixel centres. Say 430 say sugarcane, 40 soybean and 11 something else.
- Purity = 430 / 481 = 0.89.

**How I'd compute it.**
- **Method:** reuse the pixel index. It already holds every pixel's position, so we read the CDL value at each pixel centre for each year. Purity = matching pixels ÷ all pixels. This uses the exact pixels the model will see, and the calculation is cheap.
- **Optional inner version:** a second purity using only pixels ≥ 20 m from the edge, since those are the pixels we'll train on.
- **Output:** a `label_purity` column in `fields`, 89,680 values.

**Where CDL comes from.** We have only 2023 locally (`data/raw/cdl`). Earth Engine has a CDL collection, but I haven't checked that it has every year we need, especially 2025. That's the first thing to check. If years are missing, we'd download the yearly rasters from USDA.

**An honest limit to say at the viva.** Purity measures how *mixed* a field is, not whether CDL is *correct*. A field that CDL wrongly calls cane all over has purity 1.0. Two pieces of evidence cover correctness instead:
- **NASS's own accuracy figures:** for sugarcane in Louisiana, about 94–97 % per pixel, already recorded in H-24.
- **A crop-sequence check:** cane follows a cycle of planting, 2–3 ratoon years, then fallow. A field that jumps cane, rice, cane is suspicious. This is cheap to flag.

**Why it comes first.** The cut-off removes fields, so it changes everything after it: class counts, splits and features. Rare classes may lose a lot. Rice is only 1.1 %, and if rice fields tend to be mixed, a strict cut-off could leave too few to train on. We need to see that before building anything on top.

---

### 2. Spatial blocks and splits

**The problem.** Fields next to each other share soil, weather, planting dates and often a farmer, so they look alike. With a random split, a test field usually has a near-twin in training. The model then scores well by recognising neighbours, not by recognising crops, and the score is inflated. Papers show this repeatedly (H-03; Roberts et al. 2017 is the reference, still to be read).

**A second leak specific to us.** Every field appears 8 times, once per year. If field 8,112 in 2019 is in training and the same field in 2020 is in testing, the model has seen that exact patch of ground. Its soil colour and shape give it away. So all 8 years of a field must sit in the same set. Blocks do this automatically, because a field never moves.

**What blocks are.** Lay a grid of squares over the map, a few km wide, and give every field the square its centre falls in. Then assign whole squares to train, validation or test (for example 70 / 15 / 15 % of squares), with a check that every class appears in every set.

**Block size is a trade-off.**
- **Too small:** neighbours still straddle the boundaries, and the leak remains.
- **Too big:** few blocks, so the sets become lumpy. A rare class like aquaculture might fall entirely in one set.
- **How I'd choose:** measure how quickly fields become dissimilar as distance grows, and pick a block size larger than that distance. That gives evidence for the viva instead of a guess. I haven't measured it yet, so I won't name a number.

**Three tests, each answering a different question:**

| Test | How | Question it answers |
|---|---|---|
| Spatial blocks | train on some blocks, test on others | Does it work on fields it has never seen, nearby? (main score) |
| Held-out years | e.g. train 2018–2023, test 2024–2025 | Does it work in a year it has never seen? Weather differs between years. |
| Parish swap | train Iberia → test Pointe Coupee, and the reverse | Does it work in a new region? This is the closest rehearsal for Stage 2 (Pakistan). |

The two parishes are almost equal in size (5,632 and 5,578 fields), which suits the swap.

**Rules that go with splits:**
- Settings are tuned only on validation.
- The test set is used once, at the end.
- Values used to scale features are computed from training fields only.

**Output:** `block_id` and `split` columns in `fields`.

---

### 3. Loader and first features

**The problem.** A model can't eat 5 billion pixel rows. Approach A, for Random Forest and LightGBM, needs **one row per field-year** with a fixed set of columns. The loader is the code that turns the store into that table, and every deferred choice is applied here.

**What it does, in order:**
1. **Pick pixels:** those at least 20 m from the edge, from `pixel_index`.
2. **Drop cloudy values:** keep only pixels whose `cloud_class` is clear (4, 5, 6, 7).
3. **Drop mostly cloudy dates:** for example, skip a field on a date when less than half of it is clear (`pass_fields.clear_share`). This guards against haze the cloud label misses, around the edge of clouds.
4. **Drop unreliable labels:** fields below the purity cut-off.
5. **Summarise each field on each date:** the median of each band over its clear pixels. Add indices such as NDVI (vegetation), NDWI (water) and a red-edge index.
6. **Put every field on the same calendar.** Dates are irregular: clouds remove some, 15RXP has half as many images, 2025 has an extra satellite. So the year is cut into 10-day slots, about 36 per year. Each slot takes the field's values from the dates inside it. Empty slots are filled by drawing a straight line between the nearest real observations either side. We also record how many slots were real, so heavily filled fields can be flagged.
7. **Flatten:** one row per field-year, with columns like `B04_slot01 … NDVI_slot36`, plus the label, `block_id` and `split`.

**Why DuckDB.**
- **SQL on the Parquet files in place:** no database server, and no loading 105 GB into memory.
- **Reads only what it needs:** only the columns asked for, and it skips whole folders by tile and year.
- **Parallel:** it uses all 8 cores.
- **On the lab PC:** that is where the data lives. I'd time it on one tile-year before the full run.

**Size, corrected.** Earlier I said "tens of MB". A better estimate: about 89,680 rows × roughly 470 columns as 4-byte floats ≈ 170 MB, less after purity filtering. Still tiny next to 105 GB. It copies to the laptop in a minute, and training needs no lab PC.

**One known modelling assumption.** A label covers a calendar year, January to December, as decided earlier. Sugarcane really grows over 12–18 months with ratoon cycles (H-20, expected to be imperfect). For a first baseline this is fine; we test it later.

---

### 4. Baselines

**The two models:**
- **Random Forest:** 500 decision trees, each trained on a random sample of fields and features; they vote. It is robust and needs little tuning. It's the standard first model in this field: Pelletier 2019 and Garnot 2020 both use it as the baseline.
- **LightGBM:** trees built one after another, each fixing the previous ones' mistakes (gradient boosting). It is usually a few points better than Random Forest on tables like ours, and fast on a CPU.

**How they're run:**
- **Seeds:** fixed, so results repeat exactly.
- **Class weights:** rare classes count more, so the model doesn't just predict "cane" for everything. Predicting cane every time would already give 62 % accuracy.
- **Tuning:** small, on validation only.
- **Tests:** each of the three from step 2.
- **Laptop CPU:** minutes per model.

**What gets reported:**
- **Overall accuracy:** misleading alone, because of the 62 % cane.
- **Macro F1:** the average of each class's F1, so rice counts as much as cane.
- **Per-class F1 and a confusion matrix:** which crops get mixed up with which.
- **Cane vs non-cane F1:** the product's headline number.
- **Feature importance:** which bands and which months matter. It's also a sanity check: cane should be told apart by its long green season.

**Why these first:**
- **They set the floor** every later model must beat.
- **They check the whole data chain cheaply.** A score near 99 % means something leaks. A score near 40 % means something is broken.
- **They're quick.**

One correction to what I said before: TempCNN uses the same per-field 10-day series, so the loader gives it almost free. Only PSE-TAE needs a new export, a set of individual pixels per field. That is much bigger and is built later.

---

### The two decisions

#### Decision 1: multi-class or binary (DQ-14)

| | Train 8 classes, also report cane vs non-cane | Train cane vs non-cane only |
|---|---|---|
| What the model learns | each crop separately | "cane" against one mixed bag |
| "Non-cane" | split into soybeans, fallow, pasture, water … | one class that looks like many different things |
| You can see | which crops get confused with cane | only that something was confused |
| Headline cane number | yes, by merging the 7 non-cane predictions | yes |
| Fallow | its own class. It is part of the cane cycle (cane → fallow → replant), useful later for health monitoring | hidden inside non-cane |
| Cost | rare classes give low per-class scores. That is information, not a failure | slightly simpler |

**My recommendation: train on 8 classes and report both ways.** You get the binary number the sugar mills care about, plus the detail that explains it, at almost no extra cost. Binary looks simpler, but "non-cane" is a mixture of very different crops. The model has to learn that mixture either way, and binary only hides how well it did. Choose binary only if you want the shortest possible path.

#### Decision 2: the cut-offs

| Cut-off | What it controls | What I propose |
|---|---|---|
| **Edge distance** | how far inside its field a pixel must be | **20 m**, as planned. 68.5 % of pixels pass. An earlier test showed inner pixels make fields about twice as uniform. Only 42 fields (0.4 %) have no pixel this far in; drop them or fall back to 10 m for them. |
| **Purity** | how mixed a field may be before it's dropped | **Decide after step 1, from the real distribution.** Plot purity per class and show how many field-years each class loses at 0.7, 0.8 and 0.9. Pick the strictest value that doesn't wipe out rice, corn or aquaculture. |
| **Minimum clear share** | how clear a field must be on a date to use that date | **Decide from the data**, starting at 0.5. Check how many 10-day slots each field keeps and how many are filled-in, not real. |

**What decision 2 needs from you:** agree that I pick purity and clear share from the plots, and that you see the plots before they're fixed. Also agree on 20 m for edges.

Later I'd also rerun the baselines with neighbouring cut-off values, for example purity 0.7 against 0.9. If the scores barely change, you can show at the viva that the results don't depend on one arbitrary number.

---

**What I need from you to start:**
1. Multi-class (recommended) or binary.
2. OK on 20 m edges, and on me proposing purity and clear-share cut-offs from plots for you to approve.
3. OK on the plan: new branch, label purity, blocks and splits, loader, baselines.

I can also save this explanation as a note in `docs/design/` for the thesis.

---

## 11. Which baselines this semester, how are they trained, and what cleaning happens?

*2026-12-12.* **Status now:** Partly replaced. The baseline set grew (see the next two answers). Five seeds on one split became 5-fold block cross-validation with a block bootstrap. The test set is now scored three ways (all, clean, by purity band), so purity cleaning applies to training data only. The 'very small fields' step is covered by C8 in the protocol.

Will the deep models take the complete data?

What data cleaning is to be done before giving to models

### Baselines for this semester

There are three. The third and fourth columns are the ones from the plan (H-04); the first is a free reference point.

| # | Model | What it is | Why |
|---|---|---|---|
| 0 | **Majority class** | always predicts "sugarcane" | The floor. It already scores 62 % accuracy and has no skill. Any real model must beat it clearly, and showing this makes clear why accuracy alone misleads. |
| 1 | **Random Forest** | 500 trees, each grown on a random sample of fields and features; they vote | The standard baseline in the crop-type papers we used (Pelletier 2019, Garnot 2020) |
| 2 | **LightGBM** | trees built one after another, each correcting the previous ones' errors | Usually somewhat stronger than Random Forest on tables like ours, and fast |

All three train on the laptop CPU. No GPU and no lab PC are needed once the table exists.

### How they're trained

**Input.** One row per field-year. Each row is the field's median band values and indices (NDVI and others) in each of about 36 ten-day slots of the year, plus the label. Section 3 below says how that row is built.

**Procedure:**
1. **Split by spatial blocks** into train, validation and test. All 8 years of a field stay in the same set.
2. **Class weights**, so rare classes count more. Otherwise "predict cane" wins.
3. **Tune on validation only.** A small search over a few settings:
   - Random Forest: tree depth and minimum leaf size;
   - LightGBM: number of leaves and learning rate, with early stopping on validation.
4. **Test once.** Train the chosen settings and score the test set once.
5. **Repeat with 5 different seeds** and report mean ± spread, so a lucky run can't pass as a result.
6. **Run all three test designs:**
   - spatial blocks (main);
   - held-out years (train 2018–2023, test 2024–2025);
   - the parish swap (Iberia → Pointe Coupee, and the reverse).

**Reported:**
- macro F1, per-class F1 and a confusion matrix;
- cane vs non-cane F1;
- overall accuracy, shown next to the majority-class floor;
- feature importance: which bands and which months matter.

**Recorded for every run:** the config file, the seed, the data version and the scores, so any number in the thesis can be reproduced. MLflow is an option here if you want an experiment-tracking tool in the stack. It's also an option to drop: a plain results file works too.

**One sensitivity check:** rerun with a stricter and a looser purity cut-off. If the scores barely move, the results don't hinge on that one choice.

### Will the baselines get the complete cleaned data?

Yes, all of it that survives cleaning: all 3 tiles, all 8 years, every field-year that passes the filters. But they get it **summarised**, not as pixels. Each field-year is one row of medians, so the hundreds of pixels of a field on a date become one number per band. The table is roughly 100–200 MB. Nothing is subsampled: every kept field-year goes in, divided into train, validation and test by the splits.

### Will the deep models take the complete data?

They use the same cleaned set of fields, labels and splits, so all models are compared fairly. They see it at different levels of detail:

| Model | What it sees per field-year | Size of the export |
|---|---|---|
| Random Forest, LightGBM | one flat row of 10-day medians | about 100–200 MB |
| TempCNN (after the semester) | the same 10-day medians, kept as a time series (36 slots × bands) | the same table, reshaped |
| PSE-TAE (after the semester) | **individual pixels**, not medians: a set of clear inner pixels of the field on each date | a few GB; for example 64 pixels × 36 slots × 10 bands × 2 bytes per field-year ≈ 4 GB for all field-years (a rough estimate) |

So PSE-TAE uses much more of the stored data than the baselines: the pixels themselves, not their medians. It still doesn't use all 5.19 billion rows. Cloudy pixels, edge pixels and dropped fields are left out, and pixels are sampled, a fresh random 64 per field each time the model sees it. That is the design from the PSE-TAE paper. The laptop's 6 GB GPU should handle it, but that will be checked when we get there.

### The cleaning before any model sees the data

This happens in the loader, once, and is shared by all models.

**Labels:**
1. **Label purity:** drop field-years where CDL disagrees with the label too much. The cut-off comes from the plots.
2. **Crop-sequence check:** flag fields with implausible histories, such as cane → rice → cane. They are reported and probably dropped; the decision comes when we see how many there are.
3. **Class mapping:** CDL codes become our 8 classes (already done in `fields`).

**Pixels:**
4. **Edge:** keep pixels at least 20 m inside the field. The 42 fields with no such pixel are dropped, or fall back to 10 m.
5. **Clouds:** keep only clear classes (SCL 4–7). Cloud, shadow, cirrus and saturated pixels go.
6. **Impossible values:** drop reflectances at or below 0, or far above 10,000. These are the clamped dark pixels from Earth Engine and saturated values.

**Dates:**
7. **Mostly cloudy dates:** drop a field's date when too little of it is clear (minimum clear share, starting at 0.5). The partly clear rest of a cloudy field is often hazy.
8. **Odd images:** check the 5 Sentinel-2C images with processing version 99.05; drop them if they look wrong.

**Field-years:**
9. **Too few real observations:** after building the 10-day calendar, drop field-years with too few slots based on real observations, as opposed to filled-in ones. The threshold is set from the data.
10. **Very small fields:** drop fields with too few clear inner pixels to give a stable median.

**Preparation (not cleaning, but done in the same step):**
- 10-day slots with straight-line filling of gaps;
- indices (NDVI and others);
- scaling fitted on training fields only (the deep models need it; trees don't).

Each step records how many field-years it removed, per class. That table goes in the thesis, so anyone can see what cleaning did to the data. The 99 % rule from the comparison earlier also applies: we remove what is clearly wrong, but don't smooth away real dips, because sudden NDVI drops are exactly what Module B will look for later.

---

**Still needed from you before I start:**
1. Multi-class or binary. My recommendation: train on 8 classes and report cane vs non-cane as well.
2. OK on 20 m edges, and on me proposing the purity and clear-share cut-offs from plots for you to approve.
3. OK to begin. The plan: branch `build/training-data`, then label purity, blocks and splits, the loader with this cleaning, and the three baselines.

---

## 12. An example of the data the baseline models receive

*2026-12-12.* **Status now:** Still valid. The protocol uses folds instead of a single train/val/test split column.

Here's one field followed from the stored data to the row the model trains on. The numbers are made up but realistic, chosen so you can check the arithmetic; the steps and column names are the ones we'll use.

### Step 1: what's stored for one field on one date

Field 8,112, a sugarcane field in 2023, on the image of **14 July 2023**. A real field has about 481 pixels; here it has 6, to keep the example small. These are its rows in `pixel_store`, joined to `pixel_index` for the edge distance:

| pixel | metres from edge | cloud_class | B04 (red) | B08 (near infrared) | … 8 more bands |
|---|---|---|---|---|---|
| p1 | 4 | 4 (vegetation) | 610 | 2900 | … |
| p2 | 12 | 4 | 480 | 3700 | … |
| p3 | 26 | 4 | 410 | 4300 | … |
| p4 | 34 | **9 (cloud)** | 3900 | 4500 | … |
| p5 | 41 | 4 | 390 | 4600 | … |
| p6 | 29 | 4 | 430 | 4100 | … |

### Step 2: cleaning

- **p1 and p2** are less than 20 m from the edge, so they're dropped. They mix the field with the road and ditch, which is why their red is higher.
- **p4** is under a cloud (class 9), so it's dropped. Its red value, 3900, is bright white, not plant.
- **Is the date usable?** 5 of 6 pixels are clear, a clear share of 0.83, above the 0.5 minimum. So the date is kept.

Left: **p3, p5, p6**.

### Step 3: one summary per field per date

Take the median of each band over the kept pixels:
- B04: median of 410, 390, 430 = **410**
- B08: median of 4300, 4600, 4100 = **4300**

Then compute the indices:

NDVI = (B08 − B04) / (B08 + B04) = (4300 − 410) / (4300 + 410) = 3890 / 4710 = **0.83**

So field 8,112 on 14 July 2023 is now **one line**: 10 band medians plus NDVI and the other indices, 13 numbers in all.

### Step 4: put the year on a fixed calendar

The field's usable dates are irregular because clouds remove some. The year is split into 10-day slots: slot 1 is 1–10 January, slot 2 is 11–20 January, and so on up to slot 37, which is the last 5 days of the year. Each date goes into its slot:

| Date | Day of year | Slot | NDVI | Source |
|---|---|---|---|---|
| 4 Jul | 185 | 19 | 0.79 | real image |
| 14 Jul | 195 | 20 | 0.83 | real image (step 3) |
| 24 Jul | 205 | 21 | **0.84** | **filled in**: that image was cloudy, so it's the halfway value between slots 20 and 22 |
| 3 Aug | 215 | 22 | 0.85 | real image |

The same is done for all 13 numbers in every slot, and we keep a count of how many slots were real rather than filled in. A field-year with too few real slots gets dropped.

### Step 5: flatten to one row

All 37 slots × 13 numbers become the columns of a single row:

```
field_id=8112  year=2023  label=sugarcane  split=train
B02_s01 … B12_s01  NDVI_s01 …   (slot 1, early January)
…
B02_s20 = …   B04_s20 = 410   B08_s20 = 4300   NDVI_s20 = 0.83   (slot 20, mid July)
…
B02_s37 … NDVI_s37                                             (slot 37, end of December)
```

37 × 13 = **481 feature columns** per field-year.

### Step 6: the table the models get

Showing only NDVI at five dates (out of the 481 columns), for a few field-years:

| field_id | year | label | split | NDVI Mar (s07) | NDVI May (s13) | NDVI Jul (s19) | NDVI Sep (s25) | NDVI Nov (s31) | … 476 more |
|---|---|---|---|---|---|---|---|---|---|
| 8112 | 2023 | sugarcane | train | 0.35 | 0.62 | 0.79 | 0.84 | 0.30 | … |
| 8112 | 2024 | sugarcane | train | 0.32 | 0.60 | 0.81 | 0.83 | 0.28 | … |
| 2245 | 2023 | soybeans | test | 0.20 | 0.25 | 0.80 | 0.45 | 0.18 | … |
| 9310 | 2023 | fallow | val | 0.30 | 0.38 | 0.45 | 0.42 | 0.33 | … |

What each row tells the model:
- **Sugarcane** greens up in spring, stays green all summer into autumn, then drops at harvest (here in November).
- **Soybeans** stay bare until a short summer peak, then drop at their autumn harvest.
- **Fallow** never gets very green.

The model learns these shapes from tens of thousands of rows. It also uses the other bands, such as red-edge and short-wave infrared, which separate crops that look alike in NDVI.

The same field appears once per year (8112 in 2023 and 2024), and both rows are in the same split, because the split goes by block.

### What the model actually receives

```python
features = [c for c in df.columns if "_s" in c]      # the 481 slot columns
X_train = df.loc[df.split == "train", features]       # numbers in
y_train = df.loc[df.split == "train", "label"]        # answers

model = RandomForestClassifier(n_estimators=500, class_weight="balanced", random_state=0)
model.fit(X_train, y_train)

pred = model.predict(df.loc[df.split == "test", features])   # test once, at the end
```

- **X:** 481 numbers per field-year.
- **y:** one of the 8 class names.
- **Not given to the model:**
  - `field_id` and `year` would let it memorise fields instead of learning crops;
  - `split` only decides which rows go where.

The whole table is roughly 89,680 rows × 481 columns before cleaning removes some rows, about 100–200 MB. LightGBM and the majority-class baseline get exactly the same X and y.

---

## 13. If models get such a small table, why download so much data?

*2026-12-12.* **Status now:** Still valid.

The small table isn't small data. It's a summary of the big data, and making it needs the big data. There are three parts to the answer.

### 1. Every number in the small table is computed from the big one

In the example, the single value `NDVI_s20 = 0.83` came from:
- every pixel of the field on that date, with edges and clouds filtered out, then a median;
- for a real field that's about 481 pixels, not 6.

So one row of the table summarises roughly:

> 481 pixels × about 70–160 images a year × 11 values

The table has 89,680 rows, but behind them sit all 5.19 billion stored rows. Shrinking 5 billion rows to 90 thousand is the work the loader does. It is not a sign we downloaded too much.

**Why summarise at all?** Random Forest and LightGBM need every example to be the same fixed-length list of numbers. A field has a different number of pixels and usable dates from the next field, so these models can't take pixels directly. A median also removes noise: one stray hazy pixel barely moves it.

### 2. The summary depends on choices we haven't made yet

To build the table we must decide:
- the edge distance (10, 20 or 30 m);
- which cloud classes count as clear;
- the minimum clear share for a date;
- the purity cut-off;
- the slot length (5 or 10 days);
- the statistic: median only, or also percentiles and spread.

None of these is known to be right yet. Each one we change means rebuilding the table from the pixels. With the store on the lab PC, a rebuild is a query. Without it, every change would mean downloading from Earth Engine again.

That is exactly what your 15 November decision ("download all the pixels … filter at loading time") was for. It's also what makes the sensitivity checks possible ("results barely change between purity 0.7 and 0.9"), and those checks are what make the baselines defensible at the viva.

### 3. The baselines are the smallest user; everything after needs more

| Work | What it needs from the store | Could a yearly median table do it? |
|---|---|---|
| Baselines (this semester) | 10-day medians per field-year, about 100–200 MB | yes |
| TempCNN | the same medians as a series | yes |
| **PSE-TAE (main model)** | **individual pixels**, a fresh random set each time the model sees a field, a few GB | **no** |
| **Module B: crop health** | per-pixel values **date by date**, to see a stressed patch *inside* a field and react within days | **no**: a field median hides a sick corner, and a yearly row hides the date |
| In-season prediction | the season cut at any date, e.g. "what is it by June?" | only by rebuilding from the pixels |
| Module C: yield | per-field growth over the season, maybe per-pixel | partly |

The evidence that pixel-level detail pays: in Garnot et al. 2020, Random Forest on field summaries scored 91.6 % overall accuracy and PSE-TAE on pixel sets 94.2 %. The extra detail is worth a few points, and our main model depends on it.

### The honest trade-off

**If the only goal were the baselines,** the store wasn't needed. Earth Engine could have computed the 10-day medians on Google's servers and sent us the small table directly. We discussed that option on 15 November. You chose to download everything instead, because:
- the cleaning choices would have been frozen into the download;
- every change would mean a rerun on Earth Engine, which is noncommercial and could reprocess images in the meantime;
- the deep models and Module B need pixels anyway.

**What it cost:** 3 h 16 min of the lab PC and 105 GB on a disk that still has 748 GB free. That's cheap for keeping every later option open.

In short: the baselines get a small table because that's what those models can use. The big store is the raw material for that table, for every rebuild with different choices, and for the deep models and Module B.

---

## 14. How much data does each model take? (with extra models)

*2026-12-12.* **Status now:** Still valid. The user accepted the phenology rule, logistic regression and the optional pixel Random Forest, and the deep ladder shown. L-TAE stays optional until its paper is read.

U can add some more models as well in the baselines and in the deep models

The sizes are worked out from our real counts:
- 89,680 field-years before cleaning;
- 37 ten-day slots per year;
- 13 numbers per slot (10 bands plus 3 indices);
- about 68.5 % of pixels at least 20 m inside their field.

They're upper bounds, because cleaning will remove some field-years. Sizes are in memory; Parquet files on disk would be smaller.

### The models, with what each takes

**Baselines (this semester)**

| Model | Input per field-year | Shape of the whole dataset | Size | Runs on |
|---|---|---|---|---|
| Majority class | nothing (label counts only) | – | – | anything |
| **+ Phenology rule** (new) | a few numbers from the NDVI curve, e.g. how many slots NDVI stays above 0.6, and the month of peak and drop | 89,680 × ~5 | < 5 MB | laptop |
| **+ Logistic regression** (new) | the flat 481-column row | 89,680 × 481 | **≈ 173 MB** | laptop CPU |
| Random Forest | same | same | ≈ 173 MB | laptop CPU |
| LightGBM | same | same | ≈ 173 MB | laptop CPU |
| **+ Pixel Random Forest with a field vote** (optional, new) | 20 sampled inner pixels per field-year, each its own 481-column row; predictions combined by majority vote per field | 1.8 M × 481 | ≈ 1.7 GB (int16) | laptop CPU |

**Deep models (after this semester)**

| Model | Input per field-year | Shape | Size | Runs on |
|---|---|---|---|---|
| **+ MLP** (new) | the flat 481-column row | 89,680 × 481 | ≈ 173 MB | laptop GPU |
| TempCNN | field medians as a series | 89,680 × 37 slots × 13 | ≈ 173 MB (the same numbers, reshaped) | laptop GPU |
| **+ LSTM** (new) | same | same | ≈ 173 MB | laptop GPU |
| **+ Transformer** (new) | same | same | ≈ 173 MB | laptop GPU |
| PSE-TAE (main) | a set of individual inner pixels on each date | 89,680 × 64 px × 37 × 10 bands | **≈ 4.2 GB** with a fixed 64 pixels; **≈ 17 GB** with a pool of 256 pixels so a fresh 64 can be drawn each time | laptop GPU, read from disk in batches |
| **+ L-TAE** (optional, new) | same as PSE-TAE | same | same | laptop GPU |

**How the main sizes are worked out:**
- Flat table: 89,680 rows × 481 columns × 4 bytes = 172.5 MB.
- PSE-TAE, fixed 64 pixels: 89,680 × 64 × 37 × 10 × 2 bytes = 4.25 GB.
- PSE-TAE, pool of 256: four times that, 17 GB.

Note that 4 of the 6 deep models use the same 173 MB as the baselines, just reshaped. Only the pixel-set models (PSE-TAE, L-TAE) and the optional pixel Random Forest need gigabytes. All of these sizes fit the laptop: 16 GB RAM, 6 GB GPU, with PSE-TAE streamed from disk.

### Why each new model is worth adding

**Baselines**

- **Phenology rule.** A hand-made rule like "cane = green for more than N slots and harvested after October", with the threshold fitted on training data.
  - It's built on crop science, not machine learning, so it answers a viva question you'll likely get: *do you need ML at all?*
  - If Random Forest beats it clearly, you've shown why ML is needed.
  - It's also fully explainable.
- **Logistic regression.** A straight-line model on the same 481 columns.
  - Comparing it with Random Forest and LightGBM shows how much the non-linear tree models actually add.
  - It costs seconds.
- **Pixel Random Forest with a vote** (optional). It classifies pixels, then lets each field's pixels vote.
  - It answers *why summarise per field instead of classifying pixels?* That's the pixel-based against field-based debate in remote sensing.
  - Worth it only if time allows.

**Deep models**

- **MLP.** The simplest neural network, on the same flat table as Random Forest.
  - It separates "neural network against trees" from "time-aware architecture against not", so each step up the ladder has one change.
- **LSTM.** It reads the season slot by slot, in order.
  - Pelletier 2019 compared recurrent networks with TempCNN (92.18 against 93.42 overall accuracy), so including one lets us repeat that comparison on our data.
- **Transformer.** Attention over the season's slots.
  - It was the best model on BreizhCrops (0.81 overall accuracy, against 0.78 for Random Forest).
  - It's the natural step before PSE-TAE, which uses the same attention idea.
- **L-TAE** (optional). A lighter, faster version of PSE-TAE's time-attention part, from the same authors.
  - I haven't read that paper yet, so it stays optional until I have.

### Not worth adding (my view)

- **XGBoost or CatBoost:** they're the same family as LightGBM, so they add little new to compare.
- **SVM:** classic in older remote sensing papers, but slow on 90k rows, and it answers no question Random Forest and logistic regression don't already.
- **Image CNNs such as U-Net:** they need the land around fields, which we didn't store, so they're not possible with this data.

### Suggested ladder

```
This semester:   Majority → Phenology rule → Logistic regression → Random Forest → LightGBM
                 (+ pixel Random Forest with a field vote, if time)
After:           MLP → TempCNN → LSTM → Transformer → PSE-TAE   (+ L-TAE if time)
```

Every model here gets the same cleaned fields, labels and splits. Each step adds one idea: rules, then a linear model, then trees, then neural networks, then time-awareness, then pixel sets. That makes the comparison easy to defend.

Adding models extends H-04. If you agree, I'll update the hypothesis register with this ladder and the reason for each model.

**Decisions still open from before:**
1. Multi-class, my recommendation, or binary.
2. OK on 20 m edges and on cut-offs chosen from plots.
3. Which of the new models to include:
   - phenology rule and logistic regression: I'd say yes;
   - pixel Random Forest: optional;
   - MLP, LSTM, Transformer: yes, for after the semester;
   - L-TAE: optional.

---

## 15. Did we miss any baselines?

*2026-12-12.* **Status now:** The user declined these extra baselines and checks ('the previous ones are fine'). Only the changed-against-unchanged split survives, inside experiment E7.

Mostly complete, but one important baseline is missing, plus a few cheap checks that answer questions an examiner will ask.

### What we have

| Baseline | Question it answers |
|---|---|
| Majority class | What does zero skill score? |
| Phenology rule | Can crop knowledge alone do it, without ML? |
| Logistic regression | How far does a simple linear model get? |
| Random Forest | The standard baseline in the literature |
| LightGBM | The strongest usual tree model |
| Pixel Random Forest with a vote (optional) | Is summarising per field better than classifying pixels? |

### What's missing

#### 1. Last year's label (persistence), the most important gap

The rule: predict that this year's crop is the same as last year's.

Sugarcane is planted once and harvested for several years (ratoons) before a fallow and replanting. So most cane fields are cane again next year, and this "model" may score very high without ever looking at a satellite image. If it does and we don't report it, the examiner can rightly ask whether Random Forest beats simply copying last year.

It also shows where satellites really add value: in the years a field **changes**, from cane to fallow or fallow to cane. I'd report scores separately for "changed" and "unchanged" field-years.

| | |
|---|---|
| Data | `fields` only (the label of year − 1), no imagery |
| Note | evaluated on 2019–2025, since 2018 has no previous year |
| Optional extension | "most common next crop given last crop", a transition table from training fields |
| Limit to state | it needs last year's label, which exists in the US through CDL but not in Pakistan. That's exactly why a satellite model is still needed for Stage 2. |

#### 2. Random guessing by class shares

The rule: guess each class as often as it occurs, cane 62 % of the time, rice 1 %, and so on.

The majority class gives the accuracy floor, but its macro F1 is meaningless because it never predicts 7 of the 8 classes. Random guessing gives the macro-F1 floor. It costs nothing; I'd report it next to the majority class as the "chance level".

#### 3. Two ablations

These aren't new models: Random Forest on reduced inputs. Each answers a design question with evidence.

| Variant | Question |
|---|---|
| Random Forest on **NDVI only** (37 columns, not 481) | Do we need all 10 bands, or is greenness enough? |
| Random Forest on **one summer date** (the best single slot) | Do we need the whole season's time series, or would one image do? |

If the full Random Forest clearly beats both, you can show why the pipeline stores 10 bands for every date.

#### 4. A no-imagery check

Random Forest on field size and location only, with no satellite data. This is a leakage check, not a real baseline: it shows the model is reading the imagery, not geography. With proper spatial blocks it should score poorly. If it scores well, something leaks.

### Considered and left out

- **Time-weighted DTW** (matching a field's curve to typical crop curves): it's an established crop-mapping method in remote sensing, but slow on 90k field-years and close to the phenology rule in spirit. Optional only.
- **XGBoost, CatBoost, SVM:** they add no new question (reasons given before).
- **Early-season versions** ("what is it by June?"): that's an experiment for later, not a baseline.

### The complete baseline set I'd propose

```
Floors:        Majority class · Random by class shares · Last year's label
No ML:         Phenology rule
ML:            Logistic regression → Random Forest → LightGBM
Ablations:     RF on NDVI only · RF on one summer date
Checks:        RF on size + location only (leakage)
Optional:      Pixel RF with a field vote · Time-weighted DTW
```

Everything except the pixel Random Forest uses either the `fields` table alone or the same ~173 MB feature table, so the extra baselines add almost no work. They are a few more lines of training code, all evaluated on the same splits.

Say OK, and I'll record this set in the hypothesis register (H-04, baselines part). I still need your answers on multi-class or binary, and on 20 m edges with cut-offs chosen from plots, before I start building.

---

## 16. Is the experimentation correct and complete? Was a literature review done?

*2026-12-12.* **Status now:** Acted on: the literature round (literature_round3.md) and the experiment protocol were written the same day, with fixes 1-7 built in and fix 8 as optional E9.

No, not completely. Here's an honest account.

### The literature review so far

**Done:**
- **Model choice:** Pelletier 2019 (TempCNN) and Garnot 2020 (PSE-TAE) read in full, and the BreizhCrops results table. That's where the model ladder (H-04) comes from.
- **Louisiana related work:** a search found no published system doing what ours does for Louisiana. It found related pieces: Di Tommaso 2024 (a global 10 m sugarcane map), Hu 2022 (yield) and NASS hurricane reports ([related_work_louisiana.md](../research/related_work_louisiana.md)).
- **Labels:** NASS's own accuracy figures for CDL sugarcane in Louisiana, about 94–97 % (H-24).

**Not done:** how to run and judge the experiments.
- Roberts et al. 2017, on spatial cross-validation, is marked "to be read" in H-03. The block splits rest on it, and it hasn't been read.
- The sugarcane review (Som-ard 2021) and Di Tommaso 2024 are downloaded but not read in full.
- Not searched at all:
  - good practice for accuracy assessment;
  - handling label noise;
  - early-season classification;
  - sugarcane-specific classification methods.

So the *models* are backed by literature; the *experiment design* mostly isn't yet.

### What is already sound

- **Splits:** spatial blocks with all 8 years of a field in one set, plus held-out years and the parish swap. They test the three ways a model can fail to generalise.
- **Fair comparison:** the same cleaned data, splits and metrics for every model.
- **Metrics:** macro and per-class F1 next to accuracy, against the majority-class floor.
- **Leakage guards:** tuning on validation only, the test set used once, scaling fitted on training data.

### Problems I found in my own plan

1. **Filtering the test set on label purity would flatter the score.**
   - If low-purity fields are removed from the test set too, we only test on easy, clean fields. A real map has to classify every field.
   - **Fix:** clean the *training* data. Score the test set twice: on clean fields, and on all fields with the score shown by purity band.
2. **Coverage must be reported.**
   - Fields dropped for too few clear dates or no inner pixels still need a prediction in the product.
   - **Fix:** report the share of fields that get a prediction, alongside accuracy.
3. **Five seeds on one split doesn't measure uncertainty properly.**
   - Seeds vary the model's randomness, not which blocks happen to be in the test set. One unlucky split can decide the result.
   - **Fix:** spatial k-fold cross-validation (for example 5 folds of blocks), reported as mean ± spread across folds, and a test of whether model differences are larger than that spread.
4. **The labels we test against are CDL too.**
   - A high score means "agrees with CDL", not "correct".
   - **Fix:** one independent check: compare predicted sugarcane area per parish and year with NASS's official harvested acreage. That's not derived from our labels. Di Tommaso's map is a second option, once its licence is checked.
5. **The product needs a confidence value, and we don't test it.**
   - Requirement R-F-02 asks for "a confidence value", and the map filters low-confidence fields (R-F-03).
   - **Fix:** check whether predicted probabilities are honest: does "80 % sure" come true about 80 % of the time? That's a reliability plot, cheap with Random Forest and LightGBM.
6. **Error analysis isn't planned.**
   - **Fix:** break errors down by field size, purity, cloudiness (2023 was the cloudiest year), tile, and whether the field changed crop from the year before. That last split captures most of what the "last year's label" baseline would have shown, without adding it.
7. **The season definition is untested.**
   - We use calendar years, but cane grows across years (H-20, which we expect to be wrong).
   - **Fix:** at least state it as a limit. Ideally, one experiment comparing calendar-year features with a cane-season window.
8. **Early-season accuracy is missing (optional for the baselines).**
   - "How good is the map by June, August, October?" matters for a product used during the season (DQ-17).
   - It's cheap with Random Forest: train on slots up to month M only. It's optional, because O2 doesn't require it.

### Are we answering the needed questions?

Mapped against the objectives in the [requirements register](../design/requirements_register.md):

| Requirement | Question | Covered? |
|---|---|---|
| O2 | Can we tell cane from non-cane, honestly evaluated on held-out years and areas? | yes, with fixes 1–3 |
| R-F-02 | Is there a confidence value per field, and is it trustworthy? | **no**, fix 5 |
| O2, "honestly" | Does it agree with something other than CDL? | **no**, fix 4 |
| R-F-02 | "Target set after baseline" | yes: the baselines set the target |
| Stage 2 | Does it transfer to a new region? | yes, through the parish swap |
| DQ-17, in-season | How early is it reliable? | no; optional, fix 8 |

### What I propose before building

1. **A short focused literature round** on experiment design, 6–8 sources.
   - Candidates I need to verify before citing:
     - Roberts et al. 2017 (spatial cross-validation);
     - Olofsson et al. 2014 (accuracy and area-estimation good practice);
     - Meyer & Pebesma 2021 (where a model can be trusted);
     - Karasiak et al. 2022 (train/test spatial dependence in remote sensing);
     - a label-noise survey;
     - an early-classification paper.
   - Plus reading the Som-ard review and Di Tommaso 2024 in full.
2. **A written experiment protocol** in `docs/design/` that you approve. It covers:
   - research questions;
   - for each question: the experiment, data, split, metric, and what result would answer it;
   - how cleaning, coverage and uncertainty are handled;
   - fixes 1–7 built in.
3. **Then the build:** purity, blocks, loader, baselines.

Label purity and the loader don't depend on the literature round, so if you want speed I can start them in parallel. Two parts do depend on it: the split design (block size, folds) and how the test set is scored. I'd fix those only after the reading.

Should I start with the literature round and the protocol?
