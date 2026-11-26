"""Build pipeline_code.ipynb: the pipeline's source code, copied exactly from src/, configs/ and tests/,
split into one cell per function or class and ordered the way the data flows. For reading, not running.

Rebuild after any code change:  python notebooks/walkthrough/make_code_notebook.py
"""
import ast
from datetime import date
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[2]
NB = ROOT / "notebooks/walkthrough/pipeline_code.ipynb"
cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s))
code = lambda s: cells.append(nbf.v4.new_code_cell(s))


def pieces(rel):
    """(name, first line, last line, text) for the module header and each top-level def/class, in file order."""
    src = (ROOT / rel).read_text()
    lines = src.splitlines()
    tree = ast.parse(src)
    out, prev_end = [], 0
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            start = node.lineno - len(node.decorator_list)
            # attach comment lines directly above the def to it
            while start > 1 and lines[start - 2].lstrip().startswith("#"):
                start -= 1
            if start - 1 > prev_end:                                      # code between defs (imports, constants)
                chunk = "\n".join(lines[prev_end:start - 1]).strip("\n")
                if chunk.strip():
                    out.append(("module top" if prev_end == 0 else "module-level code", prev_end + 1, start - 1, chunk))
            out.append((node.name, start, node.end_lineno, "\n".join(lines[start - 1:node.end_lineno])))
            prev_end = node.end_lineno
    if prev_end < len(lines):
        chunk = "\n".join(lines[prev_end:]).strip("\n")
        if chunk.strip():
            out.append(("module-level code", prev_end + 1, len(lines), chunk))
    return out


def add_file(rel, intro, notes=None, order=None):
    """Markdown intro, then one code cell per piece; `order` lists piece names to show first."""
    md(f"## `{rel}`\n\n{intro}")
    ps = pieces(rel)
    if order:
        ps = sorted(ps, key=lambda p: order.index(p[0]) if p[0] in order else len(order))
    for name, a, b, text in ps:
        note = (notes or {}).get(name, "")
        md(f"**`{rel}` · {name} · lines {a}–{b}**" + (f"  \n{note}" if note else ""))
        code(text)


md(f"""# AgriMon pipeline: the code, in reading order

This notebook contains **the exact source code** of the extraction pipeline, copied automatically from
`src/agrimon/`, `configs/` and `tests/` on {date.today():%d %b %Y}. Each cell is one function or class; the
heading above it gives the file and line numbers, so you can find it in the real file.

**Do not run these cells.** They are for reading; the real code runs as a package
(`python -m agrimon.extract`). If the code changes, rebuild this notebook with
`python notebooks/walkthrough/make_code_notebook.py`.

**Order** = the order the data flows:

1. settings (`configs/extraction.yaml`, `config.py`)
2. the entry point (`extract.py: main`), the table of contents
3. fields and labels (`fields.py`) → tiles (`tiles.py`) → pixel index (`pixel_index.py`) → `build_index`
4. the image list (`passes.py`)
5. read windows (`chunk_plan`) → downloading pixels (`sources.py`) → one image to rows (`extract_pass`)
6. the loop over all images (`run_tile_year`), plus small helpers
7. tests (worked examples of each function)
8. appendix: report and progress screen

To see what each step *produces*, open `pipeline_sample.ipynb` next to this one.""")

md("## `configs/extraction.yaml`\n\nAll settings. Everything the pipeline does is steered from here.")
md("```yaml\n" + (ROOT / "configs/extraction.yaml").read_text() + "```")
md("## `configs/extraction_sample.yaml`\n\nThe 8-field sample run: inherits everything above (`base:`) and narrows it down.")
md("```yaml\n" + (ROOT / "configs/extraction_sample.yaml").read_text() + "```")

add_file("src/agrimon/config.py", "Reads the YAML files (following `base:` chains) and fixes the map-projection database path.")

add_file("src/agrimon/extract.py",
         "The pipeline itself. Only `main` is shown here (the overview); the other parts of this file appear "
         "later, at the point in the data flow where they are used.", order=["main"])
# keep only main from extract.py here; the rest is added below in data-flow order
ex = pieces("src/agrimon/extract.py")
main_idx = [i for i, c in enumerate(cells) if c.cell_type == "code"][-len(ex):]
keep = {"main"}
drop = []
for i in main_idx:
    if not any(f"· {k} ·" in cells[i - 1].source for k in keep):
        drop += [i - 1, i]
cells[:] = [c for j, c in enumerate(cells) if j not in drop]

md("# Step 1 to 3: fields, tiles, pixel index")
add_file("src/agrimon/fields.py", "CSB rows → one outline per field (`field_outlines`) and one label row per field and year (`fields`).")
add_file("src/agrimon/tiles.py", "Which Sentinel-2 tile each field is read from (one tile per field, so no image is counted twice).")
add_file("src/agrimon/pixel_index.py", "Field outlines → every 10 m pixel whose centre is inside a field, with its row/col in the tile and its distance to the edge.")


def from_extract(names, intro):
    md(intro)
    for name, a, b, text in pieces("src/agrimon/extract.py"):
        if name in names:
            md(f"**`src/agrimon/extract.py` · {name} · lines {a}–{b}**")
            code(text)


from_extract({"module top", "write"}, "### `extract.py`: file header, imports, safe file writing\n\nThe module docstring lists every output file.")
from_extract({"build_index"}, "### `extract.py: build_index`\n\nRuns steps 1 to 3 and writes `tiles`, `field_outlines`, `fields` and `pixel_index`.")

md("# Step 4: the list of images")
add_file("src/agrimon/passes.py", "One row per satellite image (pass) of a tile and year; where a date was processed twice, the newest version is kept.")

md("# Step 5: reading pixels")
from_extract({"chunk_plan", "to_int16"}, "### `extract.py: chunk_plan`, `to_int16`\n\nGroups a tile's field pixels into read windows aligned to the 20 m grid; converts values to 16-bit integers safely.")
add_file("src/agrimon/sources.py", "Where the pixels come from. Both sources fill the same arrays; the run used `EarthEngine`.")
from_extract({"extract_pass"}, "### `extract.py: extract_pass`\n\nOne image → `pixel_store` rows (every in-field pixel with data) and `pass_fields` rows (valid and clear counts per field).")

md("# Step 6: running over all images")
from_extract({"run_tile_year", "net_bytes", "append_csv", "module-level code"}, "### `extract.py: run_tile_year`, helpers, and the last lines\n\nParallel, resumable, logged; failures are recorded and retried on the next run. The final `if __name__ == \"__main__\"` lines are what make `python -m agrimon.extract` start `main`.")

md("# Step 7: tests\n\nEach test is a small worked example: a made-up field or image, and the exact answer the code must give.")
add_file("tests/test_pipeline.py", "Run them with `python -m pytest -v`.")

md("# Appendix: status tools (they only read the output, never change it)")
add_file("src/agrimon/report.py", "`python -m agrimon.report`: a table of passes found / done / failed per tile and year.")
add_file("src/agrimon/progress.py", "`python -m agrimon.progress`: the live progress screen.")

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, NB)
print(f"wrote {NB.relative_to(ROOT)}: {len(cells)} cells")
