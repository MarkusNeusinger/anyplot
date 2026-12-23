""" anyplot.ai
network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one position per layer type, in the order the types first appear
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_DRAWN = 8  # a wider layer shows half of this above and half below a vertical ellipsis
ELLIPSIS_GAP = 1.6  # vertical room, in unit spacings, that the ellipsis takes

# Columns: set these to your table's column names
LAYER_ORDER = "Layer order"  # role: layer_order
LAYER_NAME = "Layer"  # role: layer_name
LAYER_TYPE = "Layer type"  # role: layer_type
UNITS = "Units"  # role: units
ACTIVATION = "Activation"  # role: activation

# Data: replace this block with your own table, for example df = pd.read_csv("architecture.csv")
# A day-ahead forecaster for a regional grid: 12 weather and calendar features in,
# wind power, solar power and electricity demand out
df = pd.DataFrame(
    {
        LAYER_ORDER: [1, 2, 3, 4, 5],
        LAYER_NAME: ["Weather input", "Hidden 1", "Hidden 2", "Hidden 3", "Forecast"],
        LAYER_TYPE: ["input", "hidden", "hidden", "hidden", "output"],
        UNITS: [12, 64, 32, 8, 3],
        ACTIVATION: [None, "ReLU", "ReLU", "tanh", "linear"],
    }
)

# Plot: reads only df and the constants above
layers = df.sort_values(LAYER_ORDER, kind="stable").reset_index(drop=True)
types = layers[LAYER_TYPE].dropna().unique().tolist()
half = MAX_DRAWN // 2

# Drawn circles per layer: every unit when it fits, else the first and last `half` around an ellipsis
node_rows, dot_rows, label_rows = [], [], []
for i, row in layers.iterrows():
    units = 0 if pd.isna(row[UNITS]) else int(round(row[UNITS]))
    if units > MAX_DRAWN:
        top = np.arange(half)
        ys = np.concatenate([top, top + half - 1 + ELLIPSIS_GAP + 1])
        ys = ys - ys.max() / 2
        dot_rows += [{"x": i, "y": d} for d in (-0.35, 0.0, 0.35)]
    else:
        ys = np.arange(units) - (units - 1) / 2
    node_rows += [{"x": i, "y": y, "layer": i, LAYER_TYPE: row[LAYER_TYPE]} for y in ys]
    activation = row[ACTIVATION]
    detail = f"{units:,} units" if not pd.isna(row[UNITS]) else "units unknown"
    if not pd.isna(activation) and str(activation).strip():
        detail += f" · {activation}"
    label_rows.append({"x": i, "name": str(row[LAYER_NAME]), "detail": detail})

nodes = pd.DataFrame(node_rows, columns=["x", "y", "layer", LAYER_TYPE])
dots = pd.DataFrame(dot_rows, columns=["x", "y"])
labels = pd.DataFrame(label_rows, columns=["x", "name", "detail"])

# Links: every drawn circle to every drawn circle of the next layer, nothing else
pairs = nodes.merge(nodes.assign(layer=nodes["layer"] - 1), on="layer", suffixes=("", "_next"))
links = pairs[["x", "y", "x_next", "y_next"]]

extent = max(nodes["y"].abs().max() if len(nodes) else 0.0, 1.0)
labels["y_name"] = extent + 1.25
labels["y_detail"] = -extent - 1.25
n_layers = len(layers)

title = "Grid Renewables Forecaster · network-neural-feedforward · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * min(1.0, 67 / len(title))))

plot = (
    ggplot()
    + geom_segment(links, aes(x="x", y="y", xend="x_next", yend="y_next"), color=INK_MUTED, size=0.3, alpha=0.45)
    + geom_point(nodes, aes(x="x", y="y", fill=LAYER_TYPE), shape="o", size=7.5, stroke=0.8, color=PAGE_BG)
    + geom_point(dots, aes(x="x", y="y"), color=INK_SOFT, size=1.3)
    + geom_text(labels, aes(x="x", y="y_name", label="name"), color=INK, size=10, fontweight="bold", va="center")
    + geom_text(labels, aes(x="x", y="y_detail", label="detail"), color=INK_SOFT, size=9, va="center")
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=types, labels=[str(t).capitalize() for t in types])
    + scale_x_continuous(limits=(-0.6, n_layers - 0.4), expand=(0, 0))
    + scale_y_continuous(limits=(-extent - 2.4, extent + 2.4), expand=(0, 0))
    + guides(fill=guide_legend(override_aes={"size": 6}))
    + labs(title=title, fill=LAYER_TYPE)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=title_size, ha="center", margin={"b": 6}),
        legend_position="bottom",
        legend_direction="horizontal",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_margin=6,
        legend_title=element_text(color=INK, size=9),
        legend_text=element_text(color=INK_SOFT, size=9),
        plot_margin=0.03,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
