"""anyplot.ai
treemap-basic: Basic Treemap
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-04
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.patches import Patch, Rectangle


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
df = df.dropna(subset=[SIZE]).reset_index(drop=True)
devices = list(df[DEVICE].unique())
device_colors = {d: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, d in enumerate(devices)}

width, height = 160, 90


def worst_ratio(row, short):
    """Worst aspect ratio among the rectangles of a row laid along a side of length short."""
    total = sum(row)
    return max(max(short**2 * a / total**2, total**2 / (short**2 * a)) for a in row)


def squarify(areas, x, y, dx, dy):
    """Squarified treemap layout: rectangles in input order, each of the given area."""
    rects = []
    queue = list(areas)
    while queue:
        short = min(dx, dy)
        row = [queue.pop(0)]
        while queue:
            if worst_ratio(row + [queue[0]], short) > worst_ratio(row, short):
                break
            row.append(queue.pop(0))
        thickness = sum(row) / short
        pos = 0
        for a in row:
            length = a / thickness
            if dx >= dy:
                rects.append({"x": x, "y": y + pos, "dx": thickness, "dy": length})
            else:
                rects.append({"x": x + pos, "y": y, "dx": length, "dy": thickness})
            pos += length
        if dx >= dy:
            x, dx = x + thickness, dx - thickness
        else:
            y, dy = y + thickness, dy - thickness
    return rects


areas = (df[SIZE] * width * height / df[SIZE].sum()).tolist()
rects = squarify(areas, 0, 0, width, height)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
ax.set_xlim(0, width)
ax.set_ylim(0, height)
ax.axis("off")
ax.set_aspect("equal")

title = "Disk Usage by Device · treemap-basic · python · seaborn · anyplot.ai"
title_fontsize = max(8, round(12 * min(1.0, 67 / len(title))))
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=14)

legend_handles = [Patch(facecolor=device_colors[d], label=d, edgecolor=INK_SOFT) for d in devices]
ax.legend(
    handles=legend_handles,
    loc="upper center",
    fontsize=8,
    framealpha=0.95,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    ncol=len(devices),
    bbox_to_anchor=(0.5, -0.02),
)

fig.subplots_adjust(left=0.02, right=0.98, top=0.88, bottom=0.12)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()

for i, rect in enumerate(rects):
    device = df[DEVICE].iloc[i]
    members = df.index[df[DEVICE] == device].tolist()
    shades = sns.light_palette(device_colors[device], n_colors=len(members) + 2, reverse=True)
    shade_color = shades[members.index(i) + 1]

    ax.add_patch(
        Rectangle(
            (rect["x"], rect["y"]),
            rect["dx"],
            rect["dy"],
            facecolor=shade_color,
            edgecolor=PAGE_BG,
            linewidth=3,
            alpha=0.92,
        )
    )

    # Label color from the cell's own luminance, so it reads in both themes
    r_val, g_val, b_val = shade_color[:3]
    text_color = "#1A1A17" if 0.299 * r_val + 0.587 * g_val + 0.114 * b_val > 0.5 else "#FFFFFF"

    # Shrink the label until it fits inside its rectangle; omit it when it cannot fit
    x0, y0 = ax.transData.transform((rect["x"], rect["y"]))
    x1, y1 = ax.transData.transform((rect["x"] + rect["dx"], rect["y"] + rect["dy"]))
    label = ax.text(
        rect["x"] + rect["dx"] / 2,
        rect["y"] + rect["dy"] / 2,
        f"{df[DATA_TYPE].iloc[i]}\n{df[SIZE].iloc[i]}GB",
        ha="center",
        va="center",
        fontsize=18,
        fontweight="bold",
        color=text_color,
    )
    fits = False
    for size in range(18, 6, -1):
        label.set_fontsize(size)
        box = label.get_window_extent(renderer)
        if box.width <= 0.88 * (x1 - x0) and box.height <= 0.8 * (y1 - y0):
            fits = True
            break
    if not fits and (y1 - y0) > 2 * (x1 - x0):
        # A tall, narrow cell: turn the label to run along its long side
        label.set_rotation(90)
        for size in range(18, 6, -1):
            label.set_fontsize(size)
            box = label.get_window_extent(renderer)
            if box.width <= 0.8 * (x1 - x0) and box.height <= 0.88 * (y1 - y0):
                fits = True
                break
    if not fits:
        label.remove()

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
