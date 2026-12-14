"""Live progress screen for the E2-E8 queue on the lab PC (run on the laptop, in a terminal).

    python tools/lab_progress.py            # refresh every 30 s; Ctrl+C to quit
    python tools/lab_progress.py --once     # print one screen and exit

One SSH call per refresh reads the queue log, the training log, which runs have finished
(predictions.parquet exists) and the machine load. Nothing on the lab PC is changed.
The time left is a rough estimate: planned minutes per run, rescaled by how fast the queue has gone so far.
"""
import argparse
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime

HOST = "talha@172.30.33.30"
TABLE = "slots_e20_c50_d10_fill_jan"
TURNS = {"blocks": [f"fold{i}" for i in range(5)], "random": [f"fold{i}" for i in range(5)],
         "years": ["2024-2025"], "years_blocks": [f"fold{i}" for i in range(5)],
         "loyo": [str(y) for y in range(2018, 2026)], "parish": ["test Iberia", "test Pointe Coupee"]}
MIN_PER_TURN = {"rf": 9, "lgbm": 14, "logreg": 11}          # lab PC, from E1 and the first E4 turn
NAMES = {"rf": "Random Forest", "lgbm": "LightGBM", "logreg": "logistic regression"}


def run(tag, model, split="blocks", table=TABLE, features="raw", variant=""):
    """One training run of the queue: its result folder name, its turns and planned minutes."""
    v = ("" if split == "blocks" else f"_{split}") + variant
    return {"kind": "train", "dir": f"{tag}_{model}_{features}{v}_{table}", "model": model, "split": split,
            "label": NAMES[model], "minutes": MIN_PER_TURN[model] * len(TURNS[split])}


def prep(label, minutes, table):
    """A table-building step of the queue (loader), finished when its table exists."""
    return {"kind": "prep", "label": label, "minutes": minutes, "table": table}


# The queue, in the order of ~/agrimon/queue_e2e8.sh: (step name in the log, description, units)
QUEUE = [
    ("E4", "random split against blocks", [run("e4", "rf", "random")]),
    ("E3", "parish swap", [run("e3", m, "parish") for m in ("rf", "lgbm", "logreg")]),
    ("E5", "E1 rerun with tuning-fold predictions", [run("e5", m) for m in ("rf", "lgbm")]),
    ("E2a", "train 2018-2023, test 2024-2025", [run("e2", m, "years") for m in ("rf", "lgbm", "logreg")]),
    ("E2b", "new blocks and future years", [run("e2", m, "years_blocks") for m in ("rf", "lgbm", "logreg")]),
    ("E2c", "leave one year out", [run("e2", m, "loyo") for m in ("rf", "lgbm", "logreg")]),
    ("E8-purity", "purity cut-off 0.6 and 0.8", [run("e8", "rf", variant="_p60"), run("e8", "rf", variant="_p80")]),
    ("E8-blocks", "5 km blocks", [run("e8", "rf", variant="_b5km")]),
    ("E8-masks", "LightGBM without the 37 masks", [run("e8", "lgbm", features="raw_nomask")]),
    ("E8-clear", "clear share 0.3 and 0.7", [prep("table c30", 5, "slots_e20_c30_d10_fill_jan"),
                                            prep("table c70", 5, "slots_e20_c70_d10_fill_jan"),
                                            run("e8", "rf", table="slots_e20_c30_d10_fill_jan"),
                                            run("e8", "rf", table="slots_e20_c70_d10_fill_jan")]),
    ("E8-slots", "10-day and 5-day slots with gaps", [prep("table 10-day gaps", 5, "slots_e20_c50_d10_nan_jan"),
                                                     prep("table 5-day gaps", 5, "slots_e20_c50_d5_nan_jan"),
                                                     run("e8", "lgbm", table="slots_e20_c50_d10_nan_jan"),
                                                     run("e8", "lgbm", table="slots_e20_c50_d5_nan_jan")]),
    ("E8-window", "March-February season", [prep("table Mar-Feb", 5, "slots_e20_c50_d10_fill_mar"),
                                            run("e8", "lgbm", table="slots_e20_c50_d10_fill_mar")]),
    ("E8-edges", "edge distance 10 m and 30 m", [prep("pixels 10 m + table", 50, "slots_e10_c50_d10_fill_jan"),
                                                 run("e8", "rf", table="slots_e10_c50_d10_fill_jan"),
                                                 prep("pixels 30 m + table", 50, "slots_e30_c50_d10_fill_jan"),
                                                 run("e8", "rf", table="slots_e30_c50_d10_fill_jan")]),
]

