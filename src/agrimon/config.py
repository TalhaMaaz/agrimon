"""Load the YAML config and resolve paths against the repository root."""
import os
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]


def load(path="configs/extraction.yaml"):
    """Config as a dict; `csb_path` and `out_dir` become absolute Paths."""
    p = Path(path)
    p = p if p.is_absolute() else ROOT / p
    cfg = yaml.safe_load(open(p))
    if "base" in cfg:                    # a small config can inherit everything from the main one
        base = yaml.safe_load(open(p.parent / cfg.pop("base")))
        base.update(cfg)
        cfg = base
    for k in ("csb_path", "out_dir"):
        cfg[k] = ROOT / cfg[k]
    return cfg


def fix_proj():
    """rasterio and pyproj can disagree on the PROJ database inside conda; point both at the env's copy."""
    prefix = os.environ.get("CONDA_PREFIX")
    if prefix and (Path(prefix) / "share/proj").exists():
        os.environ.setdefault("PROJ_DATA", str(Path(prefix) / "share/proj"))
