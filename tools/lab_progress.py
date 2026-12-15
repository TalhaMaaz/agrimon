"""Live progress screen for the E2-E8 queue on the lab PC (run on the laptop, in a terminal).

    python tools/lab_progress.py            # live screen; Ctrl+C to quit
    python tools/lab_progress.py --once     # print one screen and exit

Three loops run together:
- a stream: one SSH connection kept open runs `tail -F` on the training log, so each finished setting
  shows up the moment it is logged;
- a snapshot every 10 s (--every): queue log, finished runs (predictions.parquet exists), tables, load;
- a redraw every second (--tick) on the laptop: clocks tick and the bar creeps forward between log lines,
  using how long recent settings took.
SSH connection sharing (ControlMaster) makes the snapshots reuse one connection. Nothing on the lab PC
is changed. The time left is a rough estimate: planned minutes per run, rescaled by the queue's pace so far.
"""
import argparse
import re
import shutil
import statistics
import subprocess
import sys
import threading
import time
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path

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

# Share one SSH connection between the snapshot calls and the stream (ControlMaster), and notice a dead
# link within about 45 s (ServerAlive).
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "-o", "ControlMaster=auto",
       "-o", f"ControlPath={Path.home()}/.ssh/cm-%C", "-o", "ControlPersist=120",
       "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=3"]
