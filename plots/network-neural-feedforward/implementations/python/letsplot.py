""" anyplot.ai
network-neural-feedforward: Neural Network Architecture Diagram with Fully Connected Layers
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    guide_legend,
    guides,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per layer type in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MAX_DRAWN = 10  # a layer with more units than this is drawn as circles around an ellipsis
EDGE_DRAWN = 4  # circles drawn above and below the ellipsis

# Columns: set these to your table's column names
LAYER_ORDER = "Layer order"  # role: layer_order
LAYER_NAME = "Layer"  # role: layer_name
LAYER_TYPE = "Layer type"  # role: layer_type
UNITS = "Units"  # role: units
ACTIVATION = "Activation"  # role: activation

# Data: replace this block with your own table, for example df = pd.read_csv("architecture.csv")
# A classifier that assigns excavated pottery sherds to one of seven ware groups
# from 48 measured features (XRF element counts, wall thickness, rim diameter, Munsell colour)
df = pd.DataFrame(
    {
        LAYER_ORDER: [1, 2, 3, 4, 5],
        LAYER_NAME: ["Sherd features", "Hidden 1", "Hidden 2", "Hidden 3", "Ware group"],
        LAYER_TYPE: ["input", "hidden", "hidden", "hidden", "output"],
        UNITS: [48, 128, 64, 16, 7],
        ACTIVATION: [None, "ReLU", "ReLU", "ReLU", "softmax"],
    }
)

# Plot: reads only df and the constants above
layers = df.sort_values(LAYER_ORDER, kind="stable").reset_index(drop=True)
layers["x"] = np.arange(len(layers), dtype=float)

nodes, dots = [], []
for _, layer in layers.iterrows():
    units = int(round(layer[UNITS])) if pd.notna(layer[UNITS]) else 0
    if units > MAX_DRAWN:
        slots = list(range(EDGE_DRAWN)) + list(range(EDGE_DRAWN + 1, 2 * EDGE_DRAWN + 1))
        span = 2 * EDGE_DRAWN
        dots += [{"x": layer["x"], "y": span / 2 - EDGE_DRAWN + d * 0.3} for d in (-1, 0, 1)]
    else:
        slots = list(range(max(units, 0)))
        span = max(units - 1, 0)
    nodes += [
        {"x": layer["x"], "y": span / 2 - s, LAYER_TYPE: layer[LAYER_TYPE], LAYER_NAME: layer[LAYER_NAME]}
        | {UNITS: layer[UNITS], ACTIVATION: layer[ACTIVATION]}
        for s in slots
    ]
nodes = pd.DataFrame(nodes, columns=["x", "y", LAYER_TYPE, LAYER_NAME, UNITS, ACTIVATION])
dots = pd.DataFrame(dots, columns=["x", "y"])

# Every drawn circle joins every drawn circle of the next layer, nothing else
links = pd.DataFrame(columns=["x", "y", "xend", "yend"])
for left, right in zip(layers["x"].iloc[:-1], layers["x"].iloc[1:], strict=True):
    src = nodes.loc[nodes["x"] == left, ["x", "y"]]
    dst = nodes.loc[nodes["x"] == right, ["x", "y"]].rename(columns={"x": "xend", "y": "yend"})
    links = pd.concat([links, src.merge(dst, how="cross")], ignore_index=True)

top = max(nodes["y"].max() if len(nodes) else 0.0, 0.5)
layers["name_y"] = top + 1.1
layers["info_y"] = -top - 1.1
layers["info"] = [f"{u:,.0f} units" if pd.notna(u) else "units n/a" for u in layers[UNITS]]
layers["info"] = [
    info + (f" · {act}" if pd.notna(act) and str(act).strip() else "")
    for info, act in zip(layers["info"], layers[ACTIVATION], strict=True)
]

types = list(dict.fromkeys(layers[LAYER_TYPE].dropna()))
type_colors = {t: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, t in enumerate(types)}

title = "Sherd Ware Classifier · network-neural-feedforward · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * min(1.0, 67 / len(title))))

plot = (
    ggplot()
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"), data=links, color=INK_MUTED, size=0.35, alpha=0.4, tooltips="none"
    )
    + geom_point(
        aes(x="x", y="y", fill=LAYER_TYPE),
        data=nodes,
        shape=21,
        size=8.5,
        stroke=1.2,
        color=PAGE_BG,
        tooltips=layer_tooltips()
        .title(f"@{{{LAYER_NAME}}}")
        .line(f"units|@{{{UNITS}}}")
        .line(f"activation|@{{{ACTIVATION}}}"),
    )
    + geom_point(aes(x="x", y="y"), data=dots, size=2.2, color=INK_SOFT, tooltips="none")
    + geom_text(aes(x="x", y="name_y", label=LAYER_NAME), data=layers, size=6.5, color=INK, fontface="bold")
    + geom_text(aes(x="x", y="info_y", label="info"), data=layers, size=5.5, color=INK_SOFT)
    + scale_fill_manual(values=[type_colors[t] for t in types], breaks=types, name=LAYER_TYPE)
    + scale_x_continuous(expand=[0, 0.45])
    + scale_y_continuous(limits=[-top - 1.6, top + 1.6], expand=[0, 0])
    + guides(fill=guide_legend(override_aes={"size": 7}))
    + labs(title=title)
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(size=title_size, color=INK, hjust=0.5),
        legend_position="bottom",
        legend_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=11, color=INK_SOFT),
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
