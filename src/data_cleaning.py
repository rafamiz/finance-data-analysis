"""Clean the raw tables and write trustworthy ``customers`` / ``transactions``.

Every transformation is logged so the cleaning is auditable: the script prints
a before/after row count for each rule and saves the cleaned data both to
SQLite and to ``data/processed/`` as CSV.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from db import PROCESSED_DIR, connect

OUTLIER_CEILING = 25_000
VALID_GENDER = {"M": "M", "F": "F", "Male": "M", "Female": "F", "m": "M", "f": "F"}


def clean_customers(df: pd.DataFrame, log: list[str]) -> pd.DataFrame:
    n0 = len(df)
    df = df.copy()

    # Standardise gender to {M, F}.
    df["gender"] = df["gender"].map(VALID_GENDER).fillna(df["gender"])
    bad_gender = ~df["gender"].isin(["M", "F"])
    df = df[~bad_gender]
    log.append(f"customers: dropped {int(bad_gender.sum())} rows with unmappable gender")

    # Trim stray whitespace from text columns.
    for col in ["city", "account_type"]:
        df[col] = df[col].astype(str).str.strip()

    # Impute missing credit scores with the median (a defensible default).
    median_score = df["credit_score"].median()
    n_missing = int(df["credit_score"].isna().sum())
    df["credit_score"] = df["credit_score"].fillna(median_score).astype(int)
    log.append(f"customers: imputed {n_missing} missing credit scores (median={median_score:.0f})")

    df["signup_date"] = pd.to_datetime(df["signup_date"], errors="coerce").dt.date
    log.append(f"customers: {n0} -> {len(df)} rows after cleaning")
    return df.reset_index(drop=True)


def clean_transactions(
    df: pd.DataFrame, valid_customer_ids: set[int], log: list[str]
) -> pd.DataFrame:
    n0 = len(df)
    df = df.copy()

    # Normalise category text: strip, title-case.
    df["category"] = df["category"].astype(str).str.strip().str.title()
    df["merchant"] = df["merchant"].astype(str).str.strip()

    # Parse dates; drop unparseable ones.
    df["txn_date"] = pd.to_datetime(df["txn_date"], errors="coerce")
    bad_date = df["txn_date"].isna()
    df = df[~bad_date]
    if bad_date.sum():
        log.append(f"transactions: dropped {int(bad_date.sum())} rows with invalid dates")

    # Drop missing amounts.
    n_null = int(df["amount"].isna().sum())
    df = df[df["amount"].notna()]
    log.append(f"transactions: dropped {n_null} rows with missing amount")

    # Drop non-positive amounts.
    nonpos = df["amount"] <= 0
    df = df[~nonpos]
    log.append(f"transactions: dropped {int(nonpos.sum())} rows with non-positive amount")

    # Cap / drop extreme outliers.
    outliers = df["amount"] > OUTLIER_CEILING
    df = df[~outliers]
    log.append(f"transactions: dropped {int(outliers.sum())} outlier rows (> {OUTLIER_CEILING:,})")

    # Remove exact duplicate transaction IDs, keeping the first occurrence.
    dups = int(df.duplicated(subset="transaction_id").sum())
    df = df.drop_duplicates(subset="transaction_id", keep="first")
    log.append(f"transactions: removed {dups} duplicate transaction IDs")

    # Enforce referential integrity against known customers.
    orphan = ~df["customer_id"].isin(valid_customer_ids)
    df = df[~orphan]
    log.append(f"transactions: dropped {int(orphan.sum())} rows with unknown customer_id")

    df["txn_date"] = df["txn_date"].dt.date
    df["amount"] = df["amount"].round(2)
    log.append(f"transactions: {n0} -> {len(df)} rows after cleaning")
    return df.reset_index(drop=True)


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    log: list[str] = []

    with connect() as conn:
        customers_raw = pd.read_sql_query("SELECT * FROM customers_raw", conn)
        txns_raw = pd.read_sql_query("SELECT * FROM transactions_raw", conn)

        customers = clean_customers(customers_raw, log)
        valid_ids = set(customers["customer_id"].tolist())
        transactions = clean_transactions(txns_raw, valid_ids, log)

        customers.to_sql("customers", conn, if_exists="replace", index=False)
        transactions.to_sql("transactions", conn, if_exists="replace", index=False)

    customers.to_csv(PROCESSED_DIR / "customers_clean.csv", index=False)
    transactions.to_csv(PROCESSED_DIR / "transactions_clean.csv", index=False)

    print("Cleaning log")
    print("-" * 60)
    for line in log:
        print(" -", line)
    print("-" * 60)
    print(f"Clean tables written to SQLite and {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
