---
type: runbook
status: draft
tags: [pipeline, extraction, lab-pc]
---

# Run the extraction on the lab PC

Runs `src/agrimon/extract.py`: every pixel inside a study field, on every Sentinel-2 pass 2018 to 2025, 10 bands plus the cloud class. Settings are in `configs/extraction.yaml`. The run can be stopped at any time; running the same command again continues where it stopped and retries failed passes.

Replace `USER@LABPC` with your SSH login. Commands marked **laptop** run on the laptop, the rest on the lab PC.

## 1. Copy the code and the one input file (laptop)

```bash
cd ~/Documents/University/"FYP - AgriMon"/agrimon
rsync -av --relative src tests configs pyproject.toml environment-spikes.lock.txt \
      data/interim/csb/csb1825_louisiana.parquet USER@LABPC:~/agrimon/
```

Nothing else is needed: imagery is read from Planetary Computer during the run.

## 2. Environment (lab PC, once)

```bash
ssh USER@LABPC
# only if conda/mamba is missing:
curl -L -O https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh
bash Miniforge3-Linux-x86_64.sh -b && ~/miniforge3/bin/conda init bash && exec bash

cd ~/agrimon
mamba create -y -n agrimon-spikes --file environment-spikes.lock.txt   # the exact laptop versions
conda activate agrimon-spikes
pip install -e . --no-deps
pytest -q                                                              # expect: all passed
```

## 3. Where the output goes

By default `data/processed/v1` inside `~/agrimon` (expected size about 100 GB). To use another disk, change `out_dir` in `configs/extraction.yaml`, or link the folder:

```bash
mkdir -p /big/disk/agrimon_v1 data/processed && ln -s /big/disk/agrimon_v1 data/processed/v1
```

## 4. Timing run first (about 15 min)

```bash
tmux new -s extract                     # a session that keeps running after you disconnect
conda activate agrimon-spikes && cd ~/agrimon
python -m agrimon.extract --tiles 15RWP --years 2024
python -m agrimon.report
```

The first command also builds the field and pixel tables for all fields (a few minutes). Compare `s_per_pass` with the laptop (about 10 s per pass on 15RWP 2024). If the lab PC is much faster, raise `threads` (for example 32) and `passes_parallel` (for example 4) in the config. If the log shows many `read retry` lines, lower them again.

## 5. Full run

```bash
python -m agrimon.extract 2>&1 | tail -n 3      # inside tmux; all tiles, all years
```

Detach with `Ctrl-b` then `d`; reattach later with `tmux attach -t extract`.

## 6. Check progress (any time, from a second SSH window)

```bash
cd ~/agrimon && conda activate agrimon-spikes
python -m agrimon.report               # passes found / done / failed per tile and year, disk used
tail -n 20 data/processed/v1/extract.log
```

If the run stopped (reboot, network), start the same command again. Passes that failed are in `failures.csv`; a re-run picks them up.

## 7. Bring the small tables back (laptop)

The full pixel store stays on the lab PC. These are small and are all the laptop needs to explore and to build training sets:

```bash
rsync -av --exclude pixel_store USER@LABPC:~/agrimon/data/processed/v1/ data/processed/v1/
```

## What the run writes

| Path | One row is |
|---|---|
| `field_outlines.parquet` | one field (outline, parish, acres, tile) |
| `fields.parquet` | one field in one year (CDL code, class, pixel counts) |
| `tiles.parquet` | one Sentinel-2 tile (extent) |
| `pixel_index.parquet` | one 10 m pixel inside a field (tile row/col, metres from the edge) |
| `passes/` | one pass (date, processing version, platform) |
| `pass_fields/` | one field on one pass (valid and clear pixel counts, clear share) |
| `pixel_store/` | one pixel on one pass (10 bands, cloud class) |
| `runs.csv`, `failures.csv`, `extract.log` | timing, MB downloaded, errors |

Not yet in the tables (later steps, from these outputs): label purity from CDL rasters, spatial block ids, splits.
