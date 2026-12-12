"""Every number the pipeline animation shows, with where it comes from.

Sources (repo paths unless noted):
  H  = docs/learning/pipeline_handbook.html (written from the finished lab PC tables, 2026-11-27)
  C  = configs/extraction.yaml
  D  = docs/research/datasets/usda_csb.md
  L  = docs/LOG.md
  V1 = lab PC ~/agrimon/data/processed/v1 (read directly)
Example rows drawn from data (CSB attributes, the 8-field sample run) are read at render time from
media/cache/anim_data.json (prep_data.py), so they are real values, not typed here.
"""

# Study area and fields
LA_FIELDS = 206_389          # CSB polygons in Louisiana (local CSB extract; also the mid-semester deck)
FIELDS = 11_210              # H: fields in Iberia and Pointe Coupee
IBERIA = 5_632               # H
POINTE_COUPEE = 5_578        # H
YEARS = "2018–2025"          # C
FIELD_YEARS = 89_680         # H: 11,210 × 8
BROKEN = 201                 # H: invalid outlines repaired with shapely.make_valid
CSB_COLUMNS = 22             # H: columns in CSB, most dropped
CSB_FILE = "NationalCSB_2018-2025_rev23.zip"   # D
CSB_GDB = "CSB1825.gdb · 5.4 GB"               # D: Esri File Geodatabase, layer national1825

# Sentinel-2
TILE_KM = "109.8 × 109.8 km"  # H
TILE_PX = "10,980 × 10,980 px"  # H
EE_COLLECTION = "COPERNICUS/S2_SR_HARMONIZED"  # src/agrimon/sources.py
TILES_TOUCH = 6              # H / V1 tiles.parquet
TILES_HOLD = 3               # H
FIELDS_PER_TILE = {"15RXP": 7_332, "15RXQ": 3_183, "15RWP": 695}  # H
# V1 tiles.parquet (UTM 15N metres): tile_group, x0, y0, x1, y1
TILES6 = [
    ("15RWN", 499980, 3190200, 609780, 3300000),
    ("15RWP", 499980, 3290220, 609780, 3400020),
    ("15RWQ", 499980, 3390240, 609780, 3500040),
    ("15RXN", 600000, 3190200, 709800, 3300000),
    ("15RXP", 600000, 3290220, 709800, 3400020),
    ("15RXQ", 600000, 3390240, 709800, 3500040),
]

# Pixel index
PIXELS = 9_155_433           # H
PIXELS_PER_TILE = {"15RXP": 5_105_428, "15RXQ": 3_592_619, "15RWP": 457_386}  # H
SHARE_20M = "68.5 %"         # H: pixels at least 20 m inside their field
MEDIAN_FIELD_PX = 481        # H

# Passes and the run
IMAGES = 2_908               # H
EMPTY_IMAGES = 1_194         # H: R026 images with no field pixel
TILE_YEARS = 24              # H: 3 tiles × 8 years
CHUNK_PX = 1024              # C
THREADS = 16                 # C
PASSES_PARALLEL = 2          # C
READ_SHARE = "12 %"          # H: share of the biggest tile the read windows cover
SPEED_MS = "0.27–0.45 MB/s"  # H/L: campus link to Microsoft storage
SPEED_EE = "≈ 30 MB/s"       # L: campus link to Earth Engine (measured 2026-11-26)

# Output
ROWS = 5_193_065_026         # H
GB = 104.7                   # H
PASS_FIELDS_ROWS = 6_359_284  # H
RUN_TIME = "3 h 16 min"      # H: 02:04 to 05:20, 27 Nov 2026
FAILURES = 0                 # H
RETRIES = 22                 # H: server retries, all recovered
BYTES_PER_ROW = 20.1         # H

# Checks
SAME_AS_SCRIPT = 159_579     # H: rows identical to the independent S04 script (15RWP 2024)
AGREE = "99.2 %"             # H: rows identical, Earth Engine vs Planetary Computer
AGREE_DATES = 81             # H
TESTS = 7                    # H: tests/test_pipeline.py

# Classes (H): CDL code -> class, share of field-years
CLASSES = [
    ("45", "sugarcane", 62.0),
    ("5", "soybeans", 15.7),
    ("61", "fallow", 10.0),
    ("—", "other", 3.9),
    ("176", "pasture", 3.6),
    ("92", "aquaculture", 2.0),
    ("1", "corn", 1.8),
    ("3", "rice", 1.1),
]

# Planned preprocessing (clip 13). Source: docs/design/experiment_protocol.md (draft 2026-12-12,
# awaiting approval). Values marked "decide" there are shown on screen as not final.
EDGE_M = 20                  # protocol §11 item 2: edge distance, recommended, not yet approved
MIN_CLEAR = 0.5              # protocol C6: minimum clear share of a field's date, "start 0.5"
FEATURES_PER_DATE = 13       # protocol §2.2: band medians plus NDVI, NDWI and one red-edge index
SLOTS = 37                   # protocol §2.2: ten-day slots per year
BLOCK_KM = 10                # protocol §3.1: spatial block size, provisional
FOLDS = 5                    # protocol §3.2
