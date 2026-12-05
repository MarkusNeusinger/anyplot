""" anyplot.ai
network-directed: Directed Network Graph
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-05
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    arrow,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TIER_ORDER = ["Foundation", "Data access", "Domain services", "Gateway", "Application"]  # bottom row first

# Columns: set these to your table's column names
SOURCE = "Importing module"  # role: source
TARGET = "Imported module"  # role: target
SOURCE_TIER = "Source tier"  # role: source_group
TARGET_TIER = "Target tier"  # role: target_group
NODE = "node"  # role: extra
TIER = "Build tier"  # role: extra
X, Y, EDGE, SIDE = "x", "y", "edge", "side"  # role: extra

# Data: Python package import graph for a web service, one row per import.
# Arrows point from the importing module to the module it depends on.
imports = [
    ("database", "config"),
    ("database", "logging"),
    ("cache", "config"),
    ("http_client", "logging"),
    ("http_client", "types"),
    ("auth", "database"),
    ("auth", "cache"),
    ("user_service", "database"),
    ("user_service", "auth"),
    ("payment_service", "database"),
    ("payment_service", "http_client"),
    ("notification_service", "http_client"),
    ("notification_service", "cache"),
    ("api_gateway", "auth"),
    ("api_gateway", "user_service"),
    ("admin_panel", "user_service"),
    ("admin_panel", "payment_service"),
    ("public_api", "payment_service"),
    ("public_api", "notification_service"),
    ("web_app", "api_gateway"),
    ("web_app", "public_api"),
    ("worker", "notification_service"),
    ("worker", "payment_service"),
]
tiers = {
    "config": "Foundation",
    "logging": "Foundation",
    "types": "Foundation",
    "database": "Data access",
    "cache": "Data access",
    "http_client": "Data access",
    "auth": "Domain services",
    "user_service": "Domain services",
    "payment_service": "Domain services",
    "notification_service": "Domain services",
    "api_gateway": "Gateway",
    "admin_panel": "Gateway",
    "public_api": "Gateway",
    "web_app": "Application",
    "worker": "Application",
}
df = pd.DataFrame(
    {
        SOURCE: [src for src, _ in imports],
        TARGET: [tgt for _, tgt in imports],
        SOURCE_TIER: [tiers[src] for src, _ in imports],
        TARGET_TIER: [tiers[tgt] for _, tgt in imports],
    }
)

# Plot
# Nodes: every module of the edge list once, in order of first appearance.
node_tier = {}
for row in df.itertuples(index=False):
    node_tier.setdefault(row[0], row[2])
    node_tier.setdefault(row[1], row[3])

# Layered layout: one row per tier, modules spread evenly across the row.
seen_tiers = list(dict.fromkeys(node_tier.values()))
present_tiers = [t for t in TIER_ORDER if t in seen_tiers] + [t for t in seen_tiers if t not in TIER_ORDER]
tier_rows = {tier: [n for n, t in node_tier.items() if t == tier] for tier in present_tiers}
positions = {}
for row, tier in enumerate(present_tiers):
    members = tier_rows[tier]
    count = len(members)
    xs = np.linspace(0.10, 0.80, count) if count > 1 else np.array([0.5])
    y = 0.06 + row * (0.88 / max(len(present_tiers) - 1, 1))
    for module_id, x in zip(members, xs, strict=True):
        positions[module_id] = (float(x), float(y))

# Every edge bows along a quadratic Bezier with the same curvature ratio, so
# parallel/overlapping straight lines fan out into distinguishable arcs while
# the arrow style stays consistent across the whole graph (per spec notes).
# Endpoints are trimmed by arc length so the line starts clear of the source
# marker and the arrowhead lands just outside the target marker.
CURVATURE = 0.12
START_MARGIN = 0.018
END_MARGIN = 0.032

edge_rows = []
for edge_id, (src, tgt) in enumerate(zip(df[SOURCE], df[TARGET], strict=True)):
    p0 = np.array(positions[src])
    p2 = np.array(positions[tgt])
    direction = p2 - p0
    dist = max(float(np.hypot(*direction)), 1e-6)
    unit = direction / dist
    normal = np.array([-unit[1], unit[0]])
    control = (p0 + p2) / 2 + normal * CURVATURE * dist

    t = np.linspace(0, 1, 160)
    curve_x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * control[0] + t**2 * p2[0]
    curve_y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * control[1] + t**2 * p2[1]

    seg_len = np.hypot(np.diff(curve_x), np.diff(curve_y))
    dist_from_start = np.concatenate([[0], np.cumsum(seg_len)])
    dist_from_end = dist_from_start[-1] - dist_from_start
    keep = (dist_from_start >= START_MARGIN) & (dist_from_end >= END_MARGIN)
    if keep.sum() < 2:
        keep = np.array([True] * len(t))

    for x, y in zip(curve_x[keep], curve_y[keep], strict=True):
        edge_rows.append({EDGE: edge_id, X: x, Y: y})
edge_df = pd.DataFrame(edge_rows)

# Each label takes the side of its node (right, left, below, above) whose text box
# holds the fewest edge points, so arrowheads and edge starts stay out of the text.
# Box sizes approximate the bold 8 pt text in data units on the 8 x 4.5 in canvas.
CHAR_W, TEXT_H = 0.0095, 0.034
NUDGE_X, NUDGE_Y = 0.024, 0.05
PAD_X, PAD_Y = 0.008, 0.012
NODE_R_X, NODE_R_Y = 0.022, 0.04
XLIM, YLIM = (-0.03, 1.03), (0.0, 1.0)
x_room = 0.05 * (XLIM[1] - XLIM[0])  # coord_cartesian expands each limit by 5 %
y_room = 0.05 * (YLIM[1] - YLIM[0])
edge_xy = edge_df[[X, Y]].to_numpy()
node_xy = np.array(list(positions.values()))

# Greedy: a label also avoids every node marker and every label placed before it.
label_side = {}
placed_boxes = []
for node, (nx, ny) in positions.items():
    width = CHAR_W * len(str(node))
    boxes = {
        1: (nx + NUDGE_X, nx + NUDGE_X + width, ny - TEXT_H / 2, ny + TEXT_H / 2),
        -1: (nx - NUDGE_X - width, nx - NUDGE_X, ny - TEXT_H / 2, ny + TEXT_H / 2),
        0: (nx - width / 2, nx + width / 2, ny - NUDGE_Y - TEXT_H, ny - NUDGE_Y),
        2: (nx - width / 2, nx + width / 2, ny + NUDGE_Y, ny + NUDGE_Y + TEXT_H),
    }
    scores = {}
    for side, (x0, x1, y0, y1) in boxes.items():
        inside = (
            (edge_xy[:, 0] > x0 - PAD_X)
            & (edge_xy[:, 0] < x1 + PAD_X)
            & (edge_xy[:, 1] > y0 - PAD_Y)
            & (edge_xy[:, 1] < y1 + PAD_Y)
        )
        on_node = (
            (node_xy[:, 0] + NODE_R_X > x0)
            & (node_xy[:, 0] - NODE_R_X < x1)
            & (node_xy[:, 1] + NODE_R_Y > y0)
            & (node_xy[:, 1] - NODE_R_Y < y1)
        )
        on_label = sum(
            bx0 < x1 + PAD_X and bx1 > x0 - PAD_X and by0 < y1 + PAD_Y and by1 > y0 - PAD_Y
            for bx0, bx1, by0, by1 in placed_boxes
        )
        off_canvas = x0 < XLIM[0] - x_room or x1 > XLIM[1] + x_room or y0 < YLIM[0] - y_room or y1 > YLIM[1] + y_room
        scores[side] = int(inside.sum()) + 100 * (int(on_node.sum()) + on_label) + 1000 * off_canvas
    label_side[node] = min(scores, key=scores.get)
    placed_boxes.append(boxes[label_side[node]])

node_df = pd.DataFrame(
    {
        X: [positions[n][0] for n in node_tier],
        Y: [positions[n][1] for n in node_tier],
        NODE: list(node_tier),
        SIDE: [label_side[n] for n in node_tier],
        TIER: pd.Categorical(list(node_tier.values()), categories=present_tiers, ordered=True),
    }
)

tier_colors = dict(zip(present_tiers, IMPRINT_PALETTE, strict=False))

# Plot
plot = (
    ggplot()
    + geom_path(
        data=edge_df,
        mapping=aes(x=X, y=Y, group=EDGE),
        color=INK_SOFT,
        size=0.5,
        alpha=0.6,
        arrow=arrow(angle=22, length=0.09, ends="last", type="closed"),
    )
    + geom_point(data=node_df, mapping=aes(x=X, y=Y, color=TIER), size=8, alpha=0.95, stroke=0.6)
    + geom_text(
        data=node_df[node_df[SIDE] == 1],
        mapping=aes(x=X, y=Y, label=NODE),
        color=INK,
        size=8,
        fontweight="bold",
        nudge_x=NUDGE_X,
        ha="left",
        va="center",
    )
    + geom_text(
        data=node_df[node_df[SIDE] == -1],
        mapping=aes(x=X, y=Y, label=NODE),
        color=INK,
        size=8,
        fontweight="bold",
        nudge_x=-NUDGE_X,
        ha="right",
        va="center",
    )
    + geom_text(
        data=node_df[node_df[SIDE] == 0],
        mapping=aes(x=X, y=Y, label=NODE),
        color=INK,
        size=8,
        fontweight="bold",
        nudge_y=-NUDGE_Y,
        ha="center",
        va="top",
    )
    + geom_text(
        data=node_df[node_df[SIDE] == 2],
        mapping=aes(x=X, y=Y, label=NODE),
        color=INK,
        size=8,
        fontweight="bold",
        nudge_y=NUDGE_Y,
        ha="center",
        va="bottom",
    )
    + scale_color_manual(values=tier_colors, name=TIER)
    + coord_cartesian(xlim=XLIM, ylim=YLIM)
    + labs(title="network-directed · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(color=INK, size=12, ha="center"),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_title=element_text(color=INK, size=9),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_box_spacing=0.01,
        legend_position="bottom",
        legend_direction="horizontal",
        plot_margin=0.01,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
