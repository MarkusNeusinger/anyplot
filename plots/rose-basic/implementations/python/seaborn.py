""" anyplot.ai
rose-basic: Basic Rose Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 80/100 | Updated: 2026-12-05
"""

import os

import matplotlib.patheffects as patheffects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.ticker import MaxNLocator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Apply seaborn theme with full adaptive chrome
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
MONTH = "Month"  # role: category
RAINFALL = "Rainfall (mm)"  # role: value

# Data: monthly rainfall (mm) showing seasonal patterns; replace with your own table,
# for example df = pd.read_csv("rainfall.csv")
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        RAINFALL: [89, 72, 95, 112, 135, 168, 142, 125, 98, 76, 82, 91],
    }
)

# Plot: reads only df and the constants above
months = df[MONTH].tolist()
rainfall = df[RAINFALL].tolist()

# Calculate angles - start at top (12 o'clock position)
n_categories = len(months)
angles = np.linspace(0, 2 * np.pi, n_categories, endpoint=False)
width = 2 * np.pi / n_categories

# Create figure with polar projection — canonical square canvas (2400x2400 @ dpi=400)
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, subplot_kw={"projection": "polar"})
fig.patch.set_facecolor(PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Imprint sequential marks ramp with the theme's stops; color depth follows rainfall
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)
bar_colors = imprint_seq(Normalize(vmin=min(rainfall), vmax=max(rainfall))(rainfall))

# Plot bars - full-width wedges fill the circle, radius proportional to value
ax.bar(angles, rainfall, width=width, bottom=0, color=bar_colors, edgecolor=INK_SOFT, linewidth=1, zorder=2)

# Configure polar axis - start at top (12 o'clock), clockwise
ax.set_theta_offset(np.pi / 2)
ax.set_theta_direction(-1)

# Category labels
ax.set_xticks(angles)
ax.set_xticklabels(months, fontsize=11, fontweight="bold", color=INK)
ax.tick_params(axis="x", pad=10)

# Radial gridlines and labels at one shared angle. The radial axis is lifted above the
# wedges so inner ring labels stay visible; a thin page-colored stroke keeps them legible
# where they cross a wedge fill.
max_val = max(rainfall)
ax.set_ylim(0, max_val * 1.15)
ring_values = MaxNLocator(nbins=4).tick_values(0, max_val)
ax.set_yticks(ring_values[(ring_values > 0) & (ring_values < max_val * 1.15)])
ax.yaxis.set_major_formatter("{x:.0f} mm")
ax.yaxis.set_zorder(3)
# On the boundary between the first two wedges, clear of the value labels at wedge centers
ax.set_rlabel_position(np.degrees(width / 2))
ax.tick_params(axis="y", labelsize=9, labelcolor=INK_SOFT)
for label in ax.get_yticklabels():
    label.set_path_effects([patheffects.withStroke(linewidth=2.5, foreground=PAGE_BG)])

# Grid and spine styling
ax.grid(True, alpha=0.18, linestyle="--", linewidth=1.2, color=INK_SOFT)
ax.spines["polar"].set_visible(False)

# Title (extra pad keeps it clear of the 12 o'clock "Jan" tick label)
ax.set_title(
    "Monthly Rainfall (mm) · rose-basic · python · seaborn · anyplot.ai",
    fontsize=11,
    fontweight="bold",
    pad=30,
    color=INK,
)

# Value labels on each bar
for angle, value in zip(angles, rainfall, strict=True):
    ax.text(angle, value + 12, f"{value}", ha="center", va="center", fontsize=8, fontweight="bold", color=INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
