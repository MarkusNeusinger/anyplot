""" anyplot.ai
parallel-basic: Basic Parallel Coordinates Plot
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — 8 hues, theme-independent, hybrid-v3 sort, one position per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DIMENSIONS = ["Weight (kg)", "Engine power (kW)", "Fuel use (l/100 km)", "Range per tank (km)"]  # role: dimension_
CAR_CLASS = "Class"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("cars.csv")
# 90 invented cars: power and fuel use rise with the weight, the range falls with the fuel use
rng = np.random.default_rng(42)
classes = ["Small car", "Family car", "Van"]
weight_mean = {"Small car": 1050, "Family car": 1450, "Van": 1900}
weight_sd = {"Small car": 90, "Family car": 120, "Van": 150}
per_class = 30
weight = np.concatenate([rng.normal(weight_mean[c], weight_sd[c], per_class) for c in classes])
power = 20 + 0.045 * weight + rng.normal(0, 9, weight.size)
fuel = 1.0 + 0.0035 * weight + rng.normal(0, 0.55, weight.size)
tank_range = 1150 - 60 * fuel + rng.normal(0, 45, weight.size)
df = pd.DataFrame(
    {**dict(zip(DIMENSIONS, [weight, power, fuel, tank_range], strict=True)), CAR_CLASS: np.repeat(classes, per_class)}
)

# Plot: reads only df and the constants above
# Normalize every dimension to [0, 1] so each axis uses the full height
lows, highs = df[DIMENSIONS].min(), df[DIMENSIONS].max()
norm = (df[DIMENSIONS] - lows) / (highs - lows)
class_colors = {name: IMPRINT_PALETTE[i] for i, name in enumerate(df[CAR_CLASS].unique())}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# One vertical axis line per dimension
x = np.arange(len(DIMENSIONS))
for xi in x:
    ax.axvline(xi, color=INK_SOFT, alpha=0.3, linewidth=0.8, zorder=0)

# One polyline per observation, vectorized as a LineCollection
segments = np.stack([np.tile(x, (len(norm), 1)), norm.to_numpy()], axis=2)
line_colors = df[CAR_CLASS].map(class_colors).to_numpy()
ax.add_collection(LineCollection(segments, colors=line_colors, alpha=0.4, linewidths=2, zorder=2))
ax.set_xlim(x.min() - 0.15, x.max() + 0.15)

# Axis labels with the original range of each dimension
ax.set_xticks(x)
ax.set_xticklabels(
    [
        f"{name}\n({lows[name]:,.0f}-{highs[name]:,.0f})"
        if highs[name] > 100
        else f"{name}\n({lows[name]:.1f}-{highs[name]:.1f})"
        for name in DIMENSIONS
    ],
    fontsize=8,
    color=INK_SOFT,
)
ax.set_ylabel("Normalized Value", fontsize=10, color=INK)
ax.set_title("parallel-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=34)
ax.tick_params(axis="y", labelsize=8, colors=INK_SOFT)

legend_handles = [Line2D([0], [0], color=color, linewidth=3, label=name) for name, color in class_colors.items()]
leg = ax.legend(
    handles=legend_handles,
    title=CAR_CLASS,
    fontsize=8,
    title_fontsize=8,
    loc="lower center",
    bbox_to_anchor=(0.5, 1.0),
    ncols=3,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK_SOFT)

# Styling
ax.set_ylim(-0.05, 1.05)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.8, color=INK)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # no bbox_inches='tight'
