""" anyplot.ai
treemap-basic: Basic Treemap
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import seaborn.objects as so
import squarify
from matplotlib.patches import Patch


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
        "text.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Imprint palette - canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEVICE = "Device"  # role: category
DATA_TYPE = "Data type"  # role: subcategory
SIZE = "Size (GB)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("disk_usage.csv")
df = pd.DataFrame(
    {
        DEVICE: ["SSD-1"] * 3 + ["SSD-2"] * 2 + ["HDD-1"] * 2 + ["HDD-2"] * 2 + ["Cloud"] * 2,
        DATA_TYPE: [
            "Documents",
            "Media",
            "Cache",
            "Applications",
            "System",
            "Archives",
            "Backups",
            "Videos",
            "Photos",
            "Sync",
            "Versioning",
        ],
        SIZE: [120, 85, 45, 150, 60, 320, 280, 410, 190, 75, 40],
    }
)

# Plot: reads only df and the constants above
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.02, right=0.98, top=0.88, bottom=0.14)
ax.set_facecolor(PAGE_BG)

# Lay the treemap out in points of the axes box, so areas stay proportional on screen
box = ax.get_position()
width = box.width * fig.get_figwidth() * 72
height = box.height * fig.get_figheight() * 72
areas = squarify.normalize_sizes(df[SIZE].tolist(), width, height)
rects = squarify.squarify(areas, 0, 0, width, height)

devices = list(df[DEVICE].unique())
device_colors = {d: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, d in enumerate(devices)}

# Within a device the largest item takes the device color, smaller ones its lighter tints
rank = df.groupby(DEVICE, sort=False)[SIZE].rank(ascending=False, method="first").astype(int) - 1
group_size = df.groupby(DEVICE, sort=False)[SIZE].transform("size")

treemap = so.Plot().on(ax)
fills = []
for i, rect in enumerate(rects):
    device = df[DEVICE].iloc[i]
    tints = sns.light_palette(device_colors[device], n_colors=group_size.iloc[i] + 1, reverse=True)
    fills.append(tints[rank.iloc[i]])
    # Each cell is one seaborn Bar mark: centered on x, spanning baseline y to its top
    treemap = treemap.add(
        so.Bar(width=rect["dx"], baseline=rect["y"], color=fills[i], edgecolor=PAGE_BG, edgewidth=3, alpha=1),
        x=[rect["x"] + rect["dx"] / 2],
        y=[rect["y"] + rect["dy"]],
    )
treemap.plot()

for i, rect in enumerate(rects):
    fill = fills[i]
    # Label inside its own cell: the font shrinks to the cell, a cell too small stays unlabeled
    name = df[DATA_TYPE].iloc[i]
    amount = f"{df[SIZE].iloc[i]:g} GB"
    n_chars = max(len(name), len(amount))
    upright = min(18, (rect["dx"] - 12) / (0.68 * n_chars), (rect["dy"] - 12) / 2.8)
    turned = min(18, (rect["dy"] - 12) / (0.68 * n_chars), (rect["dx"] - 12) / 2.8)
    rotation = 90 if turned > upright else 0
    fontsize = max(upright, turned)
    if fontsize >= 8:
        luminance = 0.299 * fill[0] + 0.587 * fill[1] + 0.114 * fill[2]
        ax.text(
            rect["x"] + rect["dx"] / 2,
            rect["y"] + rect["dy"] / 2,
            f"{name}\n{amount}",
            ha="center",
            va="center",
            rotation=rotation,
            fontsize=fontsize,
            fontweight="bold",
            color="#1A1A17" if luminance > 0.5 else "#FFFFFF",
        )

ax.set_xlim(0, width)
ax.set_ylim(0, height)
ax.set_facecolor(PAGE_BG)
ax.axis("off")

# Style
title = "Disk Usage by Device · treemap-basic · python · seaborn · anyplot.ai"
title_fontsize = max(8, round(12 * min(1.0, 67 / len(title))))
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=14)

legend_handles = [Patch(facecolor=device_colors[d], label=d, edgecolor=PAGE_BG) for d in devices]
ax.legend(
    handles=legend_handles,
    title=DEVICE,
    loc="upper center",
    fontsize=8,
    title_fontsize=8,
    framealpha=0.95,
    ncol=len(devices),
    bbox_to_anchor=(0.5, -0.015),
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
