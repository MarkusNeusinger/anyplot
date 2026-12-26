"""anyplot.ai
network-weighted: Weighted Network Graph with Edge Thickness
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
EDGE_WIDTH = (0.8, 5.5)  # line size of the lightest and the heaviest edge
EDGE_ALPHA = 0.6  # translucent edges keep crossings readable
NODE_SIZE = (7.0, 14.0)  # point size of the node with the least and the most shared visits
LAYOUT_STEPS = 500  # Fruchterman-Reingold iterations with a linear cooling schedule
EDGE_CLEARANCE = 0.75  # a node closer than this share of the ideal spacing k to a foreign edge is pushed off it
LEGEND_SAMPLES = (20, 60, 100)  # weights drawn as sample lines in the legend
LABEL_SIZE = 7  # geom_text size; the text is drawn at about 2 px per unit
PANEL_PX = (610, 335)  # approximate panel size in plot px, used to place the names clear of edges
PX_PER_SIZE = 2.5  # approximate point diameter in plot px per unit of point size
EDGE_PX_PER_SIZE = 2.0  # approximate line width in plot px per unit of line size

# Columns: set these to your table's column names
SOURCE = "Plant A"  # role: source
TARGET = "Plant B"  # role: target
WEIGHT = "Shared visits per day"  # role: weight
SOURCE_GROUP = "Family A"  # role: source_group
TARGET_GROUP = "Family B"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("visits.csv")
edge_list = [
    ("Red Clover", "Pea", "White Clover", "Pea", 118),
    ("Red Clover", "Pea", "Vetch", "Pea", 64),
    ("Red Clover", "Pea", "Trefoil", "Pea", 41),
    ("White Clover", "Pea", "Trefoil", "Pea", 52),
    ("Vetch", "Pea", "Trefoil", "Pea", 23),
    ("Red Clover", "Pea", "Oxeye Daisy", "Daisy", 36),
    ("White Clover", "Pea", "Dandelion", "Daisy", 71),
    ("Oxeye Daisy", "Daisy", "Yarrow", "Daisy", 104),
    ("Oxeye Daisy", "Daisy", "Knapweed", "Daisy", 57),
    ("Yarrow", "Daisy", "Knapweed", "Daisy", 33),
    ("Dandelion", "Daisy", "Knapweed", "Daisy", 27),
    ("Dandelion", "Daisy", "Oxeye Daisy", "Daisy", 46),
    ("Yarrow", "Daisy", "Wild Carrot", "Carrot", 88),
    ("Wild Carrot", "Carrot", "Hogweed", "Carrot", 96),
    ("Wild Carrot", "Carrot", "Angelica", "Carrot", 45),
    ("Hogweed", "Carrot", "Angelica", "Carrot", 62),
    ("Knapweed", "Daisy", "Hogweed", "Carrot", 19),
    ("Self-heal", "Mint", "Thyme", "Mint", 79),
    ("Thyme", "Mint", "Marjoram", "Mint", 55),
    ("Self-heal", "Mint", "Marjoram", "Mint", 31),
    ("Marjoram", "Mint", "Betony", "Mint", 24),
    ("Betony", "Mint", "Self-heal", "Mint", 17),
    ("Knapweed", "Daisy", "Marjoram", "Mint", 38),
    ("Yarrow", "Daisy", "Thyme", "Mint", 12),
    ("Trefoil", "Pea", "Thyme", "Mint", 15),
    ("Vetch", "Pea", "Self-heal", "Mint", 9),
    ("Angelica", "Carrot", "Betony", "Mint", 8),
    ("Hogweed", "Carrot", "Marjoram", "Mint", 21),
]
df = pd.DataFrame(edge_list, columns=[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP, WEIGHT])

# Plot: reads only df and the constants above
edges = df.dropna(subset=[SOURCE, TARGET, WEIGHT]).reset_index(drop=True)
plants = list(dict.fromkeys(edges[SOURCE].tolist() + edges[TARGET].tolist()))
n_nodes = len(plants)
index_of = {name: i for i, name in enumerate(plants)}
src = edges[SOURCE].map(index_of).to_numpy()
tgt = edges[TARGET].map(index_of).to_numpy()
weights = edges[WEIGHT].to_numpy(dtype=float)

# Family of each plant, in the order the families first appear
family_of = dict(zip(edges[SOURCE], edges[SOURCE_GROUP])) | dict(zip(edges[TARGET], edges[TARGET_GROUP]))
families = list(dict.fromkeys(family_of[p] for p in plants))
family_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(families))]

# Weighted Fruchterman-Reingold layout: every pair repels with k²/d, every edge attracts with
# w·d²/k, so a pair with many shared visits is pulled together; the step shrinks each round.
# In the second half a node is also pushed off any edge it does not belong to, so no edge
# runs behind a third plant.
rng = np.random.default_rng(42)
pos = rng.uniform(-1, 1, size=(n_nodes, 2))
k = np.sqrt(4.0 / n_nodes)
w_rel = np.sqrt(weights / weights.max())  # square root keeps the heaviest pairs from collapsing
node_ids = np.arange(n_nodes)[:, None]
foreign = (node_ids != src) & (node_ids != tgt)  # node i is not an endpoint of edge e
for step in range(LAYOUT_STEPS):
    delta = pos[:, None, :] - pos[None, :, :]
    dist = np.maximum(np.linalg.norm(delta, axis=2), 0.01)
    disp = (delta * (k**2 / dist**2)[:, :, None]).sum(axis=1)
    edge_delta = pos[src] - pos[tgt]
    edge_dist = np.maximum(np.linalg.norm(edge_delta, axis=1), 0.01)
    pull = edge_delta * (w_rel * edge_dist / k)[:, None]
    np.add.at(disp, src, -pull)
    np.add.at(disp, tgt, pull)
    if step >= LAYOUT_STEPS // 2:
        seg = -edge_delta
        along = ((pos[:, None, :] - pos[src]) * seg).sum(axis=2) / np.maximum((seg**2).sum(axis=1), 1e-9)
        off = pos[:, None, :] - (pos[src] + np.clip(along, 0, 1)[:, :, None] * seg)
        gap = np.maximum(np.linalg.norm(off, axis=2), 0.01)
        push = np.where(foreign & (gap < EDGE_CLEARANCE * k), k**2 / gap**2, 0.0)
        disp += (off * push[:, :, None]).sum(axis=1)
    temperature = 0.1 * (1 - step / LAYOUT_STEPS) + 0.002
    length = np.maximum(np.linalg.norm(disp, axis=1), 1e-9)
    pos += disp / length[:, None] * np.minimum(length, temperature)[:, None]
pos -= pos.mean(axis=0)
pos = pos / np.abs(pos).max(axis=0) * [2.7, 2.0]

# Weighted degree for node sizing
weighted_degree = np.zeros(n_nodes)
np.add.at(weighted_degree, src, weights)
np.add.at(weighted_degree, tgt, weights)

# Edge width grows linearly with the weight between the EDGE_WIDTH bounds; node diameter grows with
# the square root of the weighted degree, so its area tracks the shared visits. Both are computed
# here and drawn through one identity size scale, because lets-plot has a single size scale per plot.
min_w, max_w = weights.min(), weights.max()
width_per_weight = (EDGE_WIDTH[1] - EDGE_WIDTH[0]) / max(max_w - min_w, 1e-9)
line_width = EDGE_WIDTH[0] + (weights - min_w) * width_per_weight
node_size = NODE_SIZE[0] + (NODE_SIZE[1] - NODE_SIZE[0]) * np.sqrt(weighted_degree / weighted_degree.max())

# Plot window: the layout plus room on each side for the names, which sit beside their nodes
x_pad, y_pad = 1.75, 0.55
x_lim = [pos[:, 0].min() - x_pad, pos[:, 0].max() + x_pad]
y_lim = [pos[:, 1].min() - y_pad, pos[:, 1].max() + y_pad]
unit_px = np.array([PANEL_PX[0] / (x_lim[1] - x_lim[0]), PANEL_PX[1] / (y_lim[1] - y_lim[0])])  # plot px per unit

# Name placement: each name goes beside its node in the direction (right, left, above, below or
# a diagonal) where its box meets the fewest edges, nodes and other names. The text is about
# 2 px per size unit tall and 0.62 of that wide per letter.
node_radius_px = node_size * PX_PER_SIZE / 2
text_h_px = LABEL_SIZE * 2.0
text_w_px = np.array([len(p) for p in plants]) * text_h_px * 0.62
samples = np.linspace(0, 1, 80)[None, :, None]
edge_points = (pos[src][:, None, :] + samples * (pos[tgt] - pos[src])[:, None, :]).reshape(-1, 2) * unit_px
edge_owner = np.repeat(np.arange(len(weights)), samples.shape[1])
directions = [
    (a, g)
    for g in (6, 14)
    for a in np.deg2rad([0, 180, 90, 270, 45, 135, 315, 225, 20, 160, 200, 340, 70, 110, 250, 290])
]
label_box = np.zeros((n_nodes, 4))  # centre x, centre y, half width, half height, in plot px
label_pos = np.zeros((n_nodes, 2))
placed = []
for i in np.argsort(-weighted_degree):
    half = np.array([text_w_px[i], text_h_px]) / 2 + 2
    centre_px = pos[i] * unit_px
    best, best_cost = None, np.inf
    for rank, (angle, gap_px) in enumerate(directions):
        unit = np.array([np.cos(angle), np.sin(angle)])
        # the box centre sits on the ray from the node, far enough out that the box clears the node
        to_edge = np.min(half / np.maximum(np.abs(unit), 1e-9))
        centre = centre_px + unit * (node_radius_px[i] + gap_px + to_edge)
        inside = np.all(
            np.abs(edge_points - centre) < half + EDGE_PX_PER_SIZE * line_width[edge_owner][:, None] / 2, axis=1
        )
        cost = 40.0 * len(set(edge_owner[inside])) + 40.0 * inside.sum() / samples.shape[1]
        for j in range(n_nodes):
            if j != i:
                nearest = np.clip(pos[j] * unit_px, centre - half, centre + half)
                cost += 400.0 * (np.linalg.norm(nearest - pos[j] * unit_px) < node_radius_px[j] + 2)
        for other in placed:
            gap = np.abs(centre - label_box[other, :2]) - (half + label_box[other, 2:])
            cost += 400.0 * (gap < 0).all()
        cost += 400.0 * ((centre - half < np.array([x_lim[0], y_lim[0]]) * unit_px).any())
        cost += 400.0 * ((centre + half > np.array([x_lim[1], y_lim[1]]) * unit_px).any())
        cost += 0.5 * rank
        if cost < best_cost:
            best, best_cost = centre, cost
    label_box[i] = [*best, *half]
    label_pos[i] = best / unit_px
    placed.append(i)

nodes_df = pd.DataFrame(
    {
        "x": pos[:, 0],
        "y": pos[:, 1],
        "label_x": label_pos[:, 0],
        "label_y": label_pos[:, 1],
        "label": plants,
        "family": [family_of[p] for p in plants],
        "weighted_degree": weighted_degree,
        "node_size": node_size,
    }
)
edges_df = pd.DataFrame(
    {
        "x": pos[src, 0],
        "y": pos[src, 1],
        "xend": pos[tgt, 0],
        "yend": pos[tgt, 1],
        "weight": weights,
        "line_width": line_width,
    }
)

# Hover targets: lets-plot opens no tooltip on a segment, so every edge also carries a row of
# invisible points along its whole length; hovering anywhere on the line names both plants
steps = np.maximum((np.hypot(*((pos[tgt] - pos[src]) * unit_px).T) / 3).astype(int), 2)
hover_df = pd.concat(
    [
        pd.DataFrame(
            {
                "x": np.linspace(pos[src[e], 0], pos[tgt[e], 0], steps[e]),
                "y": np.linspace(pos[src[e], 1], pos[tgt[e], 1], steps[e]),
                "pair": f"{plants[src[e]]} – {plants[tgt[e]]}",
                "weight": weights[e],
                "hover_size": max(line_width[e], 3.0),
            }
        )
        for e in range(len(weights))
    ],
    ignore_index=True,
)

# Legend keys: the sample weights drawn as lines of the width an edge of that weight has. lets-plot
# draws translucent line keys opaque, so the keys get the color an edge shows on the page.
legend_widths = [EDGE_WIDTH[0] + (w - min_w) * width_per_weight for w in LEGEND_SAMPLES]
ink_rgb, page_rgb = (np.array([int(h[i : i + 2], 16) for i in (1, 3, 5)]) for h in (INK_SOFT, PAGE_BG))
edge_key_color = "#" + "".join(f"{round(c):02X}" for c in EDGE_ALPHA * ink_rgb + (1 - EDGE_ALPHA) * page_rgb)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    plot_margin=[14, 14, 14, 14],
    panel_background=element_blank(),
    panel_grid=element_blank(),
    axis_title=element_blank(),
    axis_text=element_blank(),
    axis_ticks=element_blank(),
    axis_line=element_blank(),
    axis_tooltip=element_blank(),
    plot_title=element_text(size=16, face="bold", color=INK),
    plot_subtitle=element_text(size=11, color=INK_SOFT),
    plot_caption=element_text(size=10, color=INK_SOFT),
    legend_title=element_text(size=11, color=INK),
    legend_text=element_text(size=10, color=INK_SOFT),
    legend_background=element_blank(),
    legend_position="right",
)

plot = (
    ggplot()
    # Edges as segments, width from the shared visits
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend", size="line_width"),
        data=edges_df,
        color=INK_SOFT,
        alpha=EDGE_ALPHA,
        tooltips="none",
    )
    # Invisible points along each edge carry its tooltip
    + geom_point(
        aes(x="x", y="y", size="hover_size"),
        data=hover_df,
        alpha=0,
        show_legend=False,
        tooltips=layer_tooltips().title("@pair").line("Shared visits|@weight per day"),
    )
    # Nodes drawn on top of the edges, sized by weighted degree and colored by family
    + geom_point(
        aes(x="x", y="y", size="node_size", fill="family"),
        data=nodes_df,
        shape=21,
        color=PAGE_BG,
        stroke=1.0,
        tooltips=layer_tooltips()
        .title("@label")
        .line("Family|@family")
        .line("All shared visits|@weighted_degree per day"),
    )
    # Names beside the nodes, without a plate, where they meet no edge or node
    + geom_text(
        aes(x="label_x", y="label_y", label="label"),
        data=nodes_df,
        size=LABEL_SIZE,
        color=INK,
        fontface="bold",
        tooltips="none",
    )
    + scale_size_identity(
        name=WEIGHT.replace("Shared ", "Shared\n"),
        breaks=legend_widths,
        labels=[f"{w:g}" for w in LEGEND_SAMPLES],
        guide="legend",
    )
    + scale_fill_manual(values=family_colors, breaks=families, name="Family")
    + guides(
        size=guide_legend(override_aes={"color": edge_key_color, "fill": "rgba(0,0,0,0)", "stroke": 0}),
        fill=guide_legend(override_aes={"size": 6}),
    )
    + labs(
        title="Meadow Pollinators · network-weighted · python · letsplot · anyplot.ai",
        subtitle="Edge thickness = shared visits per day",
        caption="Node size = all shared visits of a plant",
    )
    + scale_x_continuous(limits=x_lim)
    + scale_y_continuous(limits=y_lim)
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

# Save PNG (scaled 4x for 3200 × 1800 px)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)

# Save HTML for interactive version
ggsave(plot, f"plot-{THEME}.html", path=".")
