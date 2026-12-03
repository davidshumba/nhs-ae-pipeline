"""Draw the findings as a set of LinkedIn carousel slides (1080 x 1350 px each, plus one PDF).

One finding per slide. The headline states the takeaway; the chart is the evidence.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from nhs_ae.report import SQL_DIR, STANDARD  # noqa: E402

# Palette: one accent for the point of each slide, a second hue only where polarity matters,
# neutral grey for context. Text never takes a series colour.
ACCENT = "#257de0"        # blue
ACCENT_2 = "#f47230"      # orange (worse / below threshold)
CONTEXT = "#d3d8e0"       # grey for context marks
INK = "#191919"
INK_2 = "#5f6368"
GRID = "#ececec"
BG = "#ffffff"

W_IN, H_IN, DPI = 9.0, 11.25, 120  # 1080 x 1350 px

SOURCE = "Source: NHS England, Monthly A&E Attendances and Emergency Admissions (OGL v3.0)"
CREDIT = "David Shumba  ·  github.com/davidshumba/nhs-ae-pipeline"


def _use_inter() -> str:
    """Prefer Inter if it's installed; otherwise fall back to the default sans."""
    names = {f.name for f in font_manager.fontManager.ttflist}
    family = "Inter" if "Inter" in names else "DejaVu Sans"
    plt.rcParams.update({
        "font.family": family,
        "font.size": 15,
        "text.color": INK,
        "axes.labelcolor": INK_2,
        "xtick.color": INK_2,
        "ytick.color": INK_2,
        "xtick.labelsize": 14,
        "ytick.labelsize": 14,
        "axes.edgecolor": GRID,
        "figure.facecolor": BG,
        "axes.facecolor": BG,
    })
    return family


def _slide(number: int, total: int, headline: str, subtitle: str):
    """A blank slide with headline, subtitle and footer; returns (fig, ax) with ax placed for the chart."""
    fig = plt.figure(figsize=(W_IN, H_IN), dpi=DPI)
    left = 0.085
    fig.text(left, 0.935, f"{number}/{total}", fontsize=13, color=INK_2, fontweight="medium")
    fig.text(left, 0.905, headline, fontsize=31, fontweight="bold", va="top", linespacing=1.15)
    fig.text(left, 0.775, subtitle, fontsize=15.5, color=INK_2, va="top", linespacing=1.4)
    fig.add_artist(plt.Line2D([left, 1 - left], [0.075, 0.075], color=GRID, linewidth=1.2))
    fig.text(left, 0.045, SOURCE, fontsize=11, color=INK_2)
    fig.text(left, 0.022, CREDIT, fontsize=11, color=INK_2, fontweight="medium")
    ax = fig.add_axes([left + 0.02, 0.15, 1 - 2 * left - 0.02, 0.54])
    ax.grid(axis="y", color=GRID, linewidth=1, zorder=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#cfd4db")
    ax.tick_params(length=0, pad=8)
    return fig, ax


PCT = FuncFormatter(lambda v, _: f"{v:.0f}%")


def _q(con, name: str):
    return con.sql((SQL_DIR / name).read_text()).df()


def slide_trend(con, n, total):
    df = _q(con, "01_england_monthly.sql")
    last = df.iloc[-1]
    peak = df.loc[df["pct_within_4h_all"].idxmax()]
    low = df.loc[df["pct_within_4h_all"].idxmin()]
    fig, ax = _slide(
        n, total,
        f"{last['pct_within_4h_all']:.0f}% of A&E patients\nwere seen within 4 hours",
        "England, all A&E types, April 2025 to October 2026.\nThe NHS standard is 95%. It hasn't been met nationally in over a decade.",
    )
    x, y = df["month"], df["pct_within_4h_all"]
    ax.fill_between(x, y, STANDARD, color=ACCENT_2, alpha=0.07, linewidth=0, zorder=1)
    ax.axhline(STANDARD, color=INK_2, linewidth=1.4, linestyle=(0, (5, 4)), zorder=2)
    ax.text(x.iloc[0], STANDARD + 0.8, "95% standard", fontsize=13.5, color=INK_2, va="bottom")
    ax.text(x.iloc[len(x) // 2], (STANDARD + y.mean()) / 2, "the gap", fontsize=14,
            color=ACCENT_2, ha="center", va="center", fontweight="medium")
    ax.plot(x, y, color=ACCENT, linewidth=3, zorder=3, solid_capstyle="round")
    ax.scatter(x, y, s=46, color=ACCENT, edgecolor=BG, linewidth=2, zorder=4)
    for row, label, dy, va in ((peak, "peak", 10, "bottom"), (low, "low", -12, "top")):
        ax.annotate(f"{label} {row['pct_within_4h_all']:.1f}%", (row["month"], row["pct_within_4h_all"]),
                    xytext=(0, dy), textcoords="offset points", ha="center", va=va,
                    fontsize=13.5, color=INK_2)
    ax.annotate(f"{last['pct_within_4h_all']:.1f}%", (last["month"], last["pct_within_4h_all"]),
                xytext=(0, -14), textcoords="offset points", ha="center", va="top",
                fontsize=17, fontweight="bold", color=INK)
    ax.set_ylim(60, 100)
    ax.yaxis.set_major_formatter(PCT)
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b\n%Y"))
    ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=[4, 10]))
    return fig


