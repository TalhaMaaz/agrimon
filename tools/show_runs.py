"""Progress screen of all the training done so far, played back from the saved records.

    python tools/show_runs.py                # play every run back in about a minute, then show the results
    python tools/show_runs.py --seconds 30   # faster playback
    python tools/show_runs.py --table        # only the results table
    python tools/show_runs.py e1 e3          # only these experiments

Trains nothing and needs no network. Everything on screen comes from data/results: runtimes from run.json, each
setting's tuning score from tuning.csv, final scores recomputed from predictions.parquet. The screen says
that it is a playback. Ctrl+C skips to the table.
"""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))                       # so it runs without PYTHONPATH
RESULTS = ROOT / "data/results"
CACHE = RESULTS / "show_runs_cache.json"                    # scores take about 30 s to recompute
MAIN = "slots_e20_c50_d10_fill_jan"
G, Y, D, B, X = "\033[32m", "\033[33m", "\033[2m", "\033[1m", "\033[0m"
MODEL = {"majority": "Majority class", "phenology": "Phenology rule", "logreg": "Logistic regression",
         "rf": "Random Forest", "lgbm": "LightGBM", "minirocket": "MiniRocket", "pixel_rf": "Pixel Random Forest"}

# (experiment, question, what its runs share, [(folder name, what is different)])
EXPERIMENTS = [
    ("e1", "Which model is best?", "same data, tested on areas never trained on", [
        (f"e1_majority_raw_{MAIN}", "always answers the most common crop (the floor)"),
        (f"e1_phenology_phenology_{MAIN}", "small decision tree on 6 growth-curve facts"),
        (f"e1_logreg_raw_{MAIN}", "weighted sum of all 518 inputs"),
        (f"e1_minirocket_series_{MAIN}", "random pattern filters over the season"),
        (f"e1_rf_raw_{MAIN}", "500 independent trees that vote"),
        (f"e1_rf_raw_tf_{MAIN}", "the same + extra time features"),
        (f"e1_pixel_rf_pixels_{MAIN}", "classifies single pixels, then they vote"),
        (f"e1_lgbm_raw_{MAIN}", "trees in sequence, each fixing the last"),
        (f"e1_lgbm_raw_tf_{MAIN}", "the same + extra time features")]),
    ("e2", "Does it work in other years?", "trained on some years, tested on others", [
        *[(f"e2_{m}_raw_years_{MAIN}", "train 2018-23, test 2024-25") for m in ("logreg", "rf", "lgbm")],
        *[(f"e2_{m}_raw_years_blocks_{MAIN}", "train 2018-23, test 2024-25 in new areas")
          for m in ("logreg", "rf", "lgbm")],
        *[(f"e2_{m}_raw_loyo_{MAIN}", "leave one year out, for all 8 years") for m in ("logreg", "rf", "lgbm")]]),
    ("e3", "Does it work in a new place?", "trained on one parish, tested on the other", [
        (f"e3_{m}_raw_parish_{MAIN}", "Iberia <-> Pointe Coupee") for m in ("logreg", "rf", "lgbm")]),
    ("e4", "Would an easy test flatter us?", "random test rows instead of separate areas", [
        (f"e4_rf_raw_random_{MAIN}", "neighbouring fields on both sides")]),
    ("e5", "Can its confidence be trusted?", "E1 repeated, also saving tuning predictions", [
        (f"e5_{m}_raw_{MAIN}", "input for calibration") for m in ("rf", "lgbm")]),
    ("e8", "Do our data choices matter?", "one setting changed at a time, against E1", [
        (f"e8_rf_raw_p60_{MAIN}", "label purity at least 0.6 (main: 0.7)"),
        (f"e8_rf_raw_p80_{MAIN}", "label purity at least 0.8 (main: 0.7)"),
        (f"e8_rf_raw_b5km_{MAIN}", "5 km test areas (main: 10 km)"),
        ("e8_rf_raw_slots_e20_c30_d10_fill_jan", "dates at least 30 % clear (main: 50 %)"),
        ("e8_rf_raw_slots_e20_c70_d10_fill_jan", "dates at least 70 % clear (main: 50 %)"),
        ("e8_rf_raw_slots_e10_c50_d10_fill_jan", "pixels 10 m from the edge (main: 20 m)"),
        ("e8_rf_raw_slots_e30_c50_d10_fill_jan", "pixels 30 m from the edge (main: 20 m)"),
        (f"e8_lgbm_raw_nomask_{MAIN}", "not told which values were gap-filled"),
        ("e8_lgbm_raw_slots_e20_c50_d10_nan_jan", "gaps left empty instead of filled"),
        ("e8_lgbm_raw_slots_e20_c50_d5_nan_jan", "5-day steps, gaps left empty"),
        ("e8_lgbm_raw_slots_e20_c50_d10_fill_mar", "season runs March-February")]),
]


