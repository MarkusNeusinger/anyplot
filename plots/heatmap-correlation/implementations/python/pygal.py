"""anyplot.ai
heatmap-correlation: Correlation Matrix Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-28
"""

import math
import os
import re
from itertools import pairwise

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Imprint diverging ramp for fields: red (negative) -> page color (zero) -> blue (positive)
DIV_FIELDS = [(0.0, "#AE3030"), (0.5, PAGE_BG), (1.0, "#4467A3")]
CORRELATION_RANGE = (-1.0, 1.0)  # fixed color range, so the midpoint is always zero
DARK_TEXT, LIGHT_TEXT = "#1A1A17", "#FAF8F1"  # cell values: whichever contrasts with the fill

# Columns: one column per variable, one row per observation
VARIABLES = [
    "Mol. Weight",
    "LogP",
    "TPSA",
    "H-Bond Donors",
    "H-Bond Acceptors",
    "Rotatable Bonds",
    "Aromatic Rings",
    "LogS",
]  # role: variable_
DESCRIPTOR = "Molecular Descriptors"  # axis title for the variables
CORRELATION = "Correlation"  # color bar title

# Data: replace this block with your own observations, e.g. df = pd.read_csv("descriptors.csv")
# 300 molecules described by 8 QSAR descriptors, drawn around a chemically plausible correlation structure
target = np.array(
    [
        [1.00, 0.45, 0.55, 0.25, 0.60, 0.70, 0.50, -0.55],
        [0.45, 1.00, -0.75, -0.50, -0.35, 0.20, 0.40, -0.80],
        [0.55, -0.75, 1.00, 0.80, 0.85, 0.15, -0.10, 0.50],
        [0.25, -0.50, 0.80, 1.00, 0.45, 0.10, -0.15, 0.40],
        [0.60, -0.35, 0.85, 0.45, 1.00, 0.25, 0.05, 0.35],
        [0.70, 0.20, 0.15, 0.10, 0.25, 1.00, -0.20, -0.15],
        [0.50, 0.40, -0.10, -0.15, 0.05, -0.20, 1.00, -0.35],
        [-0.55, -0.80, 0.50, 0.40, 0.35, -0.15, -0.35, 1.00],
    ]
)
eigenvalues, eigenvectors = np.linalg.eigh(target)  # clip the negative eigenvalues: a valid covariance
covariance = eigenvectors @ np.diag(np.clip(eigenvalues, 1e-3, None)) @ eigenvectors.T
covariance /= np.sqrt(np.outer(np.diag(covariance), np.diag(covariance)))  # back to unit diagonal
rng = np.random.default_rng(42)
df = pd.DataFrame(rng.multivariate_normal(np.zeros(len(VARIABLES)), covariance, size=300), columns=VARIABLES)

# Plot: pygal has no heatmap type, so a stacked bar holds one cell per column and row, colored by value
corr = df.corr()
names = [str(name) for name in corr.columns]
n = len(names)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"  # a missing value draws nothing
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def cell_color(value):
    """Diverging fill for a correlation value on the fixed -1..1 range."""
    lo, hi = CORRELATION_RANGE
    return ramp_color(DIV_FIELDS, (value - lo) / (hi - lo))


def is_dark(color):
    """True when a fill is dark enough to need light text."""
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return (r * 299 + g * 587 + b * 114) / 1000 < 140


# Each matrix row is two series (dark-text cells, light-text cells) so the value color can switch per cell
rows = list(reversed(range(n)))  # first variable on top
series = []
for i in rows:
    dark_text_cells, light_text_cells = [], []
    for j in range(n):
        value = corr.iloc[i, j]
        fill = cell_color(value)
        cell = {
            "value": 1,
            "color": fill,
            "formatter": lambda _, v=value: f"{v:.2f}",
            "label": f"{names[i]} / {names[j]}",
        }
        empty = {"value": 0, "color": fill, "formatter": lambda _: ""}
        light_text_cells.append(cell if is_dark(fill) else empty)
        dark_text_cells.append(empty if is_dark(fill) else cell)
    series.append((names[i], dark_text_cells, DARK_TEXT))
    series.append((names[i], light_text_cells, LIGHT_TEXT))

