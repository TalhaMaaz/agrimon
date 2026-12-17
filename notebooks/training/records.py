"""Helpers for baseline_training.ipynb: read the saved records of finished runs. Nothing here trains a model."""
import json
import re
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import Markdown, display

ROOT = Path(__file__).resolve().parents[2]
for p in ("src", "tools"):
    sys.path.insert(0, str(ROOT / p))

from show_runs import EXPERIMENTS, MAIN, MODEL, duration, machine

from agrimon import calibrate as CA
from agrimon import evaluate as EV

RES = ROOT / "data/results"
WHAT = {name: what for *_, entries in EXPERIMENTS for name, what in entries}
GREEN, GREY, INK = "#2e7d32", "#b9c2bb", "#14261c"
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": GREY, "text.color": INK, "axes.labelcolor": INK, "font.size": 10})


def predictions(name):
    return pd.read_parquet(RES / name / "predictions.parquet")


def info(name):
    return json.loads((RES / name / "run.json").read_text())


def training_log(name):
    """The lines this run wrote to train.log: everything between the previous run's 'done' line and its own."""
    for f in ("train.log", "train_lab.log"):
        lines = (RES / f).read_text().splitlines()
        end = next((i for i, x in enumerate(lines) if f"INFO {name} done in" in x), None)
        if end is not None:
            start = end
            while start > 0 and " done in " not in lines[start - 1]:
                start -= 1
            return [x for x in lines[start:end + 1] if re.match(r"\d{4}-\d\d-\d\d ", x)]
    raise FileNotFoundError(f"no log for {name}")


def show_run(name):
    """Scores of one finished run, recomputed from its saved predictions, then its original training log."""
    r, log, m = info(name), training_log(name), EV.metrics(predictions(name))
    display(Markdown(f"**{MODEL[r['model']]}** · {WHAT[name]}  \nTrained {log[-1][:16]} on the "
                     f"{machine(r.get('host'))} in {duration(r['minutes'])} · seed {r['seed']} · run `{name}`"))
    display(pd.DataFrame({"tested field-years": [f"{m['n']:,}"], "macro F1": [m["macro_f1"]], "cane F1": [m["cane_f1"]],
                          "accuracy": [m["accuracy"]], "accuracy by acres": [m["accuracy_acres"]]}).round(3)
            .style.hide(axis="index").format(precision=3))
    print("Training log, as written during the run:\n" + "\n".join(log))


def all_runs():
    """One row per finished run, in experiment order."""
    rows = []
    for key, _, _, entries in EXPERIMENTS:
        for name, what in entries:
            r, m = info(name), EV.metrics(predictions(name))
            rows.append({"experiment": key.upper(), "model": MODEL[r["model"]], "what is different": what,
                         "ran on": machine(r.get("host")), "minutes": r["minutes"], "tested field-years": m["n"],
                         "macro F1": m["macro_f1"], "cane F1": m["cane_f1"], "run": name})
    return pd.DataFrame(rows)


def e1_table():
    """E1 scores with 95 % block-bootstrap intervals, worst to best."""
    rows = []
    for name, what in EXPERIMENTS[0][3]:
        b = EV.block_bootstrap(predictions(name), keys=("macro_f1", "cane_f1"))
        label = MODEL[info(name)["model"]] + (" + time features" if "time features" in what else "")
        rows.append({"model": label, "macro F1": b["macro_f1"][0], "low": b["macro_f1"][1], "high": b["macro_f1"][2],
                     "cane F1": b["cane_f1"][0], "minutes": info(name)["minutes"]})
    return pd.DataFrame(rows).sort_values("macro F1", ignore_index=True)


def against_e1(key):
    """Every run of one experiment against the same model in E1, on the field-years both tested.

    The interval is a 95 % paired block bootstrap of the macro F1 difference (E1's 10 km blocks)."""
    rows = []
    for name, what in next(e[3] for e in EXPERIMENTS if e[0] == key):
        model = info(name)["model"]
        a, b = predictions(f"e1_{model}_raw_{MAIN}"), predictions(name)
        shared = a[["field_id", "year"]].merge(b[["field_id", "year"]])
        a = shared.merge(a, on=["field_id", "year"])
        b = shared.merge(b, on=["field_id", "year"]).assign(block_id=a.block_id.values)
        ma, mb = EV.metrics(a), EV.metrics(b)
        d, low, high = EV.paired_difference(b, a)
        rows.append({"model": MODEL[model], "what is different": what, "field-years": len(a),
                     "macro F1 in E1": ma["macro_f1"], "macro F1 here": mb["macro_f1"], "difference": d, "low": low,
                     "high": high, "cane F1 in E1": ma["cane_f1"], "cane F1 here": mb["cane_f1"]})
    return pd.DataFrame(rows)


