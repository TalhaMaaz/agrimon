"""Print field_id, centroid (UTM 15N metres) and primary tile for every field of the full run.

Run on the lab PC, from ~/agrimon/data/processed/v1, with output saved locally (see render.sh):
    ssh lab 'cd ~/agrimon/data/processed/v1 && python -' < lab_field_tiles.py > media/cache/field_tiles.csv
Read-only: it opens field_outlines.parquet and writes CSV to stdout.
"""

import geopandas as gpd

g = gpd.read_parquet("field_outlines.parquet")
c = g.geometry.centroid
g.assign(x=c.x.round(0), y=c.y.round(0))[["field_id", "x", "y", "tile_group"]].to_csv(
    __import__("sys").stdout, index=False
)