def slide_trusts(con, n, total):
    df = _q(con, "02_trust_type1_latest.sql")
    # Recompute unrounded so the 50% threshold isn't distorted by display rounding.
    raw = con.sql("""
        SELECT 100 * (1 - (over4_type1 + over4_booked_type1) / (att_type1 + att_booked_type1)) AS p
        FROM ae_monthly
        WHERE month = (SELECT max(month) FROM ae_monthly) AND att_type1 + att_booked_type1 >= 1000
        ORDER BY p""").df()["p"]
    below = int((raw < 50).sum())
    fig, ax = _slide(
        n, total,
        "Where you go matters\nmore than when",
        f"4-hour performance in the major A&E of each of {len(raw)} trusts, October 2026.\n"
        f"From {raw.iloc[0]:.1f}% at the lowest to {raw.iloc[-1]:.1f}% at the highest.",
    )
    colours = [ACCENT_2 if p < 50 else CONTEXT for p in raw]
    ax.bar(range(len(raw)), raw, width=0.78, color=colours, zorder=3)
    ax.axhline(STANDARD, color=INK_2, linewidth=1.4, linestyle=(0, (5, 4)), zorder=2)
    ax.text(-0.6, STANDARD + 0.8, "95% standard", fontsize=13.5, color=INK_2, va="bottom")
    ax.annotate(f"{below} trusts: fewer than half\nseen within 4 hours", (below / 2, 50),
                xytext=(1, 72), textcoords="data", fontsize=15, fontweight="semibold",
                color=INK, ha="left", va="bottom", linespacing=1.3,
                arrowprops=dict(arrowstyle="-", color=INK_2, linewidth=1, shrinkA=4, shrinkB=2))
    ax.set_ylim(0, 100)
    ax.set_xlim(-1.2, len(raw) + 0.2)
    ax.set_xticks([])
    ax.yaxis.set_major_formatter(PCT)
    ax.set_xlabel("Each bar is one trust, lowest to highest", fontsize=13.5, labelpad=10)
    return fig


def slide_yoy(con, n, total):
    df = _q(con, "03_trust_year_on_year.sql").sort_values("change_pts").reset_index(drop=True)
    worse, better = int((df["change_pts"] < 0).sum()), int((df["change_pts"] > 0).sum())
    fig, ax = _slide(
        n, total,
        f"{worse} trusts got worse.\n{better} got better.",
        "Change in each trust's major A&E 4-hour performance,\n"
        "October 2025 to October 2026 (percentage points).",
    )
    colours = [ACCENT_2 if c < 0 else ACCENT if c > 0 else CONTEXT for c in df["change_pts"]]
    ax.bar(range(len(df)), df["change_pts"], width=0.78, color=colours, zorder=3)
    ax.axhline(0, color=INK_2, linewidth=1.2, zorder=4)
    lim = max(abs(df["change_pts"].min()), df["change_pts"].max()) + 3
    ax.set_ylim(-lim, lim)
    ax.text(worse / 2, -lim * 0.62, f"{worse} worse", ha="center", fontsize=19,
            fontweight="bold", color=INK)
    ax.text(worse + better / 2, lim * 0.62, f"{better} better", ha="center", fontsize=19,
            fontweight="bold", color=INK)
    ax.set_xlim(-1.2, len(df) + 0.2)
    ax.set_xticks([])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.0f}" if v else "0"))
    ax.set_xlabel("Each bar is one trust, biggest fall to biggest rise", fontsize=13.5, labelpad=10)
    return fig


