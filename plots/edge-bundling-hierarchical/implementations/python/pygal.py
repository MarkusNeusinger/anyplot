""" anyplot.ai
edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
Library: pygal 3.1.3 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-25
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy.interpolate import BSpline


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one hue per group, in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BUNDLING = 0.85  # 0 draws straight lines, 1 follows the hierarchy fully
LEAF_RADIUS = 1.0  # leaves sit on the unit circle
GROUP_RADIUS = 0.55  # the group nodes that steer the curves sit inside it
GAP_SHARE = 0.35  # the gap before each group, as a share of one group's leaf slots
LINK_ALPHA = 0.38
CURVE_SAMPLES = 40
ARC_RADIUS = 1.035  # the group arcs ring the leaves just outside them
VIEW_RADIUS = 1.62  # room outside the circle for the leaf names
LABEL_OFFSET = 56  # px from a leaf dot to the start of its name, clear of the group arc
CANVAS = 2400
MARGIN = 30
SPACING = 24
LEGEND_BOX = 40


def to_rgba(hex_color, alpha):
    """A hex colour as an rgba() string with the given opacity."""
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r}, {g}, {b}, {alpha})"


# Columns: set these to your table's column names
SOURCE = "Source station"  # role: source
SOURCE_GROUP = "Source area"  # role: source_group
TARGET = "Target station"  # role: target
TARGET_GROUP = "Target area"  # role: target_group
WEIGHT = "Signals per cycle"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("plant_signals.csv")
np.random.seed(42)
areas = {
    "Press shop": [
        "coil_feeder",
        "blank_press",
        "transfer_press",
        "die_changer",
        "press_hmi",
        "scrap_conveyor",
        "lube_unit",
    ],
    "Body welding": [
        "spot_weld_r1",
        "spot_weld_r2",
        "laser_seam",
        "framing_jig",
        "stud_gun",
        "weld_vision",
        "body_buffer",
        "sealer_robot",
    ],
    "Paint shop": [
        "pretreat_bath",
        "e_coat_tank",
        "primer_booth",
        "base_booth",
        "clear_booth",
        "curing_oven",
        "paint_mixer",
    ],
    "Final assembly": [
        "door_line",
        "cockpit_module",
        "marriage_lift",
        "wheel_station",
        "glazing_robot",
        "fluid_fill",
        "seat_install",
        "torque_tools",
        "end_of_line",
    ],
    "Quality lab": ["cmm_station", "gap_flush", "leak_tester", "paint_scanner", "roll_test", "audit_desk"],
    "Logistics": [
        "agv_fleet",
        "parts_supermarket",
        "kanban_server",
        "dock_scheduler",
        "pick_to_light",
        "rack_tracker",
        "line_feeder",
    ],
    "Utilities": [
        "air_compressor",
        "chiller_plant",
        "power_monitor",
        "water_treatment",
        "hvac_control",
        "exhaust_fans",
    ],
}
leaf_area = {leaf: area for area, leaves in areas.items() for leaf in leaves}
area_names = list(areas)
# how strongly each pair of areas exchanges signals: neighbours in the flow talk most
affinity = np.full((len(area_names), len(area_names)), 0.08)
for i in range(len(area_names) - 1):
    affinity[i, i + 1] = affinity[i + 1, i] = 0.6
for a, b, strength in [(4, 0, 0.35), (4, 2, 0.5), (4, 3, 0.55), (5, 3, 0.7), (5, 0, 0.4), (6, 2, 0.45), (6, 0, 0.3)]:
    affinity[a, b] = affinity[b, a] = strength
np.fill_diagonal(affinity, 0.35)
# who supplies whom: logistics and utilities feed the line, the line runs press to final assembly, quality checks last
supply_rank = {
    "Logistics": 0,
    "Utilities": 0,
    "Press shop": 1,
    "Body welding": 2,
    "Paint shop": 3,
    "Final assembly": 4,
    "Quality lab": 5,
}
pairs = set()
rows = []
leaf_names = list(leaf_area)
while len(rows) < 190:
    src, tgt = np.random.choice(leaf_names, 2, replace=False)
    a, b = area_names.index(leaf_area[src]), area_names.index(leaf_area[tgt])
    if (src, tgt) in pairs or (tgt, src) in pairs or np.random.rand() > affinity[a, b]:
        continue
    # signals run from the supplying area to the one that uses them; within an area the order is free
    if supply_rank[leaf_area[src]] > supply_rank[leaf_area[tgt]]:
        src, tgt = tgt, src
        a, b = b, a
    pairs.add((src, tgt))
    # the heaviest links join leaves of one area or of areas next to each other in the flow
    strong = a == b or affinity[a, b] >= 0.5
    weight = np.random.choice([1, 1, 2, 2, 3, 4] if strong else [1, 1, 1, 2])
    rows.append((src, leaf_area[src], tgt, leaf_area[tgt], int(weight)))
df = pd.DataFrame(rows, columns=[SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP, WEIGHT])

# Plot: the leaf layout, the hierarchy paths and the curves all come from df
leaf_groups = (
    pd.concat(
        [
            df[[SOURCE, SOURCE_GROUP]].set_axis(["leaf", "group"], axis=1),
            df[[TARGET, TARGET_GROUP]].set_axis(["leaf", "group"], axis=1),
        ]
    )
    .dropna()
    .drop_duplicates("leaf")
)
leaf_group = dict(zip(leaf_groups["leaf"], leaf_groups["group"], strict=True))
groups = leaf_groups["group"].drop_duplicates().tolist()
group_color = {group: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, group in enumerate(groups)}
members = {group: leaf_groups.loc[leaf_groups["group"] == group, "leaf"].tolist() for group in groups}

# angles: one slot per leaf, plus a gap of GAP_SHARE times an average group's slots before each group
slot = 2 * math.pi / ((1 + GAP_SHARE) * len(leaf_groups))
gap = GAP_SHARE * slot * len(leaf_groups) / len(groups)
leaf_angle, group_angle = {}, {}
angle = math.pi / 2 + gap / 2
for group in groups:
    start = angle
    for leaf in members[group]:
        leaf_angle[leaf] = angle + slot / 2
        angle += slot
    group_angle[group] = (start + angle) / 2
    angle += gap
leaf_xy = {leaf: (LEAF_RADIUS * math.cos(a), LEAF_RADIUS * math.sin(a)) for leaf, a in leaf_angle.items()}
group_xy = {g: (GROUP_RADIUS * math.cos(a), GROUP_RADIUS * math.sin(a)) for g, a in group_angle.items()}

# each link: control points leaf → group → (center → group) → leaf, straightened by BUNDLING, then a clamped B-spline
width_min, width_max = df[WEIGHT].min(), df[WEIGHT].max()
links = {}
for src, tgt, weight in zip(df[SOURCE], df[TARGET], df[WEIGHT], strict=True):
    if src not in leaf_group or tgt not in leaf_group:
        continue  # a link without both leaves has no ends to draw between
    src_group, tgt_group = leaf_group[src], leaf_group[tgt]
    path = [leaf_xy[src], group_xy[src_group]]
    if src_group != tgt_group:
        path += [(0.0, 0.0), group_xy[tgt_group]]
    path.append(leaf_xy[tgt])
    control = np.array(path)
    straight = np.linspace(control[0], control[-1], len(control))
    control = BUNDLING * control + (1 - BUNDLING) * straight
    degree = min(3, len(control) - 1)
    knots = np.concatenate([np.zeros(degree), np.linspace(0, 1, len(control) - degree + 1), np.ones(degree)])
    curve = BSpline(knots, control, degree)(np.linspace(0, 1, CURVE_SAMPLES))
    width = 3 + 8 * (weight - width_min) / max(width_max - width_min, 1) if pd.notna(weight) else 3
    key = (src_group, round(width, 1))
    links.setdefault(key, []).extend([*map(tuple, curve.round(4)), None])

title = "edge-bundling-hierarchical · python · pygal · anyplot.ai"

# chart: one titled arc series per group feeds the legend; untitled leaf and link series stay out of it
leaf_order = [leaf for group in groups for leaf in members[group]]
series_colors = (
    [group_color[g] for g in groups]
    + [group_color[leaf_group[leaf]] for leaf in leaf_order]
    + [to_rgba(group_color[g], LINK_ALPHA) for g, _ in links]
)
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=series_colors,
    title_font_size=62,  # pygal's wrap estimate breaks this title in two at 66 on the square canvas
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    value_label_font_size=36,
    stroke_width="inherit",  # each series sets its own width through stroke_style
    stroke_opacity=1,
    opacity=1,
)

# plot area: pygal sizes the legend column by its text estimate (0.6 x font size per character)
# and gives the title and the one-line caption a font size plus spacing each
legend_width = SPACING + 0.6 * style.legend_font_size * max(len(g) for g in groups) + LEGEND_BOX
plot_left = MARGIN + legend_width
plot_width = CANVAS - plot_left - MARGIN
plot_height = CANVAS - 2 * (MARGIN + SPACING + style.title_font_size)
# equal units per pixel keep the circle round; the circle's center sits in the middle of the canvas
units_per_px = 2 * VIEW_RADIUS / plot_height
center_x = CANVAS / 2 - plot_left  # in the plot area's pixels

# leaf names: pygal prints each name one font size right of and below its dot (plus a third for the
# baseline); one CSS matrix per name moves it LABEL_OFFSET px out along its baseline and turns it onto
# its radius about the dot, flipped on the left half so it reads outward
font = style.value_font_size
label_rules = []
for index, leaf in enumerate(leaf_order, start=len(groups)):
    deg = math.degrees(leaf_angle[leaf]) % 360
    flip = 90 < deg < 270
    turn = math.radians(-deg + 180 if flip else -deg)
    c, s = math.cos(turn), math.sin(turn)
    px, py = center_x + leaf_xy[leaf][0] / units_per_px, (VIEW_RADIUS - leaf_xy[leaf][1]) / units_per_px
    dx, dy = (-LABEL_OFFSET if flip else LABEL_OFFSET) - font, -font
    tx = px - c * px + s * py + c * dx - s * dy
    ty = py - s * px - c * py + s * dx + c * dy
    label_rules.append(
        f".serie-{index} text.label {{ text-anchor: {'end' if flip else 'start'}; fill: {INK_SOFT} !important;"
        f" transform: matrix({c:.4f}, {s:.4f}, {-s:.4f}, {c:.4f}, {tx:.1f}, {ty:.1f}); }}"
    )
label_css = " ".join(label_rules)

chart = pygal.XY(
    width=CANVAS,
    height=CANVAS,
    style=style,
    title=title,
    # the key line under the circle; pygal wraps an x title past about 45 characters at this size
    x_title="Color = sending area · width = signals/cycle",
    xrange=(-center_x * units_per_px, (plot_width - center_x) * units_per_px),
    range=(-VIEW_RADIUS, VIEW_RADIUS),
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    allow_interruptions=True,
    print_labels=True,
    legend_box_size=LEGEND_BOX,
    margin=MARGIN,
    spacing=SPACING,
    show_minor_x_labels=False,
    tooltip_border_radius=6,
    truncate_legend=-1,
    css=[
        "file://style.css",
        "file://graph.css",
        # inline rules carry no chart id, so they need !important to outrank pygal's own #chart rules;
        # the caption (pygal's x title) is set smaller and softer than the chart title
        f"inline:.title:not(.plot_title) {{ font-size: 40px !important; fill: {INK_SOFT} !important; }}",
        f"inline:{label_css}",
    ],
)

for group in groups:
    angles = [leaf_angle[leaf] for leaf in members[group]]
    arc = np.linspace(min(angles) - slot / 2, max(angles) + slot / 2, 30)
    chart.add(
        group,
        [(ARC_RADIUS * math.cos(a), ARC_RADIUS * math.sin(a)) for a in arc],
        stroke_style={"width": 22, "linecap": "butt"},
        show_dots=False,
    )

# one series per leaf, so each printed name has its own .serie-N selector for the CSS below
for leaf in leaf_order:
    chart.add(None, [{"value": leaf_xy[leaf], "label": leaf}], stroke=False, dots_size=8)

for (_group, width), points in links.items():
    chart.add(None, points, stroke_style={"width": width, "linecap": "round"}, show_dots=False)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
