# Data-Quality Report (raw data)

- Checks run: **8**
- Checks failed: **8**
- Total issues found: **974**

| Check | Description | Issues | Status |
| --- | --- | ---: | :---: |
| `missing_amount` | Transactions with a missing amount | 590 | FAIL |
| `non_positive_amount` | Transactions with a zero / negative amount | 41 | FAIL |
| `extreme_outliers` | Transactions above the outlier ceiling (> 25,000) | 25 | FAIL |
| `duplicate_transactions` | Duplicated transaction IDs | 150 | FAIL |
| `orphan_customer_ids` | Transactions referencing an unknown customer | 60 | FAIL |
| `inconsistent_category_labels` | Category labels differing only by case/space | 24 | FAIL |
| `missing_credit_score` | Customers with a missing credit score | 21 | FAIL |
| `inconsistent_gender_labels` | Customers with a non-standard gender label | 63 | FAIL |

All issues above are resolved by `src/data_cleaning.py`; the clean tables are re-validated afterwards.