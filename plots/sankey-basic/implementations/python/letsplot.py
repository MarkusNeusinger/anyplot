""" anyplot.ai
sankey-basic: Basic Sankey Diagram
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-25
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_polygon,
    geom_rect,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (canonical order, first = #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

SOURCE = "Cargo type"  # role: source
TARGET = "Transport mode"  # role: target
VALUE = "Flow (million tonnes)"  # role: value
UNIT = "million tonnes"

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
df = pd.DataFrame(
    [
        ("Liquid bulk", "Pipeline", 34),
        ("Liquid bulk", "Barge", 12),
        ("Liquid bulk", "Rail", 9),
        ("Liquid bulk", "Truck", 5),
        ("Dry bulk", "Barge", 34),
        ("Dry bulk", "Rail", 28),
        ("Dry bulk", "Truck", 6),
        ("Containers", "Barge", 8),
        ("Containers", "Rail", 22),
        ("Containers", "Truck", 30),
        ("General cargo", "Barge", 4),
        ("General cargo", "Rail", 12),
        ("General cargo", "Truck", 16),
    ],
    columns=[SOURCE, TARGET, VALUE],
)

# Plot
sources = list(dict.fromkeys(df[SOURCE]))
targets = list(dict.fromkeys(df[TARGET]))
# Stack the links at every bar in the order of the bars at their other end, so links sharing a bar never cross
df = df.assign(
    _s=df[SOURCE].map({n: i for i, n in enumerate(sources)}), _t=df[TARGET].map({n: i for i, n in enumerate(targets)})
)
df = df.sort_values(["_s", "_t"]).drop(columns=["_s", "_t"])
source_color_map = {s: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, s in enumerate(sources)}

source_totals = df.groupby(SOURCE)[VALUE].sum()
target_totals = df.groupby(TARGET)[VALUE].sum()

# Layout parameters
total_flow = df[VALUE].sum()
node_gap = 0.04
x_left = 0.18
x_right = 0.82
x_pad = 0.3 * (x_right - x_left)

# Position nodes (sources left, targets right)
source_positions = {}
y_offset = 0.05
for src in sources:
    height = source_totals[src] / total_flow * 0.85
    source_positions[src] = {"y0": y_offset, "y1": y_offset + height, "x": x_left}
    y_offset += height + node_gap

target_positions = {}
y_offset = 0.05
for tgt in targets:
    height = target_totals[tgt] / total_flow * 0.85
    target_positions[tgt] = {"y0": y_offset, "y1": y_offset + height, "x": x_right}
    y_offset += height + node_gap

y_top = max(y_offset, max(p["y1"] for p in source_positions.values())) + 0.02

# Track flow offsets within each node
source_offsets = dict.fromkeys(sources, 0.0)
target_offsets = dict.fromkeys(targets, 0.0)

# Build flow polygons with smooth cubic bezier curves
flow_data = []
for src, tgt, val in df[[SOURCE, TARGET, VALUE]].itertuples(index=False):
    flow_height = val / total_flow * 0.85

    src_y0 = source_positions[src]["y0"] + source_offsets[src]
    src_y1 = src_y0 + flow_height
    source_offsets[src] += flow_height

    tgt_y0 = target_positions[tgt]["y0"] + target_offsets[tgt]
    tgt_y1 = tgt_y0 + flow_height
    target_offsets[tgt] += flow_height

    n_points = 40
    x_vals, y_top_edge, y_bottom_edge = [], [], []
    for i in range(n_points + 1):
        t = i / n_points
        ease = t * t * (3 - 2 * t)
        x_vals.append(x_left + t * (x_right - x_left))
        y_top_edge.append(src_y1 + ease * (tgt_y1 - src_y1))
        y_bottom_edge.append(src_y0 + ease * (tgt_y0 - src_y0))

    x_polygon = x_vals + x_vals[::-1]
    y_polygon = y_top_edge + y_bottom_edge[::-1]

    for x, y in zip(x_polygon, y_polygon, strict=True):
        flow_data.append({"x": x, "y": y, "flow_id": f"{src} → {tgt}", SOURCE: src, TARGET: tgt, VALUE: val})

df_flows = pd.DataFrame(flow_data)

# Node rectangles and labels with node totals
node_width = 0.025
label_gap = node_width + 0.015
node_rects = []
left_labels, right_labels = [], []
for labels, direction, names, positions, totals in (
    (left_labels, -1, sources, source_positions, source_totals),
    (right_labels, 1, targets, target_positions, target_totals),
):
    for name in names:
        pos = positions[name]
        node_rects.append(
            {
                "xmin": pos["x"] - node_width / 2,
                "xmax": pos["x"] + node_width / 2,
                "ymin": pos["y0"],
                "ymax": pos["y1"],
                "name": name,
                "total": totals[name],
            }
        )
        labels.append(
            {
                "x": pos["x"] + direction * label_gap,
                "y": (pos["y0"] + pos["y1"]) / 2,
                "label": f"{name}\n({totals[name]} {UNIT})",
            }
        )

df_nodes = pd.DataFrame(node_rects)
df_labels_left = pd.DataFrame(left_labels)
df_labels_right = pd.DataFrame(right_labels)

flow_tooltips = layer_tooltips().line("@flow_id").line(f"@{{{VALUE}}} {UNIT}")
node_tooltips = layer_tooltips().line("@name").line(f"@total {UNIT}")

plot = (
    ggplot()
    + geom_polygon(
        aes(x="x", y="y", group="flow_id", fill=SOURCE),
        data=df_flows,
        alpha=0.6,
        color=PAGE_BG,
        size=0.2,
        tooltips=flow_tooltips,
    )
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=df_nodes,
        fill=INK,
        color=INK,
        size=1.5,
        tooltips=node_tooltips,
    )
    + geom_text(
        aes(x="x", y="y", label="label"), data=df_labels_left, size=5.5, hjust=1, color=INK_SOFT, family="sans-serif"
    )
    + geom_text(
        aes(x="x", y="y", label="label"), data=df_labels_right, size=5.5, hjust=0, color=INK_SOFT, family="sans-serif"
    )
    + scale_fill_manual(values=[source_color_map[s] for s in sources], name=f"{SOURCE}   ")
    + labs(title="Port Cargo · sankey-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=20, face="bold", color=INK),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        panel_grid=element_blank(),
        legend_text=element_text(size=13, color=INK_SOFT),
        legend_title=element_text(size=14, face="bold", color=INK),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    )
    + scale_x_continuous(limits=[x_left - x_pad, x_right + x_pad])
    + scale_y_continuous(limits=[-0.02, y_top])
    + ggsize(800, 450)
)

# Save PNG (3200 × 1800 px) and interactive HTML (hover tooltips on flows and nodes)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
