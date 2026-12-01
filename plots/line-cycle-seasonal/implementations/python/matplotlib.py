"""anyplot.ai
line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
Library: matplotlib 3.11.0 | Python 3.13.13
Quality: pending | Created: 2026-06-15
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order (position 1 is always the first series)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Column constants
SEASON = "Month"  # role: season
CYCLE = "Year"  # role: cycle
VALUE = "Avg. Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
rng = np.random.default_rng(42)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
years = np.arange(2000, 2025)
# Seasonal baseline (Northern Hemisphere mid-latitude, °C) and warming rate per year per month
base_temp = np.array([-2.0, 0.0, 5.5, 11.5, 17.0, 21.5, 24.0, 23.0, 17.5, 11.0, 4.5, -0.5])
warming = np.array([0.05, 0.05, 0.04, 0.03, 0.03, 0.02, 0.02, 0.03, 0.03, 0.04, 0.05, 0.05])
df = pd.DataFrame(
    {
        SEASON: np.repeat(month_names, len(years)),
        CYCLE: np.tile(years, len(month_names)),
        VALUE: np.concatenate(
            [base_temp[m] + warming[m] * (years - years[0]) + rng.normal(0, 0.7, len(years)) for m in range(12)]
        ),
    }
)

# Plot
groups = list(df.groupby(SEASON, sort=False))
n_cycles = int(df.groupby(SEASON, sort=False)[CYCLE].count().max())
group_span = n_cycles - 1  # points spaced 1 apart
gap_span = 5
x_group_starts = np.arange(len(groups)) * (group_span + gap_span)
tick_positions = x_group_starts + group_span / 2
brand = IMPRINT_PALETTE[0]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for x0, (_season, rows) in zip(x_group_starts, groups, strict=True):
    rows = rows.sort_values(CYCLE)
    x_vals = x0 + np.arange(len(rows))
    y_vals = rows[VALUE].to_numpy()

    # Thin subseries line with one marker per cycle
    ax.plot(x_vals, y_vals, color=brand, linewidth=1.2, alpha=0.75, zorder=2)
    ax.scatter(x_vals, y_vals, color=brand, s=26, alpha=0.75, zorder=3, linewidths=0)

    # Horizontal mean reference line spanning the full group width
    ax.hlines(y_vals.mean(), x0, x0 + group_span, colors=INK, linewidth=2.0, zorder=4)

# Subtle vertical separators between groups
for x0 in x_group_starts[1:]:
    ax.axvline(x0 - gap_span / 2, color=INK_MUTED, linewidth=0.5, alpha=0.3)

# Trend callout for the first group, linked to its last point with an arrow
first_season, first_rows = groups[0]
first_rows = first_rows.sort_values(CYCLE)
slope = np.polyfit(first_rows[CYCLE], first_rows[VALUE], 1)[0]
span_years = first_rows[CYCLE].max() - first_rows[CYCLE].min()
ax.annotate(
    f"{first_season} trend: {slope * span_years:+.1f}°C\n{first_rows[CYCLE].min()} → {first_rows[CYCLE].max()}",
    xy=(x_group_starts[0] + len(first_rows) - 1, first_rows[VALUE].iloc[-1]),
    xytext=(x_group_starts[0] + 1, first_rows[VALUE].mean() + 8),
    fontsize=8,
    color=INK_SOFT,
    ha="left",
    va="bottom",
    style="italic",
    arrowprops={"arrowstyle": "->", "color": INK_SOFT, "linewidth": 0.8, "shrinkA": 2, "shrinkB": 3},
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_MUTED, "alpha": 0.85, "boxstyle": "round,pad=0.3"},
    zorder=5,
)

# Axes
ax.set_xticks(tick_positions)
ax.set_xticklabels([season for season, _ in groups], fontsize=8, color=INK_SOFT)
ax.tick_params(axis="x", length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax.set_ylabel(VALUE, fontsize=10, color=INK)

# Grid (y-axis only, very subtle)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK, zorder=0)

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# X limits — slight padding beyond outermost groups
ax.set_xlim(x_group_starts[0] - 3, x_group_starts[-1] + group_span + 3)

# Title
title = "line-cycle-seasonal · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)

# Legend
handles = [
    Line2D([0], [0], color=brand, linewidth=1.5, label=f"Yearly observations ({df[CYCLE].min()}–{df[CYCLE].max()})"),
    Line2D([0], [0], color=INK, linewidth=2.0, label="Monthly mean"),
]
leg = ax.legend(handles=handles, fontsize=8, loc="upper left", framealpha=0.9)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Layout — fixed subplots_adjust instead of bbox_inches='tight' (avoids canvas drift)
fig.subplots_adjust(left=0.08, right=0.98, top=0.91, bottom=0.10)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
