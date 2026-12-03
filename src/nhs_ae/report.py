"""Run the SQL analysis against the DuckDB database and draw the summary chart."""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

SQL_DIR = Path(__file__).resolve().parents[2] / "sql"

# Chart styling: one hue for data, neutral inks for text, recessive grid.
SERIES = "#257de0"
TEXT = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e6e6e6"
STANDARD = 95.0  # NHS constitutional standard: 95% within 4 hours


def run_query(con: duckdb.DuckDBPyConnection, name: str):
    return con.sql((SQL_DIR / name).read_text()).df()


def draw_chart(con: duckdb.DuckDBPyConnection, out_path: str | Path) -> Path:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    england = run_query(con, "01_england_monthly.sql")
    trusts = run_query(con, "02_trust_type1_latest.sql").sort_values("pct_within_4h")
    latest = england["month"].max()
    latest_label = latest.strftime("%B %Y")

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 13, "text.color": TEXT,
        "axes.labelcolor": TEXT_SECONDARY, "xtick.color": TEXT_SECONDARY,
        "ytick.color": TEXT_SECONDARY, "axes.edgecolor": GRID,
    })
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(10, 12.5), dpi=120,
                                      gridspec_kw={"height_ratios": [1, 1.15], "hspace": 0.55})
    pct = FuncFormatter(lambda v, _: f"{v:.0f}%")

    # Panel 1: England trend against the 95% standard.
    top.plot(england["month"], england["pct_within_4h_all"], color=SERIES, linewidth=2.5,
             marker="o", markersize=6, markeredgecolor="white", markeredgewidth=1.5, zorder=3)
    top.axhline(STANDARD, color=TEXT_SECONDARY, linewidth=1.2, linestyle=(0, (4, 4)), zorder=2)
    top.text(england["month"].min(), STANDARD + 0.6, "95% standard", color=TEXT_SECONDARY,
             fontsize=12, va="bottom")
    last = england.iloc[-1]
    top.annotate(f"{last['pct_within_4h_all']:.1f}%", (last["month"], last["pct_within_4h_all"]),
                 xytext=(0, -22), textcoords="offset points", ha="center", fontsize=13,
                 fontweight="bold", color=TEXT)
    lo = min(65, england["pct_within_4h_all"].min() - 3)
    top.set_ylim(lo, 100)
    top.yaxis.set_major_formatter(pct)
    top.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b\n%Y"))
    top.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=[1, 4, 7, 10]))
    top.set_title("England: A&E patients seen within 4 hours (all A&E types)",
                  loc="left", fontsize=15, fontweight="bold", pad=14)

    # Panel 2: every trust's major A&E performance in the latest month.
    x = range(len(trusts))
    bottom.bar(x, trusts["pct_within_4h"], width=0.72, color=SERIES, zorder=3)
    bottom.axhline(STANDARD, color=TEXT_SECONDARY, linewidth=1.2, linestyle=(0, (4, 4)), zorder=4)
    median = trusts["pct_within_4h"].median()
    bottom.axhline(median, color=TEXT, linewidth=1, zorder=4)
    bottom.text(-0.5, median + 1, f"median trust {median:.1f}%", fontsize=12, color=TEXT, va="bottom")
    bottom.text(-0.5, STANDARD + 0.8, "95% standard", color=TEXT_SECONDARY, fontsize=12, va="bottom")
    lowest, highest = trusts["pct_within_4h"].min(), trusts["pct_within_4h"].max()
    bottom.text(0, 1.03, f"Range {lowest:.1f}% to {highest:.1f}%. No trust is near the 95% standard.",
                transform=bottom.transAxes, fontsize=12.5, color=TEXT_SECONDARY)
    bottom.set_ylim(0, 100)
    bottom.set_xlim(-1, len(trusts))
    bottom.set_xticks([])
    bottom.yaxis.set_major_formatter(pct)
    bottom.set_xlabel(f"{len(trusts)} trusts with major (Type 1) A&E departments, lowest to highest")
    bottom.set_title(f"Every trust's major A&E, {latest_label}: within 4 hours",
                     loc="left", fontsize=15, fontweight="bold", pad=32)

    for ax in (top, bottom):
        ax.grid(axis="y", color=GRID, linewidth=1, zorder=0)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(length=0)

    fig.text(0.125, 0.035, "Source: NHS England, Monthly A&E Attendances and Emergency Admissions "
             "(Open Government Licence v3.0).\nAnalysis: github.com/davidshumba/nhs-ae-pipeline",
             fontsize=10.5, color=TEXT_SECONDARY)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="data/nhs_ae.duckdb")
    parser.add_argument("--chart", default="docs/ae_4hr_summary.png")
    args = parser.parse_args()

    with duckdb.connect(args.db, read_only=True) as con:
        for sql_file in sorted(SQL_DIR.glob("*.sql")):
            print(f"\n== {sql_file.stem}")
            print(con.sql(sql_file.read_text()).df().to_string(index=False, max_rows=12))
        print(f"\nChart saved to {draw_chart(con, args.chart)}")


if __name__ == "__main__":
    main()
