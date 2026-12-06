""" anyplot.ai
network-basic: Basic Network Graph
Library: plotly 7.1.0 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-06
"""

import os
import sys


# Prevent this file from shadowing the installed plotly package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]
del _here

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per layer in order of first appearance,
# cycling from the ninth layer on
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FONT_FAMILY = "DejaVu Sans"
# FONT_FAMILY's metrics in ems: the advance of each printable ASCII character from space to
# tilde, and the reach of its ink above and below the baseline; any other character counts
# as wide as the widest, and a name with one reaches as high as an accented capital
ASCII_ADVANCE_EM = [
    int(width) / 1000
    for row in (
        "318 401 460 838 636 950 780 275 390 390 500 838 318 361 318 337 636 636 636 636 636 636 636 636 636",
        "636 337 337 838 838 838 531 1000 684 686 698 770 632 575 775 752 295 295 656 557 863 748 787 603 787",
        "695 635 611 732 684 989 685 611 685 390 337 390 838 500 500 613 635 550 635 615 352 635 634 278 278",
        "579 278 974 634 612 635 635 411 521 392 634 592 818 592 592 525 636 337 636 838",
    )
    for width in row.split()
]
OTHER_ADVANCE_EM = 1.0
ASCENT_EM, ACCENT_ASCENT_EM, DESCENT_EM = 0.76, 0.93, 0.24


def advance_em(text):
    """Width of a text set in FONT_FAMILY, in ems; kerning only ever narrows it."""
    return sum(ASCII_ADVANCE_EM[ord(c) - 32] if " " <= c <= "~" else OTHER_ADVANCE_EM for c in text)


LABEL_FONT_SIZE = 12
LEGEND_TITLE_SIZE = 13
SPRING_K = 0.6  # Fruchterman-Reingold ideal edge length, in the units of the seed circle below
GROUP_RADIUS = 1.3  # the groups seed evenly around a circle of this radius
SEAT_RADIUS = 0.34  # each node seeds on a small ring of this radius around its group's seat
ITERATIONS = 400
NODE_SIZE_MIN, NODE_SIZE_RANGE = 14, 35  # marker diameter (px) at no connections, and added at the most
LINK_CLEARANCE = 6  # px a link keeps from the edge of a node it does not join
CLEARANCE_STEP, LABEL_ROUNDS = 8, 8  # a node whose name finds no clean spot asks for this much more room
ROOM_FULL_SIZE = 110  # markers keep their full size while each node has at least this many px square

# Columns: set these to your table's column names
SOURCE = "Package"  # role: source
TARGET = "Linked package"  # role: target
SOURCE_GROUP = "Package layer"  # role: source_group
TARGET_GROUP = "Linked package layer"  # role: target_group

# Data: a software package dependency graph of a mid-sized monorepo, 20 packages in 4
# architectural layers, one row per dependency; replace this block with your own edge list,
# for example df = pd.read_csv("links.csv").
packages = {  # package name: layer
    # Core (5 packages: low-level, widely depended upon)
    "core-utils": "Core",
    "type-defs": "Core",
    "config-loader": "Core",
    "logger": "Core",
    "event-bus": "Core",
    # Services (6 packages: API/backend layer)
    "http-client": "Services",
    "auth-service": "Services",
    "cache-layer": "Services",
    "rate-limiter": "Services",
    "graphql-gateway": "Services",
    "webhook-dispatcher": "Services",
    # UI Components (4 packages: frontend layer)
    "button-kit": "UI Components",
    "form-fields": "UI Components",
    "chart-widgets": "UI Components",
    "layout-grid": "UI Components",
    # Tooling (5 packages: build/dev tooling)
    "build-cli": "Tooling",
    "lint-rules": "Tooling",
    "test-runner": "Tooling",
    "bundler-plugin": "Tooling",
    "release-bot": "Tooling",
}
links = [
    # Core: foundational packages depend on each other
    ("core-utils", "type-defs"),
    ("core-utils", "config-loader"),
    ("core-utils", "logger"),
    ("core-utils", "event-bus"),
    ("logger", "config-loader"),
    # Services: API layer internal dependencies
    ("http-client", "auth-service"),
    ("http-client", "cache-layer"),
    ("http-client", "rate-limiter"),
    ("auth-service", "graphql-gateway"),
    ("cache-layer", "graphql-gateway"),
    ("rate-limiter", "webhook-dispatcher"),
    ("graphql-gateway", "webhook-dispatcher"),
    # UI Components: frontend internal dependencies
    ("button-kit", "form-fields"),
    ("form-fields", "chart-widgets"),
    ("button-kit", "layout-grid"),
    # Tooling: dev tooling internal dependencies
    ("build-cli", "lint-rules"),
    ("build-cli", "test-runner"),
    ("build-cli", "bundler-plugin"),
    ("bundler-plugin", "release-bot"),
    # Cross-layer dependencies (core-utils is the most depended-upon package)
    ("core-utils", "http-client"),  # Services depend on core-utils
    ("core-utils", "button-kit"),  # UI depends on core-utils
    ("core-utils", "build-cli"),  # Tooling depends on core-utils
    ("event-bus", "graphql-gateway"),  # graphql-gateway subscribes to event-bus
    ("event-bus", "chart-widgets"),  # chart-widgets subscribes to event-bus
    ("type-defs", "form-fields"),  # form-fields depends on type-defs
    ("logger", "test-runner"),  # test-runner depends on logger
    ("http-client", "chart-widgets"),  # chart-widgets fetches data via http-client
]
df = pd.DataFrame(
    {
        SOURCE: [src for src, _ in links],
        TARGET: [tgt for _, tgt in links],
        SOURCE_GROUP: [packages[src] for src, _ in links],
        TARGET_GROUP: [packages[tgt] for _, tgt in links],
    }
)

