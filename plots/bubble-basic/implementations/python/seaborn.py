""" anyplot.ai
bubble-basic: Basic Bubble Chart
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import FuncFormatter


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Theme setup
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

# Columns: set these to your table's column names
SPENDING = "Healthcare Spending ($ per person per year)"  # role: x
MORTALITY = "Child Mortality (per 1,000 births)"  # role: y
POPULATION = "Population (M)"  # role: size
TIER = "Income Tier"  # role: extra

# Data: countries, healthcare spending vs child mortality, bubble = population.
# Replace this block with your own table, for example df = pd.read_csv("countries.csv")
np.random.seed(42)

tier_params = [
    ("Low Income", 35, 380, 85, 30, 15),
    ("Lower-Middle Income", 380, 950, 38, 11, 15),
    ("Upper-Middle Income", 950, 3200, 14, 5, 15),
    ("High Income", 3200, 8500, 5, 2, 15),
]

rows = []
for tier, s_min, s_max, m_ctr, m_std, n in tier_params:
    spending = np.random.uniform(s_min, s_max, n)
    mortality = np.clip(np.random.normal(m_ctr, m_std, n), 0.5, 150)
    population = np.clip(np.random.lognormal(3.1, 0.35, n), 10.0, 100.0)
    for s, m, pop in zip(spending, mortality, population, strict=False):
        rows.append({SPENDING: round(s, 0), MORTALITY: round(m, 1), POPULATION: round(pop, 1), TIER: tier})
df = pd.DataFrame(rows)

# Plot
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

tiers = list(df[TIER].unique())
MAX_AREA = 650  # marker area (pt²) of the largest population
BUBBLE_ALPHA = 0.58
EDGE_WIDTH = 1.0

sns.scatterplot(
    data=df,
    x=SPENDING,
    y=MORTALITY,
    size=POPULATION,
    hue=TIER,
    hue_order=tiers,
    sizes=(0, MAX_AREA),
    size_norm=(0, df[POPULATION].max()),
    alpha=BUBBLE_ALPHA,
    palette=IMPRINT_PALETTE[: len(tiers)],
    edgecolor=PAGE_BG,
    linewidth=EDGE_WIDTH,
    legend=False,
    ax=ax,
)

# Style
title = "bubble-basic · python · seaborn · anyplot.ai"
n_chars = len(title)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))

ax.set_xlabel(SPENDING, fontsize=10, color=INK)
ax.set_ylabel(MORTALITY, fontsize=10, color=INK)
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK)

# Spending spans two orders of magnitude across tiers, so a linear x-axis
# crushes the Low Income cluster into a sliver; log scale spaces every tier
# evenly and separates its 15 points instead.
ax.set_xscale("log")
ax.set_xticks([100, 300, 1000, 3000, 8000])
ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:,.0f}"))
ax.xaxis.set_minor_formatter(FuncFormatter(lambda x, _: ""))

ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8)
ax.xaxis.grid(True, alpha=0.15, linewidth=0.8)

# Two legends, built by hand so that the size key is drawn exactly like the data:
# a marker of diameter d points has area d², the same unit as the scatter's `s`.
LEGEND_FONT = 8
tier_handles = [
    plt.Line2D(
        [],
        [],
        ls="",
        marker="o",
        markersize=8,
        markerfacecolor=color,
        markeredgecolor=PAGE_BG,
        markeredgewidth=EDGE_WIDTH,
        alpha=BUBBLE_ALPHA,
    )
    for color in IMPRINT_PALETTE[: len(tiers)]
]
pop_max = df[POPULATION].max()
size_levels = np.arange(10, pop_max, 20)
diameters = np.sqrt(MAX_AREA * size_levels / pop_max)
size_handles = [
    plt.Line2D(
        [],
        [],
        ls="",
        marker="o",
        markersize=d,
        markerfacecolor=INK_SOFT,
        markeredgecolor=PAGE_BG,
        markeredgewidth=EDGE_WIDTH,
        alpha=BUBBLE_ALPHA,
    )
    for d in diameters
]

legend_style = {
    "frameon": True,
    "facecolor": ELEVATED_BG,
    "edgecolor": INK_SOFT,
    "framealpha": 0.92,
    "fontsize": LEGEND_FONT,
    "labelcolor": INK,
    "borderpad": 0.7,
    "borderaxespad": 0.6,
}
tier_legend = ax.legend(
    tier_handles, tiers, title=TIER, loc="upper right", handletextpad=0.5, labelspacing=0.5, **legend_style
)
ax.add_artist(tier_legend)

# Rows tall enough for the largest reference bubble, so no two circles touch each other or the frame
key_height = diameters.max() / LEGEND_FONT
size_legend = ax.legend(
    size_handles,
    [f"{level:g}" for level in size_levels],
    title=POPULATION,
    loc="upper right",
    handleheight=key_height,
    handlelength=key_height,
    handletextpad=0.5,
    labelspacing=0.45,
    **legend_style,
)
for leg in (tier_legend, size_legend):
    leg.get_title().set_fontsize(LEGEND_FONT)
    leg.get_title().set_fontweight("semibold")
    leg.get_title().set_color(INK)

# Place the size legend directly left of the tier legend
plt.tight_layout()
fig.canvas.draw()
tier_box = tier_legend.get_window_extent().transformed(ax.transAxes.inverted())
size_legend.set_bbox_to_anchor((tier_box.x0 - 0.015, 1.0), transform=ax.transAxes)

# Save — no bbox_inches='tight' to preserve exact 3200×1800 canvas
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
