"""Builds flights.db, a SQLite database with the flights, weather and airlines tables."""

import sqlite3
from importlib.metadata import distribution
from pathlib import Path

import pandas as pd

DB_FILE = Path(__file__).parent / "flights.db"
SQL_DIR = Path(__file__).parent / "sql"

FLIGHT_COLUMNS = [
    "origin", "dest", "carrier", "tailnum", "flight", "distance",
    "month", "hour", "minute", "dep_delay", "time_hour",
]
WEATHER_COLUMNS = ["origin", "time_hour", "temp", "wind_speed", "precip", "visib"]


def read_dataset(name):
    # The nycflights13 package can't be imported with recent versions of
    # setuptools, so read the data files inside it directly.
    path = distribution("nycflights13").locate_file(f"nycflights13/data/{name}")
    return pd.read_csv(path)


def build_features(connection):
    """Creates the features table from the raw tables."""
    connection.executescript((SQL_DIR / "features.sql").read_text())


def main():
    DB_FILE.unlink(missing_ok=True)
    connection = sqlite3.connect(DB_FILE)

    flights = read_dataset("flights.csv.zip")[FLIGHT_COLUMNS]
    flights.to_sql("flights", connection, index_label="id")
    read_dataset("weather.csv")[WEATHER_COLUMNS].to_sql("weather", connection, index=False)
    read_dataset("airlines.csv").to_sql("airlines", connection, index=False)

    build_features(connection)
    connection.commit()

    for table in ["flights", "weather", "airlines", "features"]:
        count = connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        print(f"{table}: {count:,} rows")
    connection.close()


if __name__ == "__main__":
    main()