# Plot: reads only df and the constants above
links_df = df.dropna(subset=[SOURCE, TARGET])  # a link without both ends cannot be drawn

# Nodes in order of first appearance, each with the layer of the row it first appears in
node_layer_name = {}
for src, tgt, src_layer, tgt_layer in zip(
    links_df[SOURCE], links_df[TARGET], links_df[SOURCE_GROUP], links_df[TARGET_GROUP], strict=True
):
    node_layer_name.setdefault(src, src_layer)
    node_layer_name.setdefault(tgt, tgt_layer)
names = list(node_layer_name)
node_index = {name: i for i, name in enumerate(names)}
edges = [(node_index[src], node_index[tgt]) for src, tgt in zip(links_df[SOURCE], links_df[TARGET], strict=True)]
layers = list(dict.fromkeys(node_layer_name.values()))
layer_index = {layer: g for g, layer in enumerate(layers)}
node_layer = np.array([layer_index[node_layer_name[name]] for name in names])
n, n_groups = len(names), len(layers)
edge_src = np.array([src for src, _ in edges])
edge_tgt = np.array([tgt for _, tgt in edges])

# Spring layout (fully deterministic, no RNG): the groups seed evenly around a circle, the
# first at the top, and each group's nodes on a small ring around its seat, so
# Fruchterman-Reingold only refines local structure instead of untangling an interleaved
# ring; the groups stay apart and the links between them read as long bridges
group_angles = np.pi / 2 + 2 * np.pi * np.arange(n_groups) / n_groups
seat = pd.Series(node_layer).groupby(node_layer).cumcount().to_numpy()
seat_angles = group_angles[node_layer] + 2 * np.pi * seat / np.bincount(node_layer)[node_layer]
positions = GROUP_RADIUS * np.column_stack([np.cos(group_angles[node_layer]), np.sin(group_angles[node_layer])])
positions += SEAT_RADIUS * np.column_stack([np.cos(seat_angles), np.sin(seat_angles)])

for iteration in range(ITERATIONS):
    diff = positions[:, None, :] - positions[None, :, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 0.01)
    displacement = (SPRING_K**2 / dist**2)[:, :, None] * diff  # repulsion between every pair
    displacement = displacement.sum(axis=1)
    link = positions[edge_src] - positions[edge_tgt]
    pull = np.maximum(np.linalg.norm(link, axis=1), 0.01)[:, None] * link / SPRING_K  # attraction along links
    np.subtract.at(displacement, edge_src, pull)
    np.add.at(displacement, edge_tgt, pull)
    length = np.linalg.norm(displacement, axis=1, keepdims=True)
    step = np.minimum(length, 0.12 * (1 - iteration / ITERATIONS))
    positions += np.divide(displacement, length, out=np.zeros_like(displacement), where=length > 0) * step

# Square canvas (2400x2400 final): a network graph has no preferred horizontal axis.
# Data coordinates equal output px 1:1 in the plot area (600x600 before scale=4), so the
# declutter below works against the real pixel geometry of markers and labels.
MARGIN_L, MARGIN_R, MARGIN_T, MARGIN_B = 20, 20, 70, 20
PLOT_W_PX, PLOT_H_PX = 600 - MARGIN_L - MARGIN_R, 600 - MARGIN_T - MARGIN_B

