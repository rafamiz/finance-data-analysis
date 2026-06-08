"""Run the full pipeline end to end.

    python run_pipeline.py

Stages:
    1. generate_data   - create the raw CSVs (synthetic, seeded, reproducible)
    2. build_database  - load raw CSVs into SQLite
    3. data_quality    - measure quality of the raw data (SQL checks)
    4. data_cleaning   - clean and write the trustworthy tables
    5. analysis        - run analysis SQL and render the figures
"""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
sys.path.insert(0, str(SRC))

STAGES = [
    "generate_data",
    "build_database",
    "data_quality",
    "data_cleaning",
    "analysis",
]


def main() -> None:
    for i, stage in enumerate(STAGES, 1):
        print(f"\n{'=' * 70}\n[{i}/{len(STAGES)}] {stage}\n{'=' * 70}")
        runpy.run_path(str(SRC / f"{stage}.py"), run_name="__main__")
    print("\nPipeline complete. See reports/ and reports/figures/.")


if __name__ == "__main__":
    main()
