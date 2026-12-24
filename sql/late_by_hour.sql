-- Share of flights that were late, by scheduled hour.
SELECT hour, count(*) AS flights, 100.0 * avg(late) AS late_percent
FROM features
GROUP BY hour
HAVING count(*) >= 100
ORDER BY hour;
