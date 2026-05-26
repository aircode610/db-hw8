#!/usr/bin/env python3
"""test.py - Verify that both databases are set up correctly and queries work."""

import subprocess
import sys


def run(container, cmd, stdin=None):
    r = subprocess.run(
        ["docker", "exec", "-i", container] + cmd,
        capture_output=True, text=True, input=stdin,
    )
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def pg(sql):
    return run("hw8-postgres", ["psql", "-U", "postgres", "-d", "taxi", "-t", "-c", sql])


def ch(sql):
    return run("hw8-clickhouse", ["clickhouse-client", "--query", sql])


passed = 0
failed = 0


def check(name, condition, detail=""):
    global passed, failed
    if condition:
        print(f"  PASS  {name}")
        passed += 1
    else:
        print(f"  FAIL  {name}  {detail}")
        failed += 1


def main():
    global failed

    # ── 1. Containers running ──────────────────────────────────────────
    print("\n--- Containers ---")
    rc, out, _ = run("hw8-postgres", ["pg_isready", "-U", "postgres"])
    check("PostgreSQL container is running", rc == 0)

    rc, out, _ = ch("SELECT 1")
    check("ClickHouse container is running", rc == 0 and out == "1")

    # ── 2. Tables exist ────────────────────────────────────────────────
    print("\n--- Tables ---")
    rc, out, _ = pg("SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'trips';")
    check("PostgreSQL 'trips' table exists", out.strip() == "1")

    rc, out, _ = ch("EXISTS TABLE trips")
    check("ClickHouse 'trips' table exists", rc == 0 and out.strip() == "1")

    # ── 3. Row counts ──────────────────────────────────────────────────
    print("\n--- Row counts ---")
    rc, pg_count, _ = pg("SELECT COUNT(*) FROM trips;")
    pg_n = int(pg_count.strip()) if rc == 0 else 0
    check(f"PostgreSQL has data ({pg_n:,} rows)", pg_n > 0)

    rc, ch_count, _ = ch("SELECT COUNT(*) FROM trips")
    ch_n = int(ch_count.strip()) if rc == 0 else 0
    check(f"ClickHouse has data ({ch_n:,} rows)", ch_n > 0)

    check("Row counts match", pg_n == ch_n, f"PG={pg_n} CH={ch_n}")

    # ── 4. Schema check (column count) ─────────────────────────────────
    print("\n--- Schema ---")
    rc, out, _ = pg(
        "SELECT COUNT(*) FROM information_schema.columns "
        "WHERE table_name = 'trips';"
    )
    check("PostgreSQL has 19 columns", out.strip() == "19", f"got {out.strip()}")

    rc, out, _ = ch("SELECT COUNT(*) FROM system.columns WHERE table = 'trips' AND database = 'default'")
    check("ClickHouse has 19 columns", out.strip() == "19", f"got {out.strip()}")

    # ── 5. Indexes (PostgreSQL) ────────────────────────────────────────
    print("\n--- Indexes ---")
    rc, out, _ = pg(
        "SELECT COUNT(*) FROM pg_indexes WHERE tablename = 'trips';"
    )
    idx_count = int(out.strip()) if rc == 0 else 0
    check(f"PostgreSQL has indexes ({idx_count})", idx_count >= 2)

    # ── 6. Analytical query runs ───────────────────────────────────────
    print("\n--- Analytical query ---")
    rc, out, _ = pg(
        "SELECT COUNT(*) FROM ("
        "  SELECT EXTRACT(MONTH FROM tpep_pickup_datetime) AS m "
        "  FROM trips "
        "  WHERE tpep_pickup_datetime >= '2024-01-01' "
        "    AND tpep_pickup_datetime < '2024-07-01' "
        "  GROUP BY m"
        ") sub;"
    )
    check("PostgreSQL query returns results", rc == 0 and int(out.strip()) > 0)

    rc, out, _ = ch(
        "SELECT COUNT(*) FROM ("
        "  SELECT toMonth(tpep_pickup_datetime) AS m "
        "  FROM trips "
        "  WHERE tpep_pickup_datetime >= '2024-01-01 00:00:00' "
        "    AND tpep_pickup_datetime < '2024-07-01 00:00:00' "
        "  GROUP BY m"
        ") sub"
    )
    check("ClickHouse query returns results", rc == 0 and int(out.strip()) > 0)

    # ── Summary ────────────────────────────────────────────────────────
    print(f"\n{'='*40}")
    print(f"  {passed} passed, {failed} failed")
    print(f"{'='*40}\n")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
