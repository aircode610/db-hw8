SELECT
    EXTRACT(MONTH FROM tpep_pickup_datetime)::INT   AS month,
    EXTRACT(DOW FROM tpep_pickup_datetime)::INT     AS day_of_week,
    COUNT(*)                                        AS trip_count,
    ROUND(AVG(trip_distance)::NUMERIC, 2)           AS avg_distance,
    ROUND(AVG(fare_amount)::NUMERIC, 2)             AS avg_fare,
    ROUND(AVG(tip_amount)::NUMERIC, 2)              AS avg_tip,
    ROUND(SUM(total_amount)::NUMERIC, 2)            AS total_revenue,
    ROUND(AVG(EXTRACT(EPOCH FROM (tpep_dropoff_datetime - tpep_pickup_datetime)) / 60)::NUMERIC, 2)
                                                    AS avg_duration_min
FROM trips
WHERE tpep_pickup_datetime >= '2024-01-01'
  AND tpep_pickup_datetime <  '2024-07-01'
  AND trip_distance > 0
  AND fare_amount > 0
GROUP BY month, day_of_week
ORDER BY month, day_of_week;
