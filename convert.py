#!/usr/bin/env python3
"""Convert parquet files in data/ to CSV for database import."""

import glob
import os
import time

import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def main():
    parquets = sorted(glob.glob(os.path.join(DATA_DIR, "*.parquet")))
    if not parquets:
        print("No parquet files found in data/. Run download.sh first.")
        return

    for pq in parquets:
        csv_path = pq.replace(".parquet", ".csv")
        if os.path.exists(csv_path):
            print(f"  skip {os.path.basename(csv_path)} (already exists)")
            continue

        print(f"  converting {os.path.basename(pq)} ...", end=" ", flush=True)
        t0 = time.time()
        df = pd.read_parquet(pq)
        df.to_csv(csv_path, index=False)
        elapsed = time.time() - t0
        print(f"{len(df):,} rows, {elapsed:.1f}s")

    print("Done.")


if __name__ == "__main__":
    main()
