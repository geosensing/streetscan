"""Check the reported samples and contrasts against their inputs."""

import pandas as pd
import pytest

from streetscan.config import TABLE_DIR
from streetscan.sources import read_raw


def test_air_uses_field_readings_and_co2_quality_flag():
    estimates = pd.read_csv(TABLE_DIR / "estimates.csv")
    air = estimates.query("application == 'air'").set_index("outcome")
    assert air.loc["pm25", ["n", "n_clusters"]].tolist() == [97, 4]
    assert air.loc["co2", ["n", "n_clusters"]].tolist() == [96, 4]
    raw = read_raw("air_readings.csv")
    field = raw.loc[raw["field_reading"]]
    assert len(raw) == 98
    assert len(field) == 97
    assert field["captured_at"].str[:10].nunique() == 4
    assert air.loc["pm25", "estimate"] == pytest.approx(field["pm25"].mean())
    gas = field.loc[field["co2_qc_pass"]]
    assert air.loc["co2", "estimate"] == pytest.approx(gas["co2"].mean())


def test_video_shift_compares_the_two_reported_estimates():
    estimates = pd.read_csv(TABLE_DIR / "estimates.csv")
    video = estimates.query("application == 'gopro' and outcome == 'women_share'")
    values = video.pivot(index="city", columns="estimator", values="estimate")
    shift = values["road network minus per minute"]
    expected = values["road network"] - values["per minute of riding"]
    pd.testing.assert_series_equal(shift, expected, check_names=False, atol=1e-9)
    # Independent resampling of 11 day totals, including 51 off-frame images
    # in Mumbai's per-minute estimate.
    row = video.query(
        "city == 'mumbai' and estimator == 'road network minus per minute'"
    )
    assert row.iloc[0][["conf_low", "conf_high"]].tolist() == pytest.approx(
        [0.00142645, 0.01876624], abs=1e-8
    )
