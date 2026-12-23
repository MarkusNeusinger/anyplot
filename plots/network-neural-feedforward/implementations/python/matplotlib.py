""" anyplot.ai
network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per layer type in order of appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_DRAWN = 9  # a layer wider than this shows circles above and below an ellipsis
SHOWN_ABOVE = 4  # circles drawn above the ellipsis of a wide layer
SHOWN_BELOW = 3  # circles drawn below it

# Columns: set these to your table's column names
LAYER_ORDER = "Layer order"  # role: layer_order
LAYER_NAME = "Layer name"  # role: layer_name
LAYER_TYPE = "Layer type"  # role: layer_type
UNITS = "Units"  # role: units
ACTIVATION = "Activation"  # role: activation

# Data: replace this block with your own table, for example df = pd.read_csv("architecture.csv")
# A small classifier that turns 12 houseplant sensor readings (soil moisture, light,
# temperature, humidity, ...) into one of 4 care actions
df = pd.DataFrame(
    {
        LAYER_ORDER: [1, 2, 3, 4, 5],
        LAYER_NAME: ["Sensor input", "Hidden 1", "Hidden 2", "Hidden 3", "Care action"],
        LAYER_TYPE: ["input", "hidden", "hidden", "hidden", "output"],
        UNITS: [12, 32, 16, 8, 4],
        ACTIVATION: [None, "ReLU", "ReLU", "ReLU", "softmax"],
    }
)

# Plot: reads only df and the constants above
layers = df.dropna(subset=[UNITS]).sort_values(LAYER_ORDER).reset_index(drop=True)
type_colors = {kind: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, kind in enumerate(layers[LAYER_TYPE].unique())}

# Slot positions per layer: one per drawn circle, plus one for the ellipsis of a wide layer
columns = []
for i, row in layers.iterrows():
    units = int(row[UNITS])
    if units > MAX_DRAWN:
        slots = SHOWN_ABOVE + 1 + SHOWN_BELOW
        ys = (slots - 1) / 2 - np.arange(slots)
        circles_y = np.concatenate([ys[:SHOWN_ABOVE], ys[SHOWN_ABOVE + 1 :]])
        ellipsis_y = ys[SHOWN_ABOVE]
    else:
        circles_y = (units - 1) / 2 - np.arange(units)
        ellipsis_y = None
    columns.append({"x": float(i), "y": circles_y, "ellipsis": ellipsis_y, "row": row})

half_height = max(len(c["y"]) + (c["ellipsis"] is not None) for c in columns) / 2

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Links: every drawn circle to every drawn circle of the next layer, behind the circles
segments = [
    [(left["x"], y0), (right["x"], y1)]
    for left, right in zip(columns[:-1], columns[1:], strict=True)
    for y0 in left["y"]
    for y1 in right["y"]
]
ax.add_collection(LineCollection(segments, colors=INK_MUTED, linewidths=0.45, alpha=0.4, zorder=1))

for col in columns:
    row = col["row"]
    color = type_colors[row[LAYER_TYPE]]
    ax.scatter(
        np.full(len(col["y"]), col["x"]), col["y"], s=190, color=color, edgecolors=PAGE_BG, linewidths=1.2, zorder=3
    )
    if col["ellipsis"] is not None:
        ax.scatter(
            [col["x"]] * 3, col["ellipsis"] + np.array([-0.25, 0, 0.25]), s=5, color=INK_SOFT, linewidths=0, zorder=3
        )
    top = col["y"].max()
    bottom = col["y"].min()
    ax.text(col["x"], top + 0.75, row[LAYER_NAME], ha="center", va="bottom", fontsize=10, fontweight="bold", color=INK)
    activation = row[ACTIVATION]
    detail = f"{int(row[UNITS]):,} units"
    if isinstance(activation, str) and activation.strip():
        detail += f"\n{activation}"
    ax.text(col["x"], bottom - 0.75, detail, ha="center", va="top", fontsize=9, color=INK_SOFT, linespacing=1.3)

# Style: no data axes, ticks or grid; position encodes only layer order and unit index
ax.set_xlim(-0.55, len(columns) - 0.45)
ax.set_ylim(-half_height - 3.0, half_height + 1.0)
ax.axis("off")

legend_handles = [
    Line2D(
        [],
        [],
        marker="o",
        linestyle="",
        markersize=8,
        markerfacecolor=color,
        markeredgecolor=PAGE_BG,
        label=str(kind).title(),
    )
    for kind, color in type_colors.items()
]
leg = ax.legend(
    handles=legend_handles,
    title=LAYER_TYPE,
    loc="lower center",
    bbox_to_anchor=(0.5, 0.0),
    ncol=len(legend_handles),
    fontsize=8,
    title_fontsize=8,
    frameon=True,
    borderaxespad=0.1,
)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK)

title = "Houseplant Care Model · network-neural-feedforward · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=10)

fig.subplots_adjust(left=0.02, right=0.98, top=0.92, bottom=0.03)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
