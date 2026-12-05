""" anyplot.ai
donut-nested: Nested Donut Chart
Library: seaborn 0.13.2 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os
import sys


sys.path.pop(0)

import matplotlib.pyplot as plt
import numpy as np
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
DARK_TEXT = (
    "#1A1A17"  # fixed ink for label text on light wedges - data colors don't flip with theme, so neither should this
)


def _luminance(color):
    """Relative (WCAG) luminance of a matplotlib color spec."""
    r, g, b = to_rgb(color)

    def channel(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = channel(r), channel(g), channel(b)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _label_color(wedge_color):
    """White reads well on most Imprint hues, but lighter wedges (e.g. lavender) need dark text for AA contrast."""
    return DARK_TEXT if _luminance(wedge_color) > 0.3 else "white"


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
        "grid.color": INK,
        "grid.alpha": 0.15,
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
# Each region's rows in the data's order; the inner ring holds their totals
region_groups = [rows for _, rows in df.groupby(REGION, sort=False)]
regions = [rows[REGION].iloc[0] for rows in region_groups]
inner_values = [rows[BUDGET].sum() for rows in region_groups]
outer_values = [value for rows in region_groups for value in rows[BUDGET]]
total_budget = sum(inner_values)
# seaborn's palette cycle over all eight hues, one per region
region_colors = sns.color_palette(IMPRINT, n_colors=len(regions))

# Create figure (square for symmetric donut) — canonical 2400x2400 px
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Create outer colors - lighter shades of each parent category color, one per child row
outer_colors = []
for i, rows in enumerate(region_groups):
    parent_color = region_colors[i]
    shades = sns.light_palette(parent_color, n_colors=len(rows) + 1, reverse=True)[:-1]
    outer_colors.extend(shades)

# Donut geometry - shrunk 10% from a full radius=1.0 ring to leave clearance
# between the outer wedges and the "Categories (Outer)" legend box
OUTER_RADIUS = 0.9
OUTER_WIDTH = 0.315
INNER_RADIUS = 0.54
INNER_WIDTH = 0.27
INNER_LABEL_R = 0.49  # biased toward the outer edge of the inner ring for center-text clearance
OUTER_LABEL_R = OUTER_RADIUS - OUTER_WIDTH / 2  # midpoint of the outer ring

# The legend column occupies the axes' left margin, so the donut is shifted right
# of the data origin to balance the canvas whitespace evenly left-to-right.
CX, CY = 0.31, 0.0

# Outer ring (categories within regions)
outer_wedges, _ = ax.pie(
    outer_values,
    radius=OUTER_RADIUS,
    colors=outer_colors,
    wedgeprops={"width": OUTER_WIDTH, "edgecolor": PAGE_BG, "linewidth": 2.5},
    startangle=90,
    center=(CX, CY),
)

# Inner ring (regions)
inner_wedges, inner_texts = ax.pie(
    inner_values,
    radius=INNER_RADIUS,
    colors=region_colors,
    wedgeprops={"width": INNER_WIDTH, "edgecolor": PAGE_BG, "linewidth": 2.5},
    startangle=90,
    labels=None,
    center=(CX, CY),
)

# Pin the viewport to the un-shifted symmetric range so the CX offset above
# actually moves the donut within the axes instead of being auto-recentered.
ax.set_xlim(-1.25, 1.25)
ax.set_ylim(-1.25, 1.25)

# Add center text
ax.text(CX, CY, f"Total\nBudget\n${total_budget}M", ha="center", va="center", fontsize=11, fontweight="bold", color=INK)

# Add labels for inner ring (regions with values)
cumsum = 0
for region, val, color in zip(regions, inner_values, region_colors, strict=True):
    # matplotlib pie() sweeps counterclockwise from startangle by default — match that direction
    angle = 90 + (cumsum + val / 2) / total_budget * 360
    angle_rad = np.radians(angle)
    x = CX + INNER_LABEL_R * np.cos(angle_rad)
    y = CY + INNER_LABEL_R * np.sin(angle_rad)
    ax.text(
        x, y, f"{region}\n${val}M", ha="center", va="center", fontsize=7, fontweight="bold", color=_label_color(color)
    )
    cumsum += val

# Add a direct label to the single largest outer (category) wedge per region,
# so viewers aren't limited to the legend/position-parity to read the biggest segments
cumsum = 0
wedge_idx = 0  # position of the current outer wedge in outer_colors
for rows in region_groups:
    region_values = rows[BUDGET].tolist()
    max_idx = region_values.index(max(region_values))
    for c_idx, val in enumerate(region_values):
        mid_angle = 90 + (cumsum + val / 2) / total_budget * 360
        if c_idx == max_idx:
            angle_rad = np.radians(mid_angle)
            x = CX + OUTER_LABEL_R * np.cos(angle_rad)
            y = CY + OUTER_LABEL_R * np.sin(angle_rad)
            wedge_color = outer_colors[wedge_idx]
            ax.text(
                x,
                y,
                f"{rows[CATEGORY].iloc[c_idx]}\n${val}M",
                ha="center",
                va="center",
                fontsize=7,
                fontweight="bold",
                color=_label_color(wedge_color),
            )
        cumsum += val
        wedge_idx += 1

# Create legend for regions (inner ring)
region_patches = [
    Patch(facecolor=region_colors[i], label=f"{regions[i]}", edgecolor=INK_SOFT, linewidth=1)
    for i in range(len(regions))
]

# Create legend for categories, shown in the first region's shade family
# (each region's outer wedges use its own tint of the same categories, in this order)
first_region = region_groups[0]
category_patches = [
    Patch(
        facecolor=outer_colors[i],
        label=category,
        edgecolor=INK_SOFT,
        linewidth=1,
    )
    for i, category in enumerate(first_region[CATEGORY])
]

# Add legends
legend1 = ax.legend(
    handles=region_patches,
    title="Regions (Inner)",
    loc="upper left",
    bbox_to_anchor=(-0.02, 1.0),
    fontsize=8,
    title_fontsize=9,
    framealpha=0.95,
    edgecolor=INK_SOFT,
    facecolor=ELEVATED_BG,
    labelcolor=INK,
)
for text in legend1.get_texts():
    text.set_color(INK)
legend1.get_title().set_fontsize(9)
legend1.get_title().set_weight("bold")
legend1.get_title().set_color(INK)
ax.add_artist(legend1)

legend2 = ax.legend(
    handles=category_patches,
    title="Categories (Outer)\n(N. Am. shades)",
    loc="lower left",
    bbox_to_anchor=(-0.02, 0.0),
    fontsize=8,
    title_fontsize=9,
    framealpha=0.95,
    edgecolor=INK_SOFT,
    facecolor=ELEVATED_BG,
    labelcolor=INK,
)
for text in legend2.get_texts():
    text.set_color(INK)
legend2.get_title().set_fontsize(9)
legend2.get_title().set_weight("bold")
legend2.get_title().set_color(INK)

# Title
ax.set_title("donut-nested · python · seaborn · anyplot.ai", fontsize=14, fontweight="bold", pad=16, color=INK)

ax.set_aspect("equal")
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
