"""Generate a synthetic retail-banking dataset with realistic data-quality issues.

Writes two raw CSV files to ``data/raw/``:

* ``customers.csv``      - one row per customer
* ``transactions.csv``   - one row per card / account transaction

The data is generated from a fixed random seed so the whole pipeline is fully
reproducible. It deliberately contains duplicates, missing values, inconsistent
labels, outliers and referential-integrity violations so that the cleaning and
data-quality stages have something real to fix.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

N_CUSTOMERS = 500
N_TRANSACTIONS = 20_000
START_DATE = pd.Timestamp("2023-01-01")
END_DATE = pd.Timestamp("2024-12-31")

# Per-category spend profile. Amounts are drawn from a log-normal distribution
# so the long right tail looks like real spending behaviour.
CATEGORY_PROFILE = {
    "Groceries":     {"weight": 0.22, "mu": 4.0, "sigma": 0.45},
    "Dining":        {"weight": 0.16, "mu": 3.5, "sigma": 0.55},
    "Transport":     {"weight": 0.12, "mu": 2.9, "sigma": 0.60},
    "Shopping":      {"weight": 0.14, "mu": 4.3, "sigma": 0.70},
    "Utilities":     {"weight": 0.10, "mu": 4.7, "sigma": 0.35},
    "Entertainment": {"weight": 0.09, "mu": 3.6, "sigma": 0.60},
    "Travel":        {"weight": 0.07, "mu": 5.6, "sigma": 0.80},
    "Health":        {"weight": 0.10, "mu": 4.4, "sigma": 0.55},
}

MERCHANTS = {
    "Groceries":     ["FreshMart", "GreenGrocer", "DailyFoods", "SuperValu"],
    "Dining":        ["The Bistro", "Pizza Co", "Sushi House", "Cafe Roma"],
    "Transport":     ["CityMetro", "QuickCab", "FuelStop", "RideShare"],
    "Shopping":      ["StyleHub", "TechWorld", "HomeNest", "BookBarn"],
    "Utilities":     ["PowerGrid", "AquaCorp", "FibreNet", "GasLine"],
    "Entertainment": ["StreamPlus", "CinemaOne", "GameZone", "LiveNation"],
    "Travel":        ["SkyJet", "StayInn", "RentaCar", "GlobeTours"],
    "Health":        ["MediCare", "PharmaPlus", "FitGym", "DentalCo"],
}

CITIES = ["Madrid", "Barcelona", "Valencia", "Seville", "Bilbao", "Malaga"]
ACCOUNT_TYPES = ["Checking", "Savings", "Premium", "Student"]
CHANNELS = ["online", "in_store", "mobile", "atm"]


def make_customers(rng: np.random.Generator) -> pd.DataFrame:
    ids = np.arange(1, N_CUSTOMERS + 1)
    df = pd.DataFrame(
        {
            "customer_id": ids,
            "first_name": [f"Customer{i:03d}" for i in ids],
            "age": rng.integers(18, 80, size=N_CUSTOMERS),
            "gender": rng.choice(["M", "F"], size=N_CUSTOMERS),
            "city": rng.choice(CITIES, size=N_CUSTOMERS),
            "account_type": rng.choice(
                ACCOUNT_TYPES, size=N_CUSTOMERS, p=[0.45, 0.30, 0.15, 0.10]
            ),
            "signup_date": [
                (START_DATE - pd.Timedelta(days=int(d))).date()
                for d in rng.integers(0, 1500, size=N_CUSTOMERS)
            ],
            "credit_score": rng.integers(450, 850, size=N_CUSTOMERS),
        }
    )
    return df


def make_transactions(rng: np.random.Generator) -> pd.DataFrame:
    categories = list(CATEGORY_PROFILE)
    weights = np.array([CATEGORY_PROFILE[c]["weight"] for c in categories])
    weights = weights / weights.sum()

    cat = rng.choice(categories, size=N_TRANSACTIONS, p=weights)
    mu = np.array([CATEGORY_PROFILE[c]["mu"] for c in cat])
    sigma = np.array([CATEGORY_PROFILE[c]["sigma"] for c in cat])
    amount = np.round(rng.lognormal(mean=mu, sigma=sigma), 2)

    span_days = (END_DATE - START_DATE).days
    dates = START_DATE + pd.to_timedelta(
        rng.integers(0, span_days, size=N_TRANSACTIONS), unit="D"
    )

    merchant = [rng.choice(MERCHANTS[c]) for c in cat]
    status = rng.choice(
        ["completed", "pending", "failed"], size=N_TRANSACTIONS, p=[0.94, 0.04, 0.02]
    )

    df = pd.DataFrame(
        {
            "transaction_id": np.arange(1, N_TRANSACTIONS + 1),
            "customer_id": rng.integers(1, N_CUSTOMERS + 1, size=N_TRANSACTIONS),
            "txn_date": dates.date,
            "amount": amount,
            "category": cat,
            "merchant": merchant,
            "channel": rng.choice(CHANNELS, size=N_TRANSACTIONS),
            "status": status,
        }
    )
    return df


def inject_quality_issues(
    customers: pd.DataFrame, txns: pd.DataFrame, rng: np.random.Generator
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Corrupt the clean data with the kind of problems found in real exports."""
    customers = customers.copy()
    txns = txns.copy()

    # 1. Inconsistent gender encoding.
    mask = rng.random(len(customers)) < 0.15
    customers.loc[mask, "gender"] = customers.loc[mask, "gender"].map(
        {"M": "Male", "F": "Female"}
    )

    # 2. Missing credit scores for some customers.
    miss = rng.random(len(customers)) < 0.06
    customers.loc[miss, "credit_score"] = np.nan

    # 3. Stray whitespace in city names.
    ws = rng.random(len(customers)) < 0.10
    customers.loc[ws, "city"] = " " + customers.loc[ws, "city"] + " "

    # 4. Inconsistent category casing / whitespace in transactions.
    case = rng.random(len(txns)) < 0.12
    txns.loc[case, "category"] = txns.loc[case, "category"].str.upper()
    pad = rng.random(len(txns)) < 0.05
    txns.loc[pad, "category"] = " " + txns.loc[pad, "category"] + " "

    # 5. Missing amounts.
    namt = rng.random(len(txns)) < 0.03
    txns.loc[namt, "amount"] = np.nan

    # 6. A handful of impossible negative / zero amounts.
    neg_idx = rng.choice(txns.index, size=40, replace=False)
    txns.loc[neg_idx, "amount"] = -txns.loc[neg_idx, "amount"].abs().fillna(10.0)

    # 7. Extreme outliers (data-entry errors, e.g. cents entered as units).
    out_idx = rng.choice(txns.index, size=25, replace=False)
    txns.loc[out_idx, "amount"] = txns.loc[out_idx, "amount"].abs() * 1000 + 50_000

    # 8. Referential-integrity violations: transactions for unknown customers.
    orphan_idx = rng.choice(txns.index, size=60, replace=False)
    txns.loc[orphan_idx, "customer_id"] = rng.integers(9000, 9999, size=60)

    # 9. Exact duplicate transaction rows.
    dup = txns.sample(n=150, random_state=SEED).copy()
    txns = pd.concat([txns, dup], ignore_index=True)
    txns = txns.sample(frac=1.0, random_state=SEED).reset_index(drop=True)

    return customers, txns


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    customers = make_customers(rng)
    txns = make_transactions(rng)
    customers, txns = inject_quality_issues(customers, txns, rng)

    customers.to_csv(RAW_DIR / "customers.csv", index=False)
    txns.to_csv(RAW_DIR / "transactions.csv", index=False)

    print(f"Wrote {len(customers):,} customers -> {RAW_DIR / 'customers.csv'}")
    print(f"Wrote {len(txns):,} transactions -> {RAW_DIR / 'transactions.csv'}")


if __name__ == "__main__":
    main()
