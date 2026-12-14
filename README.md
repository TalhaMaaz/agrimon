# AgriMon

AgriMon is a final-year project (working name) on crop intelligence from satellite imagery. It answers three questions for every farm field on a map:

- **Module A:** is it sugarcane? (crop type)
- **Module B:** is it healthy right now, compared with the expected cane cycle?
- **Module C:** roughly how much will it yield? (a short feasibility study)

**Stage 1** builds the whole system on open US data. The area is Louisiana's Iberia and Pointe Coupee parishes, 2018–2025: 11,210 fields and 89,680 field-years. **Stage 2** adapts it to the Pakistani data that exists.

> **Status (December 2026):** Module A experiments. The best baseline, LightGBM, reaches a sugarcane F1 of 0.971 and a macro F1 of 0.768 over 8 crop classes, tested on 10 km areas the model never saw. See [docs/project_map.md](docs/project_map.md) for every part and its status.

## How it works

```
CSB field boundaries ─┐
CDL crop labels ──────┼─► pixels inside each field, every satellite pass ─► one row per field and year
Sentinel-2 imagery ───┘   (cloud class kept, about 5 billion rows)           (10-day slots, 13 numbers each)
                                                                                     │
                     spatial-block cross-validation (10 km blocks, 5 folds) ◄────────┘
                                         │
                     models (LightGBM, Random Forest, logistic regression, MiniRocket, ...)
                                         │
                     scores with block-bootstrap intervals ─► web map (planned)
```

## Repository

| Path | Contents |
|---|---|
| `src/agrimon/` | The Python package: extraction, label purity, spatial folds, feature loader, training, evaluation, calibration |
| `configs/` | Settings for extraction and features (every sensitivity-test choice is a setting) |
| `tests/` | Unit tests (pytest) |
| `notebooks/` | Exploration, data checks and the result reports (`notebooks/results/`) |
| `tools/` | Helpers, such as a live progress view of a training queue |
| `docs/` | Research notes, design, experiment protocol, results, presentations and the project log |

Data, rasters and model outputs are never committed: they live under `data/` locally and on the lab machine.

## Running it

```bash
conda env create -f environment-spikes.yml      # Python 3.12, pinned packages
conda activate agrimon-spikes
PYTHONPATH=src python -m pytest tests           # unit tests

# The pipeline (needs the extracted data; see docs/run_extraction_lab_pc.md)
python -m agrimon.loader slots                  # field-year feature table
python -m agrimon.train --models lgbm rf        # E1: spatial-block cross-validation
python notebooks/results/e1_report.py           # scores, intervals, primary comparison
```

## Key documents

- [Experiment protocol](docs/design/experiment_protocol.md): the questions, splits, metrics and comparisons, fixed before the runs.
- [E1 results](docs/research/e1_results.md) and [E7 error analysis](docs/research/e7_errors.md).
- [Hypothesis register](docs/design/hypothesis_register.md): every design choice and the evidence for it.
- [Project log](docs/LOG.md) and [current status](docs/STATUS.md).

## Data and licences

- **USDA Crop Sequence Boundaries (CSB)** and the **Cropland Data Layer (CDL)**: "considered public domain and free to redistribute" according to their metadata ([CSB](docs/research/datasets/usda_csb.md), [CDL](docs/research/datasets/usda_cdl.md)).
- **Sentinel-2:** Copernicus Sentinel data, read through Google Earth Engine under its noncommercial terms, for university work only. A licence note for Sentinel-2 and Earth Engine is still to be written in `docs/research/datasets/`.

The code licence is not chosen yet.