# Node degrees size the markers, on one scale from no connections to the most; the scale
# shrinks once the plot gives each node less room than ROOM_FULL_SIZE px square
degrees = np.bincount(np.concatenate([edge_src, edge_tgt]), minlength=n)
room_scale = min(1.0, np.sqrt(PLOT_W_PX * PLOT_H_PX / n) / ROOM_FULL_SIZE)
marker_sizes = (NODE_SIZE_MIN + NODE_SIZE_RANGE * degrees / degrees.max()) * room_scale
marker_r = marker_sizes / 2

# Each name's width and its ink above and below the baseline, in the font plotly prints it in
label_w = np.array([advance_em(str(name)) for name in names]) * LABEL_FONT_SIZE
ink_above = np.array([ASCENT_EM if str(name).isascii() else ACCENT_ASCENT_EM for name in names]) * LABEL_FONT_SIZE
ink_below = DESCENT_EM * LABEL_FONT_SIZE

# Each node's footprint is a box holding its circle and the name printed below it
half_w = np.maximum(marker_r, label_w / 2) + 4
box_top = marker_r + 3  # above the node center
box_bottom = marker_r + 3 + ink_above + ink_below + 3  # below the node center

# Spread the layout over the plot box; the declutter below pulls every footprint inside it
low, high = positions.min(axis=0), positions.max(axis=0)
spread = np.divide(positions - low, high - low, out=np.full_like(positions, 0.5), where=high > low)
positions = spread * [PLOT_W_PX, PLOT_H_PX]

# The legend goes into the corner that the fewest footprints reach, and the declutter keeps
# that corner clear. Its size is estimated from its texts: a title line takes 1.3 em, and
# plotly gives each entry of these traces about 29 px
legend_title = f"{SOURCE_GROUP}<br>(node size =<br>connections)"
legend_w = 16 + max(
    max(advance_em(line) for line in legend_title.split("<br>")) * LEGEND_TITLE_SIZE,
    40 + max(advance_em(str(layer)) for layer in layers) * LABEL_FONT_SIZE,
)
legend_h = 10 + 1.3 * LEGEND_TITLE_SIZE * len(legend_title.split("<br>")) + 29 * n_groups
corner_scores = []
for right, bottom in ((1, 1), (1, 0), (0, 1), (0, 0)):  # lower right first
    lx0 = PLOT_W_PX - legend_w if right else 0
    ly0 = 0 if bottom else PLOT_H_PX - legend_h
    reached = (
        (positions[:, 0] + half_w > lx0)
        & (positions[:, 0] - half_w < lx0 + legend_w)
        & (positions[:, 1] + box_top > ly0)
        & (positions[:, 1] - box_bottom < ly0 + legend_h)
    )
    corner_scores.append((reached.sum(), right, bottom, lx0, ly0))
_, legend_right, legend_bottom, legend_x0, legend_y0 = min(corner_scores, key=lambda score: score[0])
legend_x1, legend_y1 = legend_x0 + legend_w, legend_y0 + legend_h

