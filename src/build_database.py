"""Load the raw CSV files into SQLite as ``*_raw`` tables.

These tables are intentionally untyped and dirty - they mirror the CSV exactly.
The cleaning stage reads from them and writes the trustworthy ``customers`` and
``transactions`` tables that the analysis queries run against.
"""
from __future__ import annotations

import pandas as pd

from db import RAW_DIR, connect


def main() -> None:
    customers = pd.read_csv(RAW_DIR / "customers.csv")
    txns = pd.read_csv(RAW_DIR / "transactions.csv")

    with connect() as conn:
        customers.to_sql("customers_raw", conn, if_exists="replace", index=False)
        txns.to_sql("transactions_raw", conn, if_exists="replace", index=False)

    print(f"Loaded customers_raw     ({len(customers):,} rows)")
    print(f"Loaded transactions_raw  ({len(txns):,} rows)")


if __name__ == "__main__":
    main()