def slide_long_waits(con, n, total):
    df = _q(con, "01_england_monthly.sql")
    col = "waits_12h_plus_from_decision_to_admit"
    last = df.iloc[-1]
    year_ago = df[df["month"] == last["month"] - pd.DateOffset(years=1)].iloc[0]
    change = 100 * (last[col] / year_ago[col] - 1)
    fig, ax = _slide(
        n, total,
        f"12-hour waits for a bed\nare up {change:.1f}% on last year",
        "Patients waiting 12+ hours in A&E between the decision to admit them\n"
        "and actually being admitted, England, each month.",
    )
    highlight = {year_ago["month"], last["month"]}
    colours = [ACCENT if m in highlight else CONTEXT for m in df["month"]]
    ax.bar(df["month"], df[col], width=22, color=colours, zorder=3)
    for row in (year_ago, last):
        ax.text(row["month"], row[col] + 1200, f"{row[col]:,.0f}", ha="center", va="bottom",
                fontsize=15, fontweight="bold", color=INK)
    ax.set_ylim(0, df[col].max() * 1.18)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1000:.0f}k" if v else "0"))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b\n%Y"))
    ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=[4, 10]))
    return fig


def slide_regions(con, n, total):
    df = _q(con, "05_region_latest.sql")
    short = {"SOUTH EAST": "South East", "LONDON": "London", "EAST OF ENGLAND": "East of England",
             "NORTH EAST AND YORKSHIRE": "NE & Yorkshire", "MIDLANDS": "Midlands",
             "SOUTH WEST": "South West", "NORTH WEST": "North West"}
    df["name"] = df["region"].str.replace("NHS ENGLAND ", "", regex=False).map(short)
    df = df.sort_values("pct_within_4h").reset_index(drop=True)
    gap = df["pct_within_4h"].max() - df["pct_within_4h"].min()
    fig, ax = _slide(
        n, total,
        f"A {gap:.0f}-point gap\nbetween regions",
        "Major A&E 4-hour performance by NHS England region, October 2026.\n"
        "Every region is more than 30 points short of the 95% standard.",
    )
    ax.set_position([0.30, 0.15, 0.615, 0.54])
    best = df["pct_within_4h"].max()
    colours = [ACCENT if p == best else CONTEXT for p in df["pct_within_4h"]]
    ax.barh(df["name"], df["pct_within_4h"], height=0.62, color=colours, zorder=3)
    for i, p in enumerate(df["pct_within_4h"]):
        ax.text(p + 1, i, f"{p:.1f}%", va="center", fontsize=15, fontweight="semibold", color=INK)
    ax.axvline(STANDARD, color=INK_2, linewidth=1.4, linestyle=(0, (5, 4)), zorder=2)
    ax.text(STANDARD, len(df) - 0.35, "95% standard", ha="right", va="bottom", fontsize=13.5,
            color=INK_2)
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(PCT)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=1, zorder=0)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(True)
    ax.spines["left"].set_color("#cfd4db")
    ax.tick_params(axis="y", labelsize=15, labelcolor=INK)
    return fig


SLIDES = [slide_trend, slide_trusts, slide_yoy, slide_long_waits, slide_regions]


def build(db_path: str | Path, out_dir: str | Path) -> list[Path]:
    from PIL import Image

    _use_inter()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    with duckdb.connect(str(db_path), read_only=True) as con:
        for i, make in enumerate(SLIDES, start=1):
            fig = make(con, i, len(SLIDES))
            path = out / f"{i:02d}_{make.__name__.removeprefix('slide_')}.png"
            fig.savefig(path, dpi=DPI, facecolor=BG)
            plt.close(fig)
            paths.append(path)
    images = [Image.open(p).convert("RGB") for p in paths]
    images[0].save(out / "nhs_ae_carousel.pdf", save_all=True, append_images=images[1:], resolution=DPI)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="data/nhs_ae.duckdb")
    parser.add_argument("--out", default="docs/carousel")
    args = parser.parse_args()
    for path in build(args.db, args.out):
        print(f"  {path}")


if __name__ == "__main__":
    main()
