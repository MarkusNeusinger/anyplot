""" anyplot.ai
spiral-timeseries: Spiral Time Series Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 79/100 | Updated: 2026-12-03
"""

import os
import sys


# Prevent this file from shadowing the installed seaborn package
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not (p and os.path.abspath(p) == _this_dir)]

import matplotlib.cm as cm
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — ALWAYS first series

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

# Imprint sequential ramp for the spiral line (marks stops, per theme)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Constants
DAYS_PER_CYCLE = 365  # one revolution of the spiral is one year
R_MIN = 2.0  # radius where the first revolution starts
ARM_SPACING = 1.9  # radius gained per revolution (Archimedean spiral)
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_START_DAYS = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TEMPERATURE = "Daily Avg. Temp. (°C)"  # role: value
CYCLE_PERIOD = "Cycle period"  # role: cycle_period

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
np.random.seed(42)
dates = pd.date_range("2020-01-01", periods=5 * 365, freq="D")
doy = dates.day_of_year.to_numpy()
years_since_start = dates.year.to_numpy() - 2020
# Seasonal temperature: peak ~July, trough ~January, with warming trend + noise
temperature = (
    12.0 + 14.0 * np.sin(2 * np.pi * (doy - 80) / 365) + 0.4 * years_since_start + np.random.normal(0, 2.5, len(dates))
)
df = pd.DataFrame({DATE: dates, TEMPERATURE: temperature, CYCLE_PERIOD: "year"})

# Plot: reads only df and the constants above
day_of_year = df[DATE].dt.day_of_year.to_numpy()
year_num = (df[DATE].dt.year - df[DATE].dt.year.min()).to_numpy()
first_year = int(df[DATE].dt.year.min())
n_years = int(df[DATE].dt.year.nunique())
n = len(df)
temp = df[TEMPERATURE].to_numpy()

# Archimedean spiral: theta increases 2π per cycle, r grows with each revolution
theta = 2 * np.pi * np.arange(n) / DAYS_PER_CYCLE
r = R_MIN + ARM_SPACING * (theta / (2 * np.pi))

# Build colored line segments for the spiral
points = np.column_stack([theta, r]).reshape(-1, 1, 2)
segments = np.concatenate([points[:-1], points[1:]], axis=1)

norm = Normalize(vmin=np.nanmin(temp), vmax=np.nanmax(temp))
lc = LineCollection(segments, cmap=imprint_seq, norm=norm, linewidth=4.5, alpha=0.92, zorder=3)
lc.set_array(temp[:-1])

# Square canvas: spiral (left) beside two seaborn-native supplementary panels (right)
fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
gs = fig.add_gridspec(
    2,
    2,
    width_ratios=[1.35, 1],
    height_ratios=[1, 1],
    left=0.11,
    right=0.97,
    top=0.90,
    bottom=0.08,
    wspace=0.38,
    hspace=0.55,
)

ax = fig.add_subplot(gs[:, 0], projection="polar")
ax_trend = fig.add_subplot(gs[0, 1])
ax_season = fig.add_subplot(gs[1, 1])

# January at top, spiral growing clockwise
ax.set_facecolor(PAGE_BG)
ax.set_theta_zero_location("N")
ax.set_theta_direction(-1)
ax.add_collection(lc)

# Radial limits
r_outer = R_MIN + ARM_SPACING * n_years + 0.8
ax.set_ylim(0, r_outer)

# Month angular ticks and labels around the outer ring
month_angles_deg = [360.0 * (d - 1) / DAYS_PER_CYCLE for d in MONTH_START_DAYS]

ax.set_thetagrids(month_angles_deg, labels=MONTH_NAMES)
for label in ax.get_xticklabels():
    label.set_color(INK_SOFT)
    label.set_fontsize(12)
ax.tick_params(axis="x", pad=14, length=0)

# Remove radial tick marks and labels (they clutter the spiral)
ax.set_rticks([])
ax.set_yticklabels([])

# Year labels just outside the outer edge of each spiral arm (past Jan 1, clockwise);
# a background swatch means contrast never depends on the local spiral color.
year_label_angle = np.radians(10)
for yr in range(n_years):
    yr_r = R_MIN + ARM_SPACING * yr + 0.4
    ax.text(
        year_label_angle,
        yr_r,
        str(first_year + yr),
        ha="left",
        va="center",
        fontsize=10,
        color=INK,
        fontweight="bold",
        zorder=6,
        bbox={"boxstyle": "round,pad=0.12", "facecolor": PAGE_BG, "edgecolor": "none", "alpha": 0.85},
    )

# Show only spoke grid lines (months), hide concentric r-circles
ax.yaxis.grid(False)
ax.xaxis.grid(True, alpha=0.15, color=INK, linewidth=0.8)
ax.spines["polar"].set_visible(False)

# Colorbar below the spiral — horizontal, so it never competes with the month-label ring
sm = cm.ScalarMappable(cmap=imprint_seq, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, ax=ax, orientation="horizontal", pad=0.1, shrink=0.75, aspect=28)
cbar.set_label(TEMPERATURE, fontsize=9, color=INK, labelpad=6)
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

# Supplementary panel: annual warming trend (seaborn regplot over all daily obs.)
fractional_year = first_year + year_num + (day_of_year - 1) / DAYS_PER_CYCLE
sns.regplot(
    x=fractional_year,
    y=temp,
    ax=ax_trend,
    color=BRAND,
    scatter_kws={"alpha": 0.15, "s": 8},
    line_kws={"linewidth": 2.5},
)
ax_trend.set_title("Annual Warming Trend", fontsize=10, color=INK, pad=6)
ax_trend.set_xlabel("Year", fontsize=9, color=INK)
ax_trend.set_ylabel(TEMPERATURE, fontsize=9, color=INK)
ax_trend.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax_trend.set_xticks(first_year + np.arange(n_years))
sns.despine(ax=ax_trend)
ax_trend.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)

# Supplementary panel: seasonal cycle (seaborn lineplot aggregates mean ± sd across years)
sns.lineplot(x=day_of_year, y=temp, ax=ax_season, color=BRAND, errorbar="sd", linewidth=2.5)
ax_season.set_title("Seasonal Cycle", fontsize=10, color=INK, pad=6)
ax_season.set_xlabel("Month", fontsize=9, color=INK)
ax_season.set_ylabel(TEMPERATURE, fontsize=9, color=INK)
ax_season.set_xticks(MONTH_START_DAYS[::2])
ax_season.set_xticklabels(MONTH_NAMES[::2])
ax_season.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
sns.despine(ax=ax_season)
ax_season.yaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)

# Title
fig.suptitle("spiral-timeseries · python · seaborn · anyplot.ai", fontsize=13, fontweight="medium", color=INK, y=0.97)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
