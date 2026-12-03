""" anyplot.ai
line-yield-curve: Yield Curve (Interest Rate Term Structure)
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-03
"""

import os
import sys


# Prevent local files (matplotlib.py, etc.) from shadowing installed packages
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir in sys.path:
    sys.path.remove(_script_dir)
if "" in sys.path:
    sys.path.remove("")
if "." in sys.path:
    sys.path.remove(".")

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens — Imprint palette (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint categorical palette — hybrid-v3 sort, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEMANTIC_RED = "#AE3030"  # Imprint anchor — bad / loss / error

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
SHORT_YEARS = 2  # the "2s10s" spread: short end of the inversion zone
LONG_YEARS = 10  # long end of the inversion zone

# Columns: set these to your table's column names
DATE = "Date"  # role: date
MATURITY = "Maturity"  # role: maturity
MATURITY_YEARS = "Maturity (years)"  # role: maturity_years
YIELD = "Yield (%)"  # role: yield_pct

# Data: replace this block with your own table, for example df = pd.read_csv("yields.csv")
maturities = ["1M", "3M", "6M", "1Y", "2Y", "3Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
maturity_years = [1 / 12, 0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30]
curves = {
    "2021-07-15 (Normal)": [0.05, 0.05, 0.06, 0.09, 0.25, 0.46, 0.83, 1.13, 1.34, 1.86, 1.99],
    "2023-07-15 (Inverted)": [5.28, 5.40, 5.47, 5.40, 4.87, 4.55, 4.18, 4.07, 3.98, 4.22, 4.05],
    "2024-09-15 (Partly inverted)": [4.96, 4.92, 4.72, 4.25, 3.60, 3.48, 3.44, 3.52, 3.65, 4.03, 4.01],
}
df = pd.DataFrame(
    {
        DATE: [date for date in curves for _ in maturities],
        MATURITY: maturities * len(curves),
        MATURITY_YEARS: maturity_years * len(curves),
        YIELD: [y for yields in curves.values() for y in yields],
    }
)

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

n_curves = df[DATE].nunique()
sns.lineplot(
    data=df,
    x=MATURITY_YEARS,
    y=YIELD,
    hue=DATE,
    style=DATE,
    markers=True,
    dashes=False,
    palette=IMPRINT_PALETTE[:n_curves],
    linewidth=2.5,
    markersize=8,
    ax=ax,
)

# Shade the inversion zone of the curve with the widest short-over-long spread (semantic red: loss / danger)
table = df.pivot_table(index=MATURITY_YEARS, columns=DATE, values=YIELD, sort=False)
years = table.index.to_numpy(dtype=float)
x_short = years[np.abs(years - SHORT_YEARS).argmin()]
x_long = years[np.abs(years - LONG_YEARS).argmin()]
spread = table.loc[x_short] - table.loc[x_long]
if x_short < x_long and spread.max() > 0:
    inverted = spread.idxmax()
    y_short = table.loc[x_short, inverted]
    y_long = table.loc[x_long, inverted]
    labels = df.drop_duplicates(MATURITY_YEARS).set_index(MATURITY_YEARS)[MATURITY]
    ax.fill_between([x_short, x_long], y_long, y_short, alpha=0.18, color=SEMANTIC_RED, zorder=0)
    ax.annotate(
        f"{labels.loc[x_short]}–{labels.loc[x_long]} Inversion",
        xy=(np.sqrt(x_short * x_long), y_short),
        xytext=(0, 8),
        textcoords="offset points",
        fontsize=10,
        color=INK,
        ha="center",
        va="bottom",
    )

# Style
title = "U.S. Treasury Yield Curves · line-yield-curve · python · seaborn · anyplot.ai"
n = len(title)
title_fontsize = max(8, round(12 * 67 / n)) if n > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)
ax.set_xlabel(MATURITY, fontsize=10, color=INK)
ax.set_ylabel(YIELD, fontsize=10, color=INK)

ax.set_xscale("log")
ticks = df.drop_duplicates(MATURITY_YEARS)
ax.set_xticks(ticks[MATURITY_YEARS])
ax.set_xticklabels(ticks[MATURITY], fontsize=8)
ax.xaxis.set_minor_locator(mticker.NullLocator())
ax.xaxis.set_minor_formatter(mticker.NullFormatter())
ax.tick_params(axis="y", labelsize=8)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8)

# Seaborn-idiomatic refinements
sns.despine(ax=ax)
handles, labels = ax.get_legend_handles_labels()
ax.legend(handles, labels, loc="center left", title=DATE, fontsize=8, title_fontsize=9, frameon=False)

# Save — no bbox_inches='tight' (avoids canvas trimming from 3200×1800)
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
