"""anyplot.ai
bar-3d-categorical: 3D Bar Chart for Categorical Comparison
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Created: 2026-05-15
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
TITLE = "Crop Yield by Variety & Treatment"
BAR_FILL = 0.62  # share of a grid cell a bar covers (the rest is the gap between bars)
SKEW_X = 0.5  # oblique view: sideways shift of the picture per grid row going back
SKEW_Y = 0.15  # oblique view: upward shift per grid row going back, as a share of the tallest bar
SLICES = 16  # thin strokes that paint one slanted bar face

VARIETY = "Crop Variety"  # role: x_category
TREATMENT = "Fertilizer Treatment"  # role: y_category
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
    [(v, t, y) for t, ys in yields.items() for v, y in zip(varieties, ys, strict=True)],
    columns=[VARIETY, TREATMENT, YIELD],
)

# Plot
table = df.pivot_table(index=TREATMENT, columns=VARIETY, values=YIELD, sort=False)
rows, cols = table.index.tolist(), table.columns.tolist()
top = float(df[YIELD].astype(float).max())
rise = SKEW_Y * top
gap = (1 - BAR_FILL) / 2
# Pixels per data unit on the 3200 x 1800 canvas, to give the strokes their thickness
px_x = 2650 / (len(cols) + SKEW_X * len(rows) + 0.6)
px_y = 1010 / (top * 1.02 + rise * len(rows))


def mix(hex_color, target, share):
    """Blend a hex color toward a target channel value (255 lightens, 0 darkens)."""
    channels = [int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c + (target - c) * share):02X}" for c in channels)


def project(x, depth, z):
    """Oblique projection of a point: x along the varieties, depth along the treatments, z up."""
    return x + SKEW_X * depth, z + rise * depth


def strokes(lines):
    """Join (start, end) line segments into one point list, separated by None."""
    points = []
    for start, end in lines:
        points += [start, end, (None, None)]
    return points


chart_colors, drawing = [], []
# Floor grid first: thin lines on the base plane, so the bars stand on their cells
floor = [(project(0, d, 0), project(len(cols), d, 0)) for d in range(len(rows) + 1)]
floor += [(project(x, 0, 0), project(x, len(rows), 0)) for x in range(len(cols) + 1)]
chart_colors.append(INK_MUTED)
drawing.append((None, strokes(floor), {"width": 2.5, "linecap": "butt", "linejoin": "miter"}))

# Bars, farthest row first so nearer bars paint over them
for depth in reversed(range(len(rows))):
    base = IMPRINT[depth % len(IMPRINT)]
    d0, d1 = depth + gap, depth + 1 - gap
    for i, col in enumerate(cols):
        value = float(table.iloc[depth, i])
        if pd.isna(value):
            continue
        x0, x1 = i + gap, i + 1 - gap
        label = f"{rows[depth]} · {col}: {value:,.0f}"
        # Right face: vertical strokes sliding back along the depth axis
        side = [
            (project(x1, d0 + (d1 - d0) * k / SLICES, 0), project(x1, d0 + (d1 - d0) * k / SLICES, value))
            for k in range(SLICES + 1)
        ]
        side_w = max(2.0, 1.15 * (d1 - d0) * SKEW_X * px_x / SLICES)
        chart_colors.append(mix(base, 0, 0.28))
        drawing.append((None, strokes(side), {"width": side_w, "linecap": "butt", "linejoin": "miter"}))
        # Top face: horizontal strokes sliding back along the depth axis
        lid = [
            (project(x0, d0 + (d1 - d0) * k / SLICES, value), project(x1, d0 + (d1 - d0) * k / SLICES, value))
            for k in range(SLICES + 1)
        ]
        lid_w = max(2.0, 1.15 * (d1 - d0) * rise * px_y / SLICES)
        chart_colors.append(mix(base, 255, 0.3))
        drawing.append((None, strokes(lid), {"width": lid_w, "linecap": "butt", "linejoin": "miter"}))
        # Front face: one thick vertical stroke, the legend entry for the row is its first bar
        front = [project((x0 + x1) / 2, d0, 0), {"value": project((x0 + x1) / 2, d0, value), "label": label}]
        chart_colors.append(base)
        title = rows[depth] if i == 0 else None
        drawing.append((title, front, {"width": (x1 - x0) * px_x, "linecap": "butt", "linejoin": "miter"}))

# Row names on the base plane, beside the right end of each row
for depth, row in enumerate(rows):
    anchor = project(len(cols) + 0.12, depth + 0.5, 0)
    chart_colors.append(INK)
    drawing.append((None, [{"value": anchor, "label": row}], {"width": 0.1}))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(chart_colors),
    title_font_size=52,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=40,
    stroke_opacity="1",
    stroke_opacity_hover="1",
    opacity="1",
    opacity_hover="1",
)

# pygal sets one stroke width for every series, so each series gets its own through a CSS rule
rules = "".join(
    f".serie-{n} .line{{stroke-width:{stroke['width']:.1f}px !important;stroke-linecap:butt !important;"
    f"stroke-opacity:1 !important}}"
    for n, (_, _, stroke) in enumerate(drawing)
)
rules += f".text-overlay text.label{{font-size:44px !important;fill:{INK} !important}}"

tick = 1000
chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title=f"{TITLE} · bar-3d-categorical · python · pygal · anyplot.ai",
    x_title=VARIETY,
    y_title=YIELD,
    show_legend=True,
    show_y_guides=True,
    show_x_guides=False,
    show_dots=False,
    print_labels=True,
    print_values=False,
    legend_box_size=36,
    range=(0, top * 1.02 + rise * len(rows)),
    xrange=(0, len(cols) + SKEW_X * len(rows) + 0.6),
    x_labels=[{"value": i + 0.5, "label": col} for i, col in enumerate(cols)],
    y_labels=list(range(0, int(top) + tick, tick)),
    truncate_label=-1,
    margin=60,
    include_x_axis=True,
    css=["file://style.css", "file://graph.css", f"inline:{rules}"],
)

for title, points, stroke in drawing:
    # Only the row-name points draw a dot, because pygal prints a label beside a dot
    chart.add(title, points, show_dots=stroke["width"] < 1, dots_size=0.1)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
