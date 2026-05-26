CREATE TABLE IF NOT EXISTS trips (
    vendorid              INT,
    tpep_pickup_datetime  TIMESTAMP,
    tpep_dropoff_datetime TIMESTAMP,
    passenger_count       FLOAT,
    trip_distance         FLOAT,
    ratecodeid            FLOAT,
    store_and_fwd_flag    TEXT,
    pulocationid          INT,
    dolocationid          INT,
    payment_type          INT,
    fare_amount           FLOAT,
    extra                 FLOAT,
    mta_tax               FLOAT,
    tip_amount            FLOAT,
    tolls_amount          FLOAT,
    improvement_surcharge FLOAT,
    total_amount          FLOAT,
    congestion_surcharge  FLOAT,
    airport_fee           FLOAT
);

CREATE INDEX IF NOT EXISTS idx_pickup_dt ON trips (tpep_pickup_datetime);
CREATE INDEX IF NOT EXISTS idx_pulocation ON trips (pulocationid);
