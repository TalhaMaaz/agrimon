"""S04 backend B: the same extraction (tile 15RWP, 2024) done inside Earth Engine, exported as CSV tables.

Earth Engine paints our field ids onto the 10 m tile grid, keeps in-field pixels, and samples the 10 bands
+ SCL of every pass; one export task per month (the chunking a full run would use). Tables go to the
user's Google Drive folder `agrimon_s04` and are downloaded here, so total time = EE queue + compute + download.
Earth Engine use is noncommercial (university work only).

Usage:  python s04_extract_gee.py submit <ee-project-id>     start the 12 export tasks
        python s04_extract_gee.py status <ee-project-id>     task states and EE-side times -> s04/gee_tasks.csv
        python s04_extract_gee.py download <ee-project-id>   fetch the CSVs from Drive, timed -> s04/gee_download.csv
"""
import sys, time, json, io
import pandas as pd, ee, requests, shapely
import s04_common as s

COLL = "COPERNICUS/S2_SR_HARMONIZED"     # 'harmonized' = values of baseline >= 04.00 already shifted by -1000
EE_BANDS = ["B2", "B3", "B4", "B5", "B6", "B7", "B8", "B8A", "B11", "B12"]     # EE names of s.BANDS
FOLDER, PREFIX = "agrimon_s04", "s04_15RWP_2024_m"


def submit():
    sub, box, _ = s.test_fields(); win = s.grid(sub, box)
    x0, _, _, y1 = box
    # the tile's own 10 m grid, so EE samples exactly the pixels our pixel index uses
    proj = ee.Projection("EPSG:32615", [10, 0, x0, 0, -10, y1])
    feats = [ee.Feature(ee.Geometry(shapely.geometry.mapping(g), "EPSG:32615", False), {"fid": int(f)})
             for g, f in zip(sub.geometry, sub.fid)]
    fc = ee.FeatureCollection(feats)
    fid = ee.Image.constant(0).toInt32().paint(fc, "fid").rename("fid").reproject(proj)
    xy = ee.Image.pixelCoordinates(ee.Projection("EPSG:32615")).toInt32()   # pixel centre, metres -> row/col later
    wx0, wy1 = x0 + win.col_off * 10, y1 - win.row_off * 10
    region = ee.Geometry.Rectangle([wx0, wy1 - win.height * 10, wx0 + win.width * 10, wy1], "EPSG:32615", False)

    def per_pass(img):
        stack = img.select(EE_BANDS + ["SCL"]).addBands([fid, xy]).updateMask(fid.gt(0))
        smp = stack.sample(region=region, projection=proj, dropNulls=True, geometries=False, tileScale=4)
        return smp.map(lambda f: f.set("pass", img.get("system:index")))

    started = []
    for m in range(1, 13):
        ic = (ee.ImageCollection(COLL).filter(ee.Filter.eq("MGRS_TILE", s.TILE))
              .filterDate(f"{s.YEAR}-{m:02d}-01", ee.Date(f"{s.YEAR}-{m:02d}-01").advance(1, "month")))
        table = ic.map(per_pass).flatten()
        t = ee.batch.Export.table.toDrive(collection=table, description=f"{PREFIX}{m:02d}", folder=FOLDER,
                                          fileNamePrefix=f"{PREFIX}{m:02d}", fileFormat="CSV",
                                          selectors=["pass", "fid", "x", "y"] + EE_BANDS + ["SCL"])
        t.start(); started.append(dict(month=m, task_id=t.id, submitted=time.time()))
        print(started[-1], flush=True)
    pd.DataFrame(started).to_csv(s.OUT / "gee_submitted.csv", index=False)


def status():
    ids = set(pd.read_csv(s.OUT / "gee_submitted.csv").task_id)
    rows = []
    for t in ee.data.getTaskList():
        if t["id"] in ids:
            rows.append(dict(task=t["description"], state=t["state"], created=t.get("creation_timestamp_ms"),
                             started=t.get("start_timestamp_ms"), updated=t.get("update_timestamp_ms"),
                             eecu_seconds=t.get("batch_eecu_usage_seconds"), error=t.get("error_message")))
    df = pd.DataFrame(rows).sort_values("task"); df.to_csv(s.OUT / "gee_tasks.csv", index=False)
    print(df.to_string())


def download():
    """Download the exported CSVs from Drive with the Earth Engine login (it has the drive scope), timed."""
    cred = ee.data.get_persistent_credentials(); cred.refresh(__import__("google.auth.transport.requests").auth.transport.requests.Request())
    h = {"Authorization": f"Bearer {cred.token}"}
    q = f"name contains '{PREFIX}' and trashed = false"
    files = requests.get("https://www.googleapis.com/drive/v3/files", headers=h,
                         params={"q": q, "fields": "files(id,name,size)", "pageSize": 100}).json()["files"]
    d = s.OUT / "gee"; d.mkdir(exist_ok=True); rows = []
    for f in sorted(files, key=lambda f: f["name"]):
        t0 = time.time()
        r = requests.get(f"https://www.googleapis.com/drive/v3/files/{f['id']}", headers=h, params={"alt": "media"}, stream=True)
        r.raise_for_status()
        with open(d / f["name"], "wb") as out:
            for chunk in r.iter_content(1 << 20): out.write(chunk)
        rows.append(dict(file=f["name"], mb=round(int(f["size"]) / 1e6, 1), seconds=round(time.time() - t0, 1)))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(s.OUT / "gee_download.csv", index=False)


if __name__ == "__main__":
    cmd, project = sys.argv[1], sys.argv[2]
    ee.Initialize(project=project)
    {"submit": submit, "status": status, "download": download}[cmd]()
