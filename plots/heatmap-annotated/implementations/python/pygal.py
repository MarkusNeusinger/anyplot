"""anyplot.ai
heatmap-annotated: Annotated Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-27
"""

import math
import os
import re
from itertools import pairwise

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Imprint diverging ramp for fields (colored cells): red, the page color at the midpoint, blue
DIV_FIELDS = [(0.0, "#AE3030"), (0.5, PAGE_BG), (1.0, "#4467A3")]
DARK_TEXT = "#1A1A17"  # annotation on pale cells
LIGHT_TEXT = "#FAF8F1"  # annotation on dark cells

# Columns: set these to your table's labels, one column per variable
REVENUE = "Revenue"
MARKETING = "Marketing"
RND_SPEND = "R&D Spend"
CUSTOMERS = "Customers"
SATISFACTION = "Satisfaction"
RETENTION = "Retention"
X_LABELS = [REVENUE, MARKETING, RND_SPEND, CUSTOMERS, SATISFACTION, RETENTION]  # role: x
Y_LABELS = X_LABELS  # role: y
VALUE = "Correlation"  # role: value

# Data: replace this block with your own table of observations, for example df = pd.read_csv("quarters.csv")
# 200 simulated company quarters that share three causes (market growth, R&D effort, service quality);
# R&D effort draws budget from marketing and briefly disrupts satisfaction, hence the mild negative values.
rng = np.random.default_rng(84)
loadings = np.array(
    [
        [0.96, 0.14, 0.00],  # revenue
        [0.89, -0.20, 0.00],  # marketing
        [0.00, 0.97, 0.00],  # R&D spend
        [0.79, 0.15, 0.55],  # customers
        [0.65, -0.09, 0.58],  # satisfaction
        [0.73, 0.15, 0.51],  # retention
    ]
)
causes = rng.standard_normal((200, 3))
noise = rng.standard_normal((200, 6)) * np.sqrt(1 - (loadings**2).sum(axis=1))
df = pd.DataFrame(causes @ loadings.T + noise, columns=X_LABELS)


# Plot: reads only df and the constants above
def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"  # a missing value draws nothing, never the low end
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


corr = df.corr()
names = [str(c) for c in corr.columns]
n = len(names)
# The scale is the full correlation domain -1..1, wider only if the values ask for it
span = max(1.0, float(np.nanmax(np.abs(corr.to_numpy()))))
tick_step = 0.5 if span <= 1 else 0.5 * math.ceil(span)


def cell_text_color(color):
    """Dark text on pale cells, light text on deep ones."""
    if not color.startswith("#"):
        return DARK_TEXT  # a missing cell has no text to contrast
    red, green, blue = (int(color[k : k + 2], 16) for k in (1, 3, 5))
    return LIGHT_TEXT if (red * 299 + green * 587 + blue * 114) / 1000 < 140 else DARK_TEXT


# One stacked bar per row of the matrix; a row is split into a series per text color so the
# printed value switches with its cell
chart_style_colors = []
value_colors = []
rows = []  # (series name, values) from the bottom row up
for r in reversed(range(n)):
    cells = []
    for c in range(n):
        v = float(corr.iat[r, c])
        color = ramp_color(DIV_FIELDS, (v / span + 1) / 2)
        cells.append((v, color, cell_text_color(color)))
    for text_color in (DARK_TEXT, LIGHT_TEXT):
        values = [
            {"value": 1, "color": color, "label": f"{names[r]} × {names[c]}", "formatter": lambda _, v=v: f"{v:.2f}"}
            if text == text_color
            else {"value": 0, "color": "transparent", "formatter": lambda _: ""}
            for c, (v, color, text) in enumerate(cells)
        ]
        rows.append((f"{names[r]} ({'dark' if text_color == DARK_TEXT else 'light'} text)", values))
        value_colors.append(text_color)
        chart_style_colors.append(IMPRINT_PALETTE[0])

# Style
title = "heatmap-annotated · python · pygal · anyplot.ai"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(chart_style_colors),
    value_colors=tuple(value_colors),
    title_font_size=72,
    label_font_size=40,
    major_label_font_size=40,
    value_font_size=56,
    font_family="sans-serif",
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
)

chart = pygal.StackedBar(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    show_legend=False,
    print_values=True,
    print_values_position="center",
    truncate_label=-1,
    show_y_guides=False,
    show_x_guides=False,
    range=(0, n),
    margin_left=60,
    margin_right=430,
    margin_top=40,
    margin_bottom=40,
    spacing=40,
    rounded_bars=4,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 26px); font-weight: 600; }",
        "inline:.axis.y text { transform: translate(-14px, 0); font-weight: 600; }",
        f"inline:.bar {{ stroke: {PAGE_BG}; stroke-width: 6px; }}",
        "inline:.bar[height='0'] { stroke-width: 0; }",
        "inline:.text-overlay text.value { font-weight: bold; }",
    ],
)
chart.x_labels = names
chart.y_labels = [{"value": i + 0.5, "label": name} for i, name in enumerate(reversed(names))]
chart.y_labels_major = []
for series_name, values in rows:
    chart.add(series_name, values)

# Color bar beside the grid: a gradient on the same scale, labelled at round values
svg = chart.render(is_unicode=True)
plot_x, plot_y = (float(v) for v in re.search(r'translate\(([\d.]+), ([\d.]+)\)" class="plot"', svg).groups())
plot_w, plot_h = (
    float(v)
    for v in re.search(
        r'<rect x="0" y="0" width="([\d.]+)" height="([\d.]+)" class="background"', svg.split('class="plot"', 1)[1]
    ).groups()
)
bar_x = plot_x + plot_w + 90
bar_top, bar_bottom = plot_y + 90, plot_y + plot_h - 90
bar_width = 60
ticks = np.arange(-span, span + 1e-9, tick_step)
stops = "".join(f'<stop offset="{k / 40:.4f}" stop-color="{ramp_color(DIV_FIELDS, 1 - k / 40)}"/>' for k in range(41))
colorbar = (
    f'<defs><linearGradient id="cb" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient></defs>'
    f'<rect x="{bar_x}" y="{bar_top}" width="{bar_width}" height="{bar_bottom - bar_top}" fill="url(#cb)" '
    f'stroke="{INK}" stroke-width="2"/>'
    f'<text x="{bar_x + bar_width / 2}" y="{bar_top - 40}" text-anchor="middle" fill="{INK}" '
    f'style="font-size:48px;font-weight:bold;font-family:sans-serif">{VALUE}</text>'
)
for tick in ticks:
    y = bar_bottom - (tick / span + 1) / 2 * (bar_bottom - bar_top)
    colorbar += (
        f'<line x1="{bar_x + bar_width}" x2="{bar_x + bar_width + 14}" y1="{y}" y2="{y}" stroke="{INK}" '
        f'stroke-width="2"/>'
        f'<text x="{bar_x + bar_width + 24}" y="{y + 16}" fill="{INK}" '
        f'style="font-size:44px;font-family:sans-serif">{tick:.2f}</text>'
    )
svg = svg.replace("</svg>", f"{colorbar}</svg>")

# Save
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=2400, output_height=2400)
html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{title}</title>
    <style>
        body {{ margin: 0; display: flex; justify-content: center; align-items: center; min-height: 100vh; background: {PAGE_BG}; }}
        .chart {{ width: 100%; max-width: 100vh; margin: 0; }}
        .chart svg {{ width: 100%; height: auto; display: block; }}
    </style>
</head>
<body>
    <figure class="chart">
        {svg}
    </figure>
</body>
</html>
"""
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(html_content)
