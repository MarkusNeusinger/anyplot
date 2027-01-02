""" anyplot.ai
hive-basic: Basic Hive Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
"""

import math
import os
import re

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
# Software module dependency network: one row per dependency, every one between two module types
module_type = {
    **dict.fromkeys(["kernel", "config", "database", "auth", "cache", "logger", "events"], "Core"),
    **dict.fromkeys(["helpers", "validators", "formatters", "parsers", "converters", "crypto", "compress"], "Utility"),
    **dict.fromkeys(["rest_api", "graphql", "websocket", "cli", "admin_ui", "public_ui"], "Interface"),
}
edges = [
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
    ("helpers", "rest_api"),
    ("helpers", "public_ui"),
    ("validators", "rest_api"),
    ("validators", "graphql"),
    ("formatters", "cli"),
    ("parsers", "graphql"),
    ("crypto", "websocket"),
    ("config", "converters"),
    ("events", "converters"),
    ("cache", "compress"),
    ("auth", "compress"),
    ("kernel", "crypto"),
    ("database", "validators"),
    ("config", "admin_ui"),
    ("logger", "admin_ui"),
    ("events", "public_ui"),
    ("kernel", "websocket"),
    ("database", "cli"),
    ("kernel", "validators"),
    ("kernel", "cli"),
    ("database", "public_ui"),
    ("converters", "public_ui"),
    ("compress", "cli"),
    ("formatters", "admin_ui"),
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
angle_of = dict(zip(groups, axis_angles, strict=False))
axis_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n_axes)]
inner_radius = 1.2
outer_radius = 4.0

# Position along each axis follows the degree rank (counted from the edges): highest degree nearest the center
degree = pd.concat([df[SOURCE], df[TARGET]]).value_counts()
nodes[DEGREE] = nodes[MODULE].map(degree)
ranked = nodes.sort_values([DEGREE, MODULE], ascending=[False, True], kind="stable")
rank = ranked.groupby(GROUP, sort=False).cumcount()
span = ranked.groupby(GROUP, sort=False)[MODULE].transform("size").clip(lower=2) - 1
ranked = ranked.assign(radius=inner_radius + rank / span * (outer_radius - inner_radius))
positions = {
    name: (radius * math.cos(angle_of[group]), radius * math.sin(angle_of[group]))
    for name, group, radius in zip(ranked[MODULE], ranked[GROUP], ranked["radius"], strict=False)
}
group_of = dict(zip(nodes[MODULE], nodes[GROUP], strict=False))

# Sizes in pixels of the 2400 x 2400 canvas
TITLE_FONT, LEGEND_FONT, VALUE_FONT, LABEL_FONT, CAPTION_FONT, TOOLTIP_FONT = 66, 44, 40, 36, 34, 44
DOT_RADIUS = 14
HALO_STEPS, HALO_PX = 12, 6  # the ring of page-colored copies under each module name
LABEL_GAP = 26  # from the dot's center to the near end of its name
CHAR_WIDTH = 0.6 * LABEL_FONT  # the labels are set in a monospace font
label_px = max(len(name) for name in nodes[MODULE]) * CHAR_WIDTH  # longest module name, drawn width
name_px = max(len(group) for group in groups) * CHAR_WIDTH  # longest group name, drawn width

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(
        [INK_SOFT] * n_axes + [color + "55" for color in axis_colors] + axis_colors + axis_colors + axis_colors
    ),
    title_font_size=TITLE_FONT,
    label_font_size=LEGEND_FONT,
    major_label_font_size=LEGEND_FONT,
    legend_font_size=LEGEND_FONT,
    value_font_size=VALUE_FONT,
    value_label_font_size=LABEL_FONT,
    tooltip_font_size=TOOLTIP_FONT,
    value_colors=tuple([INK] * (3 * n_axes) + [PAGE_BG] * (HALO_STEPS * n_axes) + [INK] * (2 * n_axes)),
    stroke_width=3,
)

