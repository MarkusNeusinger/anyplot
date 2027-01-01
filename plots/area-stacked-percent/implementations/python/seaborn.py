"""anyplot.ai
area-stacked-percent: 100% Stacked Area Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
YEAR = "Year"  # role: time
CROP = "Crop"  # role: category
AREA = "Area (thousand hectares)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("cropland.csv")
# Invented farming region: crop shares (%) move smoothly between 2010 and 2024, bottom to top
years = np.arange(2010, 2025)
crops = ["Soy", "Maize", "Peas", "Barley", "Wheat"]
share_2010 = np.array([14, 12, 2, 23, 49]) / 100
share_2024 = np.array([34, 24, 7, 5, 30]) / 100
total = np.linspace(600, 620, len(years))
blend = np.linspace(0, 1, len(years))[:, None]
shares = share_2010 * (1 - blend) + share_2024 * blend
area = shares * total[:, None]
df = pd.DataFrame({YEAR: np.tile(years, len(crops)), CROP: np.repeat(crops, len(years)), AREA: area.T.ravel().round(1)})

# Plot: reads only df and the constants above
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
    },
)

order = list(dict.fromkeys(df[CROP]))
n_cat = len(order)
palette = dict(zip(order, IMPRINT_PALETTE[:n_cat], strict=True))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)

# seaborn's weighted histogram with multiple="fill" normalizes every year to 100 %
sns.histplot(
    data=df,
    x=YEAR,
    hue=CROP,
    weights=AREA,
    hue_order=order[::-1],
    multiple="fill",
    discrete=True,
    element="poly",
    palette=palette,
    alpha=0.9,
    linewidth=0.8,
    edgecolor=PAGE_BG,
    legend=True,
    ax=ax,
)

ax.set_title("area-stacked-percent · python · seaborn · anyplot.ai", fontsize=12, color=INK)
ax.set_xlabel(YEAR, fontsize=10)
ax.set_ylabel("Share of cropland (%)", fontsize=10)
ax.tick_params(axis="both", labelsize=8)
ax.set_xlim(df[YEAR].min(), df[YEAR].max())
ax.set_ylim(0, 1)
ax.set_yticks(np.linspace(0, 1, 6), [f"{int(v * 100)}" for v in np.linspace(0, 1, 6)])
ax.set_xticks(np.arange(df[YEAR].min(), df[YEAR].max() + 1, 2))
ax.yaxis.grid(True, linewidth=0.6)
ax.set_axisbelow(True)
sns.despine(ax=ax)

sns.move_legend(
    ax,
    "center left",
    bbox_to_anchor=(1.01, 0.5),
    title=CROP,
    fontsize=8,
    title_fontsize=9,
    frameon=True,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)

fig.subplots_adjust(left=0.08, right=0.87, top=0.92, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
