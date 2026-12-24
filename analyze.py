"""Runs the SQL queries, prints the results and draws the first two charts."""

import sqlite3

import pandas as pd

from charts import BLUE, ORANGE, new_chart, save
from load_data import DB_FILE, SQL_DIR


def query(connection, name):
    return pd.read_sql((SQL_DIR / f"{name}.sql").read_text(), connection)


def label_hours(axis):
    axis.set_xticks(range(5, 24, 2), [f"{hour}:00" for hour in range(5, 24, 2)])
    axis.set_xlabel("Scheduled departure hour")


def draw_by_hour(data):
    figure, axis = new_chart("Delays build up through the day",
                             "Flights late or cancelled, by scheduled hour")
    axis.bar(data["hour"], data["late_percent"], width=0.6, color=BLUE)
    for row in [data.loc[data["late_percent"].idxmin()], data.loc[data["late_percent"].idxmax()]]:
        axis.annotate(f"{row['late_percent']:.0f}%", (row["hour"], row["late_percent"]),
                      xytext=(0, 4), textcoords="offset points", ha="center")
    label_hours(axis)
    save(figure, "late_by_hour.png")


def draw_knock_on(data):
    figure, axis = new_chart("A plane that left late earlier tends to be late again",
                             "Flights late or cancelled, by the same plane's previous New York departure")
    for status, color in [("late", ORANGE), ("on time", BLUE)]:
        line = data[data["previous_flight"] == status]
        axis.plot(line["hour"], line["late_percent"], color=color, linewidth=2)
        axis.annotate(f"Previous flight {status}",
                      (line["hour"].iloc[-1], line["late_percent"].iloc[-1]),
                      xytext=(8, 0), textcoords="offset points", va="center")
    label_hours(axis)
    save(figure, "knock_on.png")


def main():
    connection = sqlite3.connect(DB_FILE)
    by_hour = query(connection, "late_by_hour")
    knock_on = query(connection, "knock_on")
    by_airline = query(connection, "late_by_airline")
    connection.close()

    for title, table in [("Late by hour", by_hour), ("Knock-on delays", knock_on),
                         ("Late by airline", by_airline)]:
        print(f"\n{title}\n{table.round(1).to_string(index=False)}")

    draw_by_hour(by_hour)
    draw_knock_on(knock_on)


if __name__ == "__main__":
    main()