REMOTE = r"""cd ~/agrimon
echo '##QUEUE'; cat queue_e2e8.out 2>/dev/null | grep '^==='
echo '##DONE'; ls -d data/results/e[2-8]_*/predictions.parquet 2>/dev/null | cut -d/ -f3
echo '##TABLES'; ls data/processed/v1/features/ 2>/dev/null
echo '##LOG'; tail -n 400 data/results/train.log | grep -E 'config [0-9]+/[0-9]+|done in|Error|Traceback' | tail -n 60
echo '##LOADER'; tail -n 3 data/processed/v1/loader.log 2>/dev/null
echo '##PROC'; pgrep -fa 'agrimon\.(train|loader)' | grep -v pgrep | head -3
echo '##MACHINE'; date '+%Y-%m-%d %H:%M:%S'; cat /proc/loadavg; free -m | awk '/Mem:/{print $2, $7}'
"""

CONFIG = re.compile(r"^(\S+ \S+) INFO (\w+) (.+?) config (\d+)/(\d+): inner macro F1 ([\d.]+), (\d+) s")
G, Y, D, B, R, X = "\033[32m", "\033[33m", "\033[2m", "\033[1m", "\033[31m", "\033[0m"


def fetch():
    out = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", HOST, REMOTE],
                         check=False, capture_output=True, text=True, timeout=60)
    if out.returncode != 0 and "##MACHINE" not in out.stdout:
        raise RuntimeError(out.stderr.strip() or "ssh failed")
    parts, key = {}, None
    for line in out.stdout.splitlines():
        if line.startswith("##"):
            key = line[2:]
            parts[key] = []
        elif key:
            parts[key].append(line)
    return parts


def bar(frac, width):
    frac = max(0.0, min(1.0, frac))
    full = int(frac * width)
    part = " ▏▎▍▌▋▊▉"[int((frac * width - full) * 8)] if full < width else ""
    return "█" * full + part + " " * (width - full - len(part))


def hm(minutes):
    minutes = round(minutes)
    return f"{minutes // 60} h {minutes % 60:02d} min" if minutes >= 60 else f"{minutes} min"


