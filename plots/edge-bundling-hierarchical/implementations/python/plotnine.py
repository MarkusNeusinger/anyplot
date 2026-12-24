""" anyplot.ai
edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_size_continuous,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)
from scipy.interpolate import BSpline


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BUNDLING = 0.85  # 0 = straight lines, 1 = full bundling along the hierarchy
GROUP_RADIUS = 0.45  # radius of the group nodes that steer the curves
GAP_SLOTS = 1.5  # empty leaf slots left between two groups on the circle
CURVE_POINTS = 60
LABEL_SIZE = 8  # leaf-name font size in pt
LABEL_START = 1.07  # radius where the leaf names begin
LABEL_CHAR = 0.024  # length of one label character as a share of the axis half-width

# Columns: set these to your table's column names
ACTIVITY = "Activity"  # role: source
ACTIVITY_GROUP = "Activity group"  # role: source_group
LINKED = "Linked activity"  # role: target
LINKED_GROUP = "Linked activity group"  # role: target_group
SHARED = "Shared members"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("activity_links.csv")
np.random.seed(42)
catalogue = {
    "Racket sports": ["tennis", "padel", "squash", "badminton", "table tennis", "pickleball", "beach tennis"],
    "Aquatics": ["lap swim", "aqua aerobics", "water polo", "diving", "kids swim", "open water", "aqua jog"],
    "Fitness classes": ["spin", "HIIT", "pilates", "zumba", "body pump", "circuit", "boxfit", "step"],
    "Team sports": ["futsal", "netball", "basketball", "volleyball", "hockey", "touch rugby"],
    "Outdoor": ["trail run", "cycling club", "climbing", "kayaking", "orienteering", "Nordic walking", "golf"],
    "Mind & body": ["yoga", "tai chi", "meditation", "stretch", "barre", "sauna club"],
}
groups = list(catalogue)
affinity = np.array(
    [
        [3.0, 0.4, 1.2, 0.5, 0.6, 0.3],
        [0.4, 3.0, 1.0, 0.6, 1.0, 0.8],
        [1.2, 1.0, 3.0, 0.5, 0.4, 1.6],
        [0.5, 0.6, 0.5, 3.0, 0.9, 0.2],
        [0.6, 1.0, 0.4, 0.9, 3.0, 0.5],
        [0.3, 0.8, 1.6, 0.2, 0.5, 3.0],
    ]
)
pairs = [
    (gi, a, gj, b)
    for gi in range(len(groups))
    for gj in range(gi, len(groups))
    for a in catalogue[groups[gi]]
    for b in catalogue[groups[gj]]
    if gi != gj or a < b
]
probs = np.array([affinity[gi, gj] for gi, _, gj, _ in pairs])
picked = np.random.choice(len(pairs), size=190, replace=False, p=probs / probs.sum())
rows = []
for k in picked:
    gi, a, gj, b = pairs[k]
    if np.random.rand() < 0.5:
        gi, a, gj, b = gj, b, gi, a
    rows.append((a, groups[gi], b, groups[gj], int(np.random.gamma(2.0, 12 * affinity[gi, gj] ** 0.5)) + 4))
df = pd.DataFrame(rows, columns=[ACTIVITY, ACTIVITY_GROUP, LINKED, LINKED_GROUP, SHARED])

# Plot: reads only df and the constants above
leaves = (
    pd.concat(
        [
            df[[ACTIVITY, ACTIVITY_GROUP]].set_axis(["leaf", "group"], axis=1),
            df[[LINKED, LINKED_GROUP]].set_axis(["leaf", "group"], axis=1),
        ]
    )
    .dropna()
    .drop_duplicates("leaf")
)
group_order = pd.unique(pd.concat([df[ACTIVITY_GROUP], df[LINKED_GROUP]]).dropna()).tolist()
leaves["group"] = pd.Categorical(leaves["group"], categories=group_order)
leaves = leaves.sort_values(["group", "leaf"]).reset_index(drop=True)

# Leaf angles: each group side by side, with a gap of GAP_SLOTS before the next group
group_index = leaves["group"].cat.codes.to_numpy()
slots = np.arange(len(leaves)) + group_index * GAP_SLOTS
total_slots = len(leaves) + len(group_order) * GAP_SLOTS
leaves["angle"] = np.pi / 2 - 2 * np.pi * (slots + 0.5) / total_slots
leaves["x"] = np.cos(leaves["angle"])
leaves["y"] = np.sin(leaves["angle"])
leaf_xy = leaves.set_index("leaf")[["x", "y"]]

# Group nodes sit inside the circle at the mean direction of their leaves
group_xy = leaves.groupby("group", observed=True)[["x", "y"]].mean()
group_xy = group_xy.div(np.hypot(group_xy["x"], group_xy["y"]), axis=0) * GROUP_RADIUS

# Each link: B-spline through leaf -> group -> center -> group -> leaf, straightened by BUNDLING
curves = []
t_eval = np.linspace(0, 1, CURVE_POINTS)
leaf_group = leaves.set_index("leaf")["group"]
links = df[df[ACTIVITY].isin(leaf_group.index) & df[LINKED].isin(leaf_group.index)]
for link_id, (src, tgt, weight) in enumerate(links[[ACTIVITY, LINKED, SHARED]].itertuples(index=False)):
    src_group, tgt_group = leaf_group[src], leaf_group[tgt]
    start, end = leaf_xy.loc[src].to_numpy(), leaf_xy.loc[tgt].to_numpy()
    if src_group == tgt_group:
        control = np.array([start, group_xy.loc[src_group].to_numpy(), end])
    else:
        control = np.array(
            [start, group_xy.loc[src_group].to_numpy(), [0.0, 0.0], group_xy.loc[tgt_group].to_numpy(), end]
        )
    straight = start + np.linspace(0, 1, len(control))[:, None] * (end - start)
    control = BUNDLING * control + (1 - BUNDLING) * straight
    degree = min(3, len(control) - 1)
    knots = np.concatenate([np.zeros(degree), np.linspace(0, 1, len(control) - degree + 1), np.ones(degree)])
    path = BSpline(knots, control, degree)(t_eval)
    curves.append(
        pd.DataFrame({"x": path[:, 0], "y": path[:, 1], "link": link_id, ACTIVITY_GROUP: src_group, SHARED: weight})
    )
edges = pd.concat(curves, ignore_index=True)
edges[SHARED] = pd.to_numeric(edges[SHARED], errors="coerce").astype(float)
edges[ACTIVITY_GROUP] = pd.Categorical(edges[ACTIVITY_GROUP], categories=group_order)

# Leaf labels outside the circle, rotated along the radius and flipped on the left half;
# each label is centred on the radius at half its length, so rotation keeps it radial
name_length = leaves["leaf"].str.len()
lim = LABEL_START / (0.97 - LABEL_CHAR * name_length.max())
label_radius = LABEL_START + 0.5 * LABEL_CHAR * lim * name_length
leaves["label_x"] = label_radius * leaves["x"]
leaves["label_y"] = label_radius * leaves["y"]
degrees = np.degrees(leaves["angle"]) % 360
leaves["text_angle"] = np.where((degrees <= 90) | (degrees >= 270), degrees, degrees - 180)
leaves[ACTIVITY_GROUP] = leaves["group"]

title = "Leisure Centre Activity Links · edge-bundling-hierarchical · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

plot = (
    ggplot()
    + geom_path(edges, aes(x="x", y="y", group="link", color=ACTIVITY_GROUP, size=SHARED), alpha=0.38, lineend="round")
    + geom_point(leaves, aes(x="x", y="y", color=ACTIVITY_GROUP), size=2.2, show_legend=False)
    + geom_text(
        leaves,
        aes(x="label_x", y="label_y", label="leaf", angle="text_angle"),
        ha="center",
        va="center",
        size=LABEL_SIZE,
        color=INK_SOFT,
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=group_order, name=ACTIVITY_GROUP)
    + scale_size_continuous(range=(0.25, 1.8), name=SHARED)
    + guides(
        color=guide_legend(ncol=3, override_aes={"size": 2.5, "alpha": 1}, order=1),
        size=guide_legend(override_aes={"color": INK_SOFT, "alpha": 1}, order=2),
    )
    + scale_x_continuous(limits=(-lim, lim), expand=(0, 0))
    + scale_y_continuous(limits=(-lim, lim), expand=(0, 0))
    + coord_fixed()
    + labs(title=title)
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=title_size, ha="center"),
        legend_position="bottom",
        legend_box="horizontal",
        legend_title_position="top",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(color=INK, size=8),
        legend_text=element_text(color=INK_SOFT, size=8),
        plot_margin=0.03,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
