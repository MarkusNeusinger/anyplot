""" anyplot.ai
pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-25
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
DARK_INK = "#1A1A17"
LIGHT_INK = "#F0EFE8"

# Imprint palette: pie slices in canonical order, the merged slice takes the next position
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_BROKEN_OUT = 4  # how many of the smallest categories move from the pie into the bar
OTHER_LABEL = "Other"  # name of the merged slice
EXPLODE = 0.07  # pull-out of the merged slice, in pie radii


def luminance(hex_color):
    """WCAG relative luminance of a #RRGGBB colour."""
    rgb = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def shade(hex_color, amount):
    """Blend a hue toward white (amount < 0) or black (amount > 0)."""
    target = 0 if amount > 0 else 255
    share = abs(amount)
    return "#" + "".join(
        f"{round(int(hex_color[i : i + 2], 16) * (1 - share) + target * share):02X}" for i in (1, 3, 5)
    )


def ink_on(fill):
    """The ink of the two that contrasts more with the fill."""
    lum = luminance(fill)
    light_contrast = (luminance(LIGHT_INK) + 0.05) / (lum + 0.05)
    dark_contrast = (lum + 0.05) / (luminance(DARK_INK) + 0.05)
    return LIGHT_INK if light_contrast > dark_contrast else DARK_INK


def wedge(start, end, offset=0.0):
    """Closed polygon of a unit pie slice from angle start to end (radians, counter-clockwise)."""
    mid = (start + end) / 2
    cx, cy = offset * math.cos(mid), offset * math.sin(mid)
    arc = [(cx + math.cos(t), cy + math.sin(t)) for t in np.linspace(start, end, max(8, int((end - start) * 120)))]
    return [(cx, cy), *arc, (cx, cy)]


# Columns: set these to your table's column names
CATEGORY = "Spending category"  # role: category
VALUE = "Monthly spending (USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("household_budget.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Rent", "Groceries", "Utilities", "Hobbies", "Garden", "Pet care", "Home repairs", "Streaming"],
        VALUE: [1450, 620, 310, 240, 95, 70, 55, 30],
    }
)

# Plot: split the table into pie and bar parts by value
table = (
    df.dropna(subset=[CATEGORY, VALUE])
    .astype({CATEGORY: str, VALUE: float})
    .sort_values(VALUE, ascending=False, kind="stable")
    .reset_index(drop=True)
)
total = table[VALUE].sum()
# the pie keeps at most one slice fewer than the palette has colours, since the merged slice takes the next one
n_bar = min(max(N_BROKEN_OUT, len(table) - len(IMPRINT_PALETTE) + 1), len(table) - 1)
cutoff = table[VALUE].iloc[len(table) - n_bar]
in_bar = table[VALUE] <= cutoff
pie_part = table[~in_bar]
bar_part = table[in_bar]
other_share = bar_part[VALUE].sum() / total

# Geometry in data units: pie of radius 1 at the origin, merged slice centred on the +x direction
half_angle = math.pi * other_share
corner_top = (EXPLODE + math.cos(half_angle), math.sin(half_angle))
corner_bottom = (EXPLODE + math.cos(half_angle), -math.sin(half_angle))
bar_height = min(2.0, max(1.7, 2.3 * math.sin(half_angle)))
bar_left = 1.75
bar_width = 0.55
bar_right = bar_left + bar_width

# Canvas: compute the plot box so one data unit spans the same pixels on x and y
WIDTH, HEIGHT, MARGIN, SPACING = 3200, 1800, 70, 10
TITLE = "Household Monthly Spending · pie-breakout-bar · python · pygal · anyplot.ai"
TITLE_SIZE = round(66 * min(1.0, 67 / len(TITLE)))
NAME_SIZE, SHARE_SIZE = 46, 42
plot_w = WIDTH - 2 * MARGIN
plot_h = HEIGHT - 2 * MARGIN - (SPACING + TITLE_SIZE)
y_span = 2.2
px = plot_h / y_span  # pixels per data unit
x_span = plot_w / px

series = []  # (title, colour, points)

# Pie slices: the merged slice spans -half_angle..half_angle, the rest follow clockwise, largest first
angle = -half_angle
pie_labels = []
for i, row in enumerate(pie_part.itertuples(index=False)):
    share = row[1] / total
    span = 2 * math.pi * share
    series.append((row[0], IMPRINT_PALETTE[i], wedge(angle - span, angle)))
    pie_labels.append((row[0], share, angle - span / 2, 0.62 if span > 0.7 else 0.74, IMPRINT_PALETTE[i]))
    angle -= span
other_color = IMPRINT_PALETTE[len(pie_part)]
series.append((OTHER_LABEL, other_color, wedge(-half_angle, half_angle, EXPLODE)))
pie_labels.append((OTHER_LABEL, other_share, 0.0, 0.62 + EXPLODE, other_color))

