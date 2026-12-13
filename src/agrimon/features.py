"""Engineered features from the filled slot table (experiment protocol, section 2.2 and the ablation in 4).

Input: the loader's wide table with gaps='fill' (every <feature>_sNN present). Two groups:

- phenology(t): the 5 NDVI measures the phenology-rule baseline uses (a depth-3 decision tree on them).
- time_features(t): the extra columns for the time-feature ablation (Random Forest / LightGBM on raw slots
  against raw slots + these): slot-to-slot changes and the largest drop of the three indices, phenology,
  whole-year statistics of all 13 series, monthly means, and band ratios at the NDVI peak.

Data-quality measures (real-slot count, clear share) are deliberately not here: they describe clouds,
orbits and years rather than crops (protocol 2.2), so they are kept for error analysis only.
"""
import numpy as np
import pandas as pd

from agrimon.loader import FEATURES, INDICES

GREEN = 0.5          # NDVI level for green-up and senescence (protocol 2.2)
LUSH = 0.6           # NDVI level for "slots above 0.6" (phenology rule)
BARE = 0.3           # NDVI of roughly bare soil; area above it measures how much green a season had


def series(t, feature):
    """(rows x slots) float array of one feature, slots in order."""
    cols = sorted(c for c in t.columns if c.startswith(f"{feature}_s"))
    return t[cols].to_numpy("float32")


def _first_last(mask):
    """Index of the first and last True per row; -1 where a row has none."""
    any_ = mask.any(1)
    first = np.where(any_, mask.argmax(1), -1)
    last = np.where(any_, mask.shape[1] - 1 - mask[:, ::-1].argmax(1), -1)
    return first, last


def phenology(t):
    """Per row: slots with NDVI > 0.6, peak slot and value, first and last slot with NDVI >= 0.5, and the
    season length between them (0 if NDVI never reaches 0.5). Slots are numbered from 1; -1 = never."""
    v = series(t, "NDVI")
    first, last = _first_last(v >= GREEN)
    return pd.DataFrame({
        "ph_slots_above_06": (v > LUSH).sum(1).astype("int16"),
        "ph_peak_slot": (v.argmax(1) + 1).astype("int16"),
        "ph_peak_value": v.max(1),
        "ph_greenup_slot": np.where(first >= 0, first + 1, -1).astype("int16"),
        "ph_senescence_slot": np.where(last >= 0, last + 1, -1).astype("int16"),
        "ph_season_length": np.where(first >= 0, last - first + 1, 0).astype("int16"),
    }, index=t.index)


def slot_month(n_slots, slot_days):
    """Month (1-12) of each slot's middle day in a January-December season (non-leap year)."""
    mid = np.minimum(np.arange(n_slots) * slot_days + slot_days // 2, 364)
    return (pd.Timestamp("2023-01-01") + pd.to_timedelta(mid, unit="D")).month.values


def time_features(t, slot_days=10):
    """The time-feature block for the ablation (about 370 columns, float32)."""
    out = {}
    for f in INDICES:
        v = series(t, f)
        d = np.diff(v, axis=1)
        for s in range(d.shape[1]):
            out[f"tf_{f}_d{s + 2:02d}"] = d[:, s]                 # change into slot s + 2
        out[f"tf_{f}_maxdrop"] = d.min(1)
        out[f"tf_{f}_maxdrop_slot"] = (d.argmin(1) + 2).astype("float32")
    months = slot_month(len(series(t, "NDVI")[0]), slot_days)
    for f in FEATURES:
        v = series(t, f)
        out[f"tf_{f}_mean"], out[f"tf_{f}_max"], out[f"tf_{f}_std"] = v.mean(1), v.max(1), v.std(1)
        for q in (10, 50, 90):
            out[f"tf_{f}_p{q}"] = np.percentile(v, q, axis=1)
        for m in range(1, 13):
            out[f"tf_{f}_m{m:02d}"] = v[:, months == m].mean(1)
    ndvi = series(t, "NDVI")
    out["tf_NDVI_area_above_03"] = np.clip(ndvi - BARE, 0, None).sum(1)
    peak = ndvi.argmax(1)
    at = {f: series(t, f)[np.arange(len(t)), peak] for f in ("B05", "B08", "B8A", "B11", "B12", "NDRE", "NDWI")}
    out["tf_peak_swir1_nir"] = at["B11"] / at["B08"]
    out["tf_peak_swir2_nir"] = at["B12"] / at["B08"]
    out["tf_peak_re_ratio"] = at["B05"] / at["B8A"]
    out["tf_peak_NDRE"], out["tf_peak_NDWI"] = at["NDRE"], at["NDWI"]
    tf = pd.DataFrame({k: np.asarray(v, dtype="float32") for k, v in out.items()}, index=t.index)
    return pd.concat([tf, phenology(t).astype("float32")], axis=1)
