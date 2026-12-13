"""Unit tests for the Module A loader (no network, tiny made-up tables)."""
import duckdb
import numpy as np
import pandas as pd

from agrimon import loader as L


def test_edge_limit_with_fallback():
    pix = pd.DataFrame({"field_id": [1, 1, 2, 2, 3], "metres_from_edge": [5, 25, 5, 12, 4], "pixel_id": range(5),
                        "tile_group": "T"})
    assert L.edge_limit(pix, 20, 10).to_dict() == {1: 20, 2: 10, 3: 0}
    assert L.selected_pixels(pix, 20, 10).pixel_id.tolist() == [1, 3, 4]


def test_dates_sql_filters_clouds_bad_values_and_dropped_images(tmp_path):
    rows = []
    for pid, cc, b in [(1, 4, 100), (2, 4, 300), (3, 9, 5000), (4, 4, 0), (5, 4, 12000)]:
        rows.append({"pass_id": "A", "pixel_id": pid, **{x: b for x in L.BANDS}, "cloud_class": cc})
    rows.append({"pass_id": "BAD", "pixel_id": 1, **{x: 100 for x in L.BANDS}, "cloud_class": 4})
    f = tmp_path / "p.parquet"
    pd.DataFrame(rows).astype({x: "int16" for x in L.BANDS} | {"cloud_class": "uint8"}).to_parquet(f)
    con = duckdb.connect()
    con.register("sel", pd.DataFrame({"pixel_id": [1, 2, 3, 4, 5], "field_id": [7] * 5}))
    d = con.execute(L.dates_sql([str(f)], ["BAD"], [4, 5, 6, 7], 10000)).df()
    # pixel 3 is cloud, 4 has a zero, 5 is above 10000, image BAD is dropped: median of 100 and 300
    assert len(d) == 1 and d.n_pixels_used[0] == 2 and d.B04[0] == 200


def test_slots_jan_and_mar_windows():
    dates = pd.Series(pd.to_datetime(["2023-01-01", "2023-01-10", "2023-01-11", "2023-12-31", "2024-12-31",
                                      "2024-02-15", "2024-03-01"]))
    season, slot = L.slot_of(dates, 10, "jan")
    assert list(slot[:5]) == [0, 0, 1, 36, 36] and list(season[:2]) == [2023, 2023]
    season, slot = L.slot_of(dates, 5, "mar")
    assert list(season[5:]) == [2023, 2024] and slot[6] == 0 and slot[5] == 70   # 15 Feb 2024 is day 351 of the 2023 season
    assert L.n_slots(10) == 37 and L.n_slots(5) == 73


def test_to_slots_median_fill_and_mask():
    fd = pd.DataFrame({"field_id": 1, "season": 2023, "slot": [0, 0, 4],
                       **{f: [0.2, 0.4, 0.7] for f in L.FEATURES}})
    t = L.to_slots(fd, 10, "fill")
    assert np.isclose(t.NDVI_s01[0], 0.3)               # two dates in slot 1: median
    assert np.isclose(t.NDVI_s03[0], 0.5)               # halfway between 0.3 (slot 1) and 0.7 (slot 5)
    assert np.isclose(t.NDVI_s37[0], 0.7)               # after the last real slot: nearest value
    assert t.real_s01[0] == 1 and t.real_s03[0] == 0 and t.n_real[0] == 2
    t = L.to_slots(fd, 10, "nan")
    assert np.isnan(t.NDVI_s03[0]) and t.n_real[0] == 2


def test_switch_flags():
    lab = pd.DataFrame({"field_id": 1, "year": np.int16([2018, 2019, 2020, 2021]),
                        "crop_class": ["sugarcane", "fallow", "sugarcane", "soybeans"]})
    f = L.switch_flags(lab).set_index("year")
    assert f.one_year_switch.tolist() == [False, True, False, False]
    assert f.short_cane_run.tolist() == [False, False, True, False]


def test_phenology_and_time_features():
    from agrimon import features as FT
    # one cane-like season: NDVI 0.2, rising to 0.8 from slot 10 to slot 30, then dropping to 0.25
    ndvi = np.r_[np.full(9, 0.2), np.full(21, 0.8), np.full(7, 0.25)].astype("float32")
    t = pd.DataFrame({f"{f}_s{s + 1:02d}": (ndvi if f == "NDVI" else np.full(37, 1000.0))[s:s + 1]
                      for f in L.FEATURES for s in range(37)})
    p = FT.phenology(t).iloc[0]
    assert p.ph_greenup_slot == 10 and p.ph_senescence_slot == 30 and p.ph_season_length == 21
    assert p.ph_slots_above_06 == 21 and p.ph_peak_value == np.float32(0.8)
    tf = FT.time_features(t).iloc[0]
    assert np.isclose(tf.tf_NDVI_maxdrop, -0.55) and tf.tf_NDVI_maxdrop_slot == 31
    assert np.isclose(tf.tf_NDVI_area_above_03, 21 * 0.5) and tf.tf_peak_swir1_nir == 1.0
    assert FT.slot_month(37, 10)[0] == 1 and FT.slot_month(37, 10)[36] == 12


def test_fill_linear_matches_numpy_interp():
    rng = np.random.default_rng(1)
    v = rng.random((200, 37)).astype("float32")
    v[rng.random(v.shape) < 0.6] = np.nan
    v[0] = np.nan                                         # a row with no real value stays empty
    got = L.fill_linear(v.copy())
    x = np.arange(37)
    for i in range(1, 200):
        ok = ~np.isnan(v[i])
        if ok.any():
            assert np.allclose(got[i], np.interp(x, x[ok], v[i, ok]), atol=1e-6)
    assert np.isnan(got[0]).all()


def test_sample_pixels_caps_per_field():
    from agrimon import pixels as PX
    pix = pd.DataFrame({"pixel_id": range(30), "field_id": [1] * 25 + [2] * 5, "metres_from_edge": [25] * 30,
                        "tile_group": "T"})
    s = PX.sample_pixels(pix, 20, 10, n=20)
    assert s.groupby("field_id").size().to_dict() == {1: 20, 2: 5}
    assert s.equals(PX.sample_pixels(pix, 20, 10, n=20))       # same seed, same pixels
