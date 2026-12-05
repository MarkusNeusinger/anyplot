""" anyplot.ai
donut-nested: Nested Donut Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 81/100 | Updated: 2026-12-05
"""

import os
import sys
import textwrap


sys.path.pop(0)

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_rgb
from matplotlib.patches import Patch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette - one position per parent category, in order
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DARK_TEXT = "#1A1A17"  # label ink on light wedges - data colors don't flip with theme, so neither does this


def _label_color(wedge_color):
    """Dark ink on light wedges, white on dark ones, by WCAG relative luminance."""
    channels = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in to_rgb(wedge_color)]
    luminance = 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
    return DARK_TEXT if luminance > 0.3 else "white"


# Set seaborn style with theme-adaptive colors (Imprint chrome mapping)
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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
REGION = "Region"  # role: level_1
CATEGORY = "Expense Category"  # role: level_2
BUDGET = "Budget (million USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
# Regional budget allocation with expense categories, one row per region and category
df = pd.DataFrame(
    {
        REGION: ["North America"] * 4 + ["Europe"] * 4 + ["Asia Pacific"] * 4 + ["Latin America"] * 4,
        CATEGORY: ["Salaries", "Marketing", "Operations", "R&D"] * 4,
        BUDGET: [45, 22, 18, 35, 38, 18, 15, 24, 28, 20, 25, 32, 18, 12, 10, 10],
    }
)

# Plot: reads only df and the constants above
df = df.dropna(subset=[REGION, CATEGORY, BUDGET])
# Each region's rows in the data's order; the inner ring holds their totals
region_groups = [rows for _, rows in df.groupby(REGION, sort=False)]
regions = [rows[REGION].iloc[0] for rows in region_groups]
inner_values = [rows[BUDGET].sum() for rows in region_groups]
outer_values = [value for rows in region_groups for value in rows[BUDGET]]
outer_categories = [category for rows in region_groups for category in rows[CATEGORY]]
total_budget = sum(inner_values)

# One hue per region; one lightness rank per category, the same rank in every region,
# so a category reads as the same shade step around the whole ring
region_colors = sns.color_palette(IMPRINT, n_colors=len(regions))
categories = list(dict.fromkeys(df[CATEGORY]))
category_rank = {category: rank for rank, category in enumerate(categories)}
region_shades = [sns.light_palette(color, n_colors=len(categories) + 1, reverse=True)[:-1] for color in region_colors]
outer_colors = [
    region_shades[i][category_rank[category]] for i, rows in enumerate(region_groups) for category in rows[CATEGORY]
]
# Neutral ramp for the category key: the shade step, independent of any one region's hue;
# fixed gray so the key keeps the data's lightness order in both themes
category_key = sns.light_palette("#4A4A44", n_colors=len(categories) + 1, reverse=True)[:-1]

# Donut geometry
OUTER_RADIUS = 1.0
OUTER_WIDTH = 0.32
INNER_RADIUS = 0.645
INNER_WIDTH = 0.3
LABEL_MIN_SHARE = 0.06  # outer wedges below this share of the total are named only in the legend

# Square canvas - canonical 2400x2400 px
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Outer ring (categories within regions)
outer_ring = ax.pie(
    outer_values,
    radius=OUTER_RADIUS,
    colors=outer_colors,
    wedgeprops={"width": OUTER_WIDTH, "edgecolor": PAGE_BG, "linewidth": 2.5},
    startangle=90,
    counterclock=False,
)

# Inner ring (regions)
inner_ring = ax.pie(
    inner_values,
    radius=INNER_RADIUS,
    colors=region_colors,
    wedgeprops={"width": INNER_WIDTH, "edgecolor": PAGE_BG, "linewidth": 2.5},
    startangle=90,
    counterclock=False,
)

# Segment labels at the middle of each ring, centered on their wedges
label_style = {"fontsize": 7, "fontweight": "bold", "linespacing": 1.1}
inner_texts = ax.pie_label(
    inner_ring,
    [f"{textwrap.fill(region, 10)}\n${value:g}M" for region, value in zip(regions, inner_values, strict=True)],
    distance=1 - INNER_WIDTH / 2 / INNER_RADIUS,
    alignment="center",
    textprops=label_style,
)
outer_texts = ax.pie_label(
    outer_ring,
    [
        f"{category}\n${value:g}M" if value / total_budget >= LABEL_MIN_SHARE else ""
        for category, value in zip(outer_categories, outer_values, strict=True)
    ],
    distance=1 - OUTER_WIDTH / 2 / OUTER_RADIUS,
    alignment="center",
    textprops=label_style,
)
for text, color in zip(inner_texts + outer_texts, list(region_colors) + outer_colors, strict=True):
    text.set_color(_label_color(color))

# Center total
ax.text(0, 0, f"Total Budget\n${total_budget:g}M", ha="center", va="center", fontsize=11, fontweight="bold", color=INK)

# Legends below the donut: regions, and the category shade steps
legend_style = {
    "fontsize": 8,
    "title_fontsize": 9,
    "framealpha": 0.95,
    "edgecolor": INK_SOFT,
    "facecolor": ELEVATED_BG,
    "labelcolor": INK,
    "ncol": 2,
    "columnspacing": 1.2,
    "handlelength": 1.4,
}
region_legend = ax.legend(
    handles=[
        Patch(facecolor=color, edgecolor=INK_SOFT, linewidth=0.8, label=region)
        for region, color in zip(regions, region_colors, strict=True)
    ],
    title="Region (inner ring)",
    loc="upper right",
    bbox_to_anchor=(0.49, -0.01),
    **legend_style,
)
ax.add_artist(region_legend)
category_legend = ax.legend(
    handles=[
        Patch(facecolor=color, edgecolor=INK_SOFT, linewidth=0.8, label=category)
        for category, color in zip(categories, category_key, strict=True)
    ],
    title="Category (outer ring shade)",
    loc="upper left",
    bbox_to_anchor=(0.51, -0.01),
    **legend_style,
)
for legend in (region_legend, category_legend):
    legend.get_title().set_fontweight("bold")
    legend.get_title().set_color(INK)

ax.set_title("donut-nested · python · seaborn · anyplot.ai", fontsize=13, fontweight="bold", pad=10, color=INK)
ax.set_xlim(-1.02, 1.02)
ax.set_ylim(-1.02, 1.02)
fig.subplots_adjust(left=0.13, right=0.87, top=0.93, bottom=0.17)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
