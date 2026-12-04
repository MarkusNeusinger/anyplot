"""anyplot.ai
hive-basic: Basic Hive Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import math
import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per axis group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your tables' column names
SOURCE = "Source module"  # role: source
SOURCE_GROUP = "Source type"  # role: source_group
TARGET = "Target module"  # role: target
TARGET_GROUP = "Target type"  # role: target_group
MODULE = "Module"
GROUP = "Module type"
DEGREE = "Degree"

# Data: replace this block with your own table, for example df = pd.read_csv("edges.csv")
# Software module dependency network: one row per dependency, nodes sit on one axis per module type
module_type = {
    **dict.fromkeys(["kernel", "config", "database", "auth", "cache", "logger", "events"], "Core"),
    **dict.fromkeys(["helpers", "validators", "formatters", "parsers", "converters", "crypto", "compress"], "Utility"),
    **dict.fromkeys(["rest_api", "graphql", "websocket", "cli", "admin_ui", "public_ui"], "Interface"),
}
edges = [
    ("kernel", "config"),
    ("kernel", "database"),
    ("kernel", "auth"),
    ("config", "cache"),
    ("config", "logger"),
    ("database", "cache"),
    ("database", "logger"),
    ("auth", "events"),
    ("kernel", "helpers"),
    ("config", "validators"),
    ("database", "parsers"),
    ("auth", "crypto"),
    ("cache", "formatters"),
    ("logger", "formatters"),
    ("events", "helpers"),
    ("kernel", "rest_api"),
    ("kernel", "graphql"),
    ("database", "rest_api"),
    ("database", "graphql"),
    ("auth", "rest_api"),
    ("auth", "websocket"),
    ("logger", "cli"),
    ("helpers", "validators"),
    ("validators", "parsers"),
    ("formatters", "converters"),
    ("parsers", "converters"),
    ("crypto", "compress"),
    ("helpers", "rest_api"),
    ("helpers", "public_ui"),
    ("validators", "rest_api"),
    ("validators", "graphql"),
    ("formatters", "cli"),
    ("parsers", "graphql"),
    ("crypto", "websocket"),
    ("rest_api", "admin_ui"),
    ("rest_api", "public_ui"),
    ("graphql", "public_ui"),
    ("websocket", "admin_ui"),
]
df = pd.DataFrame(edges, columns=[SOURCE, TARGET])
df[SOURCE_GROUP] = df[SOURCE].map(module_type)
df[TARGET_GROUP] = df[TARGET].map(module_type)

# Plot: reads only df and the constants above
nodes = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis([MODULE, GROUP], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis([MODULE, GROUP], axis=1),
    ]
).drop_duplicates(MODULE)
groups = nodes[GROUP].unique().tolist()
n_axes = len(groups)
axis_angles = [2 * math.pi * i / n_axes - math.pi / 2 for i in range(n_axes)]
center = 5.0
inner_radius = 1.2
outer_radius = 4.0

# Position along each axis follows the degree rank (counted from the edges): highest degree nearest the center
degree = pd.concat([df[SOURCE], df[TARGET]]).value_counts()
nodes[DEGREE] = nodes[MODULE].map(degree)
ranked = nodes.sort_values(DEGREE, ascending=False, kind="stable")
rank = ranked.groupby(GROUP, sort=False).cumcount()
span = ranked.groupby(GROUP, sort=False)[MODULE].transform("size").clip(lower=2) - 1
ranked = ranked.assign(radius=inner_radius + rank / span * (outer_radius - inner_radius))
angle_of = dict(zip(groups, axis_angles, strict=False))
positions = {
    name: (center + radius * math.cos(angle_of[group]), center + radius * math.sin(angle_of[group]))
    for name, group, radius in zip(ranked[MODULE], ranked[GROUP], ranked["radius"], strict=False)
}
group_of = dict(zip(nodes[MODULE], nodes[GROUP], strict=False))
axis_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n_axes)]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(
        [INK_SOFT] * n_axes + [color + "55" for color in axis_colors] + axis_colors + axis_colors + axis_colors
    ),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=40,
    value_label_font_size=34,
    value_colors=tuple([INK] * (5 * n_axes)),
    stroke_width=3,
)

chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="hive-basic · python · pygal · anyplot.ai",
    x_title=f"Distance from center = {DEGREE.lower()} rank, highest nearest",
    show_legend=True,
    legend_at_bottom=True,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    stroke=True,
    dots_size=14,
    range=(0.1, 7.9),
    xrange=(0, 10),
    print_labels=True,
    print_values=False,
    # the caption under the plot is a note: node-label size, not title size
    css=["file://style.css", "file://graph.css", "inline:.title:not(.plot_title) {font-size: 34px !important}"],
)

# Straight radial axes from a common center
for angle in axis_angles:
    chart.add(
        None,
        [
            (center + (inner_radius - 0.3) * math.cos(angle), center + (inner_radius - 0.3) * math.sin(angle)),
            (center + (outer_radius + 0.3) * math.cos(angle), center + (outer_radius + 0.3) * math.sin(angle)),
        ],
        show_dots=False,
        fill=False,
        stroke_style={"width": 6, "linecap": "round"},
    )

# Edges as Bezier curves pulled toward the center, grouped by source axis
edge_points = {group: [] for group in groups}
for src, tgt in zip(df[SOURCE], df[TARGET], strict=False):
    src_group, tgt_group = group_of.get(src), group_of.get(tgt)
    if src_group == tgt_group:
        continue  # the basic variant draws links between axes only
    src_x, src_y = positions[src]
    tgt_x, tgt_y = positions[tgt]
    pull = 0.35
    ctrl_x = center + pull * ((src_x + tgt_x) / 2 - center)
    ctrl_y = center + pull * ((src_y + tgt_y) / 2 - center)
    for step in range(26):
        t = step / 25
        edge_points[src_group].append(
            (
                (1 - t) ** 2 * src_x + 2 * (1 - t) * t * ctrl_x + t**2 * tgt_x,
                (1 - t) ** 2 * src_y + 2 * (1 - t) * t * ctrl_y + t**2 * tgt_y,
            )
        )
    edge_points[src_group].append(None)

for group in groups:
    chart.add(None, edge_points[group], show_dots=False, fill=False, stroke_style={"width": 2, "linecap": "round"})

# Nodes per axis
for group in groups:
    members = nodes.loc[nodes[GROUP] == group, MODULE]
    chart.add(group, [positions[name] for name in members], stroke=False)

# Node names (first four letters) beside each node, on the outer side of its axis, away from the edges
label_offset = 0.55  # horizontal distance from the node to the label center, right side
label_offset_left = 0.85  # wider on the left: the centered text must clear the node
label_drop = 0.18  # pygal prints a label below its point; raise the point by this much
for group in groups:
    side = -1 if math.cos(angle_of[group]) < -0.1 else 1
    members = nodes.loc[nodes[GROUP] == group, MODULE]
    chart.add(
        None,
        [
            {
                "value": (
                    positions[name][0] + (label_offset if side > 0 else -label_offset_left),
                    positions[name][1] + label_drop,
                ),
                "label": name[:4].upper(),
                "color": "transparent",
            }
            for name in members
        ],
        stroke=False,
        dots_size=1,
    )

# Axis names at the outer end of each axis, in the axis color
label_radius = outer_radius + 0.8
for group, angle in zip(groups, axis_angles, strict=False):
    chart.add(
        None,
        [
            {
                "value": (center + label_radius * math.cos(angle), center + label_radius * math.sin(angle)),
                "label": group,
                "color": "transparent",
            }
        ],
        stroke=False,
        dots_size=1,
    )

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
