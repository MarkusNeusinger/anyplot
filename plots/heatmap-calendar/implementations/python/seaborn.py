"""anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap


# Theme-adaptive chrome tokens (Imprint)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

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

# Imprint sequential ramp (fields: colored cells fill the plot), stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants
WEEKDAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]  # Monday at top

DATE = "Date"  # role: date
CONTRIBUTIONS = "Daily Contributions"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("activity.csv")
# One year of daily activity (GitHub-style contributions): more on weekdays, fewer
# on weekends, some zero days, and a capped maximum.
np.random.seed(42)
dates = pd.date_range(start="2024-01-01", end="2024-12-31", freq="D")
base_activity = np.random.exponential(scale=3, size=len(dates))
weekday_boost = np.where(dates.day_of_week < 5, 1.5, 0.6)
activity = np.clip((base_activity * weekday_boost).astype(int), 0, 15)
zero_mask = np.random.random(len(dates)) < 0.15
activity[zero_mask] = 0
df = pd.DataFrame({DATE: dates, CONTRIBUTIONS: activity})

# Plot
# Weekday (row) and week count from the first date's week (column) of each day
first_date = df[DATE].min()
weekday = df[DATE].dt.day_of_week
week_num = ((df[DATE] - first_date).dt.days + first_date.day_of_week) // 7
pivot_df = df.assign(weekday=weekday, week_num=week_num).pivot(
    index="weekday", columns="week_num", values=CONTRIBUTIONS
)

# Days outside the data (the ragged ends of the first and last week) stay empty
missing_mask = pivot_df.isna()

# Month labels sit above the week in which each month begins
month_starts = week_num.groupby(df[DATE].dt.month).min()
month_names = df[DATE].groupby(df[DATE].dt.month).first().dt.strftime("%b")

# Landscape canvas (16:9): the 52-week x 7-day grid is inherently wide
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Cell borders match the page so gaps read as punched out
sns.heatmap(
    pivot_df,
    ax=ax,
    mask=missing_mask,
    cmap=imprint_seq,
    linewidths=0.8,
    linecolor=PAGE_BG,
    cbar_kws={"label": CONTRIBUTIONS, "shrink": 0.7, "aspect": 18, "fraction": 0.035, "pad": 0.015},
    vmin=0,
    vmax=df[CONTRIBUTIONS].max(),
)

ax.set_yticks(np.arange(len(WEEKDAY_LABELS)) + 0.5)
ax.set_yticklabels(WEEKDAY_LABELS, fontsize=8, rotation=0, color=INK_SOFT)

ax.xaxis.set_ticks_position("top")
ax.xaxis.set_label_position("top")
ax.set_xticks(month_starts.to_numpy() + 0.5)
ax.set_xticklabels(month_names, fontsize=8, color=INK_SOFT)

ax.set_xlabel("")
ax.set_ylabel("")
ax.tick_params(top=False, bottom=False, left=False, right=False)

# Reserve headroom above the top-mounted month labels so the title doesn't clip
fig.subplots_adjust(top=0.86, bottom=0.06, left=0.08, right=0.91)
fig.suptitle("heatmap-calendar · python · seaborn · anyplot.ai", fontsize=12, y=0.96, color=INK)

# Colorbar chrome follows the theme
cbar = ax.collections[0].colorbar
cbar.ax.tick_params(labelsize=8, color=INK_SOFT, labelcolor=INK_SOFT)
cbar.ax.set_ylabel(CONTRIBUTIONS, fontsize=10, color=INK)
cbar.outline.set_edgecolor(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
