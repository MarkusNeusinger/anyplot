""" anyplot.ai
sankey-basic: Basic Sankey Diagram
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-25
"""

import os
import sys


sys.path = [p for p in sys.path if os.path.abspath(p) != os.path.dirname(os.path.abspath(__file__))]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_polygon,
    geom_rect,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    theme,
    theme_minimal,
)


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (canonical order); sources take the first positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
X_LEFT = 0.10  # x of the source column, leaving margin for labels
X_RIGHT = 0.90  # x of the target column
NODE_WIDTH = 0.06
NODE_GAP = 0.03
HEIGHT_SCALE = 0.8  # share of the panel height that the flows fill
CAPTION_GAP = 0.05  # distance of the column captions above the top of the bars
N_POINTS = 50  # samples along each ribbon
UNIT = "visits"  # what the node totals count
SOURCE_CAPTION = "Visitors"
TARGET_CAPTION = "Facilities"

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
VALUE = "Visits per week"  # role: value

# Data: replace this block with your own edge list, for example df = pd.read_csv("flows.csv")
df = pd.DataFrame(
    {
        SOURCE: ["Members", "Members", "Members", "Day guests", "Day guests", "Day guests"]
        + ["Schools", "Schools", "Club teams", "Club teams"],
        TARGET: ["Gym", "Pool", "Climbing wall", "Climbing wall", "Pool", "Gym"]
        + ["Pool", "Sports hall", "Sports hall", "Climbing wall"],
        VALUE: [520, 240, 160, 240, 250, 70, 180, 200, 380, 60],
    }
)

# Plot: reads only df and the constants above
sources = df[SOURCE].unique().tolist()
targets = df[TARGET].unique().tolist()
x_left, x_right, node_width, node_gap = X_LEFT, X_RIGHT, NODE_WIDTH, NODE_GAP

# Node sizes from the total flow through each node
source_totals = df.groupby(SOURCE, sort=False)[VALUE].sum().to_dict()
target_totals = df.groupby(TARGET, sort=False)[VALUE].sum().to_dict()
total_flow = df[VALUE].sum()

# Calculate source node positions (left side)
source_positions = {}
current_y = 1.0
for src in sources:
    height = source_totals[src] / total_flow * HEIGHT_SCALE
    source_positions[src] = {
        "x": x_left,
        "y_top": current_y,
        "y_bottom": current_y - height,
        "height": height,
        "flow_offset": 0,
    }
    current_y = current_y - height - node_gap

# Calculate target node positions (right side)
target_positions = {}
current_y = 1.0
for tgt in targets:
    height = target_totals[tgt] / total_flow * HEIGHT_SCALE
    target_positions[tgt] = {
        "x": x_right,
        "y_top": current_y,
        "y_bottom": current_y - height,
        "height": height,
        "flow_offset": 0,
    }
    current_y = current_y - height - node_gap

# Imprint colors for sources; theme-adaptive neutral for targets
source_colors_map = {src: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, src in enumerate(sources)}
target_colors_map = dict.fromkeys(targets, INK_SOFT)

# Build node rectangles dataframe
node_data = []
for src in sources:
    pos = source_positions[src]
    node_data.append(
        {
            "name": src,
            "xmin": pos["x"],
            "xmax": pos["x"] + node_width,
            "ymin": pos["y_bottom"],
            "ymax": pos["y_top"],
            "label_x": pos["x"] - 0.02,
            "label": f"{src}\n{source_totals[src]:,} {UNIT}",
            "label_y": (pos["y_top"] + pos["y_bottom"]) / 2,
            "side": "source",
            "node": src,
        }
    )

for tgt in targets:
    pos = target_positions[tgt]
    node_data.append(
        {
            "name": tgt,
            "xmin": pos["x"] - node_width,
            "xmax": pos["x"],
            "ymin": pos["y_bottom"],
            "ymax": pos["y_top"],
            "label_x": pos["x"] + 0.02,
            "label": f"{tgt}\n{target_totals[tgt]:,} {UNIT}",
            "label_y": (pos["y_top"] + pos["y_bottom"]) / 2,
            "side": "target",
            "node": tgt,
        }
    )

