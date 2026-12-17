"""Shared setup of the showcase notebooks: paths, settings, plot style and small display helpers. Read-only."""
import inspect
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
os.environ.setdefault("PROJ_DATA", str(Path(sys.prefix) / "share/proj"))
sys.path.insert(0, str(ROOT / "src"))

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from IPython.display import Code, display

from agrimon import config, loader

config.fix_proj()
cfg = config.load("configs/features.yaml")
OUT = cfg["out_dir"]
TABLE = "slots_e20_c50_d10_fill_jan"
INK, GREY, GREEN = "#14261c", "#b9c2bb", "#2e7d32"
CLASSES = ["sugarcane", "soybeans", "fallow", "pasture", "aquaculture", "corn", "rice", "other"]
plt.rcParams.update({"figure.dpi": 100, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GREY})
pd.set_option("display.max_columns", 40, "display.width", 160, "display.float_format", "{:,.3f}".format)


def show_code(*functions):
    """The source of pipeline functions, as it is in src/agrimon."""
    display(Code("\n\n".join(inspect.getsource(f) for f in functions), language="python"))


def files(table):
    """All Parquet files of one stored table (a single file or a folder of parts)."""
    f = OUT / f"{table}.parquet"
    return [f] if f.exists() else sorted((OUT / table).rglob("*.parquet"))


def size_row(table, meaning):
    """Rows, columns, files and size of one stored table, from the file headers only."""
    fs = files(table)
    meta = [pq.ParquetFile(f).metadata for f in fs]
    return {"table": table, "one row is": meaning, "rows": sum(m.num_rows for m in meta),
            "columns": meta[0].num_columns, "files": len(fs), "size (GB)": sum(f.stat().st_size for f in fs) / 1e9}


def example_field(year=2024):
    """A clean, medium-sized sugarcane field, followed through the notebooks: the first that fits."""
    p = pd.read_parquet(OUT / "field_purity.parquet")
    f = pd.read_parquet(OUT / "fields.parquet").merge(p, on=["field_id", "year"])
    ok = f[(f.year == year) & (f.crop_class == "sugarcane") & (f.parish == "Iberia") & (f.purity_class >= 0.98)
           & f.area_acres.between(30, 45)]
    return f[(f.field_id == ok.sort_values("field_id").field_id.iloc[0]) & (f.year == year)].iloc[0]


def field_pixels(field_id, tile, year):
    """Every stored pixel row of one field in one year, with its position and the image date (DuckDB query)."""
    import duckdb
    pix = pd.read_parquet(OUT / "pixel_index.parquet", filters=[("field_id", "==", int(field_id))])
    con = duckdb.connect()
    con.register("pix", pix.drop(columns="tile_group"))
    folder = OUT / f"pixel_store/tile_group={tile}/year={year}"
    d = con.execute(f"SELECT s.*, p.field_id, p.row, p.col, p.metres_from_edge "
                    f"FROM read_parquet('{folder}/*.parquet', hive_partitioning = false) s JOIN pix p USING (pixel_id)").df()
    passes = pd.read_parquet(OUT / f"passes/tile_group={tile}/year={year}.parquet")[["pass_id", "date"]]
    return d.merge(passes, on="pass_id").assign(date=lambda x: pd.to_datetime(x.date))


def rgb(rows):
    """True-colour picture of one field on one image; grey is outside the field, white is cloud."""
    img = np.full((rows.row.max() - rows.row.min() + 1, rows.col.max() - rows.col.min() + 1, 3), 0.8)
    img[rows.row - rows.row.min(), rows.col - rows.col.min()] = np.clip(rows[["B04", "B03", "B02"]].values / 2500, 0, 1)
    return img


def barh(series, title, xlabel, fmt="{:,.0f}"):
    """Horizontal bars with the value at the end of each bar."""
    _, ax = plt.subplots(figsize=(7.5, 0.36 * len(series) + 1.1))
    s = series[::-1]
    ax.barh(s.index.astype(str), s.values, color=GREEN, height=0.7)
    for i, v in enumerate(s.values):
        ax.text(v, i, " " + fmt.format(v), va="center", fontsize=9)
    ax.set(title=title, xlabel=xlabel)
    ax.margins(x=0.14)
    plt.tight_layout()
    plt.show()


__all__ = ["CLASSES", "GREEN", "GREY", "INK", "OUT", "ROOT", "TABLE", "barh", "cfg", "display", "example_field",
           "field_pixels", "files", "gpd", "loader", "np", "pd", "plt", "pq", "rgb", "show_code", "size_row"]
