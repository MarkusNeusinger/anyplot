"""anyplot.ai
bar-3d-categorical: 3D Bar Chart for Categorical Comparison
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BAR_INK = "#1A1A17"  # value text sits on the light lids in both themes

# Imprint palette: all eight positions, one per treatment in order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
VARIETY = "Crop variety"  # role: x_category
TREATMENT = "Fertilizer treatment"  # role: y_category
YIELD = "Yield (kg / hectare)"  # role: value

# Data: crop yield across five wheat varieties and four fertilizer treatments
varieties = ["Aster", "Borealis", "Crocus", "Delphi", "Ember"]
yields = {
    "Control": [2850, 3120, 2640, 3380, 2970],
    "Nitrogen+": [3540, 3820, 3290, 4050, 3650],
    "Phosphorus+": [3180, 3460, 2980, 3720, 3310],
    "NPK Blend": [3920, 4210, 3680, 4480, 4020],
}
df = pd.DataFrame(
    [
        {VARIETY: variety, TREATMENT: treatment, YIELD: value}
        for treatment, values in yields.items()
        for variety, value in zip(varieties, values, strict=True)
    ]
)

# Plot
# View: azimuth 45 degrees, elevation 30 degrees; x_category runs along the right edge, y_category along the left
AZIMUTH, ELEVATION = math.radians(45), math.radians(30)
GAP = 0.15  # free margin around each bar inside its grid cell
PLOT_W, PLOT_H = 3120, 1657  # pixel size of pygal's plot box, measured from the render
FONT = 44  # names and tick labels
VALUE_FONT = 40  # numbers on the lids
ROW_SHADE = (0.32, 0.0, -0.34)  # lid, left face, right face: lighter, base, darker tone of the treatment color

x_names = list(dict.fromkeys(df[VARIETY]))
y_names = list(dict.fromkeys(df[TREATMENT]))
table = df.pivot_table(index=VARIETY, columns=TREATMENT, values=YIELD, sort=False).reindex(index=x_names)
value_max = df[YIELD].max()
tick_step = 10 ** math.floor(math.log10(value_max))
axis_top = math.ceil(value_max / tick_step) * tick_step
z_scale = 1.6 / axis_top  # height of the value axis in grid cells (its full length is axis_top)


def project(u, v, z):
    """Screen position (in grid cells) of a point u, v on the base plane at height z (in grid cells)."""
    return ((u - v) * math.cos(AZIMUTH), (u + v) * math.sin(AZIMUTH) * math.sin(ELEVATION) + z * math.cos(ELEVATION))


def tone(color, amount):
    """The hex color lightened toward white (amount > 0) or darkened toward black (amount < 0)."""
    target = 255 if amount > 0 else 0
    channels = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(c + (target - c) * abs(amount)):02X}" for c in channels)


def inside(point, polygon):
    """True when the point lies inside the polygon (ray casting)."""
    px, py = point
    hit = False
    for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1], strict=True):
        if (y0 > py) != (y1 > py) and px < x0 + (py - y0) / (y1 - y0) * (x1 - x0):
            hit = not hit
    return hit


# Geometry of every bar, farthest first so that nearer bars paint over it
bars = []
for i, x_name in enumerate(x_names):
    for j, y_name in enumerate(y_names):
        u0, u1, v0, v1 = i + GAP, i + 1 - GAP, j + GAP, j + 1 - GAP
        z = table.loc[x_name, y_name] * z_scale
        bars.append(
            {
                "i": i,
                "j": j,
                "x": x_name,
                "y": y_name,
                "value": table.loc[x_name, y_name],
                "lid": [project(u0, v0, z), project(u1, v0, z), project(u1, v1, z), project(u0, v1, z)],
                "left": [project(u0, v0, 0), project(u0, v1, 0), project(u0, v1, z), project(u0, v0, z)],
                "right": [project(u0, v0, 0), project(u1, v0, 0), project(u1, v0, z), project(u0, v0, z)],
            }
        )
bars.sort(key=lambda b: -(b["i"] + b["j"]))
for n, bar in enumerate(bars):
    centre = tuple(sum(p[k] for p in bar["lid"]) / 4 for k in (0, 1))
    covering = [
        face
        for other in bars[n + 1 :]
        for face in (other["lid"], other["left"], other["right"])
        if inside(centre, face)
    ]
    bar["centre"], bar["shown"] = centre, not covering

# Screen extent in grid cells: the left corner of the base plane, the right corner and the tallest point
n_x, n_y = len(x_names), len(y_names)
left_x, axis_y0 = project(0, n_y, 0)
right_x = project(n_x, 0, 0)[0]
top_y = max(max(p[1] for p in bar["lid"]) for bar in bars)
top_y = max(top_y, axis_y0 + axis_top * z_scale * math.cos(ELEVATION)) + 0.1
bottom_y = -0.75
unit = min(PLOT_W / (right_x - left_x + 1.0), PLOT_H / (top_y - bottom_y))  # pixels per grid cell
x_min = (left_x + right_x) / 2 - PLOT_W / unit / 2
y_min = bottom_y + ((top_y - bottom_y) - PLOT_H / unit) / 2


def px(pixels):
    """A length in pixels as a length in grid cells."""
    return pixels / unit


def label_dot(text, x, y, align=0.0):
    """An invisible dot whose printed label sits at x, y; align 0 starts the text there, 0.5 centers it, 1 ends it.
    pygal prints a label right of and below its dot, in a monospace font."""
    width = 0.6 * FONT * len(text)
    return {
        "value": (x - px(VALUE_FONT + align * width), y + px(VALUE_FONT * 4 / 3 - FONT * 0.35)),
        "label": text,
        "node": {"r": 0, "opacity": 0},
    }


series, colors, value_colors = [], [], []


def add_shape(title, points, color, kind, ink=INK):
    """Queue one series of kind 'line', 'face', 'lid' or 'text' with its color and the color of its printed text."""
    series.append((title, points, kind))
    colors.append(color)
    value_colors.append(ink)


# Base plane grid, drawn first so that everything else stands on it
grid_lines = []
for a in range(n_x + 1):
    grid_lines += [project(a, 0, 0), project(a, n_y, 0), (None, None)]
for b in range(n_y + 1):
    grid_lines += [project(0, b, 0), project(n_x, b, 0), (None, None)]
add_shape("Base plane", grid_lines, INK_MUTED, "line")

# Value axis at the left corner with ticks every tick_step
axis = [(left_x, axis_y0), (left_x, axis_y0 + axis_top * z_scale * math.cos(ELEVATION))]
ticks = list(range(0, int(axis_top) + 1, int(tick_step)))
tick_marks = []
for t in ticks:
    y = axis_y0 + t * z_scale * math.cos(ELEVATION)
    tick_marks += [(left_x - px(16), y), (left_x, y), (None, None)]
add_shape("Yield axis", axis + [(None, None)] + tick_marks, INK, "line")

# Bars: two side faces and a lid in three tones of the treatment color
for bar in bars:
    base = IMPRINT_PALETTE[y_names.index(bar["y"])]
    for face, shade in zip(("lid", "left", "right"), ROW_SHADE, strict=True):
        points = bar[face] + [bar[face][0]]
        if face == "lid":
            cx, cy = bar["centre"]
            points = [
                {
                    "value": (cx, cy),
                    "formatter": lambda _, v=bar["value"], b=bar: f"{b['x']} · {b['y']}: {v:,.0f} kg / hectare",
                    "node": {"r": 55, "opacity": 0},
                }
            ] + points
        add_shape(bar["y"], points, tone(base, shade), "lid" if face == "lid" else "face")

# Names and axis titles: varieties along the right front edge, treatments along the left front edge
variety_labels = [label_dot(name, *project(i + 0.5, -0.3, 0), 0.5) for i, name in enumerate(x_names)]
variety_labels.append(label_dot(VARIETY, *project(n_x / 2, -1.3, 0), 0.5))
add_shape("Varieties", variety_labels, INK, "text")
treatment_labels = [label_dot(name, *project(-0.3, j + 0.5, 0), 1) for j, name in enumerate(y_names)]
add_shape("Treatments", treatment_labels, INK, "text")
treatment_title = [label_dot(TREATMENT, *project(-1.3, n_y / 2, 0), 1)]
add_shape("Treatment title", treatment_title, INK, "text")

# Value axis tick labels and title
axis_labels = [label_dot(f"{t:,}", left_x - px(34), axis_y0 + t * z_scale * math.cos(ELEVATION), 1) for t in ticks]
axis_labels.append(label_dot(YIELD, left_x - px(20), axis_y0 + axis_top * z_scale * math.cos(ELEVATION) + px(90), 1))
add_shape("Yield axis labels", axis_labels, INK, "text")

# The value of each bar on its lid, left out where a nearer bar covers the lid's center
lid_values = [label_dot(f"{bar['value']:,.0f}", *bar["centre"], 0.5) for bar in bars if bar["shown"]]
add_shape("Lid values", lid_values, BAR_INK, "text", ink=BAR_INK)

title = "Crop Yield by Variety & Treatment · bar-3d-categorical · python · pygal · anyplot.ai"
title_size = round(66 * min(1.0, 67 / len(title)))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(colors),
    value_colors=tuple(value_colors),
    opacity="1",
    stroke_opacity="1",
    title_font_size=title_size,
    label_font_size=FONT,
    major_label_font_size=FONT,
    legend_font_size=FONT,
    value_font_size=VALUE_FONT,
    value_label_font_size=FONT,
    stroke_width=2.5,
)

chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=title,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(x_min, x_min + PLOT_W / unit),
    range=(y_min, y_min + PLOT_H / unit),
    print_labels=True,
    margin=40,
)
chart._fill = lambda values: values
for name, points, kind in series:
    if kind == "line":
        chart.add(name, points, fill=False, show_dots=False, allow_interruptions=True)
    elif kind == "text":
        chart.add(name, points, show_dots=True, stroke=False)
    else:
        chart.add(name, points, fill=True, show_dots=kind == "lid", stroke_style={"width": 0})

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