MARGIN_LEFT, MARGIN_RIGHT, MARGIN_TOP, MARGIN_BOTTOM = 20, 330, 20, 408
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    value_colors=tuple(color for _, _, color in series),
    opacity="1",
    opacity_hover="1",
    title_font_size=72,
    label_font_size=50,
    major_label_font_size=50,
    value_font_size=46,
    value_label_font_size=46,
    font_family="sans-serif",
    guide_stroke_color=PAGE_BG,
    major_guide_stroke_color=PAGE_BG,
)

chart = pygal.StackedBar(
    width=2400,
    height=2400,
    style=custom_style,
    title="heatmap-correlation · python · pygal · anyplot.ai",
    x_title=DESCRIPTOR,
    y_title=DESCRIPTOR,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    print_values=True,
    print_values_position="center",
    margin_left=MARGIN_LEFT,
    margin_right=MARGIN_RIGHT,
    margin_top=MARGIN_TOP,
    margin_bottom=MARGIN_BOTTOM,
    x_label_rotation=45,
    range=(0, n),
    include_x_axis=True,
    truncate_label=-1,
    spacing=0,
    rounded_bars=0,
)
chart.x_labels = names
chart.y_labels = [k + 0.5 for k in range(n)]
chart.value_formatter = lambda v: names[n - 1 - int(v)]  # y axis ticks only: cells carry their own formatter
for name, cells, _ in series:
    chart.add(name, cells)

# Color bar: fixed -1..1 range, drawn into the right margin of the finished SVG, aligned to the plot area
svg = chart.render(is_unicode=True)
plot_x, plot_y = (
    float(v) for v in re.search(r'<g transform="translate\(([\d.]+), ([\d.]+)\)" class="plot">', svg).groups()
)
plot_w, plot_h = (
    float(v) for v in re.findall(r'<rect x="0" y="0" width="([\d.]+)" height="([\d.]+)" class="background"', svg)[-1]
)
bar_x, bar_w = plot_x + plot_w + 110, 60
bar_h = plot_h * 0.84
bar_y = plot_y + plot_h * 0.08
segments = 60
parts = []
for k in range(segments):
    value = CORRELATION_RANGE[1] - (CORRELATION_RANGE[1] - CORRELATION_RANGE[0]) * k / (segments - 1)
    parts.append(
        f'<rect x="{bar_x}" y="{bar_y + k * bar_h / segments:.1f}" width="{bar_w}" '
        f'height="{bar_h / segments + 1:.1f}" fill="{cell_color(value)}"/>'
    )
parts.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="none" stroke="{INK_SOFT}"/>')
text_style = "font-family:sans-serif;"
for frac, tick in ((0.0, "+1.00"), (0.5, "0.00"), (1.0, "-1.00")):
    parts.append(
        f'<text x="{bar_x + bar_w + 18}" y="{bar_y + bar_h * frac + 15:.1f}" fill="{INK_SOFT}" '
        f'style="{text_style}font-size:44px">{tick}</text>'
    )
parts.append(
    f'<text x="{bar_x + bar_w / 2}" y="{bar_y - 40:.1f}" text-anchor="middle" fill="{INK}" '
    f'style="{text_style}font-size:48px;font-weight:bold">{CORRELATION}</text>'
)
svg = svg.replace("</svg>", "<g>" + "".join(parts) + "</g></svg>")

# Save
with open(f"plot-{THEME}.svg", "w", encoding="utf-8") as f:
    f.write(svg)
import cairosvg  # noqa: E402


cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=2400, output_height=2400)

html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>heatmap-correlation - pygal</title>
    <style>
        body {{ margin: 0; display: flex; justify-content: center; align-items: center; min-height: 100vh; background: {PAGE_BG}; }}
        .chart {{ max-width: 100%; height: auto; }}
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
