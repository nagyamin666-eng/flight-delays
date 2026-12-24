"""Checks the features table, mainly that it never uses information from the future."""

import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from load_data import build_features


def flight(time, delay, tailnum="N1", origin="JFK"):
    """A flight on 10 January 2013. `time` is New York time, such as "17:40"."""
    hour, minute = map(int, time.split(":"))
    time_hour = pd.Timestamp("2013-01-10") + pd.Timedelta(hours=hour + 5)  # In UTC.
    return {
        "origin": origin, "dest": "LAX", "carrier": "AA", "tailnum": tailnum, "flight": 1,
        "distance": 100, "month": 1, "hour": hour, "minute": minute, "dep_delay": delay,
        "time_hour": time_hour.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def features(*flights, weather=()):
    connection = sqlite3.connect(":memory:")
    pd.DataFrame(flights).to_sql("flights", connection, index_label="id")
    columns = ["origin", "time_hour", "temp", "wind_speed", "precip", "visib"]
    pd.DataFrame(weather, columns=columns).to_sql("weather", connection, index=False)
    build_features(connection)
    return pd.read_sql("SELECT * FROM features ORDER BY id", connection)


@pytest.mark.parametrize("delay, late", [(14, 0), (15, 1), (-5, 0), (None, 1)])
def test_late_means_15_minutes_or_cancelled(delay, late):
    assert features(flight("09:00", delay), flight("10:00", 0, "N2"))["late"][0] == late


@pytest.mark.parametrize("delay, expected", [(40, "late"), (0, "on time")])
def test_previous_flight_of_the_same_plane(delay, expected):
    result = features(flight("08:00", delay), flight("17:40", 0), flight("17:40", 0, "N2"))
    assert list(result["previous_flight"]) == ["none", expected, "none"]


def test_previous_flight_is_ignored_when_too_recent():
    # At 15:30, the cut-off for a 17:40 flight, only the 15:15 result is known.
    assert features(flight("15:15", 40), flight("17:40", 0))["previous_flight"][1] == "late"
    assert features(flight("15:16", 40), flight("17:40", 0))["previous_flight"][1] == "none"


def test_airport_share_uses_the_hour_that_began_three_hours_earlier():
    result = features(
        flight("14:10", 60, "N1"), flight("14:50", 0, "N2"),   # Counted.
        flight("15:00", 60, "N3"), flight("14:20", 60, "N4", origin="LGA"),  # Not counted.
        flight("17:40", 0, "N5"),
    )
    assert result["airport_late_share"][4] == 0.5


def test_weather_is_from_two_hours_earlier():
    weather = [("JFK", f"2013-01-10T{hour + 5}:00:00Z", hour, 0, 0, 10) for hour in (14, 15, 16, 17)]
    assert features(flight("17:40", 0), weather=weather)["temp"][0] == 15


def test_weekday_uses_new_york_time():
    # 21:00 on Thursday in New York is already Friday in UTC.
    assert features(flight("21:00", 0))["weekday"][0] == "4"
