""" anyplot.ai
line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
"""

import os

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

# Imprint palette: all eight positions, first series always #009E73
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
GROUP_WIDTH = 1.0  # width of one season group on the x axis
GAP = 0.28  # empty space between neighbouring groups

# Columns: set these to your table's column names
SEASON = "Month"  # role: season
CYCLE = "Year"  # role: cycle
VALUE = "Avg Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
# Monthly average temperatures (°C) over 24 years for a mid-latitude city,
# with a warming trend of ~0.035 °C/year inside each month's subseries
np.random.seed(42)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
base_temps = [1.8, 3.2, 7.5, 12.1, 17.0, 21.3, 24.1, 23.6, 18.8, 13.0, 6.8, 2.9]
rows = []
for yi, year in enumerate(range(2000, 2024)):
    for month_name, base_temp in zip(month_names, base_temps, strict=True):
        rows.append({SEASON: month_name, CYCLE: year, VALUE: base_temp + 0.035 * yi + np.random.normal(0, 0.7)})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
seasons = list(pd.unique(df[SEASON]))
n_seasons = len(seasons)
group_starts = np.arange(n_seasons) * (GROUP_WIDTH + GAP)
group_centers = group_starts + GROUP_WIDTH / 2
n_cycles = df[CYCLE].nunique()
cycle_rank = df[CYCLE].rank(method="dense") - 1
season_idx = df[SEASON].map({s: i for i, s in enumerate(seasons)})

# Absolute x-position per row: years spread evenly inside their month's group
df["x_pos"] = group_starts[season_idx] + cycle_rank * GROUP_WIDTH / max(n_cycles - 1, 1)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Chronological subseries lines via seaborn lineplot — one line per month (units=SEASON)
# estimator=None draws raw observations; each month's years form a connected line
sns.lineplot(
    data=df,
    x="x_pos",
    y=VALUE,
    units=SEASON,
    estimator=None,
    color=IMPRINT_PALETTE[0],
    linewidth=1.5,
    alpha=0.75,
    ax=ax,
    zorder=2,
)

# Horizontal reference lines at each group's mean (key visual for seasonal comparison)
means = df.groupby(SEASON, sort=False)[VALUE].mean()
ax.hlines(means.to_numpy(), group_starts, group_starts + GROUP_WIDTH, colors=INK, linewidth=2.0, alpha=0.85, zorder=3)

# Vertical dividers between seasonal groups
for x_start in group_starts[1:]:
    ax.axvline(x_start - GAP / 2, color=INK_MUTED, linewidth=0.6, alpha=0.4, zorder=1)

# Warming annotation on the warmest month — the within-season upward slope tells the climate story
peak_season = means.idxmax()
peak_df = df[df[SEASON] == peak_season].sort_values(CYCLE)
peak_warming = peak_df[VALUE].iloc[-1] - peak_df[VALUE].iloc[0]
ax.text(
    group_centers[seasons.index(peak_season)],
    peak_df[VALUE].max() + 0.8,
    f"+{peak_warming:.1f}°C ({peak_df[CYCLE].iloc[0]}→{peak_df[CYCLE].iloc[-1]})",
    ha="center",
    va="bottom",
    fontsize=6.5,
    color=INK_SOFT,
    style="italic",
)

# Style
ax.set_xticks(group_centers)
ax.set_xticklabels(seasons, fontsize=8, color=INK_SOFT)
ax.tick_params(axis="x", length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax.set_xlim(group_starts[0] - 0.18, group_starts[-1] + GROUP_WIDTH + 0.18)

ax.set_xlabel(SEASON, fontsize=10, color=INK)
ax.set_ylabel(VALUE, fontsize=10, color=INK)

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
