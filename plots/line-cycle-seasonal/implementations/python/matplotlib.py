""" anyplot.ai
line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-05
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Columns: set these to your table's column names
MONTH = "Month"  # role: season
YEAR = "Year"  # role: cycle
TEMP = "Avg. Temperature (°C)"  # role: value

# Constants
GAP_SPAN = 5  # empty x-units between neighbouring season groups

# Data: average monthly temperature (°C) in a mid-latitude city, 2000–2024
# Replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
np.random.seed(42)
n_years = 25
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
base_temp = np.array([-2.0, 0.0, 5.5, 11.5, 17.0, 21.5, 24.0, 23.0, 17.5, 11.0, 4.5, -0.5])
warming = np.array([0.05, 0.05, 0.04, 0.03, 0.03, 0.02, 0.02, 0.03, 0.03, 0.04, 0.05, 0.05])
temps = np.zeros((n_years, 12))
for y in range(n_years):
    temps[y] = base_temp + warming * y + np.random.normal(0, 0.7, 12)
df = pd.DataFrame(
    {MONTH: np.tile(month_names, n_years), YEAR: np.repeat(2000 + np.arange(n_years), 12), TEMP: temps.ravel()}
)

# Plot
groups = [(name, rows.sort_values(YEAR)) for name, rows in df.groupby(MONTH, sort=False)]
group_span = max(len(rows) for _, rows in groups) - 1
x_group_starts = np.arange(len(groups)) * (group_span + GAP_SPAN)
tick_positions = x_group_starts + group_span / 2

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for m, (_, rows) in enumerate(groups):
    x_vals = x_group_starts[m] + np.arange(len(rows))
    y_vals = rows[TEMP].to_numpy()
    mean_y = np.nanmean(y_vals)

    # Thin subseries line with year markers (Imprint brand green)
    ax.plot(x_vals, y_vals, color=BRAND, linewidth=1.2, alpha=0.75, zorder=2)
    ax.scatter(x_vals, y_vals, color=BRAND, s=16, alpha=0.75, zorder=3, linewidths=0)

    # Horizontal mean reference line spanning the full group width
    ax.hlines(mean_y, x_group_starts[m], x_group_starts[m] + group_span, colors=INK, linewidth=2.0, zorder=4)

# Subtle vertical separators between month groups
for m in range(1, len(groups)):
    sep_x = x_group_starts[m] - GAP_SPAN / 2
    ax.axvline(sep_x, color=INK_MUTED, linewidth=0.5, alpha=0.3)

# Trend callout: the season with the steepest fitted rise over the years
slopes = [np.polyfit(rows[YEAR][rows[TEMP].notna()], rows[TEMP].dropna(), 1)[0] for _, rows in groups]
steep = int(np.argmax(slopes))
steep_rows = groups[steep][1]
steep_change = slopes[steep] * (steep_rows[YEAR].max() - steep_rows[YEAR].min())
ax.text(
    0.97,
    0.88,
    f"{steep_change:+.1f}°C {groups[steep][0]} trend\n{steep_rows[YEAR].min()} → {steep_rows[YEAR].max()}",
    fontsize=7,
    color=INK_SOFT,
    ha="right",
    va="top",
    style="italic",
    transform=ax.transAxes,
    bbox={"facecolor": ELEVATED_BG, "edgecolor": INK_MUTED, "alpha": 0.85, "pad": 3, "boxstyle": "round,pad=0.3"},
)

# Axes
ax.set_xticks(tick_positions)
ax.set_xticklabels([name for name, _ in groups], fontsize=8, color=INK_SOFT)
ax.tick_params(axis="x", length=0)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)
ax.set_ylabel(TEMP, fontsize=10, color=INK)

# Grid (y-axis only, very subtle)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK, zorder=0)

# Spines
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)

# X limits — slight padding beyond outermost groups
ax.set_xlim(x_group_starts[0] - 3, x_group_starts[-1] + group_span + 3)

# Title (54 chars < 67 baseline → default fontsize=12)
title = "line-cycle-seasonal · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="medium", color=INK)

# Legend
handles = [
    Line2D([0], [0], color=BRAND, linewidth=1.5, label=f"Yearly observations ({df[YEAR].min()}–{df[YEAR].max()})"),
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