def duration(minutes):
    """Minutes as text; the two trivial baselines finish in seconds."""
    if minutes < 0.5:
        return "seconds"
    h, m = divmod(round(minutes), 60)
    return f"{h} h {m:02d} min" if h else f"{m} min"


def machine(host):
    """Which computer ran it. The two trivial baselines recorded no host; their log is the lab PC's."""
    if not host:
        return "lab PC"
    return "laptop" if host == "Photon" else "lab PC"


def load(name, cache):
    """Record of one run (model, minutes, machine, tuning log, scores); None if it is not in data/results."""
    run = RESULTS / name
    pred = run / "predictions.parquet"
    if not pred.exists():
        return None
    stamp = pred.stat().st_mtime
    if cache.get(name, {}).get("stamp") != stamp:
        from agrimon.evaluate import metrics
        p = pd.read_parquet(pred)
        m = metrics(p)
        cache[name] = {"stamp": stamp, "n": len(p), "macro": m["macro_f1"], "cane": m["cane_f1"]}
    info = json.loads((run / "run.json").read_text())
    tune = pd.read_csv(run / "tuning.csv")
    turn = tune["turn" if "turn" in tune else "fold"]
    names = list(dict.fromkeys(turn))
    log = [(names.index(t) + 1, i + 1, f) for t, i, f in
           zip(turn, tune.groupby(turn).cumcount(), tune.inner_macro_f1, strict=True)]
    return {**cache[name], "model": MODEL[info["model"]], "minutes": info.get("minutes") or 0.0,
            "machine": machine(info.get("host")), "log": log, "turns": len(names),
            "settings": max(i for _, i, _ in log), "fits": len(tune) + len(names)}


def load_all(wanted):
    """[(key, question, shared, [(what, record)])] for the wanted experiments, and the names not found."""
    try:
        cache = json.loads(CACHE.read_text())
    except (OSError, ValueError):
        cache = {}
        print("Reading the saved runs (about half a minute the first time) ...", flush=True)
    out, missing = [], []
    for key, question, shared, entries in EXPERIMENTS:
        if wanted and key not in wanted:
            continue
        rows = []
        for name, what in entries:
            r = load(name, cache)
            if r is None:
                missing.append(name)
            else:
                rows.append((what, r))
        if rows:
            out.append((key, question, shared, rows))
    CACHE.write_text(json.dumps(cache))
    return out, missing


def bar(frac, width):
    frac = max(0.0, min(1.0, frac))
    return "█" * int(frac * width) + "░" * (width - int(frac * width))


