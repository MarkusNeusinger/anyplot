""" anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.cm import ScalarMappable
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap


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
BOUNDS = [0, 5, 10, 15, 25, 50, 75]  # six value classes, drawn as six equal color blocks

DATE = "Date"  # role: date
PM25 = "Fine dust PM2.5, daily mean (µg/m³)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("air_quality.csv")
# Two years of daily fine dust in an invented valley town: a smooth winter peak, low
# summers, and nine inversion episodes of 4 to 9 days above 25 between November and February.
rng = np.random.default_rng(42)
dates = pd.date_range(start="2024-01-01", end="2025-12-31", freq="D")
season = np.cos(2 * np.pi * (dates.day_of_year.to_numpy() - 15) / 365.25)  # 1 in mid-January, -1 in July
pm25 = (9.5 + 4.5 * season) * np.exp(rng.normal(0, 0.3, len(dates)))
pm25 = np.clip(pm25, 3, 24)

episodes = [  # (first day, length in days, peak value)
    ("2024-01-08", 6, 48),
    ("2024-02-03", 5, 62),
    ("2024-11-18", 7, 75),
    ("2024-12-09", 9, 40),
    ("2025-01-05", 8, 55),
    ("2025-01-22", 4, 36),
    ("2025-02-11", 5, 68),
    ("2025-11-20", 6, 44),
    ("2025-12-12", 7, 58),
]
for first_day, length, peak in episodes:
    rise_and_fall = np.sin(np.pi * np.arange(1, length + 1) / (length + 1))
    start = dates.get_loc(pd.Timestamp(first_day))
    pm25[start : start + length] = 28 + (peak - 28) * rise_and_fall / rise_and_fall.max()

df = pd.DataFrame({DATE: dates, PM25: pm25.round(1)})

# Plot
# Six equal blocks, each one an even step of the ramp
colors = [imprint_seq(i / (len(BOUNDS) - 2)) for i in range(len(BOUNDS) - 1)]
cmap = ListedColormap(colors)
norm = BoundaryNorm(BOUNDS, cmap.N, clip=True)

# Landscape canvas (16:9): one 53-week x 7-day grid per year, square tiles
fig = plt.figure(figsize=(8, 4.5), dpi=400)
fig_w, fig_h = fig.get_size_inches()

years = sorted(df[DATE].dt.year.unique())
n_weeks = 53  # a year spans at most 53 Monday-to-Sunday columns
left, grid_w = 0.075, 0.905
tile = grid_w * fig_w / n_weeks  # inches per tile, equal in both directions
grid_h = 7 * tile / fig_h
grid_tops = np.linspace(0.80, 0.80 - 0.30 * (len(years) - 1), len(years))

for year, top in zip(years, grid_tops, strict=True):
    sub = df[df[DATE].dt.year == year]
    # Every column is one Monday-to-Sunday week, whatever weekday the year begins on
    first_monday = pd.Timestamp(year=year, month=1, day=1) - pd.Timedelta(
        days=pd.Timestamp(year=year, month=1, day=1).day_of_week
    )
    week_num = (sub[DATE] - first_monday).dt.days // 7
    pivot_df = (
        sub.assign(weekday=sub[DATE].dt.day_of_week, week_num=week_num)
        .pivot(index="weekday", columns="week_num", values=PM25)
        .reindex(index=range(7), columns=range(n_weeks))
    )

    ax = fig.add_axes((left, top - grid_h, grid_w, grid_h))
    # Days outside the data (before 1 January and after 31 December) stay blank
    sns.heatmap(
        pivot_df, ax=ax, mask=pivot_df.isna(), cmap=cmap, norm=norm, linewidths=0.6, linecolor=PAGE_BG, cbar=False
    )
    ax.set_aspect("equal")

    ax.set_yticks(np.arange(7) + 0.5)
    ax.set_yticklabels(WEEKDAY_LABELS, fontsize=7, rotation=0, color=INK_SOFT)
    ax.set_xticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.tick_params(left=False, pad=2)
    for spine in ax.spines.values():
        spine.set_visible(False)

    # Month names sit above the week in which each month begins; the year stands beside them
    month_starts = week_num.groupby(sub[DATE].dt.month).min()
    month_names = sub[DATE].groupby(sub[DATE].dt.month).first().dt.strftime("%b")
    for start_week, name in zip(month_starts, month_names, strict=True):
        ax.text(start_week, -0.45, name, ha="left", va="bottom", fontsize=8, color=INK_SOFT)
    ax.text(
        -0.5,
        -0.45,
        str(year),
        ha="right",
        va="bottom",
        fontsize=10,
        fontweight="bold",
        color=INK,
        transform=ax.transData,
    )

fig.suptitle("heatmap-calendar · python · seaborn · anyplot.ai", fontsize=12, y=0.96, color=INK)

# Color bar below the grids: six equal blocks labeled at their edges
cbar_w = 0.5
cax = fig.add_axes((0.5 - cbar_w / 2, 0.20, cbar_w, 0.035))
cbar = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=cax, orientation="horizontal", ticks=BOUNDS)
cbar.set_label(PM25, fontsize=10, color=INK)
cbar.ax.tick_params(labelsize=8, color=INK_SOFT, labelcolor=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