# Bar segments: largest on top, shades of the merged slice's colour, heights proportional to value
bar_values = bar_part[VALUE].to_numpy()
amounts = np.linspace(0.3, -0.4, len(bar_part)) if len(bar_part) > 1 else np.array([0.0])
seg_top = bar_height / 2
segments = []
for (name, value), amount in zip(bar_part[[CATEGORY, VALUE]].itertuples(index=False), amounts, strict=True):
    seg_h = bar_height * value / bar_values.sum()
    bottom = seg_top - seg_h
    fill = shade(other_color, amount)
    start = (bar_left, min(max(0.0, bottom), seg_top))  # pygal closes the fill through y = 0
    rect = [start, (bar_left, bottom), (bar_right, bottom), (bar_right, seg_top), (bar_left, seg_top), start]
    series.append((name, fill, rect))
    segments.append((name, value / total, bottom, seg_top, fill))
    seg_top = bottom

# Thin page-coloured separators between slices and segments
separators = []
angle = -half_angle
for row in pie_part.itertuples(index=False):
    separators += [(0, 0), (math.cos(angle), math.sin(angle)), None]
    angle -= 2 * math.pi * row[1] / total
separators += [(0, 0), (math.cos(angle), math.sin(angle)), None]
for _, _, bottom, _, _ in segments[:-1]:
    separators += [(bar_left, bottom), (bar_right, bottom), None]
separators += [(bar_left, -bar_height / 2), (bar_left, bar_height / 2)]  # hides the seam of pygal's fill closure

# Connector lines from the merged slice's rim corners to the bar's near corners
connectors = [corner_top, (bar_left, bar_height / 2), None, corner_bottom, (bar_left, -bar_height / 2)]

# Labels: name above, share below; pygal prints them at an offset from an invisible dot
dx, dy = -SHARE_SIZE / px, 1.33 * SHARE_SIZE / px
inside_labels = {DARK_INK: [], LIGHT_INK: []}
outside_labels = []
leaders = []
for name, share, mid, radius, fill in pie_labels:
    x, y = radius * math.cos(mid), radius * math.sin(mid)
    inside_labels[ink_on(fill)].append(
        {"value": (x + dx, y + dy), "label": name, "formatter": lambda _, s=share: f"{s:.1%}"}
    )
outside_y = math.inf
for name, share, bottom, top, fill in segments:
    y = (top + bottom) / 2
    if (top - bottom) * px >= 2.4 * NAME_SIZE:
        x = (bar_left + bar_right) / 2
        inside_labels[ink_on(fill)].append(
            {"value": (x + dx, y + dy), "label": name, "formatter": lambda _, s=share: f"{s:.1%}"}
        )
    else:
        label_y = min(y, outside_y - 2.3 * NAME_SIZE / px)
        outside_y = label_y
        x = bar_right + 0.14
        leaders += [(bar_right + 0.02, y), (x - 0.03, label_y), None]
        outside_labels.append(
            {"value": (x + dx, label_y + dy), "label": name, "formatter": lambda _, s=share: f"{s:.1%}"}
        )

# Chart: centre the content horizontally, with room for outside labels when there are any
content_right = bar_right + (0.55 if outside_labels else 0.05)
x_min = -1.05 - (x_span - (content_right + 1.05)) / 2
chart_colors = [color for _, color, _ in series] + [PAGE_BG, INK_MUTED, INK_MUTED, DARK_INK, LIGHT_INK, INK]
text_colors = [None] * (len(series) + 3) + [DARK_INK, LIGHT_INK, INK]
outside_index = len(chart_colors) - 1
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(chart_colors),
    value_colors=tuple(text_colors),
    opacity="1",
    opacity_hover="0.85",
    title_font_size=TITLE_SIZE,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=SHARE_SIZE,
    value_label_font_size=NAME_SIZE,
    tooltip_font_size=36,
    stroke_width=2.5,
)
chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    style=custom_style,
    title=TITLE,
    margin=MARGIN,
    spacing=SPACING,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(x_min, x_min + x_span),
    range=(-y_span / 2, y_span / 2),
    print_values=True,
    print_labels=True,
    allow_interruptions=True,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.text-overlay text { text-anchor: middle; font-weight: 500; }",
        "inline:.axis .line { stroke: none; }",
        f"inline:.text-overlay .serie-{outside_index} text {{ text-anchor: start; }}",
    ],
)
for title, _, points in series:
    chart.add(title, points, fill=True, show_dots=False, stroke_style={"width": 0}, print_values=False)
chart.add("separators", separators, show_dots=False, stroke_style={"width": 6}, print_values=False)
chart.add("connectors", connectors, show_dots=False, stroke_style={"width": 4}, print_values=False)
chart.add("leaders", leaders, show_dots=False, stroke_style={"width": 3}, print_values=False)
for points in [*inside_labels.values(), outside_labels]:
    chart.add("labels", points, stroke=False, dots_size=0)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
