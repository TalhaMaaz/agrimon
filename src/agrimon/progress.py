"""Live progress screen for a running extraction (read-only: it never writes to the output folder).

Usage (on the machine that runs the extraction, after `source proxy.sh` on the lab PC):
    python -m agrimon.progress [--config configs/extraction.yaml] [--every 5]
Ctrl+C closes the screen; the extraction keeps running.

Totals come from the saved pass lists; tile-years the run has not reached yet are counted once at start
with a read-only Earth Engine (or STAC) query, cached in ~/.cache/agrimon. Progress and the ETA are
weighted by each tile's pixel count, because a pass of a big tile takes longer than one of a small tile.
The ETA uses the speed of the last 15 minutes.
"""
import argparse
import json
import time
from pathlib import Path

import pandas as pd

from agrimon import config

BAR = 28


def bar(frac):
    full = int(round(frac * BAR))
    return "█" * full + "░" * (BAR - full)


def hms(seconds):
    seconds = int(max(seconds, 0))
    h, m = divmod(seconds // 60, 60)
    return f"{h}h {m:02d}m" if h else f"{m}m {seconds % 60:02d}s"


def totals(cfg, out, tiles):
    """Number of passes per (tile, year): saved lists first, then a cached one-off query for the rest."""
    cache = Path.home() / ".cache/agrimon" / f"pass_counts_{cfg['version']}_{cfg.get('source', 'pc')}.json"
    known = json.loads(cache.read_text()) if cache.exists() else {}
    missing = []
    for t in tiles:
        for y in cfg["years"]:
            man = out / f"passes/tile_group={t}/year={y}.parquet"
            if man.exists():
                known[f"{t}_{y}"] = len(pd.read_parquet(man, columns=["pass_id"]))
            elif f"{t}_{y}" not in known:
                missing.append((t, y))
    if missing:
        print(f"counting passes of {len(missing)} tile-years not reached yet (read-only, once)...", flush=True)
        try:
            from agrimon import sources as S
            import pystac_client
            src = S.make(cfg, pystac_client.Client.open(cfg["stac_url"]), pd.read_parquet(out / "tiles.parquet"))
            outl = None
            for t, y in missing:
                if cfg.get("source") == "earth_engine":
                    known[f"{t}_{y}"] = len(src.list_passes(t, y))
                else:                                      # STAC needs the fields' bounding box
                    import geopandas as gpd
                    outl = outl if outl is not None else gpd.read_parquet(out / "field_outlines.parquet")
                    bbox = outl[outl.tile_group == t].to_crs(4326).total_bounds
                    known[f"{t}_{y}"] = len(src.list_passes(t, y, bbox))
        except Exception as e:                           # no network: fall back to a typical count
            print(f"could not count ({repr(e)[:80]}); using about 140 passes per tile-year as a guess")
            for t, y in missing:
                known.setdefault(f"{t}_{y}", 140)
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(known))
    return known


def running():
    """True if a `python -m agrimon.extract` process is alive on this machine.

    Reads each process's argument list from /proc instead of pattern-matching command lines, so shells
    that merely mention the name (for example the one that started this screen) are not counted.
    """
    for cmd in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            args = cmd.read_bytes().split(b"\0")
        except OSError:
            continue
        if any(a.endswith(b"python") or b"python3" in a for a in args[:1]) and b"agrimon.extract" in args \
                and b"-m" in args:
            return True
    return False