# One chart configuration for a probe render (the plot area it leaves) and for the chart itself
chart_config = {
    "style": custom_style,
    "width": 2400,
    "height": 2400,
    "title": "hive-basic · python · pygal · anyplot.ai",
    "x_title": f"Distance from center = {DEGREE.lower()} rank, highest nearest",
    "show_legend": True,
    "legend_at_bottom": True,
    "legend_at_bottom_columns": n_axes,
    "show_x_guides": False,
    "show_y_guides": False,
    "show_x_labels": False,
    "show_y_labels": False,
    "print_labels": True,
    "print_values": False,
    "allow_interruptions": True,
}


def plot_area(series_count):
    """Width and height of the plot area that a chart with this many series leaves, in pixels."""
    probe = pygal.XY(**chart_config)
    for i in range(series_count):
        probe.add(groups[i] if i < n_axes else None, [(0, 0)])
    svg = probe.render().decode()
    return tuple(float(v) for v in re.findall(r'width="([\d.]+)" height="([\d.]+)" class="background"', svg)[-1])


# pygal reserves legend rows for every series, titled or not, but draws one row: the rest is given back below
series_total = (HALO_STEPS + 5) * n_axes
plot_width, plot_height = plot_area(n_axes)
legend_slack = plot_height - plot_area(series_total)[1]
LEGEND_ROOM = 80  # pygal reserves less than the legend row needs at this font size
margin_bottom = 10 - legend_slack + LEGEND_ROOM  # 10 is pygal's own margin, which this replaces
plot_height -= LEGEND_ROOM - 10

# Edges as cubic Bezier curves: each leaves its node at 60 degrees to the axis, bending toward the other axis
HANDLE = 0.38  # length of the curve's handles as a share of the distance between the two nodes
TILT = math.radians(60)
edge_points = {group: [] for group in groups}
for src, tgt in zip(df[SOURCE], df[TARGET], strict=False):
    src_angle, tgt_angle = angle_of[group_of[src]], angle_of[group_of[tgt]]
    src_turn = 1 if math.sin(tgt_angle - src_angle) >= 0 else -1  # which way the curve bends off the source axis
    tgt_turn = -src_turn
    src_x, src_y = positions[src]
    tgt_x, tgt_y = positions[tgt]
    reach = HANDLE * math.hypot(tgt_x - src_x, tgt_y - src_y)
    handles = [
        (
            x - reach * math.cos(TILT) * math.cos(angle) - turn * reach * math.sin(TILT) * math.sin(angle),
            y - reach * math.cos(TILT) * math.sin(angle) + turn * reach * math.sin(TILT) * math.cos(angle),
        )
        for (x, y), angle, turn in ((positions[src], src_angle, src_turn), (positions[tgt], tgt_angle, tgt_turn))
    ]
    (h1_x, h1_y), (h2_x, h2_y) = handles
    for step in range(41):
        t = step / 40
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t**2, t**3
        edge_points[group_of[src]].append(
            (a * src_x + b * h1_x + c * h2_x + d * tgt_x, a * src_y + b * h1_y + c * h2_y + d * tgt_y)
        )
    edge_points[group_of[src]].append(None)

# Scale and view: the drawing is centered and fits the plot area at equal scale in x and y
group_label_radius = outer_radius + 0.7
name_points = [(group_label_radius * math.cos(angle), group_label_radius * math.sin(angle)) for angle in axis_angles]
label_side = {group: -1 if math.cos(angle_of[group]) < -0.1 else 1 for group in groups}
curve_points = [p for points in edge_points.values() for p in points if p is not None]
all_points = curve_points + list(positions.values()) + name_points
left_px = max([label_px + LABEL_GAP if label_side[g] < 0 else 0 for g in groups] + [name_px / 2])
right_px = max([label_px + LABEL_GAP if label_side[g] > 0 else 0 for g in groups] + [name_px / 2])
edge_px = LABEL_FONT  # room above and below for the group names
x_low, x_high = min(p[0] for p in all_points), max(p[0] for p in all_points)
y_low, y_high = min(p[1] for p in all_points), max(p[1] for p in all_points)
scale = min(
    (plot_width - left_px - right_px) / (x_high - x_low), (plot_height - 2 * edge_px) / (y_high - y_low)
)  # pixels per data unit
x_mid = (x_low - left_px / scale + x_high + right_px / scale) / 2
y_mid = (y_low + y_high) / 2
box_grow = 1 + 2 * 0.02  # pygal widens every range by 2 % on each side, so the range is given that much narrower
x_range = (x_mid - plot_width / 2 / scale / box_grow, x_mid + plot_width / 2 / scale / box_grow)
y_range = (y_mid - plot_height / 2 / scale / box_grow, y_mid + plot_height / 2 / scale / box_grow)