def count(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def frame(exps, clock, total):
    """One playback frame: the state of the recorded training after `clock` of its `total` minutes."""
    width = min(shutil.get_terminal_size((100, 40)).columns, 110)
    out = [f"{B}AgriMon · model training{X}   {D}playback of the recorded runs · Ctrl+C skips to the results{X}", "",
           f"Overall  {bar(clock / total, width - 20)} {clock / total * 100:5.1f} %",
           f"         {D}{duration(clock)} of {duration(total)} of training{X}", ""]
    start, now, finished, table = 0.0, None, [], []
    for key, question, _, rows in exps:
        done = 0
        for what, r in rows:
            if start + r["minutes"] <= clock:
                done += 1
                finished.append((key, what, r))
            elif now is None:
                now = (key, what, r, (clock - start) / r["minutes"])
            start += r["minutes"]
        mark = f"{G}✓{X}" if done == len(rows) else (f"{Y}▶{X}" if now and now[0] == key else f"{D}·{X}")
        table.append(f"  {mark} {B}{key.upper()}{X}  {question:<34}{bar(done / len(rows), 22)}  {done:>2} of "
                     f"{count(len(rows), 'run')}")
    if now:
        key, what, r, frac = now
        turn, setting, f1 = r["log"][min(int(frac * len(r["log"])), len(r["log"]) - 1)]
        out += [f"{B}Model:{X} {key.upper()} · {B}{r['model']}{X} · {what}",
                f"       {bar(frac, width - 20)} {frac * 100:5.1f} %",
                (f"       {D}round {turn} of {r['turns']} · setting {setting} of {r['settings']} · "
                f"tuning score {f1:.3f} · took {duration(r['minutes'])} on the {r['machine']}{X}"), ""]
    else:
        out += [f"{G}{B}All {len(finished)} runs finished.{X}", "", "", ""]
    out += [f"{B}Experiments{X}", *table, "", f"{B}Finished{X}  {D}(all crops = macro F1, cane = F1 for sugarcane){X}"]
    for key, what, r in finished[-8:]:
        out.append(f"  {G}✓{X} {key.upper()} {r['model']:<20} {what[:36]:<37}{duration(r['minutes']):>11}"
                   f"   all crops {r['macro']:.3f}   cane {r['cane']:.3f}")
    return "\n".join(out)


def play(exps, seconds):
    """Play the records back over `seconds`, each run taking its recorded share of the time."""
    total = sum(r["minutes"] for *_, rows in exps for _, r in rows)
    sys.stdout.write("\033[?25l\033[2J")                     # hide the cursor, clear once
    t0 = time.monotonic()
    try:
        while True:
            done = min(1.0, (time.monotonic() - t0) / seconds)
            text = frame(exps, total if done == 1.0 else done * total, total)
            sys.stdout.write("\033[H" + text.replace("\n", "\033[K\n") + "\033[K\033[J")
            sys.stdout.flush()
            if done == 1.0:
                time.sleep(2)
                break
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\033[?25h\n")                      # show the cursor again


def results(exps):
    """The full table: every run, what is different about it, its runtime and its scores."""
    total = runs = fits = 0
    print(f"\n{B}AgriMon · all training runs{X}")
    print(f"{D}All crops = macro F1, every crop counts equally. Cane = F1 for sugarcane. 1.00 is perfect.{X}")
    for key, question, shared, rows in exps:
        minutes = sum(r["minutes"] for _, r in rows)
        print(f"\n{Y}{B}{key.upper()}  {question}{X}  {D}{shared} · {count(len(rows), 'run')} · {duration(minutes)}{X}")
        print(f"{D}    {'Model':<21}{'What is different':<49}{'Ran on':<8}{'Time':>11}{'Tested on':>11}"
              f"{'All crops':>11}{'Cane':>7}{X}")
        best = max(r["macro"] for _, r in rows) if key == "e1" else None     # only E1 is a contest of models
        for what, r in rows:
            mark, end = (f"{G}{B}", X) if r["macro"] == best else ("", "")
            print(f"  {G}✓{X} {mark}{r['model']:<21}{what:<49}{r['machine']:<8}{duration(r['minutes']):>11}"
                  f"{r['n']:>11,}{r['macro']:>11.3f}{r['cane']:>7.3f}{end}")
        total, runs, fits = total + minutes, runs + len(rows), fits + sum(r["fits"] for _, r in rows)
    print(f"\n{B}Total: {count(runs, 'run')} · {fits:,} models fitted (including tuning) · {duration(total)} of training{X}")
    print(f"{D}'Tested on' counts field-years (one field in one year). Compare scores only where it is the same.{X}\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("experiments", nargs="*", help="e1 e2 e3 e4 e5 e8 (default: all)")
    ap.add_argument("--seconds", type=float, default=60, help="length of the playback")
    ap.add_argument("--table", action="store_true", help="skip the playback")
    a = ap.parse_args()
    exps, missing = load_all({e.lower() for e in a.experiments})
    if not exps:
        sys.exit(f"No saved runs found in {RESULTS}")
    if not a.table:
        play(exps, max(a.seconds, 1.0))
    results(exps)
    if missing:
        print(f"Not found in {RESULTS}: " + ", ".join(missing))


if __name__ == "__main__":
    main()
