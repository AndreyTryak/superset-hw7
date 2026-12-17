SELECT current_user, current_database(), version(),
       pg_get_table_distributedby('team22.team22_taxi'::regclass) AS fact_key,
       pg_get_table_distributedby('public.taxi_zones'::regclass) AS zone_key,
       pg_total_relation_size('team22.team22_taxi') AS fact_bytes,
       pg_total_relation_size('team22.team22_daily') AS daily_bytes;
WITH counts AS (
  SELECT gp_segment_id AS seg, count(*) AS n FROM team22.team22_taxi GROUP BY 1
)
SELECT s.content AS segment, coalesce(c.n,0) AS trips
FROM gp_segment_configuration s LEFT JOIN counts c ON c.seg=s.content
WHERE s.role='p' AND s.content>=0 ORDER BY 1;
SELECT count(*) AS trips, sum(amount_cents) AS cents,
       round(avg(trip_distance),6) AS avg_distance,
       count(DISTINCT pickup_zone_id) AS zones,
       count(*) FILTER (WHERE amount_cents<0) AS negatives,
       count(*) FILTER (WHERE pickup_day < DATE '2024-01-01'
                         OR pickup_day >= DATE '2024-02-01') AS outside_jan
FROM team22.team22_taxi;
SELECT count(*) AS matches, count(*) FILTER (WHERE z.location_id IS NULL) AS missing
FROM team22.team22_taxi t LEFT JOIN public.taxi_zones z ON t.pickup_zone_id=z.location_id;
WITH expected AS (
 SELECT pickup_day, count(*) AS trip_count, sum(amount_cents)/100.0 AS revenue,
        avg(trip_distance) AS avg_distance FROM team22.team22_taxi GROUP BY 1
), actual AS (SELECT pickup_day,trip_count,revenue,avg_distance FROM team22.team22_daily)
SELECT count(*) AS differences FROM (
  (SELECT * FROM expected EXCEPT ALL SELECT * FROM actual)
  UNION ALL
  (SELECT * FROM actual EXCEPT ALL SELECT * FROM expected)
) delta;
