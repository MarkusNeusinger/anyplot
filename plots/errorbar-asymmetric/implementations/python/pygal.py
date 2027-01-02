""" anyplot.ai
errorbar-asymmetric: Asymmetric Error Bars Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-02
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

# Imprint palette: a single series uses position 1
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
CAP_HALF_WIDTH = 0.3  # half the cap length, in category-slot units
TICK_SIZE = 44  # tick labels and the hover box (css below) share one size
BOUNDS_NAME = "10th-90th percentile"
BOUNDS_LABEL = f"Median ({BOUNDS_NAME})"
UNIT = "MPa"

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: x
STRENGTH = "Tensile Strength (MPa)"  # role: y
ERROR_LOWER = "Lower error (MPa)"  # role: error_lower
ERROR_UPPER = "Upper error (MPa)"  # role: error_upper

# Data: replace this block with your own table, for example df = pd.read_csv("strength.csv")
df = pd.DataFrame(
    {
        MATERIAL: ["Steel", "Aluminum", "Titanium", "Copper", "Brass", "Bronze"],
        STRENGTH: [450, 150, 450, 220, 330, 240],
        ERROR_LOWER: [35, 12, 20, 25, 20, 18],
        ERROR_UPPER: [20, 28, 50, 15, 45, 30],
    }
)

# Plot
n = len(df)
low = df[STRENGTH] - df[ERROR_LOWER]
high = df[STRENGTH] + df[ERROR_UPPER]
span = high.max() - low.min()

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(BRAND,) * (1 + 3 * n),  # one color for the points, bars and caps
    title_font_size=66,
    label_font_size=TICK_SIZE,
    major_label_font_size=TICK_SIZE,
    legend_font_size=TICK_SIZE,
    value_font_size=36,
    stroke_width=9,
    stroke_opacity="1",
    opacity="1",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.guides path, .guides line { stroke-width: 1.5px !important; stroke-opacity: 0.5 !important; }",
        "inline:.series .line { stroke-width: 9px !important; }",
        "inline:.tooltip text { font-size: 44px !important; }",
        "inline:.legends { pointer-events: none !important; }",
        "inline:.legends .legend rect { rx: 16px; ry: 16px; }",
    ],
    title="errorbar-asymmetric · python · pygal · anyplot.ai",
    x_title=MATERIAL,
    y_title=STRENGTH,
    show_legend=True,
    legend_at_bottom=True,
    legend_box_size=32,
    show_y_guides=True,
    show_x_guides=False,
    print_values=False,
    tooltip_fancy_mode=False,
    margin=40,
    stroke=True,
    dots_size=12,
    range=(float(low.min() - 0.1 * span), float(high.max() + 0.1 * span)),
    xrange=(0, n + 1),
    x_labels=[{"label": m, "value": i + 1} for i, m in enumerate(df[MATERIAL])],
    truncate_legend=-1,
    truncate_label=-1,
)

# Central values: markers only; the hover box reads name, median, bounds
hover = [
    f"Median: {m:.0f} {UNIT}\n{BOUNDS_NAME}: {lo:.0f} to {hi:.0f} {UNIT}"
    for m, lo, hi in zip(df[STRENGTH], low, high, strict=True)
]
points = [
    {"value": (i + 1, float(v)), "label": name}
    for i, (name, v) in enumerate(zip(df[MATERIAL], df[STRENGTH], strict=True))
]
chart.add(BOUNDS_LABEL, points, stroke=False, dots_size=16, formatter=lambda p: hover[int(p[0]) - 1])

# Error bars and caps: unnamed line series, kept out of the legend
for i in range(n):
    x = i + 1
    chart.add(None, [(x, float(low[i])), (x, float(high[i]))], show_dots=False)
    for y in (low[i], high[i]):
        chart.add(None, [(x - CAP_HALF_WIDTH, float(y)), (x + CAP_HALF_WIDTH, float(y))], show_dots=False)

chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
