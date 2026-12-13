"""Unit tests for label purity (no network)."""
import numpy as np
import pandas as pd

from agrimon import purity as PU

CLASSES = {"sugarcane": [45], "soybeans": [5]}


def make(codes_f1, codes_f2, edge_f1):
    """Two fields in one year: field 1 labelled sugarcane (45), field 2 'other' (CDL 190, woody wetlands)."""
    n1, n2 = len(codes_f1), len(codes_f2)
    pix = pd.DataFrame({"pixel_id": np.arange(n1 + n2), "field_id": [1] * n1 + [2] * n2,
                        "metres_from_edge": list(edge_f1) + [30] * n2})
    codes = pd.DataFrame({"pixel_id": pix.pixel_id, "year": np.int16(2023),
                          "cdl_code": np.array(list(codes_f1) + list(codes_f2), dtype="uint8")})
    labels = pd.DataFrame({"field_id": [1, 2], "year": np.int16(2023), "crop_code": np.int16([45, 190]),
                           "crop_class": ["sugarcane", "other"]})
    return pix, codes, labels


def test_purity_all_and_inner():
    # field 1: 8 cane pixels and 2 soybean pixels; both soybean pixels sit on the edge (5 m)
    pix, codes, labels = make([45] * 8 + [5] * 2, [190] * 4, [25] * 8 + [5] * 2)
    t = PU.purity_table(pix, codes, labels, CLASSES).set_index("field_id")
    assert t.loc[1, "n_pixels"] == 10 and t.loc[1, "n_inner"] == 8
    assert t.loc[1, "purity_code"] == 0.8 and t.loc[1, "purity_class"] == 0.8
    assert t.loc[1, "purity_code_inner"] == 1.0        # the mixed pixels were all at the edge
    assert t.loc[1, "cdl_majority_code"] == 45 and t.loc[1, "cdl_majority_share"] == 0.8


def test_other_class_is_lenient_but_code_is_strict():
    # field 2 is 'other' (190); half its pixels are open water (111), also 'other'
    pix, codes, labels = make([45] * 4, [190, 190, 111, 111], [25] * 4)
    t = PU.purity_table(pix, codes, labels, CLASSES).set_index("field_id")
    assert t.loc[2, "purity_code"] == 0.5
    assert t.loc[2, "purity_class"] == 1.0


def test_field_without_inner_pixels_has_nan_inner_purity():
    pix, codes, labels = make([45] * 3, [190] * 2, [5, 8, 12])
    t = PU.purity_table(pix, codes, labels, CLASSES).set_index("field_id")
    assert t.loc[1, "n_inner"] == 0 and np.isnan(t.loc[1, "purity_code_inner"])
    assert t.loc[1, "purity_code"] == 1.0

