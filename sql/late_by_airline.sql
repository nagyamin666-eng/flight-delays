-- Airlines ranked by how often they were late. "vs_same_hour" compares each
-- flight with the average for its hour, because some airlines fly mostly in the
-- evening, when everyone is late.
WITH hourly AS (
    SELECT hour, avg(late) AS hour_average FROM features GROUP BY hour
)
SELECT airlines.name                                       AS airline,
       count(*)                                            AS flights,
       round(100.0 * avg(late), 1)                         AS late_percent,
       round(100.0 * avg(late - hour_average), 1)          AS vs_same_hour,
       rank() OVER (ORDER BY avg(late) DESC)               AS late_rank,
       rank() OVER (ORDER BY avg(late - hour_average) DESC) AS adjusted_rank
FROM features
JOIN hourly USING (hour)
JOIN airlines USING (carrier)
GROUP BY carrier
HAVING count(*) >= 1000
ORDER BY late_percent DESC;
