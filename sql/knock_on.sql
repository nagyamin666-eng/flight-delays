-- Does a late plane stay late? Compares flights by how the same plane's
-- previous departure went, hour by hour so that time of day can't explain it.
SELECT hour, previous_flight, count(*) AS flights, 100.0 * avg(late) AS late_percent
FROM features
WHERE previous_flight <> 'none'
GROUP BY hour, previous_flight
HAVING count(*) >= 100
ORDER BY hour, previous_flight;
