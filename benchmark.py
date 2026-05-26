#!/usr/bin/env python3
"""benchmark.py - Run the analytical query on both databases and compare timing."""

import subprocess
import time
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def run_query(container, cmd, label):
    """Execute a query via docker exec, return (output, elapsed_ms)."""
    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"{'='*60}")

    t0 = time.time()
    result = subprocess.run(
        ["docker", "exec", "-i", container] + cmd,
        capture_output=True, text=True,
    )
    elapsed = (time.time() - t0) * 1000

    if result.returncode != 0:
        print(f"ERROR: {result.stderr.strip()}")
        return None, elapsed

    print(result.stdout.strip())
    print(f"\n  Time: {elapsed:.0f} ms")
    return result.stdout.strip(), elapsed


def main():
    pg_sql = open(os.path.join(SCRIPT_DIR, "query_postgres.sql")).read()
    ch_sql = open(os.path.join(SCRIPT_DIR, "query_clickhouse.sql")).read()

    _, pg_time = run_query(
        "hw8-postgres",
        ["psql", "-U", "postgres", "-d", "taxi", "-c", pg_sql],
        "PostgreSQL (row-oriented)",
    )

    _, ch_time = run_query(
        "hw8-clickhouse",
        ["clickhouse-client", "--query", ch_sql],
        "ClickHouse (column-oriented)",
    )

    print(f"\n{'='*60}")
    print("  COMPARISON")
    print(f"{'='*60}")
    print(f"  PostgreSQL : {pg_time:>8.0f} ms")
    print(f"  ClickHouse : {ch_time:>8.0f} ms")
    if ch_time > 0:
        print(f"  Speedup    : {pg_time / ch_time:>8.1f}x")
    print()


if __name__ == "__main__":
    main()