STREAM = "tail -n 0 -F ~/agrimon/data/results/train.log"
KEEP = re.compile(r"config \d+/\d+|done in|Error|Traceback")
SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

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
    """One snapshot of the lab PC: a dict of section name -> lines."""
    out = subprocess.run([*SSH, HOST, REMOTE],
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


def setting_progress(since, recent):
    """How far the running setting probably is (0 to just under 1), from the seconds since the last
    setting finished (`since`) and how many seconds recent settings of this model took (`recent`).
    Only for drawing: it moves the bar between log lines and never changes what counts as done."""
    if not recent:
        return 0.0
    typical = statistics.median(recent)          # median: one unusually slow setting does not skew it
    # Cap below 1 so the bar never claims a setting is finished before its log line arrives.
    return min(0.95, since / typical) if typical > 0 else 0.0


def screen(p, age=0.0, spin="", warn=None):
    """The whole screen as text. `age`: seconds since the snapshot `p` was taken (keeps the clocks ticking)."""
    width = min(shutil.get_terminal_size((100, 40)).columns, 110)
    steps = [re.match(r"=== (\S+ \S+) (\S+)", s).groups() for s in p.get("QUEUE", []) if re.match(r"=== \S+ \S+ \S+", s)]
    started = datetime.strptime(steps[0][0], "%Y-%m-%d %H:%M") if steps else None
    current_step = steps[-1][1] if steps else None
    finished = current_step == "QUEUE_DONE"
    done_dirs, tables = set(p.get("DONE", [])), set(p.get("TABLES", []))
    now = datetime.strptime(p["MACHINE"][0], "%Y-%m-%d %H:%M:%S") + timedelta(seconds=age)  # lab clock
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
                    since = max(0.0, (now - datetime.strptime(last.group(1)[:19], "%Y-%m-%d %H:%M:%S")).total_seconds())
                    recent = [int(m.group(7)) for m in configs if m.group(2) == u["model"]][-10:]
                    frac = (t + (c + setting_progress(since, recent)) / (n + 1)) / len(turns)
                    doing = f"setting {c + 1} of {n}" if c < n else "refit on all training folds"
                    now_line = (f"{name} · {u['label']} · {desc}",
                                f"turn {t + 1} of {len(turns)} ({last.group(3)}) · {doing} · {hm(since / 60)} so far", frac,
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
    end = datetime.strptime(steps[-1][0], "%Y-%m-%d %H:%M") if finished else now     # stop the clock at QUEUE_DONE
    elapsed = (end - started).total_seconds() / 60 if started else 0
    left = elapsed / frac - elapsed if frac > 0.02 else total - done_min
    load, mem = p["MACHINE"][1].split()[:3], p["MACHINE"][2].split()

    out = [(f"{B}AgriMon · lab PC · E2–E8 queue{X}   {Y}{spin}{X} {D}lab time {now:%H:%M:%S} · live · "
            f"snapshot {age:.0f} s old · Ctrl+C quits{X}"), ""]
    if warn:
        out += [f"{R}{warn[:width]}{X}", ""]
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


FETCH_ERRORS = (OSError, RuntimeError, subprocess.SubprocessError, ValueError, IndexError, KeyError)


class Live:
    """State shared by the snapshot thread, the stream thread and the drawing loop (guarded by `lock`)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.parts, self.at, self.error = None, 0.0, None     # last snapshot, monotonic time it arrived
        self.lines = deque(maxlen=200)                         # training-log lines streamed since start
        self.proc = None                                       # the ssh process running tail -F


def snapshot_loop(live, every):
    """Take a snapshot every `every` seconds; on failure keep the old one and remember the error."""
    while not live.stop.is_set():
        try:
            p = fetch()
            with live.lock:
                live.parts, live.at, live.error = p, time.monotonic(), None
        except FETCH_ERRORS as e:
            with live.lock:
                live.error = f"Snapshot failed ({e}); retrying in {every} s."
        live.stop.wait(every)


def stream_loop(live):
    """Follow the training log over one open SSH connection; reconnect after 5 s if it drops."""
    while not live.stop.is_set():
        try:
            live.proc = subprocess.Popen([*SSH, HOST, STREAM], stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, text=True, bufsize=1)
            for line in live.proc.stdout:
                if KEEP.search(line):
                    with live.lock:
                        live.lines.append(line.rstrip())
                if live.stop.is_set():
                    break
            live.proc.terminate()
        except OSError:
            pass
        live.stop.wait(5)


def draw(live, tick):
    """Compose one frame from the latest snapshot plus streamed lines and paint it without flicker."""
    with live.lock:
        p, at, err, lines = live.parts, live.at, live.error, list(live.lines)
    if p is None:
        text = f"{Y}{SPIN[tick % len(SPIN)]}{X} Connecting to the lab PC …" + (f"\n{R}{err}{X}" if err else "")
    else:
        p = dict(p)
        # Lines start with their timestamp, so sorting the union puts them in time order without duplicates.
        p["LOG"] = sorted(set(p.get("LOG", [])) | set(lines))
        text = screen(p, age=time.monotonic() - at, spin=SPIN[tick % len(SPIN)], warn=err)
    # Home the cursor and overwrite in place (clear each line's tail, then below) instead of clearing the
    # whole screen, which flickers at one frame a second.
    sys.stdout.write("\033[H" + text.replace("\n", "\033[K\n") + "\033[K\033[J")
    sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--once", action="store_true", help="print one screen and exit")
    ap.add_argument("--every", type=int, default=10, help="seconds between snapshots")
    ap.add_argument("--tick", type=float, default=1.0, help="seconds between redraws")
    a = ap.parse_args()
    if a.once:
        try:
            print(screen(fetch()))
        except FETCH_ERRORS as e:
            print(f"{R}Cannot reach the lab PC ({e}).{X}")
        return
    live = Live()
    for target, args in ((snapshot_loop, (live, a.every)), (stream_loop, (live,))):
        threading.Thread(target=target, args=args, daemon=True).start()
    sys.stdout.write("\033[?25l\033[2J")                     # hide the cursor, clear once
    tick = 0
    try:
        while True:
            draw(live, tick)
            tick += 1
            time.sleep(a.tick)
    except KeyboardInterrupt:
        pass
    finally:
        live.stop.set()
        if live.proc:
            live.proc.terminate()
        sys.stdout.write("\033[?25h\n")                      # show the cursor again


if __name__ == "__main__":
    main()
