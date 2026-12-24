-- One row per flight, with only what was known 90 minutes before the start of
-- its departure hour. For a flight at 17:40 that means 15:30.
--
-- Times are in minutes since 1970, so they can be subtracted.
-- "late" means the flight left 15 or more minutes late, or was cancelled.

DROP TABLE IF EXISTS features;

CREATE TABLE features AS
WITH timed AS (
    SELECT *,
           unixepoch(time_hour) / 60          AS hour_start,
           unixepoch(time_hour) / 60 + minute AS scheduled,
           dep_delay IS NULL OR dep_delay >= 15 AS late
    FROM flights
),

-- The same plane's previous departure from New York.
with_previous AS (
    SELECT *,
           LAG(scheduled) OVER plane AS previous_scheduled,
           LAG(late)      OVER plane AS previous_late
    FROM timed
    WHERE tailnum IS NOT NULL
    WINDOW plane AS (PARTITION BY tailnum ORDER BY scheduled, id)
),

-- How each airport was doing, hour by hour.
airport_hours AS MATERIALIZED (
    SELECT origin, hour_start, avg(late) AS late_share
    FROM timed
    GROUP BY origin, hour_start
),

weather_hours AS MATERIALIZED (
    SELECT origin, unixepoch(time_hour) / 60 AS hour_start,
           temp, wind_speed, precip, visib
    FROM weather
)

SELECT f.id,
       f.origin,
       f.carrier,
       f.month,
       f.hour,
       strftime('%w', f.hour_start * 60, 'unixepoch', '-5 hours') AS weekday,
       f.distance,

       -- We only know whether the previous flight was late once 15 minutes have
       -- passed since its scheduled time. Flights over 18 hours ago don't count.
       CASE
           WHEN f.previous_scheduled + 15 > f.hour_start - 90 THEN 'none'
           WHEN f.previous_scheduled < f.scheduled - 18 * 60 THEN 'none'
           WHEN f.previous_late = 1 THEN 'late'
           WHEN f.previous_late = 0 THEN 'on time'
           ELSE 'none'
       END AS previous_flight,

       -- Flights scheduled in the hour that began 3 hours earlier. The last of
       -- them is 15 minutes overdue just before our 90 minute cut-off.
       airport.late_share AS airport_late_share,

       -- The weather reading from 2 hours earlier.
       weather.temp,
       weather.wind_speed,
       weather.precip,
       weather.visib,

       f.late
FROM with_previous AS f
LEFT JOIN airport_hours AS airport
       ON airport.origin = f.origin AND airport.hour_start = f.hour_start - 180
LEFT JOIN weather_hours AS weather
       ON weather.origin = f.origin AND weather.hour_start = f.hour_start - 120;
