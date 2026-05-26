SELECT
    toMonth(tpep_pickup_datetime)                   AS month,
    toDayOfWeek(tpep_pickup_datetime)               AS day_of_week,
    COUNT(*)                                        AS trip_count,
    ROUND(AVG(trip_distance), 2)                    AS avg_distance,
    ROUND(AVG(fare_amount), 2)                      AS avg_fare,
    ROUND(AVG(tip_amount), 2)                       AS avg_tip,
    ROUND(SUM(total_amount), 2)                     AS total_revenue,
    ROUND(AVG(dateDiff('second', tpep_pickup_datetime, tpep_dropoff_datetime) / 60), 2)
                                                    AS avg_duration_min
FROM trips
WHERE tpep_pickup_datetime >= '2024-01-01 00:00:00'
  AND tpep_pickup_datetime <  '2024-07-01 00:00:00'
  AND trip_distance > 0
  AND fare_amount > 0
GROUP BY month, day_of_week
ORDER BY month, day_of_week;