def plot_scores(t):
    """Dot and interval per model."""
    _, ax = plt.subplots(figsize=(8, 3.8))
    best = t["macro F1"].idxmax()
    colors = [GREEN if i == best else INK for i in t.index]
    ax.hlines(t.index, t.low, t.high, color=GREY, lw=4)
    ax.scatter(t["macro F1"], t.index, color=colors, zorder=3, s=45)
    for i, r in t.iterrows():
        ax.text(r.high + 0.015, i, f"{r['macro F1']:.3f}", va="center")
    ax.set(yticks=t.index, yticklabels=t.model, xlim=(0, 1), xlabel="macro F1 (line: 95 % interval)",
           title="E1: the baseline models compared")
    plt.tight_layout()
    plt.show()


def plot_confusion(name):
    """Share of each true crop's field-years that were predicted as each crop."""
    p = predictions(name)
    cm = pd.crosstab(p.y.astype(str), p.pred.astype(str)).reindex(index=EV.CLASSES, columns=EV.CLASSES, fill_value=0)
    share = cm.div(cm.sum(1), axis=0)
    _, ax = plt.subplots(figsize=(7.2, 5.4))
    ax.imshow(share, cmap="Greens", vmin=0, vmax=1)
    for i in range(len(share)):
        for j in range(len(share)):
            v = share.iloc[i, j]
            ax.text(j, i, f"{v:.0%}" if v >= 0.005 else "", ha="center", va="center", fontsize=8,
                    color="white" if v > 0.6 else INK)
    ax.set(xticks=range(len(share)), yticks=range(len(share)), yticklabels=EV.CLASSES, xlabel="predicted crop",
           ylabel="true crop (CDL label)", title=f"{MODEL[info(name)['model']]}: where each crop's fields end up")
    ax.set_xticklabels(EV.CLASSES, rotation=35, ha="right")
    plt.tight_layout()
    plt.show()


def plot_differences(t, title):
    """Change in macro F1 against E1, one line per run."""
    _, ax = plt.subplots(figsize=(8.5, 0.36 * len(t) + 1.4))
    y = np.arange(len(t))[::-1]
    ax.axvline(0, color=GREY, lw=1)
    ax.hlines(y, t.low, t.high, color=GREY, lw=4)
    ax.scatter(t.difference, y, color=GREEN, zorder=3, s=40)
    ax.set(yticks=y, yticklabels=t.model + " · " + t["what is different"], title=title,
           xlabel="change in macro F1 against E1 (line: 95 % interval)")
    plt.tight_layout()
    plt.show()


def calibration():
    """E5: the scores and reliability before and after isotonic calibration, fitted on tuning folds only."""
    rows, rel = [], {}
    for model in ("rf", "lgbm"):
        name = f"e5_{model}_raw_{MAIN}"
        p, inner = predictions(name), pd.read_parquet(RES / name / "inner_predictions.parquet")
        raw, Y = CA.proba(p), CA.onehot(p)
        fixed = np.zeros_like(raw)
        for turn, idx in p.groupby("turn").indices.items():
            i = inner[inner.turn == turn]
            fixed[idx] = CA.apply_isotonic(CA.fit_isotonic(CA.proba(i), CA.onehot(i)), raw[idx])
        for label, P in (("before", raw), ("after", fixed)):
            q = p.assign(pred=np.array(EV.CLASSES)[P.argmax(1)])
            rows.append({"model": MODEL[model], "calibration": label, "ECE": CA.ece(P, Y), "Brier": CA.brier(P, Y),
                         "macro F1": EV.metrics(q)["macro_f1"]})
            rel[model, label] = CA.reliability(P, Y)
    _, axes = plt.subplots(1, 2, figsize=(8.5, 4), sharey=True)
    for ax, model in zip(axes, ("rf", "lgbm"), strict=True):
        ax.plot([0, 1], [0, 1], color=GREY, lw=1, ls="--")
        for label, color in (("before", INK), ("after", GREEN)):
            r = rel[model, label]
            r = r[r.n >= 100]                               # tiny bins are noise
            ax.plot(r.confidence, r.accuracy, marker="o", color=color, label=f"{label} calibration")
        ax.set(title=MODEL[model], xlabel="how sure the model was", xlim=(0.2, 1), ylim=(0.1, 1))
    axes[0].set_ylabel("how often it was right")
    axes[0].legend(frameon=False)
    plt.tight_layout()
    plt.show()
    return pd.DataFrame(rows)


def plot_runtimes(t):
    """Recorded hours per run."""
    _, ax = plt.subplots(figsize=(8.5, 8.5))
    y = np.arange(len(t))[::-1]
    ax.barh(y, t.minutes / 60, color=GREEN, height=0.7)
    ax.set(yticks=y, yticklabels=t.experiment + " · " + t.model + " · " + t["what is different"], xlabel="hours",
           title="Training time of every run")
    ax.tick_params(axis="y", labelsize=8)
    plt.tight_layout()
    plt.show()