def frame(cfg, out, tiles, weight, total):
    """One screen of text."""
    done = {}
    for t in tiles:
        for y in cfg["years"]:
            d = out / f"pixel_store/tile_group={t}/year={y}"
            done[(t, y)] = sum(1 for _ in d.glob("*.parquet")) if d.exists() else 0
    runs = pd.read_csv(out / "runs.csv", parse_dates=["when"]) if (out / "runs.csv").exists() else pd.DataFrame()
    tot_w = sum(total[f"{t}_{y}"] * weight[t] for t in tiles for y in cfg["years"])
    done_w = sum(done[(t, y)] * weight[t] for t in tiles for y in cfg["years"])
    n_tot = sum(total[f"{t}_{y}"] for t in tiles for y in cfg["years"])
    n_done = sum(done.values())
    now = pd.Timestamp.now()
    lines = []
    start = runs.when.min() if len(runs) else None
    finished = n_done >= n_tot
    state = "running" if running() else ("finished" if finished else "NOT RUNNING (start it again to resume)")
    head = f"AgriMon extraction · {state}"
    if start is not None:
        head += f" · started {start:%d %b %H:%M}, {hms((now - start).total_seconds())} ago"
    lines += [head, ""]
    # speed over the last 15 minutes, in pixel-weighted units per second
    eta = "?"
    if len(runs):
        recent = runs[runs.when > now - pd.Timedelta(minutes=15)]
        if len(recent) >= 3:
            span = max((recent.when.max() - recent.when.min()).total_seconds(), 1)
            rate = recent.tile_group.map(weight).sum() / span
            eta = hms((tot_w - done_w) / rate) if rate > 0 else "?"
    frac = done_w / tot_w if tot_w else 0
    eta = "done" if finished else f"ETA ~{eta}"
    lines.append(f"Overall  {bar(frac)} {frac:5.1%}   {n_done:,} / {n_tot:,} images   {eta}")
    cur = (runs.iloc[-1].tile_group, int(runs.iloc[-1].year)) if len(runs) else None
    for t in tiles:
        td = sum(done[(t, y)] for y in cfg["years"])
        tt = sum(total[f"{t}_{y}"] for y in cfg["years"])
        f = td / tt if tt else 0
        if td >= tt:
            note = "done"
        elif cur and cur[0] == t:
            note = f"{cur[1]} now"
        else:
            note = "waiting" if td == 0 else "partly done"
        lines.append(f"{t}    {bar(f)} {f:5.1%}   {td:,} / {tt:,}   {note}")
    lines.append("")
    gb = sum(p.stat().st_size for p in out.rglob("*.parquet")) / 1e9
    fails = 0
    if (out / "failures.csv").exists():
        fl = pd.read_csv(out / "failures.csv")
        fails = int((~fl.pass_id.isin({p.stem for p in (out / "pixel_store").rglob("*.parquet")})).sum())
    retries = 0
    if (out / "extract.log").exists():
        retries = sum(1 for line in open(out / "extract.log") if "read retry" in line)
    speed = f"{runs.tail(50).seconds.mean():.1f} s/image" if len(runs) else "?"
    est_gb = gb / frac if 0.02 < frac < 1 else None
    disk = f"{gb:.1f} GB" + (f" of ~{est_gb:.0f} GB" if est_gb else "")
    lines.append(f"Speed {speed} · Disk {disk} · Failures {fails} · Retries {retries}")
    lines.append(f"Updated {now:%H:%M:%S} · Ctrl+C closes this screen (the extraction keeps running)")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="live extraction progress (read-only)")
    ap.add_argument("--config", default="configs/extraction.yaml")
    ap.add_argument("--every", type=float, default=5, help="seconds between refreshes")
    ap.add_argument("--once", action="store_true", help="print one frame and exit")
    a = ap.parse_args(argv)
    cfg = config.load(a.config)
    out = cfg["out_dir"]
    if not (out / "pixel_index.parquet").exists():
        print("no pixel index yet: the extraction has not finished its first step")
        return
    pix = pd.read_parquet(out / "pixel_index.parquet", columns=["tile_group"])
    weight = pix.tile_group.value_counts().to_dict()      # pixels per tile = relative cost of one pass
    tiles = sorted(weight)
    total = totals(cfg, out, tiles)
    try:
        while True:
            text = frame(cfg, out, tiles, weight, total)
            if a.once:
                print(text)
                return
            print("\033[2J\033[H" + text, flush=True)   # clear the terminal, cursor to the top
            time.sleep(a.every)
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
