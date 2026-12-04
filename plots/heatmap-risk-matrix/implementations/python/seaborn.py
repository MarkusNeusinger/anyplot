""" anyplot.ai
heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-04
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"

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

# Constants
LIKELIHOOD_TERMS = ["Rare", "Unlikely", "Possible", "Likely", "Almost\nCertain"]
IMPACT_TERMS = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"]
# Risk zones by score: name, lowest score, color (green, amber, ochre, red), text color on the cell
ZONES = [
    ("Low (1–4)", 1, "#009E73", "#1A1A17"),
    ("Medium (5–9)", 5, ANYPLOT_AMBER, "#1A1A17"),
    ("High (10–16)", 10, "#BD8233", "#1A1A17"),
    ("Critical (20–25)", 20, "#AE3030", "#FFFDF6"),
]

# Columns: set these to your table's column names
RISK = "Risk"  # role: risk_name
LIKELIHOOD = "Likelihood"  # role: likelihood
IMPACT = "Impact"  # role: impact
CATEGORY = "Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("risks.csv")
df = pd.DataFrame(
    [
        ("Srv Outage", 2, 4, "Technical"),
        ("Data Breach", 2, 5, "Technical"),
        ("Over Budget", 4, 3, "Financial"),
        ("Staff Loss", 3, 3, "Operational"),
        ("Vendor Fail", 2, 3, "Operational"),
        ("Scope Creep", 5, 2, "Project"),
        ("Reg. Change", 3, 4, "Financial"),
        ("Cyber Attack", 3, 5, "Technical"),
        ("Supply Delay", 4, 4, "Operational"),
        ("Mkt Shift", 3, 2, "Financial"),
        ("Power Fail", 1, 3, "Technical"),
        ("Disputes", 2, 2, "Financial"),
        ("Defects", 3, 3, "Project"),
        ("Deadline", 4, 2, "Project"),
        ("IP Theft", 1, 5, "Technical"),
    ],
    columns=[RISK, LIKELIHOOD, IMPACT, CATEGORY],
)

# Plot
n_levels = len(LIKELIHOOD_TERMS)
ratings = np.arange(1, n_levels + 1)
scores = np.outer(ratings, ratings)  # row = likelihood, column = impact
zone_floor = [zone[1] for zone in ZONES]
zone_index = np.digitize(scores, zone_floor[1:])  # 0 = Low ... 3 = Critical

fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
fig.subplots_adjust(left=0.17, right=0.95, top=0.90, bottom=0.22)

sns.heatmap(
    zone_index,
    cmap=ListedColormap([zone[2] for zone in ZONES]),
    vmin=-0.5,
    vmax=len(ZONES) - 0.5,
    linewidths=1.8,
    linecolor=PAGE_BG,
    cbar=False,
    square=True,
    ax=ax,
)

# Score of each cell in its top-left corner, in the text color that suits the zone
for i in range(n_levels):
    for j in range(n_levels):
        ax.text(
            j + 0.08,
            i + 0.08,
            str(scores[i, j]),
            ha="left",
            va="top",
            fontsize=8,
            fontweight="bold",
            color=ZONES[zone_index[i, j]][3],
            zorder=2,
        )

# Marker positions: items sharing a cell are spread apart vertically, with a slight sideways jitter
categories = list(df[CATEGORY].unique())
# Categories skip the green and ochre of the risk zones (positions 1 and 4), so no marker blends into its cell
CAT_PALETTE = [IMPRINT_PALETTE[i] for i in (1, 2, 5, 6)]
cat_colors = {cat: CAT_PALETTE[i % len(CAT_PALETTE)] for i, cat in enumerate(categories)}
shapes = ["o", "s", "D", "^", "v", "P", "X", "*"]
cat_markers = {cat: shapes[i % len(shapes)] for i, cat in enumerate(categories)}

in_cell = df.groupby([LIKELIHOOD, IMPACT])[RISK].transform("size")
rank = df.groupby([LIKELIHOOD, IMPACT]).cumcount()
spread = rank - (in_cell - 1) / 2
marks = df.assign(
    x=df[IMPACT] - 1 + 0.5 + np.where(in_cell > 1, 0.10 * np.sign(spread), 0.0),
    y=df[LIKELIHOOD] - 1 + 0.49 + 0.38 * spread,
)

sns.scatterplot(
    data=marks,
    x="x",
    y="y",
    hue=CATEGORY,
    style=CATEGORY,
    s=105,
    palette=cat_colors,
    markers=cat_markers,
    edgecolor=PAGE_BG,
    linewidth=1.4,
    legend=False,
    zorder=5,
    ax=ax,
)

# Risk name chip below its marker, inside the same cell
for _, row in marks[marks["x"].between(0, n_levels) & marks["y"].between(0, n_levels)].iterrows():
    ax.text(
        row["x"],
        row["y"] + 0.13,
        row[RISK],
        ha="center",
        va="top",
        fontsize=7,
        fontweight="bold",
        color=INK,
        zorder=6,
        clip_on=True,
        bbox={"boxstyle": "round,pad=0.12", "facecolor": ELEVATED_BG, "edgecolor": "none", "alpha": 0.9},
    )

# Axes: the grid is a fixed 5 x 5 domain
ax.set_xlim(0, n_levels)
ax.set_ylim(n_levels, 0)
ax.set_xticks(np.arange(n_levels) + 0.5, IMPACT_TERMS, fontsize=8, fontweight="medium", color=INK_SOFT)
ax.set_yticks(np.arange(n_levels) + 0.5, LIKELIHOOD_TERMS, fontsize=8, fontweight="medium", color=INK_SOFT, rotation=0)
ax.set_xlabel(IMPACT, fontsize=10, fontweight="medium", labelpad=8, color=INK)
ax.set_ylabel(LIKELIHOOD, fontsize=10, fontweight="medium", labelpad=8, color=INK)
sns.despine(ax=ax, left=True, bottom=True)

title = "heatmap-risk-matrix · python · seaborn · anyplot.ai"
n_chars = len(title)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_fontsize = max(8, round(12 * ratio))
fig.suptitle(title, fontsize=title_fontsize, fontweight="bold", color=INK, y=0.96)

# Legend below the grid: one row of categories, one row of zones
cat_handles = [
    Line2D(
        [0],
        [0],
        marker=cat_markers[cat],
        linestyle="none",
        markerfacecolor=cat_colors[cat],
        markersize=9,
        markeredgecolor=PAGE_BG,
        markeredgewidth=1.0,
        label=cat,
    )
    for cat in categories
]
zone_handles = [Patch(facecolor=zone[2], edgecolor=INK_MUTED, linewidth=0.7, label=zone[0]) for zone in ZONES]
n_cols = max(len(cat_handles), len(zone_handles))
cat_handles += [Line2D([0], [0], linestyle="none", label="")] * (n_cols - len(cat_handles))
zone_handles += [Patch(facecolor="none", edgecolor="none", label="")] * (n_cols - len(zone_handles))
interleaved = [handle for pair in zip(cat_handles, zone_handles, strict=True) for handle in pair]

leg = fig.legend(
    handles=interleaved,
    loc="lower center",
    bbox_to_anchor=(0.56, 0.01),
    ncol=n_cols,
    fontsize=8,
    framealpha=0.95,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    fancybox=False,
    borderpad=0.7,
    labelspacing=0.6,
    columnspacing=1.4,
)
for text in leg.get_texts():
    text.set_color(INK_SOFT)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
