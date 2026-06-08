"""Run the analysis SQL against the clean tables and render the figures.

Saves five publication-quality PNGs to ``reports/figures/`` and an analysis
summary to ``reports/analysis_summary.md``.
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import seaborn as sns

from db import FIGURES_DIR, REPORTS_DIR, SQL_DIR, connect, run_named_queries

# --- House style -----------------------------------------------------------
PALETTE = ["#2A6F97", "#468FAF", "#61A5C2", "#89C2D9", "#A9D6E5"]
ACCENT = "#E07A5F"
sns.set_theme(style="whitegrid", font_scale=1.05)
plt.rcParams.update(
    {
        "figure.dpi": 120,
        "savefig.dpi": 150,
        "axes.titleweight": "bold",
        "axes.titlesize": 14,
        "axes.edgecolor": "#444444",
        "axes.labelcolor": "#222222",
        "font.family": "DejaVu Sans",
    }
)


def _euro(x, _pos=None) -> str:
    if abs(x) >= 1_000_000:
        return f"€{x / 1_000_000:.1f}M"
    if abs(x) >= 1_000:
        return f"€{x / 1_000:.0f}k"
    return f"€{x:.0f}"


def _save(fig: plt.Figure, name: str) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    path = FIGURES_DIR / name
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"  saved {path.relative_to(REPORTS_DIR.parent)}")


def fig_monthly_spend(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(df["month"], df["total_spend"], color=PALETTE[0], lw=2.4, marker="o", ms=5)
    ax.fill_between(df["month"], df["total_spend"], color=PALETTE[0], alpha=0.12)
    ax.set_title("Monthly settled spend")
    ax.set_xlabel("")
    ax.set_ylabel("Total spend")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_euro))
    ax.tick_params(axis="x", rotation=45)
    _save(fig, "01_monthly_spend.png")


def fig_spend_by_category(df: pd.DataFrame) -> None:
    df = df.sort_values("total_spend")
    fig, ax = plt.subplots(figsize=(9, 5.5))
    bars = ax.barh(df["category"], df["total_spend"], color=PALETTE[1])
    bars[-1].set_color(ACCENT)
    ax.set_title("Total spend by category")
    ax.set_xlabel("Total spend")
    ax.set_ylabel("")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(_euro))
    for y, v in enumerate(df["total_spend"]):
        ax.text(v, y, f"  {_euro(v)}", va="center", fontsize=9, color="#333333")
    _save(fig, "02_spend_by_category.png")


def fig_spend_by_channel(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(7, 7))
    wedges, _texts, autotexts = ax.pie(
        df["total_spend"],
        labels=df["channel"],
        autopct="%1.1f%%",
        colors=PALETTE,
        startangle=90,
        wedgeprops={"width": 0.42, "edgecolor": "white", "linewidth": 2},
        pctdistance=0.78,
    )
    for t in autotexts:
        t.set_color("white")
        t.set_fontweight("bold")
    ax.set_title("Share of spend by channel")
    _save(fig, "03_spend_by_channel.png")


def fig_spend_per_customer(df: pd.DataFrame) -> None:
    df = df.sort_values("spend_per_customer", ascending=False)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(df["account_type"], df["spend_per_customer"], color=PALETTE[0], width=0.6)
    ax.set_title("Average spend per customer by account type")
    ax.set_xlabel("")
    ax.set_ylabel("Spend per customer")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(_euro))
    for i, v in enumerate(df["spend_per_customer"]):
        ax.text(i, v, _euro(v), ha="center", va="bottom", fontsize=10, fontweight="bold")
    _save(fig, "04_spend_per_customer.png")


def fig_category_heatmap(df: pd.DataFrame) -> None:
    pivot = df.pivot(index="category", columns="month", values="total_spend").fillna(0)
    pivot = pivot.loc[pivot.sum(axis=1).sort_values(ascending=False).index]
    fig, ax = plt.subplots(figsize=(12, 5.5))
    sns.heatmap(
        pivot,
        cmap="Blues",
        linewidths=0.4,
        linecolor="white",
        cbar_kws={"format": mticker.FuncFormatter(_euro), "label": "Spend"},
        ax=ax,
    )
    ax.set_title("Spend by category over time")
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.tick_params(axis="x", rotation=45)
    _save(fig, "05_category_heatmap.png")


def write_summary(results: dict[str, pd.DataFrame]) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    m = results["headline_metrics"].iloc[0]
    cat = results["spend_by_category"]
    top_cat = cat.iloc[0]

    lines = [
        "# Analysis Summary",
        "",
        "## Headline metrics (settled transactions)",
        "",
        f"- Active customers: **{int(m['active_customers']):,}**",
        f"- Settled transactions: **{int(m['total_transactions']):,}**",
        f"- Total spend: **€{m['total_spend']:,.0f}**",
        f"- Average transaction: **€{m['avg_transaction']:,.2f}**",
        f"- Period covered: **{m['first_date']} → {m['last_date']}**",
        "",
        "## Top category",
        "",
        f"**{top_cat['category']}** leads with €{top_cat['total_spend']:,.0f} "
        f"across {int(top_cat['n_transactions']):,} transactions "
        f"(avg ticket €{top_cat['avg_ticket']:,.2f}).",
        "",
        "## Figures",
        "",
        "| Figure | File |",
        "| --- | --- |",
        "| Monthly settled spend | `reports/figures/01_monthly_spend.png` |",
        "| Total spend by category | `reports/figures/02_spend_by_category.png` |",
        "| Share of spend by channel | `reports/figures/03_spend_by_channel.png` |",
        "| Spend per customer by account type | `reports/figures/04_spend_per_customer.png` |",
        "| Spend by category over time | `reports/figures/05_category_heatmap.png` |",
    ]
    (REPORTS_DIR / "analysis_summary.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    with connect() as conn:
        results = run_named_queries(conn, SQL_DIR / "03_analysis.sql")

    print("Rendering figures")
    fig_monthly_spend(results["monthly_spend"])
    fig_spend_by_category(results["spend_by_category"])
    fig_spend_by_channel(results["spend_by_channel"])
    fig_spend_per_customer(results["spend_by_account_type"])
    fig_category_heatmap(results["category_by_month"])

    write_summary(results)
    print("Analysis summary written to reports/analysis_summary.md")


if __name__ == "__main__":
    main()
