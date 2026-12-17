"""Build the showcase notebooks from their text sources (src_*.txt) and run them, so outputs are saved inside.

Run on the lab PC, where the full data is:  python notebooks/showcase/build.py [1 2 3]
The notebooks only read stored data; nothing is downloaded and no model is trained.
In a source file, '%% md' starts a text cell and '%% code' a code cell.
"""
import re
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

HERE = Path(__file__).resolve().parent
NAMES = {"1": "1_pipeline", "2": "2_stored_data", "3": "3_preprocessing"}

for key in sys.argv[1:] or NAMES:
    text = (HERE / f"src_{NAMES[key]}.txt").read_text()
    parts = re.split(r"^%% (md|code)\n", text, flags=re.MULTILINE)[1:]
    cells = [(new_markdown_cell if kind == "md" else new_code_cell)(body.strip())
             for kind, body in zip(parts[::2], parts[1::2], strict=True)]
    nb = new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3",
                                                            "language": "python"}})
    NotebookClient(nb, timeout=900, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}).execute()
    nbformat.write(nb, HERE / f"{NAMES[key]}.ipynb")
    print(NAMES[key], len(cells), "cells", flush=True)
