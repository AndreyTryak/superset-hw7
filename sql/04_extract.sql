WITH trips AS ($dataset)
SELECT pickup_day, pickup_hour, borough, zone_name, pickup_zone_id, vendor,
       count(*) AS trips, sum(amount_cents) AS cents, sum(trip_distance) AS miles
FROM trips GROUP BY 1,2,3,4,5,6 ORDER BY 1,2,3,4,5,6
