# HW8 — Row-Oriented vs Column-Oriented Database Comparison

Comparing **PostgreSQL** (row-oriented) and **ClickHouse** (column-oriented) on an analytical query over NYC Yellow Taxi trip data (January–June 2024).

## Dataset

**Source**: [NYC TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)

Yellow taxi trip records, January to June 2024 — approximately 20M+ rows, 19 columns including timestamps, locations, fares, tips, distances, and trip durations.

## Setup

### Prerequisites

- Docker and Docker Compose
- Python 3 with `pandas` and `pyarrow` (`pip install pandas pyarrow`)
- `curl`

### Steps

```bash
# 1. Start databases
docker compose up -d

# 2. Download data, convert, create tables, import
#    (downloads ~300MB of parquet, converts to CSV, imports into both DBs)
bash setup.sh

# 3. Verify everything is set up correctly
python3 test.py

# 4. Run the benchmark
python3 benchmark.py
```

## Table Schemas

**PostgreSQL** — standard row-oriented table with B-tree indexes on `tpep_pickup_datetime` and `pulocationid`:

```sql
CREATE TABLE trips (
    vendorid INT, tpep_pickup_datetime TIMESTAMP, tpep_dropoff_datetime TIMESTAMP,
    passenger_count FLOAT, trip_distance FLOAT, ratecodeid FLOAT,
    store_and_fwd_flag TEXT, pulocationid INT, dolocationid INT, payment_type INT,
    fare_amount FLOAT, extra FLOAT, mta_tax FLOAT, tip_amount FLOAT,
    tolls_amount FLOAT, improvement_surcharge FLOAT, total_amount FLOAT,
    congestion_surcharge FLOAT, airport_fee FLOAT
);
CREATE INDEX idx_pickup_dt ON trips (tpep_pickup_datetime);
CREATE INDEX idx_pulocation ON trips (pulocationid);
```

**ClickHouse** — MergeTree engine sorted by `(month, PULocationID)` for efficient analytical scans:

```sql
CREATE TABLE trips ( ... )
ENGINE = MergeTree
ORDER BY (toYYYYMM(tpep_pickup_datetime), PULocationID);
```

## Analytical Query

**Question**: How do taxi trip patterns (distance, fare, tip, duration) vary by month and day of week?

Both databases run logically the same query — aggregate trip metrics grouped by month and day of week, filtering for valid trips (positive distance and fare) in the first half of 2024.

**PostgreSQL version:**
```sql
SELECT
    EXTRACT(MONTH FROM tpep_pickup_datetime)::INT AS month,
    EXTRACT(DOW FROM tpep_pickup_datetime)::INT   AS day_of_week,
    COUNT(*)                                       AS trip_count,
    ROUND(AVG(trip_distance)::NUMERIC, 2)          AS avg_distance,
    ROUND(AVG(fare_amount)::NUMERIC, 2)            AS avg_fare,
    ROUND(AVG(tip_amount)::NUMERIC, 2)             AS avg_tip,
    ROUND(SUM(total_amount)::NUMERIC, 2)           AS total_revenue,
    ROUND(AVG(EXTRACT(EPOCH FROM (tpep_dropoff_datetime - tpep_pickup_datetime)) / 60)::NUMERIC, 2)
                                                   AS avg_duration_min
FROM trips
WHERE tpep_pickup_datetime >= '2024-01-01'
  AND tpep_pickup_datetime <  '2024-07-01'
  AND trip_distance > 0 AND fare_amount > 0
GROUP BY month, day_of_week
ORDER BY month, day_of_week;
```

**ClickHouse version** (same logic, different syntax):
```sql
SELECT
    toMonth(tpep_pickup_datetime) AS month,
    toDayOfWeek(tpep_pickup_datetime) AS day_of_week,
    COUNT(*) AS trip_count,
    ROUND(AVG(trip_distance), 2) AS avg_distance,
    ROUND(AVG(fare_amount), 2)   AS avg_fare,
    ROUND(AVG(tip_amount), 2)    AS avg_tip,
    ROUND(SUM(total_amount), 2)  AS total_revenue,
    ROUND(AVG(dateDiff('second', tpep_pickup_datetime, tpep_dropoff_datetime) / 60), 2)
                                 AS avg_duration_min
FROM trips
WHERE tpep_pickup_datetime >= '2024-01-01 00:00:00'
  AND tpep_pickup_datetime <  '2024-07-01 00:00:00'
  AND trip_distance > 0 AND fare_amount > 0
GROUP BY month, day_of_week
ORDER BY month, day_of_week;
```

## Results

| Metric | PostgreSQL | ClickHouse |
|--------|-----------|-----------|
| Execution Time | 9,265 ms | 367 ms |
| Speedup | — | **25.2x faster** |
| Rows scanned | ~19M | ~19M |
| Result rows | 42 | 42 |

Both queries return the same 42 rows (6 months x 7 days), with matching values (minor rounding differences due to float precision).

Note: ClickHouse uses ISO day-of-week (1=Monday ... 7=Sunday) while PostgreSQL uses 0=Sunday ... 6=Saturday, so the `day_of_week` numbering differs but the data matches.

## Explanation

### Why is ClickHouse so much faster?

**1. Column selectivity.** The query only touches 6 out of 19 columns (pickup/dropoff time, distance, fare, tip, total). ClickHouse reads *only those 6 columns* from disk. PostgreSQL reads *entire rows* (all 19 columns) because it stores data row-by-row — it must load every column even if the query doesn't need it.

**2. Compression.** Columnar storage compresses far better because adjacent values in a column are of the same type and often similar in magnitude. ClickHouse achieves 5–10x compression on numeric columns. This means less data read from disk, less I/O, faster scans.

**3. Sort key optimization.** The ClickHouse MergeTree is sorted by `(month, PULocationID)`. Since our query groups by month, ClickHouse can skip large chunks of data and aggregate in sorted order. PostgreSQL's B-tree indexes on individual columns provide little benefit for this wide-range analytical scan.

**4. Vectorized execution.** ClickHouse processes data in batches (vectors) of thousands of values at once, enabling SIMD CPU instructions. PostgreSQL processes one row at a time (tuple-at-a-time), which has higher per-row overhead.

**5. Built for analytics.** ClickHouse is an OLAP database designed for exactly this type of query — scanning millions of rows, aggregating, grouping. PostgreSQL is an OLTP database optimized for transactional workloads (single-row inserts, updates, point lookups).

### When PostgreSQL wins

PostgreSQL is better for transactional workloads: inserting individual rows, updating specific records, enforcing foreign keys, ACID transactions. ClickHouse does not support UPDATE/DELETE efficiently and has no transaction support — it's append-optimized.

## Cleanup

```bash
docker compose down -v   # stops containers and removes data volumes
rm -rf data/             # removes downloaded files
```
