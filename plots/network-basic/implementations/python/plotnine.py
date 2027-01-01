""" anyplot.ai
network-basic: Basic Network Graph
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-01
"""

import os

import matplotlib.pyplot as plt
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
XLIM, YLIM = (-0.03, 1.03), (-0.03, 1.07)  # panel limits in layout units
LABEL_SIZE = 9  # name size in points
MAX_GAP = 0.18  # furthest a name may stand from its circle, inches
EDGE_CLEARANCE = 0.05  # least distance from a name to any edge, inches

# Columns: set these to your table's column names
SOURCE = "source"  # role: source
TARGET = "target"  # role: target
SOURCE_GROUP = "source_group"  # role: source_group
TARGET_GROUP = "target_group"  # role: target_group

# Data: replace this block with your own table, for example df = pd.read_csv("edges.csv")
# df is the edge list of a small office network: one row per connection, with the department of each end.
group_of = {
    **dict.fromkeys(["Priya", "Tomasz", "Carol", "Ingrid", "Yusuf"], "Engineering"),
    **dict.fromkeys(["Lucia", "Omar", "Henry", "Mei", "Dmitri"], "Design"),
    **dict.fromkeys(["Rafael", "Anneke", "Mia", "Sunita", "Kwame"], "Sales"),
    **dict.fromkeys(["Elena", "Hiro", "Ryan", "Nadia", "Bruno"], "Support"),
}
edges = [
    ("Carol", "Priya"),
    ("Carol", "Tomasz"),
    ("Carol", "Ingrid"),
    ("Carol", "Yusuf"),
    ("Priya", "Tomasz"),
    ("Henry", "Lucia"),
    ("Henry", "Omar"),
    ("Henry", "Mei"),
    ("Henry", "Dmitri"),
    ("Lucia", "Omar"),
    ("Mia", "Rafael"),
    ("Mia", "Anneke"),
    ("Mia", "Sunita"),
    ("Mia", "Kwame"),
    ("Rafael", "Anneke"),
    ("Ryan", "Elena"),
    ("Ryan", "Hiro"),
    ("Ryan", "Nadia"),
    ("Ryan", "Bruno"),
    ("Nadia", "Bruno"),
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
groups = list(dict.fromkeys([*df[SOURCE_GROUP], *df[TARGET_GROUP]]))  # order of first appearance in the edge list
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

# Theme and layers shared by the measuring pass and the final plot
base = (
    ggplot()
    + geom_segment(data=edge_df, mapping=aes(x=X, y=Y, xend=X_END, yend=Y_END), color=INK_SOFT, size=0.4, alpha=0.45)
    + geom_point(data=node_df, mapping=aes(x=X, y=Y, color=GROUP, size=DEGREE), alpha=0.92)
    + scale_color_manual(values=group_colors, name=GROUP)
    # scale_size_area keeps area (not radius) proportional to degree; limits=(0, max) anchors the
    # domain at a literal zero, otherwise plotnine maps the observed minimum to size 0 and hides it.
    + scale_size_area(
        max_size=10,
        limits=(0, node_df[DEGREE].max()),
        guide=guide_legend(title=DEGREE, override_aes={"color": INK_SOFT, "alpha": 0.85}),
    )
    + coord_cartesian(xlim=XLIM, ylim=YLIM)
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

# Name placement, measured in inches on the drawn panel: the panel size and the text extents come from
# a first draw, so the clearances below are the ones the saved picture has.
fig = (base + theme()).draw()  # adding a theme copies the plot, so base stays unbuilt
fig.draw_without_rendering()  # runs the layout engine that places the panel
ax = fig.axes[0]
panel = ax.get_window_extent()
origin = np.array([ax.get_xlim()[0], ax.get_ylim()[0]])  # includes the scale's default expansion
span = np.array([np.diff(ax.get_xlim())[0], np.diff(ax.get_ylim())[0]])
scale = np.array([panel.width, panel.height]) / fig.dpi / span
node_xy = (positions - origin) * scale
node_radius = (
    10 * np.sqrt(degrees / degrees.max()) * np.sqrt(np.pi) / 2 / 72 + 0.01
)  # point diameter is size * sqrt(pi)
half_size = (
    np.array(
        [
            [box.width, box.height]
            for box in [fig.text(0, 0, name, fontsize=LABEL_SIZE).get_window_extent() for name in names]
        ]
    )
    / fig.dpi
    / 2
    + 0.01
)
plt.close(fig)

# Edge points outside both circles: every distance to an edge is taken along its whole visible length
edge_pts = []
for src, tgt in edge_idx:
    span = node_xy[tgt] - node_xy[src]
    t = np.linspace(0, 1, max(int(np.linalg.norm(span) / 0.01), 2))[:, None]
    pts = node_xy[src] + t * span
    keep = (np.linalg.norm(pts - node_xy[src], axis=1) > node_radius[src]) & (
        np.linalg.norm(pts - node_xy[tgt], axis=1) > node_radius[tgt]
    )
    edge_pts.append(pts[keep])
edge_pts = np.vstack(edge_pts)

# Candidate boxes: 24 directions around each circle, each at 9 distances up to MAX_GAP from the circle
directions = np.radians(np.arange(0, 360, 15))
gaps = np.linspace(0.02, MAX_GAP, 9)
unit = np.stack([np.cos(directions), np.sin(directions)], axis=1)  # (24, 2)
panel_size = span * scale


def box_gap(centers, half, points):
    """Distance from each axis-aligned box (centers, half extents) to the nearest of the points."""
    outside = np.abs(points[None, :, :] - centers[:, None, :]) - half[None, None, :]
    return np.linalg.norm(outside.clip(0), axis=2).min(axis=1, initial=np.inf)


candidates = []
for i in range(n):
    reach = np.minimum(half_size[i, 0] / np.abs(unit[:, 0]).clip(1e-9), half_size[i, 1] / np.abs(unit[:, 1]).clip(1e-9))
    centers = (node_xy[i] + unit[:, None, :] * (node_radius[i] + gaps[None, :, None] + reach[:, None, None])).reshape(
        -1, 2
    )
    gap_of = np.tile(gaps, len(directions))
    inside = np.all(np.abs(centers - panel_size / 2) + half_size[i] <= panel_size / 2 - 0.02, axis=1)
    others = np.delete(np.arange(n), i)
    clear_nodes = np.all(
        [box_gap(centers, half_size[i], node_xy[j][None, :]) >= node_radius[j] + 0.02 for j in others], axis=0
    )
    edge_clear = box_gap(centers, half_size[i], edge_pts)
    ok = inside & clear_nodes & (edge_clear >= EDGE_CLEARANCE)
    candidates.append((centers, gap_of, edge_clear, ok))

# Most constrained names first, so the last one placed still finds room
placed = {}
taken = []
for i in sorted(range(n), key=lambda k: candidates[k][3].sum()):
    centers, gap_of, edge_clear, ok = candidates[i]
    free = ok.copy()
    for j in taken:
        apart = np.abs(centers - placed[j]) < half_size[i] + half_size[j] + 0.03
        free &= ~apart.all(axis=1)
    if not free.any():
        free = ok if ok.any() else np.ones(len(centers), dtype=bool)
    best = np.lexsort((-edge_clear, gap_of))  # smallest gap first, then the widest clearance
    choice = best[free[best]][0]
    placed[i] = centers[choice]
    taken.append(i)

label_df = node_df[[LABEL]].copy()
label_xy = np.array([placed[i] for i in range(n)]) / scale + origin
label_df[X] = label_xy[:, 0]
label_df[Y] = label_xy[:, 1]

plot = base + geom_text(
    data=label_df, mapping=aes(x=X, y=Y, label=LABEL), color=INK, size=LABEL_SIZE, ha="center", va="center"
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
