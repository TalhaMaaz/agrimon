"""Write and run baseline_training.ipynb. It reads saved records only, so it is safe on the laptop (no training).

    python notebooks/training/build_notebook.py
"""
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from records import EXPERIMENTS, MAIN

cells = []


def md(text):
    cells.append(new_markdown_cell(text.strip()))


def code(text):
    cells.append(new_code_cell(text.strip()))


md("""
# AgriMon: baseline training and experiments

Every baseline model trained for Module A (which crop is in each field), with the training code, the original
training logs, the scores and the charts.

**How to read it.** The 35 runs took about 32 hours between 13 and 15 December 2026, on the laptop and the lab PC. This
notebook **does not retrain them**. It loads each run's saved log and predictions and recomputes the scores
from those predictions. Each run shows the date, machine and time of the real training.

| | Question | Runs |
|---|---|---|
| **E1** | Which model is best? | 9 |
| **E2** | Does it work in other years? | 9 |
| **E3** | Does it work in a place it never saw? | 3 |
| **E4** | Would an easy, random test flatter us? | 1 |
| **E5** | Can the model's confidence be trusted? | 2 |
| **E8** | Do our data-cleaning choices matter? | 11 |

**Scores.** *Macro F1* averages the 8 crops equally, so rare crops count as much as sugarcane. *Cane F1* is
only about finding sugarcane. 1.0 is perfect.
""")
code("""
import inspect

import pandas as pd
from IPython.display import Code, display

import records as R
from agrimon import train as T

pd.set_option("display.max_colwidth", 60)
MAIN = R.MAIN
""")

md("""
## 1. The training data

One row is one field in one year. Each row has 13 measurements (10 satellite bands and 3 indices) for each of
37 ten-day steps, which makes 481 values, plus 37 flags saying whether a step was really measured or filled in.
""")
code("""
t = pd.read_parquet(R.ROOT / f"data/processed/v1/features/{MAIN}.parquet")
print(f"{len(t):,} field-years · {t.field_id.nunique():,} fields · {t.year.min()}-{t.year.max()}")
print(f"{int(t.train_ok.sum()):,} are clean enough to train on; all are used for testing")
print("model input:", T.feature_matrix(t, "raw").shape)
t[["field_id", "year", "parish", "crop_class", "area_acres", "purity", "fold",
   "NDVI_s05", "NDVI_s15", "NDVI_s25", "NDVI_s35"]].sample(6, random_state=1).round(3)
""")
code("""
t.crop_class.astype(str).value_counts().rename("field-years").to_frame().assign(
    share=lambda d: (d["field-years"] / len(t)).map("{:.1%}".format))
""")

md("""
## 2. A fair test: folds made of 10 km blocks

Neighbouring fields look alike, so a random split would put near-copies of the test fields in the training set.
Instead the map is cut into 10 km blocks, and whole blocks go into one of 5 folds. Each model trains 5 times, and every
field is tested by a model that never saw its block.
""")
code("""
t.groupby("fold").agg(blocks=("block_id", "nunique"), fields=("field_id", "nunique"), field_years=("year", "size"))
""")

md("""
## 3. The training code

The functions that trained the models, from `src/agrimon/train.py`. `run_cv` is the main loop: for each fold it tries 20
random settings on a tuning fold, keeps the best, retrains with it, and predicts the test fold. The same code
was later checked by repeating two E1 models in E5, which gave identical predictions.
""")
for f in ("make_model", "sample_config", "turns", "run_cv"):
    code(f'Code(inspect.getsource(T.{f}), language="python")')
md("The scripts that ran the training queues on the lab PC:")
code("""
for f in ("queue_e1.sh", "queue_e2e8.sh"):
    print(f"----- {f}\\n{(R.RES / f).read_text()}")
""")