# A label is printed by pygal at the point's pixel position plus (VALUE_FONT, VALUE_FONT + VALUE_FONT / 3)
label_dx = VALUE_FONT / scale
label_dy = (VALUE_FONT + VALUE_FONT / 3 - 0.35 * LABEL_FONT) / scale

# Module names are set on a page-colored ground where a curve passes behind them: copies of each name in the page
# color, in a ring around it, are drawn first (a text stroke would paint over the glyphs in the PNG)
halo_offsets = [
    (HALO_PX * math.cos(2 * math.pi * k / HALO_STEPS), HALO_PX * math.sin(2 * math.pi * k / HALO_STEPS))
    for k in range(HALO_STEPS)
] + [(0.0, 0.0)]
chart = pygal.XY(
    stroke=True,
    dots_size=DOT_RADIUS,
    range=y_range,
    xrange=x_range,
    margin_bottom=margin_bottom,
    # the caption under the plot is a note: node-label size, not title size
    css=["file://style.css", "file://graph.css", "inline:.title:not(.plot_title) {font-size: 34px !important}"],
    **chart_config,
)

# Straight radial axes from a common center
for angle in axis_angles:
    chart.add(
        None,
        [
            (inner_radius * 0.75 * math.cos(angle), inner_radius * 0.75 * math.sin(angle)),
            ((outer_radius + 0.3) * math.cos(angle), (outer_radius + 0.3) * math.sin(angle)),
        ],
        show_dots=False,
        fill=False,
        stroke_style={"width": 6, "linecap": "round"},
    )

# One curve per dependency, grouped by source axis and colored like it
for group in groups:
    chart.add(None, edge_points[group], show_dots=False, fill=False, stroke_style={"width": 2, "linecap": "round"})

# Nodes per axis: the only hover targets, each answering with its name, type and degree
for group in groups:
    members = nodes.loc[nodes[GROUP] == group, MODULE]
    chart.add(
        group,
        [
            {
                "value": positions[name],
                "formatter": lambda _, text=f"{name} · {group} · {DEGREE.lower()} {degree[name]}": text,
            }
            for name in members
        ],
        stroke=False,
    )

# Full module names beside each node, on the outer side of its axis; their dots are invisible and unhoverable
for halo_x, halo_y in halo_offsets:
    for group in groups:
        side = label_side[group]
        members = nodes.loc[nodes[GROUP] == group, MODULE]
        chart.add(
            None,
            [
                {
                    # a name is drawn from its left end: on the left side it starts one name width before the node
                    "value": (
                        positions[name][0]
                        + (LABEL_GAP + halo_x if side > 0 else -LABEL_GAP - len(name) * CHAR_WIDTH + halo_x) / scale
                        - label_dx,
                        positions[name][1] + label_dy + halo_y / scale,
                    ),
                    "label": name,
                    "node": {"r": 0},
                }
                for name in members
            ],
            stroke=False,
        )

# Axis names at the outer end of each axis
for group, angle in zip(groups, axis_angles, strict=False):
    chart.add(
        None,
        [
            {
                "value": (
                    group_label_radius * math.cos(angle) - len(group) * CHAR_WIDTH / 2 / scale - label_dx,
                    group_label_radius * math.sin(angle) + label_dy,
                ),
                "label": group,
                "node": {"r": 0},
            }
        ],
        stroke=False,
    )

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