# Names go into spots around their nodes (below). A node whose name finds no clean spot asks
# links it does not join for more room, and the declutter and the spots run again with that
# name choosing first. When the declutter cannot settle, the plot holds too many nodes for
# more room to help, and the spots of that round stay
half_label_h = (ink_above + ink_below) / 2
directions = np.radians([270, 90, 0, 180, 315, 225, 45, 135, 292.5, 247.5, 67.5, 112.5, 337.5, 22.5, 202.5, 157.5])
square = np.column_stack([np.cos(directions), np.sin(directions)])
square /= np.abs(square).max(axis=1, keepdims=True)  # one coordinate is ±1: the box clears that axis
legend_box = np.array([legend_x0, legend_y0, legend_x1, legend_y1])
samples = np.linspace(0, 1, 240)
clearance = np.full(n, LINK_CLEARANCE, dtype=float)
unclean = np.zeros(n, dtype=bool)
for _ in range(LABEL_ROUNDS):
    for _ in range(800):
        moved = False
        for i in range(n):
            for j in range(i + 1, n):
                dx = positions[i, 0] - positions[j, 0]
                dy = positions[i, 1] - positions[j, 1]
                overlap_x = half_w[i] + half_w[j] - abs(dx)
                # Vertical extents: [y - bottom, y + top]
                overlap_y = min(positions[i, 1] + box_top[i], positions[j, 1] + box_top[j]) - max(
                    positions[i, 1] - box_bottom[i], positions[j, 1] - box_bottom[j]
                )
                if overlap_x > 0 and overlap_y > 0:
                    moved = True
                    if overlap_x < overlap_y:
                        shift = (overlap_x / 2 + 0.5) * (1 if dx >= 0 else -1)
                        positions[i, 0] += shift
                        positions[j, 0] -= shift
                    else:
                        shift = (overlap_y / 2 + 0.5) * (1 if dy >= 0 else -1)
                        positions[i, 1] += shift
                        positions[j, 1] -= shift
            # A footprint inside the legend's corner leaves it toward the plot's interior
            foot_l, foot_r = positions[i, 0] - half_w[i], positions[i, 0] + half_w[i]
            foot_b, foot_t = positions[i, 1] - box_bottom[i], positions[i, 1] + box_top[i]
            if foot_r > legend_x0 and foot_l < legend_x1 and foot_t > legend_y0 and foot_b < legend_y1:
                moved = True
                escape_x = foot_r - legend_x0 if legend_right else legend_x1 - foot_l
                escape_y = legend_y1 - foot_b if legend_bottom else foot_t - legend_y0
                if escape_x < escape_y:
                    positions[i, 0] += (escape_x + 0.5) * (-1 if legend_right else 1)
                else:
                    positions[i, 1] += (escape_y + 0.5) * (1 if legend_bottom else -1)
            # A link that passes through a node it does not join, or through the room its
            # name needs beside it, and the node push each other apart: half the step moves
            # the node, half the link's ends, so a node held at the plot's edge still gets room
            start, end = positions[edge_src], positions[edge_tgt]
            along = end - start
            t = np.clip(((positions[i] - start) * along).sum(axis=1) / np.maximum((along**2).sum(axis=1), 1e-9), 0, 1)
            away = positions[i] - (start + t[:, None] * along)
            dist = np.linalg.norm(away, axis=1)
            through = (dist < marker_r[i] + clearance[i]) & (edge_src != i) & (edge_tgt != i)
            if through.any():
                moved = True
                k = np.flatnonzero(through)[np.argmin(dist[through])]
                if dist[k] > 0:
                    normal = away[k] / dist[k]
                else:  # the node sits exactly on the line: step off it at a right angle
                    normal = np.array([-along[k, 1], along[k, 0]]) / np.linalg.norm(along[k])
                step = normal * (marker_r[i] + clearance[i] + 0.5 - dist[k]) / 2
                positions[i] += step
                positions[edge_src[k]] -= step * (1 - t[k])
                positions[edge_tgt[k]] -= step * t[k]
        # Keep every footprint inside the plot box: clamp, never rescale, so spacing stays valid
        positions[:, 0] = np.clip(positions[:, 0], half_w, PLOT_W_PX - half_w)
        positions[:, 1] = np.clip(positions[:, 1], box_bottom, PLOT_H_PX - box_top)
        if not moved:
            break

    # Each name goes to the spot around its node whose box crosses the fewest links (the
    # links are sampled every few pixels): spots in 16 directions, the nearest ring first and
    # below, above, right, left before the diagonals, the earlier spot on a tie. A spot whose
    # box covers a node, another name or the legend is taken only when every spot does, and
    # one that leaves the plot only when every spot leaves it. Two passes, so each name also
    # sees where the names after it went.
    xs, ys = positions[:, 0], positions[:, 1]
    spots = [  # (box centre x, box centre y) of each name, nearest ring first
        (xs + ux * (marker_r + gap + label_w / 2), ys + uy * (marker_r + gap + half_label_h))
        for gap in (3, 10, 17)
        for ux, uy in square
    ]
    label_boxes = np.array(  # spot, node, (x0, y0, x1, y1) with 2 px clearance
        [
            np.column_stack([cx - label_w / 2 - 2, cy - half_label_h - 2, cx + label_w / 2 + 2, cy + half_label_h + 2])
            for cx, cy in spots
        ]
    )
    link_x = xs[edge_src][:, None] + (xs[edge_tgt] - xs[edge_src])[:, None] * samples
    link_y = ys[edge_src][:, None] + (ys[edge_tgt] - ys[edge_src])[:, None] * samples
    marker_boxes = np.column_stack([xs - marker_r, ys - marker_r, xs + marker_r, ys + marker_r])
    spot_of = np.zeros(n, dtype=int)
    order = np.argsort(~unclean, kind="stable")  # names that found no clean spot choose first
    unclean = np.zeros(n, dtype=bool)
    for _ in range(2):
        for i in order:
            others = np.flatnonzero(np.arange(n) != i)
            obstacles = np.vstack([label_boxes[spot_of[others], others], marker_boxes[others], legend_box[None, :]])
            costs = []
            for k in range(len(spots)):
                x0, y0, x1, y1 = label_boxes[k, i]
                crossed = ((link_x > x0) & (link_x < x1) & (link_y > y0) & (link_y < y1)).any(axis=1).sum()
                covers = (
                    (obstacles[:, 0] < x1) & (obstacles[:, 2] > x0) & (obstacles[:, 1] < y1) & (obstacles[:, 3] > y0)
                ).any()
                leaves = x0 < 0 or y0 < 0 or x1 > PLOT_W_PX or y1 > PLOT_H_PX
                costs.append((leaves, bool(covers), crossed, k))
            best = min(costs)
            spot_of[i], unclean[i] = best[-1], best[0] or best[1] or best[2] > 0
    if moved or not unclean.any():
        break
    clearance[unclean] += CLEARANCE_STEP

