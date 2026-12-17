WITH trips AS ($dataset)
SELECT borough, count(*) AS trips, sum(amount_cents) AS cents,
       round(avg(trip_distance),4) AS avg_distance
FROM trips GROUP BY borough ORDER BY trips DESC, borough;
WITH trips AS ($dataset)
SELECT pickup_zone_id, zone_name, borough, count(*) AS trips
FROM trips GROUP BY 1,2,3 ORDER BY trips DESC, pickup_zone_id LIMIT 10;
WITH trips AS ($dataset)
SELECT vendor, count(*) AS trips, sum(amount_cents) AS cents
FROM trips GROUP BY 1 ORDER BY 1;
WITH trips AS ($dataset)
SELECT pickup_hour, count(*) AS trips, sum(amount_cents) AS cents
FROM trips GROUP BY 1 ORDER BY 1;
SELECT pickup_day, trip_count, round(revenue*100)::bigint AS cents,
       round(avg_distance,6) AS avg_distance
FROM team22.team22_daily ORDER BY pickup_day;
