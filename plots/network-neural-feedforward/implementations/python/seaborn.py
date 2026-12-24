""" anyplot.ai
network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per layer type in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "text.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
MAX_DRAWN = 8  # a layer with more units shows its first and last circles around an ellipsis
EDGE_DRAWN = (
    MAX_DRAWN // 2
)  # circles above and below the ellipsis: a shortened layer (2 * EDGE_DRAWN + 1 slots) is never shorter than a fully drawn one

# Columns: set these to your table's column names
LAYER_ORDER = "Layer order"  # role: layer_order
LAYER_NAME = "Layer"  # role: layer_name
LAYER_TYPE = "Layer type"  # role: layer_type
UNITS = "Units"  # role: units
ACTIVATION = "Activation"  # role: activation

# Data: replace this block with your own table, for example df = pd.read_csv("architecture.csv")
# A genre classifier for music clips: 128 mel-spectrogram bands in, 8 genres out
df = pd.DataFrame(
    {
        LAYER_ORDER: [1, 2, 3, 4, 5],
        LAYER_NAME: ["Mel bands", "Hidden 1", "Hidden 2", "Hidden 3", "Genre"],
        LAYER_TYPE: ["input", "hidden", "hidden", "hidden", "output"],
        UNITS: [128, 256, 64, 16, 8],
        ACTIVATION: [None, "ReLU", "ReLU", "tanh", "softmax"],
    }
)

# Plot: reads only df and the constants above
layers = df.sort_values(LAYER_ORDER, kind="stable").reset_index(drop=True)
type_order = layers[LAYER_TYPE].dropna().unique().tolist()  # input → hidden → output, as the layers run
type_colors = sns.color_palette(IMPRINT_PALETTE, n_colors=len(type_order))

# Circle positions: one evenly spaced column per layer, each column centered on y = 0
node_rows = []
ellipsis_rows = []
for x, layer in layers.iterrows():
    units = layer[UNITS]
    n_units = int(units) if pd.notna(units) else 1
    if n_units > MAX_DRAWN:
        slots = list(range(EDGE_DRAWN)) + [None] + list(range(n_units - EDGE_DRAWN, n_units))
    else:
        slots = list(range(n_units))
    for slot, unit in enumerate(slots):
        y = (len(slots) - 1) / 2 - slot
        if unit is None:
            ellipsis_rows.append({"x": x, "y": y})
        else:
            node_rows.append({"x": x, "y": y, LAYER_TYPE: layer[LAYER_TYPE]})
nodes = pd.DataFrame(node_rows)

# Links: every drawn circle to every drawn circle of the next layer, one segment each
link_rows = []
for x in range(len(layers) - 1):
    left = nodes[nodes["x"] == x]
    right = nodes[nodes["x"] == x + 1]
    for y0 in left["y"]:
        for y1 in right["y"]:
            link = len(link_rows) // 2
            link_rows += [{"x": x, "y": y0, "link": link}, {"x": x + 1, "y": y1, "link": link}]
links = pd.DataFrame(link_rows, columns=["x", "y", "link"])

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

if len(links):
    sns.lineplot(
        data=links,
        x="x",
        y="y",
        units="link",
        estimator=None,
        sort=False,
        color=INK_MUTED,
        alpha=0.35,
        linewidth=0.5,
        zorder=1,
        ax=ax,
    )

sns.scatterplot(
    data=nodes,
    x="x",
    y="y",
    hue=LAYER_TYPE,
    hue_order=type_order,
    palette=type_colors,
    s=260,
    edgecolor=INK,
    linewidth=0.9,
    zorder=3,
    ax=ax,
)

for _, dot in pd.DataFrame(ellipsis_rows, columns=["x", "y"]).iterrows():
    ax.text(dot["x"], dot["y"], "⋮", ha="center", va="center", fontsize=16, fontweight="bold", color=INK, zorder=3)

# Layer labels: name, true unit count and activation under each column
top = max(nodes["y"].max(), 0)
bottom = -top
for x, layer in layers.iterrows():
    units = layer[UNITS]
    unit_text = f"{int(units):,} units" if pd.notna(units) else "units unknown"
    activation = layer[ACTIVATION]
    detail = f"{unit_text}\n{activation}" if pd.notna(activation) and str(activation).strip() else unit_text
    ax.text(x, bottom - 0.6, str(layer[LAYER_NAME]), ha="center", va="top", fontsize=10, fontweight="bold", color=INK)
    ax.text(x, bottom - 1.2, detail, ha="center", va="top", fontsize=9, color=INK_SOFT, linespacing=1.3)

# Style
title = "Music Genre Classifier · network-neural-feedforward · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * min(1, 67 / len(title)))), fontweight="medium", color=INK, pad=14)
ax.set_xlim(-0.5, len(layers) - 0.5)
ax.set_ylim(bottom - 2.6, top + 0.6)
ax.set_axis_off()

handles, labels = ax.get_legend_handles_labels()
ax.legend(
    handles,
    [str(label).capitalize() for label in labels],
    title=LAYER_TYPE,
    loc="upper center",
    bbox_to_anchor=(0.5, 0.0),
    ncol=len(labels),
    fontsize=8,
    title_fontsize=9,
    markerscale=0.6,
    frameon=False,
    labelcolor=INK_SOFT,
)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