HOW = {
    "e1_majority": "Always answers the most common crop. It learns nothing, so any useful model must beat it.",
    "e1_phenology": "A decision tree with at most 3 levels, using 6 facts about the growth curve, such as when the field was "
                    "greenest. Simple enough to read as a rule.",
    "e1_logreg": "Gives each of the input values a weight per crop and adds them up.",
    "e1_minirocket": "Slides thousands of small fixed patterns along the season and trains a simple classifier on the "
                     "matches. A step towards neural networks.",
    "e1_rf_raw_slots": "500 decision trees, each trained on a random part of the data. They vote.",
    "e1_rf_raw_tf": "The same model with extra inputs, such as change between steps and monthly means.",
    "e1_pixel": "Classifies 20 single pixels per field, then the pixels vote on the field's crop.",
    "e1_lgbm_raw_slots": "Builds trees one after another; each new tree corrects the mistakes so far. This is our main model, "
                         "chosen on tuning scores and not on test scores.",
    "e1_lgbm_raw_tf": "The same model with the extra time inputs.",
}
INTRO = {
    "e1": "## 4. E1: which model is best?\n\nNine models, from a trivial one to strong ones. All use the same field-years and the "
          "same 5 folds.",
    "e2": "## 5. E2: does it work in other years?\n\nThree tests: future years on known fields, future years in new areas, and "
          "leaving out each year in turn.",
    "e3": "## 6. E3: does it work in a place it never saw?\n\nTrain on one parish and test on the other, both ways.",
    "e4": "## 7. E4: would an easy test flatter us?\n\nThe same Random Forest, but with test rows picked at random, so "
          "neighbours and other years of the same field are in the training set.",
    "e5": "## 8. E5: can the model's confidence be trusted?\n\nThe two main models again, this time also saving predictions on "
          "the tuning folds. Those are used to correct the confidence values.",
    "e8": "## 9. E8: do our data-cleaning choices matter?\n\nEach run changes one setting and leaves the rest as in E1.",
}
for key, _, _, entries in EXPERIMENTS:
    md(INTRO[key])
    for name, _ in entries:
        how = next((v for k, v in HOW.items() if name.startswith(k)), None)
        if how:
            md(how)
        code(f'R.show_run("{name}")')
    if key == "e1":
        md("### E1 results\n\nThe interval shows how much the score moves when the test blocks are resampled.")
        code("e1 = R.e1_table()\nR.plot_scores(e1)\ne1.iloc[::-1].style.hide(axis='index').format(precision=3)")
        code(f'R.plot_confusion("e1_lgbm_raw_{MAIN}")')
        md("**Result:** LightGBM is the best model on the plain inputs. The extra time features add only 0.004, which is too "
           "small to tell apart from chance. Sugarcane is found very well; the rare and mixed classes are harder.")
    elif key == "e5":
        md("### E5 results\n\n*ECE* is the average gap between how sure the model was and how often it was right. Lower "
           "is better. On the dashed line, confidence and accuracy match.")
        code("R.calibration().style.hide(axis='index').format(precision=3)")
        md("**Result:** after calibration the gap falls to about a third for both models, with almost no change in macro F1.")
    else:
        md(f"### {key.upper()} results\n\nEach run against the same model in E1, on exactly the same field-years. If the interval "
           "includes 0, the difference could be chance.")
        code(f'{key} = R.against_e1("{key}")\nR.plot_differences({key}, "{key.upper()} against E1")\n'
             f"{key}.style.hide(axis='index').format(precision=3)")
        md({"e2": "**Result:** sugarcane detection stays strong in other years. The average over all crops drops, most of all in "
                  "2024-2025.",
            "e3": "**Result:** the hardest test. Cane detection drops a little, the other crops a lot. Each model also had only "
                  "one parish to learn from, and Iberia has just 11 corn field-years.",
            "e4": "**Result:** the random test scores about 0.05 higher. That gain is not real skill, which is why every other "
                  "experiment uses blocks or whole years and parishes.",
            "e8": "**Result:** every change moves macro F1 by about 0.01 or less, so the conclusions do not depend on one "
                  "arbitrary setting."}[key])

md("## 10. All 35 runs")
code("""
runs = R.all_runs()
print(f"{len(runs)} runs · {runs.minutes.sum() / 60:.1f} hours of training")
R.plot_runtimes(runs)
runs.drop(columns="run").style.hide(axis="index").format(precision=3, formatter={"minutes": "{:.1f}", "tested field-years": "{:,}"})
""")
md("""
## 11. Checks and limits

**Checked** (`docs/research/run_audit.md`): no test row or test block was in training, every field-year was predicted
once, and the repeated runs in E5 gave exactly the same predictions as E1.

**Limits**
- Each model was trained with one random seed.
- The labels come from the USDA crop map (CDL), which is itself a model's output and not a ground survey.
- The E2-E8 comparisons are exploratory. Only E1's main comparison was fixed in advance.
- Still to do: which months and bands the model relies on, and the comparison with official cane statistics (E6).
""")

nb = new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
NotebookClient(nb, timeout=1200, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
nbformat.write(nb, HERE / "baseline_training.ipynb")
print("written", len(cells), "cells")
