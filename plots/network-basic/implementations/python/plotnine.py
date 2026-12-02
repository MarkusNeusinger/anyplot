""" anyplot.ai
network-basic: Basic Network Graph
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-02
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_point,
    geom_segment,
    ggplot,
    guide_legend,
    labs,
    scale_color_manual,
    scale_size_area,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ITERATIONS = 200  # spring-layout steps

# Columns: set these to your table's column names
NODE_ID = "Node"  # role: nodes
LABEL = "Name"  # role: extra
GROUP = "Community"  # role: extra
SOURCE = "Source"  # role: edges
TARGET = "Target"  # role: extra
DEGREE = "Degree"  # role: extra
X, Y, X_END, Y_END = "x", "y", "x_end", "y_end"  # role: extra

# Data: replace this block with your own tables, for example df = pd.read_csv("edges.csv")
# nodes holds one row per entity; df is the edge list (source, target) of the social network.
nodes = pd.DataFrame(
    {
        NODE_ID: range(20),
        LABEL: [
            "Alice",
            "Bob",
            "Carol",
            "David",
            "Eve",
            "Frank",
            "Grace",
            "Henry",
            "Ivy",
            "Jack",
            "Kate",
            "Leo",
            "Mia",
            "Noah",
            "Olivia",
            "Paul",
            "Quinn",
            "Ryan",
            "Sara",
            "Tom",
        ],
        GROUP: ["Engineering"] * 5 + ["Design"] * 5 + ["Sales"] * 5 + ["Support"] * 5,
    }
)
df = pd.DataFrame(
    [
        (2, 0),
        (2, 1),
        (2, 3),
        (2, 4),
        (0, 1),
        (7, 5),
        (7, 6),
        (7, 8),
        (7, 9),
        (5, 6),
        (12, 10),
        (12, 11),
        (12, 13),
        (12, 14),
        (10, 11),
        (17, 15),
        (17, 16),
        (17, 18),
        (17, 19),
        (18, 19),
        (2, 7),
        (7, 12),
        (12, 17),
        (17, 2),
        (2, 12),
    ],
    columns=[SOURCE, TARGET],
)

# Plot: reads only df, nodes and the constants above
n = len(nodes)
index_of = {node: i for i, node in enumerate(nodes[NODE_ID])}
edge_idx = np.array([[index_of[s], index_of[t]] for s, t in zip(df[SOURCE], df[TARGET], strict=True)])
degrees = np.bincount(edge_idx.ravel(), minlength=n)

# Seed each community around its own point on a ring, so the clusters start apart
groups = nodes[GROUP].unique().tolist()
rng = np.random.default_rng(7)
angles = np.radians(135 - 360 * np.arange(len(groups)) / len(groups))
centers = {g: 0.85 * np.array([np.cos(a), np.sin(a)]) for g, a in zip(groups, angles, strict=False)}
positions = np.array([centers[g] for g in nodes[GROUP]]) + rng.normal(size=(n, 2)) * 0.12

# Vectorized Fruchterman-Reingold spring layout
k = 0.52
for iteration in range(ITERATIONS):
    diff = positions[:, None, :] - positions[None, :, :]  # (n, n, 2)
    dist = np.linalg.norm(diff, axis=2, keepdims=True).clip(0.01)
    repulsion = (k * k / dist**2) * diff
    np.fill_diagonal(repulsion[:, :, 0], 0)
    np.fill_diagonal(repulsion[:, :, 1], 0)
    disp = repulsion.sum(axis=1)

    for src, tgt in edge_idx:
        d = positions[src] - positions[tgt]
        dn = max(np.linalg.norm(d), 0.01)
        f = d * dn / k
        disp[src] -= f
        disp[tgt] += f

    norms = np.linalg.norm(disp, axis=1, keepdims=True).clip(1e-10)
    step = np.minimum(norms, 0.1 * (1 - iteration / ITERATIONS))
    positions += (disp / norms) * step

positions = (positions - positions.min(axis=0)) / (np.ptp(positions, axis=0) + 1e-6) * 0.9 + 0.05

node_df = nodes.assign(x=positions[:, 0], y=positions[:, 1], degree=degrees.astype(float))
node_df.columns = [*nodes.columns, X, Y, DEGREE]
node_df[GROUP] = pd.Categorical(node_df[GROUP], categories=groups, ordered=True)
edge_df = pd.DataFrame(
    {
        X: positions[edge_idx[:, 0], 0],
        Y: positions[edge_idx[:, 0], 1],
        X_END: positions[edge_idx[:, 1], 0],
        Y_END: positions[edge_idx[:, 1], 1],
    }
)
group_colors = dict(zip(groups, IMPRINT_PALETTE, strict=False))

plot = (
    ggplot()
    + geom_segment(data=edge_df, mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END), color=INK_SOFT, size=0.4, alpha=0.45)
    + geom_point(data=node_df, mapping=aes(x=X, y=Y, color=GROUP, size=DEGREE), alpha=0.92)
    + geom_label(
        data=node_df,
        mapping=aes(x=X, y=Y, label=LABEL),
        color=INK,
        fill=PAGE_BG,
        size=9,
        nudge_y=0.045,
        va="bottom",
        label_size=0,
        label_padding=0.1,
    )
    + scale_color_manual(values=group_colors, name=GROUP)
    # scale_size_area keeps area (not radius) proportional to degree; limits=(0, max) anchors the
    # domain at a literal zero, otherwise plotnine maps the observed minimum to size 0 and hides it.
    + scale_size_area(
        max_size=10,
        limits=(0, node_df[DEGREE].max()),
        guide=guide_legend(title=DEGREE, override_aes={"color": INK_SOFT, "alpha": 0.85}),
    )
    + coord_cartesian(xlim=(-0.03, 1.03), ylim=(-0.03, 1.07))
    + labs(title="network-basic · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(8, 4.5),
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
        legend_background=element_rect(fill=ELEVATED_BG, color=None),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_title=element_text(color=INK, size=9),
        legend_key=element_rect(fill=ELEVATED_BG),
        legend_box_spacing=0.01,
        plot_margin=0.005,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
