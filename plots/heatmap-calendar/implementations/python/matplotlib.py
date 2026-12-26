""" anyplot.ai
heatmap-calendar: Basic Calendar Heatmap
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.patches import Patch, Rectangle


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
DRY_TILE = "#E3E0D3" if THEME == "light" else "#3A3934"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for filled cells (fields stops of the theme)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants: rain classes in mm (upper bounds), the key's labels follow from them
LEVELS = [2, 5, 10, 20]
FIG_W, FIG_H = 8, 4.5

# Column constants
DATE = "Date"  # role: date
RAIN = "Daily rain (mm)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("rain.csv", parse_dates=["Date"])
rng = np.random.default_rng(42)
dates = pd.date_range(start="2024-01-01", end="2025-12-31", freq="D")

# Wet days are more likely and heavier in autumn; about half the days stay dry
autumn = np.exp(-0.5 * ((dates.day_of_year.to_numpy() - 290) / 45) ** 2)
is_wet = rng.random(len(dates)) < 0.42 + 0.33 * autumn
amount = rng.gamma(0.9, 3.0 + 9.0 * autumn)
rain = np.where(is_wet, np.clip(np.round(amount, 1), 0.2, 47.0), 0.0)

# Six dry weeks from late March 2025
rain[(dates >= "2025-03-24") & (dates < "2025-05-05")] = 0.0

# Wettest day of the record, then two gaps without a reading (4 and 6 days)
rain[dates == "2025-10-22"] = 48.0
rain[(dates >= "2024-07-09") & (dates <= "2024-07-12")] = np.nan
rain[(dates >= "2025-09-02") & (dates <= "2025-09-07")] = np.nan

df = pd.DataFrame({DATE: dates, RAIN: rain})

# Plot
# Rain classes: 0 is class 0, the rest fall into even steps of the ramp
class_labels = ["0", f"up to {LEVELS[0]}"]
class_labels += [f"{a}–{b}" for a, b in zip(LEVELS[:-1], LEVELS[1:], strict=True)] + [f"over {LEVELS[-1]}"]
step_colors = imprint_seq(np.linspace(0, 1, len(class_labels) - 1))
class_cmap = ListedColormap([DRY_TILE, *step_colors])
rain_class = np.where(df[RAIN] > 0, 1 + np.digitize(df[RAIN], LEVELS, right=True), 0)

years = sorted(df[DATE].dt.year.unique())
weeks = {}
for year in years:
    days = df[DATE][df[DATE].dt.year == year]
    monday = days.min().normalize() - pd.Timedelta(days=days.min().day_of_week)
    weeks[year] = (df[DATE] - monday).dt.days // 7
n_weeks = max(weeks[year][df[DATE].dt.year == year].max() for year in years) + 1

# Layout: square tiles, so the grid height follows from the tile width
left, right = 0.075, 0.985
tile = (right - left) * FIG_W / n_weeks
grid_h = 7 * tile / FIG_H
header_h = 0.06
bottom_key, top_title = 0.15, 0.90
spare = max(top_title - bottom_key - len(years) * (grid_h + header_h), 0.0)
pad = spare / (len(years) + 1)

fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=400, facecolor=PAGE_BG)
for k, year in enumerate(years):
    top = top_title - pad * (k + 1) - (grid_h + header_h) * k - header_h
    ax = fig.add_axes((left, top - grid_h, right - left, grid_h), facecolor=PAGE_BG)
    in_year = (df[DATE].dt.year == year).to_numpy()
    grid = np.full((7, n_weeks), np.nan)
    grid[df[DATE].dt.day_of_week[in_year], weeks[year][in_year]] = rain_class[in_year]
    missing = np.full((7, n_weeks), False)
    gap = in_year & df[RAIN].isna().to_numpy()
    missing[df[DATE].dt.day_of_week[gap], weeks[year][gap]] = True
    grid[missing] = np.nan

    ax.pcolormesh(
        np.arange(n_weeks + 1),
        np.arange(8),
        np.ma.masked_invalid(grid),
        cmap=class_cmap,
        vmin=-0.5,
        vmax=len(class_labels) - 0.5,
        edgecolors=PAGE_BG,
        linewidth=1.2,
    )
    # Days without a reading: an outlined, empty tile
    for r, c in zip(*np.nonzero(missing), strict=True):
        ax.add_patch(Rectangle((c + 0.08, r + 0.08), 0.84, 0.84, fill=False, edgecolor=INK_SOFT, linewidth=0.8))

    ax.set_xlim(0, n_weeks)
    ax.set_ylim(7, 0)
    ax.set_yticks(np.arange(7) + 0.5)
    ax.set_yticklabels(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], fontsize=8, color=INK_SOFT)
    ax.set_xticks([])
    ax.tick_params(axis="y", length=0, pad=3)
    for spine in ax.spines.values():
        spine.set_visible(False)

    # Year in bold and each month's name over the week in which the month begins
    ax.text(-1.0, -0.45, str(year), fontsize=11, fontweight="bold", color=INK, ha="right", va="bottom", clip_on=False)
    month = df[DATE][in_year].dt.to_period("M")
    first_week = weeks[year][in_year].groupby(month, sort=True).min()
    for period, w in first_week.items():
        ax.text(
            w + 0.1, -0.45, period.strftime("%b"), fontsize=9, color=INK_SOFT, ha="left", va="bottom", clip_on=False
        )

# Key below the grids replaces a color bar
handles = [Patch(facecolor=c, edgecolor="none") for c in class_cmap.colors]
handles.append(Patch(facecolor="none", edgecolor=INK_SOFT, linewidth=1.0))
legend = fig.legend(
    handles,
    [*class_labels, "no reading"],
    title=RAIN,
    ncol=len(handles),
    loc="lower center",
    bbox_to_anchor=(0.5, 0.03),
    frameon=False,
    fontsize=9,
    title_fontsize=10,
    handlelength=1.3,
    handleheight=1.3,
    columnspacing=1.8,
    labelcolor=INK_SOFT,
)
legend.get_title().set_color(INK_SOFT)

fig.suptitle("heatmap-calendar · python · matplotlib · anyplot.ai", fontsize=14, fontweight="medium", color=INK, y=0.96)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
