"""anyplot.ai
hive-basic: Basic Hive Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_label,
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
FIRST_AXIS_ANGLE = 90  # degrees; the first group points up, the others follow counter-clockwise
INNER_RADIUS = 0.12  # distance from the center of the innermost rank
OUTER_RADIUS = 0.95  # distance from the center of the outermost rank
LEAVE_ANGLE = 60  # degrees between an edge and its axis where it leaves a dot
REACH = 0.3  # length of the edge's end tangents, as a share of the distance between its dots
NAME_SIZE = 8.5  # points
NAME_HEIGHT_IN = 0.17  # inches a name occupies, for placing it clear of the curves
AXIS_NAME_RADIUS = 1.13  # distance of the group names from the center
PANEL_IN = 5.3  # inches the drawing spans on the canvas, for the estimate of name widths

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
SOURCE_GROUP = "Source group"  # role: source_group
TARGET = "Target"  # role: target
TARGET_GROUP = "Target group"  # role: target_group
NODE = "Module"  # derived below: every distinct source or target
GROUP = "Module type"  # derived below: the axis a node sits on
DEGREE = "Degree"  # derived below: number of connections
RANK = "Rank by degree"  # derived below: place on the axis, 0 at the center

# Data: one row per edge, each between two different module types
df = pd.DataFrame(
    [
        ("auth", "core", "crypto", "utility"),
        ("api", "interface", "auth", "core"),
        ("api", "interface", "db", "core"),
        ("api", "interface", "logger", "utility"),
        ("web", "interface", "auth", "core"),
        ("web", "interface", "session", "core"),
        ("cli", "interface", "config", "utility"),
        ("cli", "interface", "logger", "utility"),
        ("db", "core", "cache", "utility"),
        ("db", "core", "logger", "utility"),
        ("core", "core", "cache", "utility"),
        ("core", "core", "logger", "utility"),
        ("router", "interface", "auth", "core"),
        ("session", "core", "cache", "utility"),
        ("session", "core", "crypto", "utility"),
        ("http", "interface", "parser", "utility"),
        ("grpc", "interface", "auth", "core"),
        ("websocket", "interface", "session", "core"),
        ("kernel", "core", "queue", "utility"),
        ("runtime", "core", "validator", "utility"),
        ("engine", "core", "http", "interface"),
        ("auth", "core", "cli", "interface"),
        ("runtime", "core", "router", "interface"),
        ("kernel", "core", "grpc", "interface"),
        ("engine", "core", "validator", "utility"),
        ("db", "core", "websocket", "interface"),
        ("logger", "utility", "router", "interface"),
        ("config", "utility", "web", "interface"),
        ("parser", "utility", "session", "core"),
        ("queue", "utility", "api", "interface"),
    ],
    columns=[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP],
)

# Plot: reads only df and the constants above
# Edges join two axes; a link inside one group has no place between two axes and is left out
edges = df.dropna(subset=[SOURCE, TARGET, SOURCE_GROUP, TARGET_GROUP])
edges = edges[edges[SOURCE_GROUP] != edges[TARGET_GROUP]]

# Nodes: the distinct modules of both edge ends, in order of appearance, each with its group
ends = pd.DataFrame(
    {NODE: df[[SOURCE, TARGET]].to_numpy().ravel(), GROUP: df[[SOURCE_GROUP, TARGET_GROUP]].to_numpy().ravel()}
).dropna()
pos = ends.drop_duplicates(NODE).reset_index(drop=True)
groups = pos[GROUP].unique().tolist()
spacing = 360 / max(len(groups), 3)  # two types open to 120 degrees, so the edges have room between them
angles = {g: np.radians(FIRST_AXIS_ANGLE + spacing * i) for i, g in enumerate(groups)}
group_colors = {g: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, g in enumerate(groups)}

# Place on the axis: rank by degree, the highest outermost, equal degrees side by side in name order
degree_counts = pd.concat([edges[SOURCE], edges[TARGET]]).value_counts()
pos[DEGREE] = pos[NODE].map(degree_counts).fillna(0)
pos = pos.sort_values([DEGREE, NODE]).reset_index(drop=True)
pos[RANK] = pos.groupby(GROUP).cumcount()
step = (OUTER_RADIUS - INNER_RADIUS) / max(pos.groupby(GROUP).size().max() - 1, 1)
pos["radius"] = INNER_RADIUS + pos[RANK] * step
pos["angle"] = pos[GROUP].map(angles)
pos["x"] = pos["radius"] * np.cos(pos["angle"])
pos["y"] = pos["radius"] * np.sin(pos["angle"])
node_at = pos.set_index(NODE)

# Axes and axis names
axis_df = pd.DataFrame(
    {
        "x": 0.0,
        "y": 0.0,
        "xend": [(OUTER_RADIUS + step / 2) * np.cos(angles[g]) for g in groups],
        "yend": [(OUTER_RADIUS + step / 2) * np.sin(angles[g]) for g in groups],
        GROUP: groups,
    }
)
axis_name_df = pd.DataFrame(
    {
        "x": [AXIS_NAME_RADIUS * np.cos(angles[g]) for g in groups],
        "y": [AXIS_NAME_RADIUS * np.sin(angles[g]) for g in groups],
        "label": [g.upper() for g in groups],
        GROUP: groups,
    }
)

# Edges: cubic Bezier curves that leave each dot at LEAVE_ANGLE to its axis, toward the center and the other axis
src, tgt = node_at.loc[edges[SOURCE]], node_at.loc[edges[TARGET]]
p0, p3 = src[["x", "y"]].to_numpy(float), tgt[["x", "y"]].to_numpy(float)
a0, a3 = src["angle"].to_numpy(float), tgt["angle"].to_numpy(float)
turn = np.sign(np.sin(a3 - a0))[:, None]  # +1 where the other axis lies counter-clockwise
lean = np.radians(LEAVE_ANGLE)
d0 = -np.cos(lean) * np.c_[np.cos(a0), np.sin(a0)] + np.sin(lean) * turn * np.c_[-np.sin(a0), np.cos(a0)]
d3 = -np.cos(lean) * np.c_[np.cos(a3), np.sin(a3)] - np.sin(lean) * turn * np.c_[-np.sin(a3), np.cos(a3)]
reach = REACH * np.linalg.norm(p3 - p0, axis=1)[:, None]
c1, c2 = p0 + reach * d0, p3 + reach * d3
t = np.linspace(0, 1, 41)[None, :, None]
curve = (
    (1 - t) ** 3 * p0[:, None]
    + 3 * (1 - t) ** 2 * t * c1[:, None]
    + 3 * (1 - t) * t**2 * c2[:, None]
    + t**3 * p3[:, None]
)
edge_df = pd.DataFrame(
    {
        "x": curve[:, :-1, 0].ravel(),
        "y": curve[:, :-1, 1].ravel(),
        "xend": curve[:, 1:, 0].ravel(),
        "yend": curve[:, 1:, 1].ravel(),
        GROUP: np.repeat(src[GROUP].to_numpy(), curve.shape[1] - 1),
    }
)

# Names: beside each dot, on the side and height where the fewest curves, axes and dots lie under the name
inch = 2 * (AXIS_NAME_RADIUS + 0.25) / PANEL_IN  # data units per inch
name_h = NAME_HEIGHT_IN * inch
dot_r = 0.035
blocked = np.vstack(
    [curve.reshape(-1, 2)] + [np.c_[f * axis_df["xend"], f * axis_df["yend"]] for f in np.linspace(0, 1, 60)]
)
names = []
taken = []
for _, node in pos.sort_values(RANK, ascending=False).iterrows():
    width = len(node[NODE]) * 0.55 * NAME_SIZE / 72 * inch + 0.02
    best = None
    for rise in (0.0, 0.5, -0.5):
        for side in (1, -1):
            x0 = node["x"] + side * (dot_r + 0.012) - (width if side < 0 else 0)
            y0 = node["y"] + rise * name_h * 1.2 - name_h / 2
            box = (x0, x0 + width, y0, y0 + name_h)
            inside = (
                (blocked[:, 0] > box[0])
                & (blocked[:, 0] < box[1])
                & (blocked[:, 1] > box[2])
                & (blocked[:, 1] < box[3])
            )
            others = (
                (pos["x"] > box[0] - dot_r)
                & (pos["x"] < box[1] + dot_r)
                & (pos["y"] > box[2] - dot_r)
                & (pos["y"] < box[3] + dot_r)
            )
            clash = sum(not (box[1] < b[0] or b[1] < box[0] or box[3] < b[2] or b[3] < box[2]) for b in taken)
            cost = inside.sum() + 200 * (others.sum() - 1) + 400 * clash + 40 * abs(rise)
            if best is None or cost < best[0]:
                best = (cost, side, box)
    taken.append(best[2])
    names.append((node[NODE], best[1], best[2]))
name_df = pd.DataFrame(
    {
        NODE: [n for n, _, _ in names],
        "side": [s for _, s, _ in names],
        "lx": [b[0] if s > 0 else b[1] for _, s, b in names],
        "ly": [(b[2] + b[3]) / 2 for _, _, b in names],
    }
)

# Canvas: a square window around everything drawn
boxes = np.array([b for _, _, b in names])
axis_w = np.array([len(g) * 0.7 * 12 / 72 * inch for g in groups])
lo = np.array(
    [
        min(boxes[:, 0].min(), (axis_name_df["x"] - axis_w / 2).min(), pos["x"].min()),
        min(boxes[:, 2].min(), axis_name_df["y"].min() - name_h, pos["y"].min()),
    ]
)
hi = np.array(
    [
        max(boxes[:, 1].max(), (axis_name_df["x"] + axis_w / 2).max(), pos["x"].max()),
        max(boxes[:, 3].max(), axis_name_df["y"].max() + name_h, pos["y"].max()),
    ]
)
mid, half = (lo + hi) / 2, (hi - lo).max() / 2 + 0.04

plot = (
    ggplot()
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend", color=GROUP), data=edge_df, size=0.55, alpha=0.5)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend", color=GROUP), data=axis_df, size=1.3, alpha=0.8)
    + geom_point(aes(x="x", y="y", color=GROUP, size=DEGREE), data=pos, alpha=0.95)
    + geom_label(
        aes(x="lx", y="ly", label=NODE),
        data=name_df[name_df["side"] > 0],
        size=NAME_SIZE,
        color=INK,
        fill=PAGE_BG,
        label_size=0,
        label_padding=0.1,
        boxstyle="square",
        ha="left",
    )
    + geom_label(
        aes(x="lx", y="ly", label=NODE),
        data=name_df[name_df["side"] < 0],
        size=NAME_SIZE,
        color=INK,
        fill=PAGE_BG,
        label_size=0,
        label_padding=0.1,
        boxstyle="square",
        ha="right",
    )
    + geom_text(aes(x="x", y="y", label="label", color=GROUP), data=axis_name_df, size=12, fontweight="bold")
    + scale_color_manual(values=group_colors, limits=groups)
    + scale_size_continuous(range=(2.2, 6.5))
    + coord_fixed(ratio=1)
    + xlim(mid[0] - half, mid[0] + half)
    + ylim(mid[1] - half, mid[1] + half)
    + labs(
        title="hive-basic · python · plotnine · anyplot.ai",
        caption="Distance from the center = rank by degree, dot size = degree",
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
