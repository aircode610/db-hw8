#!/usr/bin/env bash
# setup.sh - Download data, convert, create tables, and import into both databases.
# Usage: bash setup.sh

set -e
cd "$(dirname "$0")"

MONTHS="01 02 03 04 05 06"
YEAR=2024
BASE_URL="https://d37ci6vzurychx.cloudfront.net/trip-data"

# ── 1. Download parquet files ──────────────────────────────────────────

mkdir -p data
echo "=== Downloading parquet files ==="
for m in $MONTHS; do
    FILE="yellow_tripdata_${YEAR}-${m}.parquet"
    if [ -f "data/$FILE" ]; then
        echo "  skip $FILE (exists)"
    else
        echo "  downloading $FILE ..."
        curl -L -o "data/$FILE" "${BASE_URL}/$FILE"
    fi
done

# ── 2. Convert parquet to CSV ──────────────────────────────────────────

echo ""
echo "=== Converting parquet to CSV ==="
python3 convert.py

# ── 3. Create tables ──────────────────────────────────────────────────

echo ""
echo "=== Creating PostgreSQL table ==="
docker exec -i hw8-postgres psql -U postgres -d taxi < postgres_schema.sql

echo "=== Creating ClickHouse table ==="
docker exec -i hw8-clickhouse clickhouse-client < clickhouse_schema.sql

# ── 4. Import CSVs ────────────────────────────────────────────────────

echo ""
echo "=== Importing into PostgreSQL ==="
for m in $MONTHS; do
    FILE="yellow_tripdata_${YEAR}-${m}.csv"
    echo "  importing $FILE ..."
    docker exec hw8-postgres psql -U postgres -d taxi \
        -c "\\COPY trips FROM '/data/$FILE' WITH (FORMAT CSV, HEADER TRUE)"
done

echo ""
echo "=== Importing into ClickHouse ==="
for m in $MONTHS; do
    FILE="yellow_tripdata_${YEAR}-${m}.csv"
    echo "  importing $FILE ..."
    docker exec -i hw8-clickhouse clickhouse-client \
        --query "INSERT INTO trips FORMAT CSVWithNames" < "data/$FILE"
done

echo ""
echo "=== Setup complete ==="
echo ""
echo "Verify row counts:"
echo -n "  PostgreSQL: "
docker exec hw8-postgres psql -U postgres -d taxi -t -c "SELECT COUNT(*) FROM trips;"
echo -n "  ClickHouse: "
docker exec hw8-clickhouse clickhouse-client --query "SELECT COUNT(*) FROM trips;"
