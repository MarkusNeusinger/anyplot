"""anyplot.ai
line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Created: 2026-06-15
"""

import os
import sys


# Remove this script's directory from sys.path so 'import seaborn' finds the installed
# library rather than this file (Python adds the script dir to sys.path[0] automatically)
_script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _script_dir]

import matplotlib.lines as mlines
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
GROUP_WIDTH = 1.0  # width of one month's group on the shared x axis
GAP = 0.28  # empty space between neighbouring groups

# Columns: set these to your table's column names
MONTH = "Month"  # role: season
YEAR = "Year"  # role: cycle
TEMP = "Avg temperature (°C)"  # role: value
X_POS = "Position in panel"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("climate.csv")
# Monthly average temperatures (°C) over 24 years for a mid-latitude city,
# with a warming trend of ~0.035 °C per year inside every month's subseries
np.random.seed(42)
years = np.arange(2000, 2024)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
base_temps = [1.8, 3.2, 7.5, 12.1, 17.0, 21.3, 24.1, 23.6, 18.8, 13.0, 6.8, 2.9]
rows = []
for yi, year in enumerate(years):
    for month_name, base_temp in zip(month_names, base_temps, strict=True):
        rows.append({MONTH: month_name, YEAR: year, TEMP: base_temp + 0.035 * yi + np.random.normal(0, 0.7)})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
# Layout: one group per month in order of appearance, years spread evenly inside each group
months = df[MONTH].unique()
cycles = np.sort(df[YEAR].unique())
group_starts = np.arange(len(months)) * (GROUP_WIDTH + GAP)
group_centers = group_starts + GROUP_WIDTH / 2
month_start = dict(zip(months, group_starts, strict=True))
cycle_offset = dict(zip(cycles, np.linspace(0, GROUP_WIDTH, len(cycles)), strict=True))
df[X_POS] = df[MONTH].map(month_start) + df[YEAR].map(cycle_offset)
month_means = df.groupby(MONTH, sort=False)[TEMP].mean()

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Chronological subseries: one connected line per month (units=MONTH), raw observations (estimator=None)
sns.lineplot(
    data=df,
    x=X_POS,
    y=TEMP,
    units=MONTH,
    estimator=None,
    color=IMPRINT_PALETTE[0],
    linewidth=1.5,
    alpha=0.75,
    ax=ax,
    zorder=2,
)

# Horizontal reference line at each group's mean: the key visual for comparing seasons
for month, mean_val in month_means.items():
    ax.hlines(
        mean_val, month_start[month], month_start[month] + GROUP_WIDTH, colors=INK, linewidth=2.0, alpha=0.85, zorder=3
    )

# Light vertical dividers between the groups
for start in group_starts[1:]:
    ax.axvline(start - GAP / 2, color=INK_MUTED, linewidth=0.6, alpha=0.4, zorder=1)

# Callout on the warmest month: its first-to-last change tells the within-season trend
peak_month = month_means.idxmax()
peak_df = df[df[MONTH] == peak_month].sort_values(YEAR)
peak_change = peak_df[TEMP].iloc[-1] - peak_df[TEMP].iloc[0]
peak_row = peak_df.loc[peak_df[TEMP].idxmax()]
ax.annotate(
    f"{peak_change:+.1f}°C ({peak_df[YEAR].iloc[0]}→{peak_df[YEAR].iloc[-1]})",
    xy=(peak_row[X_POS], peak_row[TEMP]),
    xytext=(0, 6),
    textcoords="offset points",
    ha="center",
    va="bottom",
    fontsize=8,
    color=INK_SOFT,
    style="italic",
)

# Style
ax.set_xticks(group_centers)
ax.set_xticklabels(months, fontsize=8, color=INK_SOFT)
ax.tick_params(axis="x", length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ymin, ymax = ax.get_ylim()
ax.set_ylim(ymin, ymax + 0.08 * (ymax - ymin))  # headroom for the callout
ax.set_xlim(group_starts[0] - 0.18, group_starts[-1] + GROUP_WIDTH + 0.18)

ax.set_xlabel(MONTH, fontsize=10, color=INK)
ax.set_ylabel(TEMP, fontsize=10, color=INK)

title = "line-cycle-seasonal · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK, pad=10)

sns.despine(ax=ax, top=True, right=True)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)

ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK, zorder=0)
ax.set_axisbelow(True)

# Legend for the two visual elements
trend_handle = mlines.Line2D([], [], color=IMPRINT_PALETTE[0], linewidth=1.5, label="Yearly values")
mean_handle = mlines.Line2D([], [], color=INK, linewidth=2.0, label="Monthly mean")
ax.legend(
    handles=[trend_handle, mean_handle],
    fontsize=8,
    loc="upper left",
    frameon=True,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    labelcolor=INK_SOFT,
)

fig.subplots_adjust(left=0.08, right=0.97, top=0.90, bottom=0.12)

# Save — no bbox_inches='tight' (would trim canvas away from exact 3200×1800 target)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