nodes_df = pd.DataFrame(node_data)

# Build flow polygons (curved paths between nodes)
flow_polygons = []
flow_x_left = x_left + node_width
flow_x_right = x_right - node_width
n_points = N_POINTS

target_rank = {tgt: rank for rank, tgt in enumerate(targets)}
for src in sources:
    # Stack each source's flows in target order so ribbons cross as little as possible
    src_flows = df[df[SOURCE] == src].sort_values(TARGET, key=lambda col: col.map(target_rank))
    src_flows = src_flows.reset_index(drop=True)
    for _, row in src_flows.iterrows():
        tgt = row[TARGET]
        val = row[VALUE]

        flow_height = val / total_flow * HEIGHT_SCALE

        src_pos = source_positions[src]
        src_y_top = src_pos["y_top"] - src_pos["flow_offset"]
        src_y_bottom = src_y_top - flow_height
        src_pos["flow_offset"] += flow_height

        tgt_pos = target_positions[tgt]
        tgt_y_top = tgt_pos["y_top"] - tgt_pos["flow_offset"]
        tgt_y_bottom = tgt_y_top - flow_height
        tgt_pos["flow_offset"] += flow_height

        # Smooth cubic Hermite interpolation for flow curves
        t = np.linspace(0, 1, n_points)
        x_top = flow_x_left + (flow_x_right - flow_x_left) * t
        y_top = src_y_top + (tgt_y_top - src_y_top) * (3 * t**2 - 2 * t**3)

        x_bottom = flow_x_right + (flow_x_left - flow_x_right) * t
        y_bottom = tgt_y_bottom + (src_y_bottom - tgt_y_bottom) * (3 * t**2 - 2 * t**3)

        x_polygon = np.concatenate([x_top, x_bottom])
        y_polygon = np.concatenate([y_top, y_bottom])

        for j in range(len(x_polygon)):
            flow_polygons.append({"x": x_polygon[j], "y": y_polygon[j], "flow_id": f"{src}_{tgt}", "origin": src})

flows_df = pd.DataFrame(flow_polygons)

# Style and compose the plot
caption_y = nodes_df["ymax"].max() + CAPTION_GAP
plot = (
    ggplot()
    # Flow polygons with transparency
    + geom_polygon(flows_df, aes(x="x", y="y", group="flow_id", fill="origin"), alpha=0.44)
    # Node rectangles
    + geom_rect(nodes_df, aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="node"), color=PAGE_BG, size=0.8)
    # Source labels (right-aligned)
    + geom_text(
        nodes_df[nodes_df["side"] == "source"],
        aes(x="label_x", y="label_y", label="label"),
        ha="right",
        size=9,
        color=INK,
        fontweight="bold",
    )
    # Target labels (left-aligned)
    + geom_text(
        nodes_df[nodes_df["side"] == "target"],
        aes(x="label_x", y="label_y", label="label"),
        ha="left",
        size=9,
        color=INK,
        fontweight="bold",
    )
    + scale_fill_manual(values={**source_colors_map, **target_colors_map})
    + labs(title="Visits per Week · sankey-basic · python · plotnine · anyplot.ai", x="", y="")
    + coord_cartesian(xlim=(-0.12, 1.12), ylim=(nodes_df["ymin"].min() - 0.03, caption_y + 0.04))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        panel_grid=element_blank(),
        legend_position="none",
    )
    + annotate(
        "text", x=x_left + node_width / 2, y=caption_y, label=SOURCE_CAPTION, size=8, color=INK_SOFT, fontweight="bold"
    )
    + annotate(
        "text", x=x_right - node_width / 2, y=caption_y, label=TARGET_CAPTION, size=8, color=INK_SOFT, fontweight="bold"
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
