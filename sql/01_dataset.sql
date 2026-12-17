SELECT t.pickup_day, extract(hour FROM t.pickup_at)::integer AS pickup_hour,
       t.vendor_id::text AS vendor, t.pickup_zone_id,
       coalesce(nullif(trim(z.borough), ''), 'Unknown') AS borough,
       coalesce(nullif(trim(z.zone), ''), 'Unknown') AS zone_name,
       t.trip_distance, t.amount_cents, t.amount_cents / 100.0 AS amount_usd
FROM team22.team22_taxi t
LEFT JOIN public.taxi_zones z ON t.pickup_zone_id = z.location_id
