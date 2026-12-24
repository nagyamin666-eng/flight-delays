# Flight Delays

Which flights will leave late, and can you tell 90 minutes ahead?

This project answers that with SQL and a machine learning model, using all 336,776 flights that were scheduled to leave New York's three main airports in 2013. A flight counts as late if it left 15 or more minutes late or was cancelled.

## What I found

**Delays build up through the day.** About 6% of flights scheduled between 5:00 and 6:00 are late, against 40% between 21:00 and 22:00.

![Share of late flights by hour](charts/late_by_hour.png)

**Late planes stay late.** Between 17:00 and 18:00, 65% of flights are late if the same plane's previous New York departure was late, against 30% if it was on time.

![Late flights by the plane's previous departure](charts/knock_on.png)

**Airline rankings depend on when airlines fly.** Endeavor Air is late more often than JetBlue (26% against 24%), but its flights leave later in the day on average. Compared with other flights in the same hours, the two are almost equal.

**The model finds the risky flights.** It was trained on January to September and tested on October to December. Of the tenth of flights it rated riskiest, 62% really were late. The average is 21%.

![Late flights by predicted risk](charts/risk_groups.png)

| Model | AUC, Aug to Sep | AUC, Oct to Dec |
| --- | ---: | ---: |
| Hour only (baseline) | 0.663 | 0.641 |
| Logistic regression | 0.736 | |
| Boosted trees | **0.756** | **0.749** |

AUC is the chance that the model gives a random late flight a higher risk than a random on-time flight. Guessing scores 0.5. I chose the model on August and September, so October to December stayed unseen until the end.

## Avoiding information from the future

It is easy to get a great score by accident, by giving the model facts nobody would have before the flight. Every column here was known 90 minutes before the start of the departure hour:

- The plane's previous flight only counts if its result was known by then.
- The airport's recent delays come from the hour that began three hours earlier.
- The weather is the reading from two hours earlier, not the weather at departure.

The rules are in [`sql/features.sql`](sql/features.sql), and [`tests/test_features.py`](tests/test_features.py) checks each one.

## Run it

You need Python. I tested it with version 3.13.

```
pip install -r requirements.txt
python load_data.py
python analyze.py
python model.py
python -m pytest
```

| File | What it does |
| --- | --- |
| `load_data.py` | Loads the data into SQLite and builds the `features` table |
| `sql/` | The queries, including window functions for each plane's previous flight |
| `analyze.py` | Runs the queries and draws the first two charts |
| `model.py` | Trains, compares and tests the models |
| `charts.py` | The shared chart style |

## Limits

- The data is from one city and one year, so the exact numbers won't hold elsewhere or today.
- It only has departures from New York, so it misses delays a plane picked up on its way back.
- 2,512 flights have no tail number and were left out of the results. All of them were cancelled, so the real share of late flights is 24.1% rather than 23.5%.

## Data

[nycflights13](https://github.com/tidyverse/nycflights13), released under CC0. The flight records come from the US Bureau of Transportation Statistics.

## License

[MIT](LICENSE)
