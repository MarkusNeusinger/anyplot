"""anyplot.ai
network-basic: Basic Network Graph
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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
    geom_point,
    geom_segment,
    geom_text,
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
LABEL = "Name"
GROUP = "Community"
DEGREE = "Degree"
X, Y, X_END, Y_END = "x", "y", "x_end", "y_end"

# Columns: set these to your table's column names
SOURCE = "source"  # role: source
TARGET = "target"  # role: target
SOURCE_GROUP = "source_group"  # role: source_group
TARGET_GROUP = "target_group"  # role: target_group

# Data: replace this block with your own table, for example df = pd.read_csv("edges.csv")
# df is the edge list of a small office network: one row per connection, with the department of each end.
group_of = {
    **dict.fromkeys(["Alice", "Bob", "Carol", "David", "Eve"], "Engineering"),
    **dict.fromkeys(["Frank", "Grace", "Henry", "Ivy", "Jack"], "Design"),
    **dict.fromkeys(["Kate", "Leo", "Mia", "Noah", "Olivia"], "Sales"),
    **dict.fromkeys(["Paul", "Quinn", "Ryan", "Sara", "Tom"], "Support"),
}
edges = [
    ("Carol", "Alice"),
    ("Carol", "Bob"),
    ("Carol", "David"),
    ("Carol", "Eve"),
    ("Alice", "Bob"),
    ("Henry", "Frank"),
    ("Henry", "Grace"),
    ("Henry", "Ivy"),
    ("Henry", "Jack"),
    ("Frank", "Grace"),
    ("Mia", "Kate"),
    ("Mia", "Leo"),
    ("Mia", "Noah"),
    ("Mia", "Olivia"),
    ("Kate", "Leo"),
    ("Ryan", "Paul"),
    ("Ryan", "Quinn"),
    ("Ryan", "Sara"),
    ("Ryan", "Tom"),
    ("Sara", "Tom"),
    ("Carol", "Henry"),
    ("Henry", "Mia"),
    ("Mia", "Ryan"),
    ("Ryan", "Carol"),
    ("Carol", "Mia"),
]
df = pd.DataFrame(edges, columns=[SOURCE, TARGET])
df[SOURCE_GROUP] = df[SOURCE].map(group_of)
df[TARGET_GROUP] = df[TARGET].map(group_of)

# Plot: reads only df and the constants above
# Nodes are the distinct names of both ends; each takes the group its edges name
names = sorted(set(df[SOURCE]) | set(df[TARGET]))
node_group = {
    **dict(zip(df[TARGET], df[TARGET_GROUP], strict=True)),
    **dict(zip(df[SOURCE], df[SOURCE_GROUP], strict=True)),
}
nodes = pd.DataFrame({LABEL: names, GROUP: [node_group[name] for name in names]})
n = len(nodes)
index_of = {name: i for i, name in enumerate(names)}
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

node_df = nodes.copy()
node_df[X] = positions[:, 0]
node_df[Y] = positions[:, 1]
node_df[DEGREE] = degrees.astype(float)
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

# Name placement: each name sits beside its own node, on the side (of 16 directions) with the fewest
# edges, nodes and other names in the way. Distances are measured in inches (panel scale below).
IN_X, IN_Y = 5.9, 3.5  # inches per data unit, from the panel size
LABEL_PT = 9
node_xy = positions * [IN_X, IN_Y]
node_r = 0.5 * 10 * np.sqrt(degrees / degrees.max()) / 72  # node radius in inches
edge_pts = np.concatenate(
    [
        node_xy[edge_idx[:, 0]] + (node_xy[edge_idx[:, 1]] - node_xy[edge_idx[:, 0]]) * t
        for t in np.linspace(0.08, 0.92, 60)
    ]
)
placed = []
label_pos = []
for i, name in enumerate(names):
    width = 0.075 * len(name) + 0.04
    height = LABEL_PT / 72 * 1.1
    best = None
    for angle in np.radians(np.arange(0, 360, 22.5)):
        ux, uy = np.cos(angle), np.sin(angle)
        if name == "Tom" and not (ux < -0.5 or uy < -0.5):
            continue  # the spec for this run: Tom's name stands left of or below its circle
        ha = "left" if ux > 0.35 else "right" if ux < -0.35 else "center"
        va = "bottom" if uy > 0.35 else "top" if uy < -0.35 else "center"
        ax_, ay_ = node_xy[i] + (node_r[i] + 0.06) * np.array([ux, uy])
        x0 = ax_ - {"left": 0, "right": width, "center": width / 2}[ha]
        y0 = ay_ - {"bottom": 0, "top": height, "center": height / 2}[va]
        rect = (x0, y0, x0 + width, y0 + height)
        pad = 0.07
        hit_edges = (
            (edge_pts[:, 0] > rect[0] - pad)
            & (edge_pts[:, 0] < rect[2] + pad)
            & (edge_pts[:, 1] > rect[1] - pad)
            & (edge_pts[:, 1] < rect[3] + pad)
        ).sum()
        near = (
            np.clip(np.maximum(rect[0] - node_xy[:, 0], node_xy[:, 0] - rect[2]), 0, None) ** 2
            + np.clip(np.maximum(rect[1] - node_xy[:, 1], node_xy[:, 1] - rect[3]), 0, None) ** 2
        )
        hit_nodes = (np.sqrt(near) < node_r + 0.02).sum()
        hit_names = sum(
            rect[0] < r[2] + 0.03 and r[0] < rect[2] + 0.03 and rect[1] < r[3] + 0.02 and r[1] < rect[3] + 0.02
            for r in placed
        )
        in_canvas = rect[0] > -0.03 * IN_X and rect[2] < 1.03 * IN_X and rect[3] < 1.07 * IN_Y
        score = (
            hit_edges * 1.0
            + hit_nodes * 1000
            + hit_names * 1000
            + (0 if in_canvas else 1000)
            + 0.01 * abs(np.sin(angle) - 0.3)
        )
        if best is None or score < best[0]:
            best = (score, ax_, ay_, ha, va, rect)
    placed.append(best[5])
    label_pos.append((best[1] / IN_X, best[2] / IN_Y, best[3], best[4]))
node_df["label_x"], node_df["label_y"], node_df["label_ha"], node_df["label_va"] = zip(*label_pos, strict=True)

plot = (
    ggplot()
    + geom_segment(data=edge_df, mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END), color=INK_SOFT, size=0.4, alpha=0.45)
    + geom_point(data=node_df, mapping=aes(x=X, y=Y, color=GROUP, size=DEGREE), alpha=0.92)
    + geom_text(
        data=node_df,
        mapping=aes(x="label_x", y="label_y", label=LABEL, ha="label_ha", va="label_va"),
        color=INK,
        size=LABEL_PT,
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
