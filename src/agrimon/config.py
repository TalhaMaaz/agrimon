"""Load the YAML config and resolve paths against the repository root."""
import os
import sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]


def _read(p):
    """YAML at path p; a `base:` key (relative to p's folder) is read first and overridden, recursively."""
    cfg = yaml.safe_load(open(p))
    if "base" in cfg:
        base = _read(p.parent / cfg.pop("base"))
        base.update(cfg)
        cfg = base
    return cfg


def load(path="configs/extraction.yaml"):
    """Config as a dict; `csb_path` and `out_dir` become absolute Paths."""
    p = Path(path)
    cfg = _read(p if p.is_absolute() else ROOT / p)
    for k in ("csb_path", "out_dir"):
        cfg[k] = ROOT / cfg[k]
    return cfg


def fix_proj():
    """rasterio and pyproj can disagree on the PROJ database inside conda; point both at the env's copy."""
    # sys.prefix is the environment Python runs from, also when conda was never "activated" (nohup runs)
    proj = Path(os.environ.get("CONDA_PREFIX") or sys.prefix) / "share/proj"
    if proj.exists():
        os.environ.setdefault("PROJ_DATA", str(proj))