# Plotly prints a "middle center" text with its baseline 0.25 em below the point it is given
label_x = label_boxes[spot_of, np.arange(n)][:, [0, 2]].mean(axis=1)
label_y = label_boxes[spot_of, np.arange(n)][:, [1, 3]].mean(axis=1) + 0.25 * LABEL_FONT_SIZE
label_y -= (ink_above - ink_below) / 2

# Edge trace: one None-separated line trace for all links
edge_x, edge_y = [], []
for src, tgt in edges:
    edge_x.extend([xs[src], xs[tgt], None])
    edge_y.extend([ys[src], ys[tgt], None])

edge_color = "rgba(80,80,80,0.30)" if THEME == "light" else "rgba(200,200,200,0.25)"
edge_trace = go.Scatter(
    x=edge_x, y=edge_y, mode="lines", line={"width": 2, "color": edge_color}, hoverinfo="none", showlegend=False
)

# Node traces: one per layer so the legend shows the layers, each with a text trace in the
# same legend group that prints the names at their spots in theme ink, which reads on the
# page in both themes whatever the fill, and hides with its layer
node_traces, label_traces = [], []
for g, layer in enumerate(layers):
    members = np.flatnonzero(node_layer == g)

    # Neighbour list per node for the hover tooltip (hovertemplate + customdata)
    customdata = []
    for i in members:
        nbrs = []
        for src, tgt in edges:
            if src == i:
                nbrs.append(names[tgt])
            elif tgt == i:
                nbrs.append(names[src])
        customdata.append([names[i], degrees[i], ", ".join(map(str, nbrs)) if nbrs else "—"])

    node_traces.append(
        go.Scatter(
            x=xs[members],
            y=ys[members],
            mode="markers",
            marker={
                "size": marker_sizes[members],
                "color": IMPRINT_PALETTE[g % len(IMPRINT_PALETTE)],
                "opacity": 1,
                "line": {"width": 2, "color": PAGE_BG},
            },
            customdata=customdata,
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                f"{SOURCE_GROUP}: {layer}<br>"
                "Connections: %{customdata[1]}<br>"
                "Connected to: %{customdata[2]}"
                "<extra></extra>"
            ),
            name=str(layer),
            legendgroup=str(layer),
        )
    )
    label_traces.append(
        go.Scatter(
            x=label_x[members],
            y=label_y[members],
            mode="text",
            text=[str(names[i]) for i in members],
            textposition="middle center",
            cliponaxis=False,  # a name pushed to the plot's edge may reach into the margin
            textfont={
                "size": LABEL_FONT_SIZE,
                "color": INK,
                "family": FONT_FAMILY,
                # page-coloured halo keeps each name clear of an edge that passes close by
                "shadow": ", ".join([f"0 0 2px {PAGE_BG}"] * 4),
            },
            hoverinfo="skip",
            showlegend=False,
            legendgroup=str(layer),
        )
    )

# Figure: names drawn last, over every marker
fig = go.Figure(data=[edge_trace, *node_traces, *label_traces])

fig.update_layout(
    autosize=False,
    title={
        "text": "network-basic · python · plotly · anyplot.ai",
        "font": {"size": 22, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    showlegend=True,
    legend={
        "title": {"text": legend_title, "font": {"size": LEGEND_TITLE_SIZE, "color": INK}},
        "font": {"size": LABEL_FONT_SIZE, "color": INK_SOFT},
        "itemsizing": "constant",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": legend_right,
        "y": 1 - legend_bottom,
        "xanchor": "right" if legend_right else "left",
        "yanchor": "bottom" if legend_bottom else "top",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": FONT_FAMILY},
    xaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [0, PLOT_W_PX]},
    yaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "range": [0, PLOT_H_PX]},
    margin={"l": MARGIN_L, "r": MARGIN_R, "t": MARGIN_T, "b": MARGIN_B, "autoexpand": False},
)

# Save: 2400 x 2400 (see prompts/library/plotly.md "Canvas — hard rule")
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
