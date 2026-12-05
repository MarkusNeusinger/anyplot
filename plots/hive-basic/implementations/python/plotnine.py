"""anyplot.ai
hive-basic: Basic Hive Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_size_continuous,
    theme,
    theme_void,
    xlim,
    ylim,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per axis group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FIRST_AXIS_ANGLE = 90  # degrees; the first group points up, the others follow clockwise
INNER_RADIUS = 0.1  # distance from the center of the lowest degree
OUTER_RADIUS = 0.95  # distance from the center of the highest degree

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
SOURCE_GROUP = "Source group"  # role: source_group
TARGET = "Target"  # role: target
TARGET_GROUP = "Target group"  # role: target_group
NODE = "Module"  # derived below: every distinct source or target
GROUP = "Module type"  # derived below: the axis a node sits on
DEGREE = "Degree"  # derived below: number of connections

# Data: one row per edge; a module without connections has an empty target
df = pd.DataFrame(
    [
        ("auth", "core", "db", "core"),
        ("auth", "core", "crypto", "utility"),
        ("api", "interface", "auth", "core"),
        ("api", "interface", "db", "core"),
        ("api", "interface", "logger", "utility"),
        ("web", "interface", "auth", "core"),
        ("web", "interface", "session", "core"),
        ("web", "interface", "router", "interface"),
        ("cli", "interface", "config", "utility"),
        ("cli", "interface", "logger", "utility"),
        ("auth", "core", "session", "core"),
        ("db", "core", "cache", "utility"),
        ("db", "core", "logger", "utility"),
        ("cache", "utility", "logger", "utility"),
        ("logger", "utility", "config", "utility"),
        ("config", "utility", "validator", "utility"),
        ("validator", "utility", "logger", "utility"),
        ("core", "core", "db", "core"),
        ("core", "core", "cache", "utility"),
        ("core", "core", "logger", "utility"),
        ("router", "interface", "http", "interface"),
        ("router", "interface", "auth", "core"),
        ("session", "core", "cache", "utility"),
        ("session", "core", "crypto", "utility"),
        ("http", "interface", "parser", "utility"),
        ("crypto", "utility", "parser", "utility"),
        ("grpc", "interface", "auth", "core"),
        ("websocket", "interface", "session", "core"),
        ("kernel", "core", "runtime", "core"),
        ("runtime", "core", "engine", "core"),
        ("queue", "utility", None, None),
    ],
    columns=[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP],
)

# Plot: reads only df and the constants above
# Nodes: the distinct modules of both edge ends, in order of appearance, each with its group
ends = pd.DataFrame(
    {NODE: df[[SOURCE, TARGET]].to_numpy().ravel(), GROUP: df[[SOURCE_GROUP, TARGET_GROUP]].to_numpy().ravel()}
).dropna()
nodes = ends.drop_duplicates(NODE).reset_index(drop=True)
edges = df.dropna(subset=[TARGET])
groups = nodes[GROUP].unique().tolist()
angles = {g: np.radians(FIRST_AXIS_ANGLE + 360 * i / len(groups)) for i, g in enumerate(groups)}
group_colors = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)}

# Node positions: on the axis of the group, distance from the center set by degree
# degree = number of edge ends at a module, counted from the edge list
degree_counts = pd.concat([edges[SOURCE], edges[TARGET]]).value_counts()
top_degree = degree_counts.max()
pos = nodes.copy()
pos[DEGREE] = pos[NODE].map(degree_counts).fillna(0)
pos["radius"] = INNER_RADIUS + (pos[DEGREE] / top_degree) * (OUTER_RADIUS - INNER_RADIUS)
pos["angle"] = pos[GROUP].map(angles)
pos["x"] = pos["radius"] * np.cos(pos["angle"])
pos["y"] = pos["radius"] * np.sin(pos["angle"])

# Perpendicular label positions beside each node
# (alternating sides along the axis keeps neighbouring labels apart)
label_offset = 0.06
rank = pos.groupby(GROUP)[DEGREE].rank(method="first")
side = np.where(rank % 2 == 0, 1, -1)
dist = label_offset
pos["lx"] = pos["x"] + side * dist * np.cos(pos["angle"] + np.pi / 2)
pos["ly"] = pos["y"] + side * dist * np.sin(pos["angle"] + np.pi / 2)
# a third node at the same degree steps outward along the axis, so tied labels stay apart
tie_index = pos.groupby([GROUP, DEGREE]).cumcount()
along = 0.08 * (tie_index // 2)
pos["lx"] += along * np.cos(pos["angle"])
pos["ly"] += along * np.sin(pos["angle"])
# text grows away from the axis, so same-side neighbours never run into each other

# Axes and axis labels
axis_len = 1.0
axis_df = pd.DataFrame(
    {
        "x": 0.0,
        "y": 0.0,
        "xend": [axis_len * np.cos(angles[g]) for g in groups],
        "yend": [axis_len * np.sin(angles[g]) for g in groups],
        GROUP: groups,
    }
)
label_df = pd.DataFrame(
    {
        "x": [1.12 * np.cos(angles[g]) for g in groups],
        "y": [1.12 * np.sin(angles[g]) for g in groups],
        "label": [g.upper() for g in groups],
        GROUP: groups,
    }
)

# Edges: quadratic Bezier curves pulled toward the center, cut into short segments
lookup = pos.set_index(NODE)
n_steps = 20
t = np.linspace(0, 1, n_steps + 1)
curves = []
for src, tgt in zip(edges[SOURCE], edges[TARGET], strict=True):
    p0 = lookup.loc[src, ["x", "y"]].to_numpy(dtype=float)
    p2 = lookup.loc[tgt, ["x", "y"]].to_numpy(dtype=float)
    same_axis = lookup.loc[src, GROUP] == lookup.loc[tgt, GROUP]
    p1 = (0.3 if same_axis else 0.15) * (p0 + p2) / 2
    pts = ((1 - t) ** 2)[:, None] * p0 + (2 * (1 - t) * t)[:, None] * p1 + (t**2)[:, None] * p2
    curves.append(
        pd.DataFrame(
            {"x": pts[:-1, 0], "y": pts[:-1, 1], "xend": pts[1:, 0], "yend": pts[1:, 1], GROUP: lookup.loc[src, GROUP]}
        )
    )
edge_df = pd.concat(curves, ignore_index=True)

plot = (
    ggplot()
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend", color=GROUP), data=edge_df, size=0.55, alpha=0.5)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend", color=GROUP), data=axis_df, size=1.3, alpha=0.8)
    + geom_point(aes(x="x", y="y", color=GROUP, size=DEGREE), data=pos, alpha=0.95)
    + geom_text(aes(x="lx", y="ly", label=NODE), data=pos[pos["lx"] >= pos["x"]], size=7, color=INK, ha="left")
    + geom_text(aes(x="lx", y="ly", label=NODE), data=pos[pos["lx"] < pos["x"]], size=7, color=INK, ha="right")
    + geom_text(aes(x="x", y="y", label="label", color=GROUP), data=label_df, size=11, fontweight="bold")
    + scale_color_manual(values=group_colors, limits=groups)
    + scale_size_continuous(range=(2.5, 8))
    + coord_fixed(ratio=1)
    + xlim(-1.2, 1.2)
    + ylim(-0.75, 1.3)
    + labs(
        title="hive-basic · python · plotnine · anyplot.ai",
        caption="Distance from the center = module degree (number of connections)",
    )
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=14, color=INK, weight="bold"),
        plot_caption=element_text(size=10, color=INK_SOFT),
        legend_position="none",
        plot_margin=0.02,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
