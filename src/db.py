"""Small helpers shared across the pipeline: paths, the SQLite connection and a
tiny parser for the named-query ``.sql`` files in ``sql/``.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
SQL_DIR = ROOT / "sql"
REPORTS_DIR = ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
DB_PATH = ROOT / "data" / "finance.db"


def connect() -> sqlite3.Connection:
    """Return a connection to the project SQLite database."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)


def parse_named_queries(sql_path: Path) -> dict[str, str]:
    """Parse a ``.sql`` file into ``{name: sql}``.

    Queries are separated by a marker line of the form ``-- name: <query_name>``.
    Everything up to the next marker (or end of file) is that query's body.
    """
    queries: dict[str, str] = {}
    name: str | None = None
    buf: list[str] = []

    def flush() -> None:
        if name is not None:
            sql = "\n".join(buf).strip()
            if sql:
                queries[name] = sql

    for line in sql_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("-- name:"):
            flush()
            name = stripped.split(":", 1)[1].strip()
            buf = []
        else:
            buf.append(line)
    flush()
    return queries


def run_named_queries(conn: sqlite3.Connection, sql_path: Path) -> dict[str, pd.DataFrame]:
    """Execute every named query in ``sql_path`` and return name -> result frame."""
    return {
        name: pd.read_sql_query(sql, conn)
        for name, sql in parse_named_queries(sql_path).items()
    }
