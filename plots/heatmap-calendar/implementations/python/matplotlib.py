""" anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for filled cells (fields stops of the theme)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)
imprint_seq.set_bad(PAGE_BG)

# Column constants
DATE = "Date"  # role: date
COMMITS = "Daily Commits"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("commits.csv", parse_dates=["Date"])
np.random.seed(42)
dates = pd.date_range(start="2024-01-01", end="2024-12-31", freq="D")
n_days = len(dates)

# Developer-like activity: weekday bias, random off days and bursts
base = np.random.poisson(3, n_days)
weekday_mask = np.asarray(dates.dayofweek < 5)
weekday_bonus = np.random.poisson(2, n_days) * weekday_mask
zero_mask = np.random.random(n_days) < 0.15
spike_mask = np.random.random(n_days) < 0.05

activity = (base + weekday_bonus).astype(float)
activity[zero_mask] = 0
activity += np.random.randint(0, 15, n_days) * spike_mask

# Two weeks of vacation in August
vacation = np.asarray((dates.month == 8) & (dates.day >= 5) & (dates.day <= 19))
activity[vacation] = 0

# Project deadline spike in late March
deadline = np.asarray((dates.month == 3) & (dates.day >= 20))
activity[deadline] += np.random.randint(5, 12, int(deadline.sum()))

df = pd.DataFrame({DATE: dates, COMMITS: activity})

# Plot
# Calendar grid: weekdays as rows, weeks as columns; days with no activity stay empty
start = df[DATE].min().normalize()
week = (df[DATE] - start).dt.days.add(start.dayofweek) // 7
weekday = df[DATE].dt.dayofweek
n_weeks = week.max() + 1
grid = np.full((7, n_weeks), np.nan)
grid[weekday, week] = df[COMMITS].where(df[COMMITS] > 0)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

mesh = ax.pcolormesh(
    np.arange(n_weeks + 1),
    np.arange(8),
    np.ma.masked_invalid(grid),
    cmap=imprint_seq,
    vmin=np.nanmin(grid),
    vmax=np.nanmax(grid),
    edgecolors=PAGE_BG,
    linewidth=1.5,
)

# Weekday labels on the y-axis
ax.set_yticks(np.arange(7) + 0.5)
ax.set_yticklabels(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], fontsize=12, color=INK_SOFT)

# Month labels along the top, at the week where each month begins
months = df[DATE].dt.to_period("M")
first_week = week.groupby(months, sort=True).min()
ax.set_xticks(first_week.to_numpy())
ax.set_xticklabels([m.strftime("%b") for m in first_week.index.to_timestamp()], fontsize=12, color=INK_SOFT)
ax.xaxis.tick_top()

for spine in ax.spines.values():
    spine.set_visible(False)

ax.invert_yaxis()
ax.tick_params(colors=INK_SOFT, length=0)

# Colorbar
cbar = fig.colorbar(mesh, ax=ax, orientation="horizontal", pad=0.05, shrink=0.55, aspect=35)
cbar.ax.tick_params(labelsize=12, labelcolor=INK_SOFT, color=INK_SOFT)
cbar.set_label(f"{COMMITS} (blank = none)", fontsize=12, color=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

ax.set_title("heatmap-calendar · python · matplotlib · anyplot.ai", fontsize=14, fontweight="medium", color=INK, pad=20)

fig.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
