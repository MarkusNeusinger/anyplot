""" anyplot.ai
mindmap-basic: Mind Map with Colored Branches
Library: pygal 3.1.3 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per main branch in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
WIDTH, HEIGHT = 3200, 1800
MARGIN = 30
TITLE_FONT = 66
TITLE_BAND = TITLE_FONT + 10  # height pygal reserves above the plot for a one-line title
BOX_PAD = 1.04  # pygal's XY widens both ranges by 2 % on each side
HALF_W = (WIDTH - 2 * MARGIN) / BOX_PAD / 2  # data units equal pixels on both axes
HALF_H = (HEIGHT - 2 * MARGIN - TITLE_BAND) / BOX_PAD / 2
BIG_FONT = 50  # central topic and main branches, printed as pygal values
SMALL_FONT = 40  # deeper ideas, printed as pygal labels
CHAR_W = 0.602  # advance of DejaVu Sans Mono, pygal's default monospace face, per font pixel
LINE_WIDTHS = [22, 12, 6, 3]  # stroke at depth 1, 2, 3 and deeper
CURVE_RUNS = [160, 115, 100, 90]  # horizontal run of the curve into depth 1, 2, 3 and deeper
TEXT_PAD = 12
PILL_HEIGHT = 120
ROW_MAX = 130
BRANCH_GAP = 0.7  # empty rows between two main branches on one side
CURVE_STEPS = 28


def text_width(text, size):
    return len(text) * size * CHAR_W


def curve(x0, y0, x1, y1):
    """Points of a cubic curve that leaves (x0, y0) and enters (x1, y1) horizontally."""
    t = np.linspace(0.0, 1.0, CURVE_STEPS)
    mid = (x0 + x1) / 2
    xs = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * mid + 3 * (1 - t) * t**2 * mid + t**3 * x1
    ys = (1 - t) ** 3 * y0 + 3 * (1 - t) ** 2 * t * y0 + 3 * (1 - t) * t**2 * y1 + t**3 * y1
    return list(zip(xs.tolist(), ys.tolist(), strict=True))


# Columns: set these to your table's column names
NODE = "Node"  # role: node
PARENT = "Parent"  # role: parent
LABEL = "Label"  # role: label
SIBLING_ORDER = "Sibling order"  # role: sibling_order

# Data: replace this block with your own table, for example df = pd.read_csv("mindmap.csv")
rows = [
    ("t2d", None, "Type 2 diabetes", None),
    ("diet", "t2d", "Diet", 1),
    ("carbs", "diet", "Carb counting", 1),
    ("grains", "carbs", "Whole grains", 1),
    ("food_labels", "carbs", "Food labels", 2),
    ("portions", "diet", "Portion size", 2),
    ("drinks", "diet", "Sweet drinks", 3),
    ("activity", "t2d", "Activity", 2),
    ("walk", "activity", "Daily walk", 1),
    ("half_hour", "walk", "30 minutes", 1),
    ("strength", "activity", "Strength work", 2),
    ("sitting", "activity", "Less sitting", 3),
    ("medication", "t2d", "Medication", 3),
    ("metformin", "medication", "Metformin", 1),
    ("with_meals", "metformin", "With meals", 1),
    ("insulin", "medication", "Insulin", 2),
    ("dose_timing", "insulin", "Dose timing", 1),
    ("sites", "insulin", "Rotate sites", 2),
    ("organiser", "medication", "Pill box", 3),
    ("monitoring", "t2d", "Monitoring", 4),
    ("glucose", "monitoring", "Glucose log", 1),
    ("fasting", "glucose", "Fasting", 1),
    ("post_meal", "glucose", "After meals", 2),
    ("hba1c", "monitoring", "HbA1c test", 2),
    ("quarterly", "hba1c", "Quarterly", 1),
    ("pressure", "monitoring", "Blood pressure", 3),
    ("prevention", "t2d", "Prevention", 5),
    ("feet", "prevention", "Foot checks", 1),
    ("daily_look", "feet", "Daily look", 1),
    ("eyes", "prevention", "Eye exam", 2),
    ("kidneys", "prevention", "Kidney test", 3),
    ("support", "t2d", "Support", 6),
    ("nurse", "support", "Care nurse", 1),
    ("peers", "support", "Peer group", 2),
    ("family", "support", "Family", 3),
]
df = pd.DataFrame(rows, columns=[NODE, PARENT, LABEL, SIBLING_ORDER])

# Plot: reads only df and the constants above
ids = [str(v) if pd.notna(v) else f"#{i}" for i, v in enumerate(df[NODE])]
labels = [str(v) if pd.notna(v) else "" for v in df[LABEL]]
parent_ids = [str(v) if pd.notna(v) and str(v) != "" else None for v in df[PARENT]]
order = pd.to_numeric(df[SIBLING_ORDER], errors="coerce").to_numpy(dtype=float)
row_of = {node: i for i, node in enumerate(ids)}

# The first row without a parent is the central topic; a row whose parent is missing becomes a main branch
root = next((i for i, p in enumerate(parent_ids) if p is None), 0)
parent_row = [None if i == root else row_of.get(p, root) if p is not None else root for i, p in enumerate(parent_ids)]
children = [[] for _ in ids]
for i in sorted(range(len(ids)), key=lambda i: (np.nan_to_num(order[i], nan=np.inf), i)):
    if parent_row[i] is not None and parent_row[i] != i:
        children[parent_row[i]].append(i)

# Main branches run clockwise: down the right side, then up the left side
mains = children[root]
n_right = math.ceil(len(mains) / 2)
sides = {1: mains[:n_right], -1: mains[n_right:][::-1]}

depth, branch, side, y_pos, preorder = {root: 0}, {}, {}, {root: 0.0}, []
for sign, side_mains in sides.items():
    leaf_rows, row = {}, 0.0
    side_order = []
    for m in side_mains:
        branch[m], depth[m] = mains.index(m), 1
        stack = [m]
        while stack:
            i = stack.pop()
            side[i] = sign
            side_order.append(i)
            for c in children[i]:
                depth[c], branch[c] = depth[i] + 1, branch[i]
            stack.extend(reversed(children[i]))
            if not children[i]:
                leaf_rows[i] = row
                row += 1
        row += BRANCH_GAP
    total = max(row - BRANCH_GAP, 1.0)
    row_h = min(ROW_MAX, 2 * HALF_H / total)
    for i, r in leaf_rows.items():
        y_pos[i] = ((total - 1) / 2 - r) * row_h
    for i in reversed(side_order):
        if children[i]:
            y_pos[i] = (y_pos[children[i][0]] + y_pos[children[i][-1]]) / 2
    preorder += side_order

# Horizontal reach: each idea is a curve from its parent's outer end, then a line under its label
font = {i: BIG_FONT if depth[i] <= 1 else SMALL_FONT for i in depth}
pill_tip = text_width(labels[root], BIG_FONT) / 2  # the round caps add PILL_HEIGHT / 2 beyond the text
outer, inner = {root: pill_tip}, {}
for i in preorder:
    level = min(depth[i], len(LINE_WIDTHS)) - 1
    inner[i] = outer[parent_row[i]] + CURVE_RUNS[level]
    outer[i] = inner[i] + text_width(labels[i], font[i]) + 2 * TEXT_PAD

# One pygal series per main branch and depth, so each keeps its branch color and its line width
series, colors = [], []
for b, m in enumerate(mains):
    for d in sorted({depth[i] for i in preorder if branch[i] == b}):
        level = min(d, len(LINE_WIDTHS)) - 1
        points = []
        for i in (i for i in preorder if branch[i] == b and depth[i] == d):
            s, p = side[i], parent_row[i]
            points += curve(s * outer[p], y_pos[p], s * inner[i], y_pos[i])
            points += [(s * outer[i], y_pos[i]), None]
            text_x = min(s * inner[i], s * outer[i]) + TEXT_PAD
            baseline = y_pos[i] + LINE_WIDTHS[level] / 2 + 8
            if d == 1:
                # pygal prints a value BIG_FONT right of its dot and 4/3 BIG_FONT below it
                dot = (text_x - BIG_FONT, baseline + BIG_FONT * 4 / 3)
                points += [{"value": dot, "formatter": lambda _, t=labels[i]: t}, None]
            else:
                # with values printed too, a label sits BIG_FONT right of its dot and 5/6 BIG_FONT below it
                dot = (text_x - BIG_FONT, baseline + BIG_FONT * 5 / 6)
                points += [{"value": dot, "label": labels[i]}, None]
        series.append((f"{labels[m]} · level {d}", points, LINE_WIDTHS[level]))
        colors.append(IMPRINT_PALETTE[b % len(IMPRINT_PALETTE)])  # past eight branches the colors repeat

# Style
style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(*colors, INK),
    value_colors=(INK,) * len(colors) + (PAGE_BG,),
    title_font_size=TITLE_FONT,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=BIG_FONT,
    value_label_font_size=SMALL_FONT,
    tooltip_font_size=36,
    stroke_width="inherit",  # let each series' stroke_style width reach its path
    stroke_width_hover="inherit",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    opacity="1",
    opacity_hover="1",
)

chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    style=style,
    title="mindmap-basic · python · pygal · anyplot.ai",
    margin=MARGIN,
    xrange=(-HALF_W, HALF_W),
    range=(-HALF_H, HALF_H),
    include_x_axis=False,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    allow_interruptions=True,
    print_values=True,
    print_labels=True,
    dots_size=0,
)
for title, points, width in series:
    chart.add(
        title, points, formatter=lambda _: "", stroke_style={"width": width, "linecap": "round", "linejoin": "round"}
    )

# The central topic: a pill in the neutral ink, its text in the page color, drawn above the branches
center_text_x = -text_width(labels[root], BIG_FONT) / 2
center_baseline = -BIG_FONT * 0.36
chart.add(
    labels[root],
    [
        (-pill_tip, 0.0),
        (pill_tip, 0.0),
        None,
        {"value": (center_text_x - BIG_FONT, center_baseline + BIG_FONT * 4 / 3), "formatter": lambda _: labels[root]},
    ],
    formatter=lambda _: "",
    stroke_style={"width": PILL_HEIGHT, "linecap": "round"},
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
