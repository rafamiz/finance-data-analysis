"""Run the SQL data-quality checks against the raw tables and write a report.

The checks live in ``sql/02_data_quality_checks.sql`` so the rules are visible
and version-controlled as SQL, not buried in Python. This stage only *measures*
quality - the cleaning stage is what fixes it.
"""
from __future__ import annotations

import pandas as pd

from db import REPORTS_DIR, SQL_DIR, connect, run_named_queries

CHECK_LABELS = {
    "missing_amount": "Transactions with a missing amount",
    "non_positive_amount": "Transactions with a zero / negative amount",
    "extreme_outliers": "Transactions above the outlier ceiling (> 25,000)",
    "duplicate_transactions": "Duplicated transaction IDs",
    "orphan_customer_ids": "Transactions referencing an unknown customer",
    "inconsistent_category_labels": "Category labels differing only by case/space",
    "missing_credit_score": "Customers with a missing credit score",
    "inconsistent_gender_labels": "Customers with a non-standard gender label",
}


def run_checks() -> pd.DataFrame:
    with connect() as conn:
        results = run_named_queries(conn, SQL_DIR / "02_data_quality_checks.sql")

    rows = []
    for name, frame in results.items():
        issues = int(frame.iloc[0, 0])
        rows.append(
            {
                "check": name,
                "description": CHECK_LABELS.get(name, name),
                "issues": issues,
                "status": "PASS" if issues == 0 else "FAIL",
            }
        )
    return pd.DataFrame(rows)


def write_report(report: pd.DataFrame) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    total = int(report["issues"].sum())
    failed = int((report["status"] == "FAIL").sum())

    lines = [
        "# Data-Quality Report (raw data)",
        "",
        f"- Checks run: **{len(report)}**",
        f"- Checks failed: **{failed}**",
        f"- Total issues found: **{total:,}**",
        "",
        "| Check | Description | Issues | Status |",
        "| --- | --- | ---: | :---: |",
    ]
    for _, r in report.iterrows():
        lines.append(
            f"| `{r['check']}` | {r['description']} | {r['issues']:,} | {r['status']} |"
        )
    lines.append("")
    lines.append(
        "All issues above are resolved by `src/data_cleaning.py`; the clean "
        "tables are re-validated afterwards."
    )

    (REPORTS_DIR / "data_quality_report.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def main() -> None:
    report = run_checks()
    write_report(report)
    print(report.to_string(index=False))
    print(f"\nTotal issues found in raw data: {int(report['issues'].sum()):,}")


if __name__ == "__main__":
    main()
