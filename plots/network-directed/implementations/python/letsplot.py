"""anyplot.ai
network-directed: Directed Network Graph
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import itertools
import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    element_rect,
    element_text,
    geom_label,
    geom_point,
    geom_segment,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    theme,
    theme_void,
    xlim,
    ylim,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per node group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SOURCE = "Source"  # role: source
TARGET = "Target"  # role: target
SOURCE_GROUP = "Source type"  # role: source_group
TARGET_GROUP = "Target type"  # role: target_group
LABEL = "Module"  # node label column of the node table derived below the Data block
GROUP = "Module type"

# Data: replace this block with your own edge list (df), for example df = pd.read_csv("edges.csv")
group_of = {
    "App": "Application",
    "API": "Core",
    "Auth": "Core",
    "Database": "Core",
    "Cache": "Infrastructure",
    "HTTP Client": "Infrastructure",
    "Queue": "Infrastructure",
    "Config": "Utility",
    "Logger": "Utility",
    "Utils": "Utility",
}
df = pd.DataFrame(
    [
        ("App", "API"),
        ("App", "Config"),
        ("API", "Auth"),
        ("API", "Database"),
        ("API", "Cache"),
        ("API", "Logger"),
        ("Auth", "Database"),
        ("Auth", "Config"),
        ("Auth", "Logger"),
        ("Database", "Config"),
        ("Database", "Logger"),
        ("Cache", "Config"),
        ("Cache", "Logger"),
        ("HTTP Client", "Config"),
        ("HTTP Client", "Logger"),
        ("Queue", "Config"),
        ("Queue", "Logger"),
        ("API", "HTTP Client"),
        ("API", "Queue"),
        ("Utils", "Logger"),
    ],
    columns=[SOURCE, TARGET],
)
df[SOURCE_GROUP] = df[SOURCE].map(group_of)
df[TARGET_GROUP] = df[TARGET].map(group_of)

# Plot: hierarchical layout, each module sits one layer below its deepest dependent
# Nodes: the distinct values of source and target, in order of first appearance
nodes = pd.DataFrame(
    {LABEL: np.ravel(df[[SOURCE, TARGET]].to_numpy()), GROUP: np.ravel(df[[SOURCE_GROUP, TARGET_GROUP]].to_numpy())}
).drop_duplicates(LABEL, ignore_index=True)
layer = dict.fromkeys(nodes[LABEL], 0)
for _ in range(len(nodes)):
    for src, tgt in zip(df[SOURCE], df[TARGET], strict=True):
        layer[tgt] = max(layer[tgt], layer[src] + 1)
nodes["layer"] = nodes[LABEL].map(layer)
n_layers = nodes["layer"].max() + 1
nodes["slot"] = nodes.groupby("layer").cumcount()
width = nodes.groupby("layer")["slot"].transform("size")
nodes["x"] = (nodes["slot"] + 1) / (width + 1)
nodes["y"] = 1 - nodes["layer"] / max(n_layers - 1, 1)
# A node alone in its layer that several modules depend on sinks a little below them, which clears
# the crossing of the edges passing it from the head of its incoming edge
in_degree = nodes[LABEL].map(df[TARGET].value_counts()).fillna(0)
nodes.loc[(width == 1) & (in_degree > 1), "y"] -= 0.1 / max(n_layers - 1, 1)

PX_PER_X, PX_PER_Y = 560.0, 300.0  # approximate panel pixels per data unit
NODE_RADIUS = 12.0  # node marker radius in the same pixels
ROOM = 3 * NODE_RADIUS  # an edge that only passes a node keeps its centre at least this far away
index = {name: i for i, name in enumerate(nodes[LABEL])}
src_i, tgt_i = df[SOURCE].map(index).to_numpy(), df[TARGET].map(index).to_numpy()
passes = np.ones((len(df), len(nodes)), dtype=bool)  # edge k passes node i unless it joins it
passes[np.arange(len(df)), src_i] = passes[np.arange(len(df)), tgt_i] = False


def edge_room(xy):
    """Smallest distance in pixels from a node centre to an edge that does not join it."""
    px = xy * [PX_PER_X, PX_PER_Y]
    a, b = px[src_i][:, None, :], px[tgt_i][:, None, :]
    u = np.clip(((px[None] - a) * (b - a)).sum(-1) / ((b - a) ** 2).sum(-1), 0, 1)
    return np.linalg.norm(px[None] - (a + u[..., None] * (b - a)), axis=-1)[passes].min()


# Nodes alone in their row slide sideways together to the spots nearest the middle that leave the
# edges enough room, or else to the spots with the most room
xy = nodes[["x", "y"]].to_numpy()
alone = nodes.index[width == 1].to_numpy()
grid = np.linspace(0.04, 0.96, 47)
combos = np.array(list(itertools.product(grid, repeat=len(alone))))
rooms = np.empty(len(combos))
for k, combo in enumerate(combos):
    trial = xy.copy()
    trial[alone, 0] = combo
    rooms[k] = edge_room(trial)
enough = np.flatnonzero(rooms >= ROOM)
pick = enough[np.argmin(np.abs(combos[enough] - 0.5).sum(1))] if len(enough) else np.argmax(rooms)
xy[alone, 0] = combos[pick]
nodes[["x", "y"]] = xy
pos = nodes.set_index(LABEL)[["x", "y"]]

# Shorten edges in screen proportions so arrow tips land on the target node border
p0 = pos.loc[df[SOURCE]].to_numpy() * [PX_PER_X, PX_PER_Y]
p1 = pos.loc[df[TARGET]].to_numpy() * [PX_PER_X, PX_PER_Y]
unit = (p1 - p0) / np.linalg.norm(p1 - p0, axis=1, keepdims=True)
start = (p0 + unit * NODE_RADIUS) / [PX_PER_X, PX_PER_Y]
end = (p1 - unit * (NODE_RADIUS)) / [PX_PER_X, PX_PER_Y]
segments = pd.DataFrame({"x": start[:, 0], "y": start[:, 1], "xend": end[:, 0], "yend": end[:, 1]})

title = "network-directed · python · letsplot · anyplot.ai"
plot = (
    ggplot()
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=segments,
        color=INK_SOFT,
        size=0.6,
        arrow=arrow(length=7, angle=18, type="closed"),
        alpha=0.65,
    )
    + geom_point(
        aes(x="x", y="y", fill=GROUP),
        data=nodes,
        size=11,
        shape=21,
        stroke=1.2,
        color=PAGE_BG,
        tooltips=layer_tooltips().title(f"@{{{LABEL}}}").line(f"{GROUP}|@{{{GROUP}}}").disable_splitting(),
    )
    + geom_label(
        aes(x="x", y="y", label=LABEL),
        data=nodes,
        size=5.5,
        color=INK,
        fill=PAGE_BG,
        alpha=0.9,
        label_size=0,
        fontface="bold",
        nudge_y=-0.075,
    )
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=sorted(nodes[GROUP].unique()))
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=16, face="bold", hjust=0.5, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_title=element_text(size=11, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position="right",
        plot_margin=[20, 30, 20, 30],
    )
    + labs(title=title)
    + ggsize(800, 450)
    + xlim(nodes["x"].min() - 0.12, nodes["x"].max() + 0.12)
    + ylim(nodes["y"].min() - 0.15, nodes["y"].max() + 0.08)
)

ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