def screen(p):
    width = min(shutil.get_terminal_size((100, 40)).columns, 110)
    steps = [re.match(r"=== (\S+ \S+) (\S+)", s).groups() for s in p.get("QUEUE", []) if re.match(r"=== \S+ \S+ \S+", s)]
    started = datetime.strptime(steps[0][0], "%Y-%m-%d %H:%M") if steps else None
    current_step = steps[-1][1] if steps else None
    finished = current_step == "QUEUE_DONE"
    done_dirs, tables = set(p.get("DONE", [])), set(p.get("TABLES", []))
    now = datetime.strptime(p["MACHINE"][0], "%Y-%m-%d %H:%M:%S")
    configs = [m for m in map(CONFIG.match, p.get("LOG", [])) if m]
    last = configs[-1] if configs else None
    if last and started and datetime.strptime(last.group(1)[:19], "%Y-%m-%d %H:%M:%S") < started:
        last = None                                           # an older run's line (E1), not this queue
    errors = [line for line in p.get("LOG", []) if "Error" in line or "Traceback" in line]

    total = sum(u["minutes"] for _, _, units in QUEUE for u in units)
    done_min, rows, now_line = 0.0, [], None
    for name, desc, units in QUEUE:
        marks = []
        for u in units:
            ok = (u["dir"] in done_dirs) if u["kind"] == "train" else (u["table"] + ".parquet" in tables)
            state = "done" if ok else "todo"
            if not ok and name == current_step and now_line is None:
                state = "now"
                frac = 0.0
                if u["kind"] == "train" and last and last.group(2) == u["model"]:
                    turns = TURNS[u["split"]]
                    t = turns.index(last.group(3)) if last.group(3) in turns else 0
                    c, n = int(last.group(4)), int(last.group(5))
                    frac = (t + c / (n + 1)) / len(turns)
                    now_line = (f"{name} · {u['label']} · {desc}", f"turn {t + 1} of {len(turns)} ({last.group(3)}) · setting {c} of {n}", frac,
                                (f"last setting: inner macro F1 {float(last.group(6)):.3f}, {last.group(7)} s "
                                 f"(at {last.group(1)[11:16]})"))
                else:
                    now_line = (f"{name} · {u['label']} · {desc}", "building the input table" if u["kind"] == "prep"
                                else "loading data", 0.0, (p.get("LOADER") or [""])[-1][11:120])
                done_min += frac * u["minutes"]
            if ok:
                done_min += u["minutes"]
            sym = {"done": f"{G}✓{X}", "now": f"{Y}▶{X}", "todo": f"{D}·{X}"}[state]
            marks.append(f"{sym} {u['label']}")
        all_done = all(m.startswith(f"{G}✓") for m in marks)
        head = f"{G}✓{X}" if all_done else (f"{Y}▶{X}" if name == current_step else f"{D}·{X}")
        rows.append(f" {head} {B}{name:<10}{X}{desc:<38} " + "  ".join(marks))

    frac = done_min / total
    elapsed = (now - started).total_seconds() / 60 if started else 0
    left = elapsed / frac - elapsed if frac > 0.02 else total - done_min
    load, mem = p["MACHINE"][1].split()[:3], p["MACHINE"][2].split()

    out = [f"{B}AgriMon · lab PC · E2–E8 queue{X}   {D}lab time {now:%H:%M} · refreshes every 30 s · Ctrl+C quits{X}", ""]
    if finished:
        out += [f"{G}{B}All done.{X} Queue finished after {hm(elapsed)}.", ""]
    else:
        out += [f"Overall  {bar(frac, width - 30)} {frac * 100:5.1f} %",
                f"         {D}running {hm(elapsed)} · about {hm(left)} left (rough estimate){X}", ""]
        if now_line:
            out += [f"{B}Now:{X} {now_line[0]}", f"     {now_line[1]}",
                    f"     {bar(now_line[2], width - 30)} {now_line[2] * 100:5.1f} %", f"     {D}{now_line[3]}{X}", ""]
    out += [f"{B}Experiments{X}"] + rows + [""]
    if errors:
        out += [f"{R}{B}Problem in the log:{X}"] + [f"  {R}{e[:width - 4]}{X}" for e in errors[-3:]] + [""]
    out += [f"{B}Recent{X}"]
    for m in configs[-5:]:
        out.append(f"  {D}{m.group(1)[11:16]}{X}  {m.group(2):<7}{m.group(3):<20} setting {m.group(4):>2}/{m.group(5)}"
                   f"   inner macro F1 {m.group(6)}   {m.group(7)} s")
    busy = "training" if p.get("PROC") else "idle"
    out += ["", (f"{D}Lab PC: {busy} · load {' '.join(load)} (8 cores) · RAM free {int(mem[1]) / 1024:.1f} of "
                 f"{int(mem[0]) / 1024:.0f} GB{X}")]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--every", type=int, default=30, help="seconds between refreshes")
    a = ap.parse_args()
    try:
        while True:
            try:
                text = screen(fetch())
            except (OSError, RuntimeError, subprocess.SubprocessError, ValueError, IndexError, KeyError) as e:  # keep trying
                text = f"{R}Cannot reach the lab PC ({e}). Retrying in {a.every} s.{X}"
            if a.once:
                print(text)
                return
            sys.stdout.write("\033[H\033[2J" + text + "\n")
            sys.stdout.flush()
            time.sleep(a.every)
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
