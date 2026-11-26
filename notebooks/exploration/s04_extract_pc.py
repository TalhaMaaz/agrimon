"""S04 backend A: extract every in-field pixel of every pass (tile 15RWP, 2024) from Planetary Computer.

Per pass: read the 10 bands + SCL over the field window (never the whole scene), keep pixels inside fields
(pixel_index), drop no-data pixels (SCL 0), subtract the 1000 offset for processing baseline >= 04.00.
20 m bands and SCL are repeated 2x2 onto the 10 m grid (nearest neighbour). One Parquet per pass, so the run
is resumable. Timing and bytes received are logged to s04/pc_runs.csv.
"""
import time, logging
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, rasterio
import planetary_computer as pc
import s04_common as s
from s03_scl_scan import GDAL

OUTD = s.OUT / "pc"; OUTD.mkdir(parents=True, exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                    handlers=[logging.FileHandler(s.OUT / "pc.log"), logging.StreamHandler()])
log = logging.getLogger("pc")


def passes(cat, sub):
    """All L2A items of the tile in the year; where one date was processed twice keep the newest processing."""
    b = sub.to_crs(4326).total_bounds
    items = [i for i in cat.search(collections=["sentinel-2-l2a"], bbox=list(b),
                                   datetime=f"{s.YEAR}-01-01/{s.YEAR}-12-31").items()
             if i.properties["s2:mgrs_tile"] == s.TILE]
    best = {}
    for i in items:                                   # id = ..._<acquisition>_R<orbit>_T<tile>_<processing time>
        key = i.id.rsplit("_", 1)[0]
        if key not in best or i.id > best[key].id:
            best[key] = i
    return sorted(best.values(), key=lambda i: i.id)


def read(item, band, win):
    with rasterio.Env(**GDAL), rasterio.open(pc.sign(item.assets[band].href)) as src:
        return band, src.read(1, window=win)


def extract(item, win, r, cc):
    """Values of all bands at the in-field pixels (r, cc relative to the 10 m window) for one pass."""
    w20 = rasterio.windows.Window(win.col_off // 2, win.row_off // 2, win.width // 2, win.height // 2)
    with ThreadPoolExecutor(11) as ex:
        arrs = dict(ex.map(lambda b: read(item, b, win if b in s.B10 else w20), s.BANDS + ["SCL"]))
    out = {}
    for b, a in arrs.items():
        out[b] = a[r, cc] if b in s.B10 else a[r // 2, cc // 2]     # 20 m pixel covering each 10 m pixel
    off = 1000 if float(item.properties["s2:processing_baseline"]) >= 4.0 else 0
    df = pd.DataFrame({b: (out[b].astype("int16") - off).astype("int16") for b in s.BANDS})
    df.insert(0, "pixel_id", np.arange(1, len(r) + 1, dtype="int32"))
    df["SCL"] = out["SCL"].astype("uint8")
    return df[df.SCL > 0]                              # SCL 0 = no data (outside the swath)


def main():
    sub, box, cat = s.test_fields(); win = s.grid(sub, box)
    pi = pd.read_parquet(s.OUT / "pixel_index.parquet")
    r, cc = (pi.row - win.row_off).values, (pi.col - win.col_off).values
    items = passes(cat, sub); log.info("passes %d", len(items))
    runs = []
    for it in items:
        f = OUTD / f"{it.id}.parquet"
        if f.exists(): continue
        t0, n0 = time.time(), s.net_bytes()
        for attempt in range(3):
            try:
                df = extract(it, win, r, cc); break
            except Exception as e:                    # logged; a pass that fails 3 times is left for a re-run
                log.warning("retry %s %s", it.id, repr(e)[:150]); df = None
        if df is None: continue
        df.to_parquet(f)
        runs.append(dict(pass_id=it.id, seconds=round(time.time() - t0, 1), mb_received=round((s.net_bytes() - n0) / 1e6, 1),
                         rows=len(df), file_mb=round(f.stat().st_size / 1e6, 2)))
        log.info(runs[-1])
    if runs:
        p = s.OUT / "pc_runs.csv"
        pd.DataFrame(runs).to_csv(p, mode="a", header=not p.exists(), index=False)


if __name__ == "__main__":
    main()
