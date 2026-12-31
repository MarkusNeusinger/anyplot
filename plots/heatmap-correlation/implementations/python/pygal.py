"""anyplot.ai
heatmap-correlation: Correlation Matrix Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-28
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
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint diverging ramp for fields: red (negative) -> page color (zero) -> blue (positive)
DIV_FIELDS = [(0.0, "#AE3030"), (0.5, PAGE_BG), (1.0, "#4467A3")]
CORRELATION_RANGE = (-1.0, 1.0)  # fixed color range, so the midpoint is always zero

# Constants
# Columns: one column per molecular descriptor, one row per molecule
DESCRIPTORS = [  # role: variable_
    "Mol. Weight",
    "LogP",
    "TPSA",
    "H-Bond Donors",
    "H-Bond Acceptors",
    "Rotatable Bonds",
    "Aromatic Rings",
    "LogS",
]
N_MOLECULES = 300

AXIS_TITLE = "Molecular Descriptors"
BAR_TITLE = "Correlation"

# Data: replace this block with your own observations, one row per molecule and one column per variable
# 300 invented drug-like molecules (cheminformatics QSAR feature set). The target correlations are a valid
# (positive definite) matrix, imposed exactly on standard-normal draws, then each descriptor is put on its own scale.
target = np.eye(8)
for a, b, r in [
    (0, 1, 0.30), (0, 2, 0.35), (0, 3, 0.25), (0, 4, 0.45), (0, 5, 0.65), (0, 6, 0.40), (0, 7, -0.45),
    (1, 2, -0.45), (1, 3, -0.30), (1, 4, -0.25), (1, 5, 0.15), (1, 6, 0.35), (1, 7, -0.80),
    (2, 3, 0.75), (2, 4, 0.85), (2, 5, 0.15), (2, 6, -0.10), (2, 7, 0.30),
    (3, 4, 0.55), (3, 5, 0.10), (3, 6, -0.15), (3, 7, 0.25),
    (4, 5, 0.20), (4, 6, 0.05), (4, 7, 0.25),
    (5, 6, -0.20), (5, 7, -0.10),
    (6, 7, -0.30),
]:  # fmt: skip
    target[a, b] = target[b, a] = r
rng = np.random.default_rng(42)
draws = rng.standard_normal((N_MOLECULES, len(DESCRIPTORS)))
draws = (draws - draws.mean(axis=0)) @ np.linalg.inv(np.linalg.cholesky(np.cov(draws.T))).T
scores = draws @ np.linalg.cholesky(target).T
centers = np.array([380.0, 2.8, 85.0, 2.0, 5.0, 6.0, 2.5, -3.5])
spreads = np.array([85.0, 1.3, 30.0, 1.1, 2.0, 3.0, 1.2, 1.4])
df = pd.DataFrame(centers + scores * spreads, columns=DESCRIPTORS)

# Plot: pygal draws one stacked-bar series per cell, so each cell keeps its own color, value and tooltip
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


def text_color_on(bg_color):
    """Dark or light text, whichever contrasts with the fill."""
    if bg_color == "none":
        return INK
    r, g, b = (int(bg_color[i : i + 2], 16) for i in (1, 3, 5))
    return "#FAF8F1" if (r * 299 + g * 587 + b * 114) / 1000 < 140 else "#1A1A17"


# Stack order is bottom to top, so the last descriptor is added first and the first one ends on top
cells = [(i, j) for i in reversed(range(n)) for j in range(n)]
fills = [cell_color(corr.iat[i, j]) for i, j in cells]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(fills),
    value_colors=tuple(text_color_on(fill) for fill in fills),
    opacity="1",
    opacity_hover="1",
    title_font_size=72,
    label_font_size=50,
    major_label_font_size=50,
    value_font_size=42,
    legend_font_size=44,
    font_family="sans-serif",
)

chart = pygal.StackedBar(
    width=2400,
    height=2400,
    style=custom_style,
    title="heatmap-correlation · python · pygal · anyplot.ai",
    x_title=AXIS_TITLE,
    y_title=AXIS_TITLE,
    x_labels=names,
    x_label_rotation=45,
    y_labels=[{"value": k + 0.5, "label": name} for k, name in enumerate(reversed(names))],
    range=(0, n),
    show_legend=False,
    show_y_guides=False,
    show_x_guides=False,
    print_values=True,
    print_zeroes=False,
    margin_left=60,
    margin_right=0,
    margin_top=300,
    margin_bottom=98,
    css=[
        "file://style.css",
        "file://graph.css",
        f"inline:.bar .rect {{ stroke: {PAGE_BG}; stroke-width: 12px !important; stroke-opacity: 1 !important; }}",
        "inline:.axis.y text { transform: translate(-14px, 0); }",
    ],
)
chart._series_margin = 0  # no extra gap between columns, so the page-colored gaps match on both axes
for (i, j), label in zip(cells, (f"{names[i]} × {names[j]}" for i, j in cells), strict=True):
    value = corr.iat[i, j]
    point = {"value": 1, "formatter": lambda _, v=value: f"{v:.2f}"} if math.isfinite(value) else None
    chart.add(label, [point if col == j else 0 for col in range(n)])

# Color bar, fixed to the full -1..1 range, laid over the free band above the plot
svg = chart.render().decode("utf-8")
plot_x, plot_y = map(float, re.search(r'translate\(([\d.]+), ([\d.]+)\)" class="plot"', svg).groups())
plot_w = float(re.findall(r'width="([\d.]+)" height="[\d.]+" class="background"', svg)[1])
bar_w, bar_h, bar_y = plot_w * 0.55, 44, plot_y - 150
bar_x = plot_x + (plot_w - bar_w) / 2
segments = 60
low, high = CORRELATION_RANGE
extra = [
    f'<rect x="{bar_x + k * bar_w / segments:.1f}" y="{bar_y}" width="{bar_w / segments + 1:.1f}" height="{bar_h}" '
    f'fill="{cell_color(low + (high - low) * k / (segments - 1))}"/>'
    for k in range(segments)
]
extra.append(
    f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="none" stroke="{INK_SOFT}" stroke-width="2"/>'
)
for frac, tick, anchor in ((0.0, "-1.00", "middle"), (0.5, "0.00", "middle"), (1.0, "+1.00", "middle")):
    extra.append(
        f'<text x="{bar_x + bar_w * frac:.1f}" y="{bar_y + bar_h + 46}" text-anchor="{anchor}" fill="{INK_SOFT}" '
        f'style="font-size:42px;font-family:sans-serif">{tick}</text>'
    )
extra.append(
    f'<text x="{bar_x - 30}" y="{bar_y + bar_h * 0.5 + 15}" text-anchor="end" fill="{INK}" '
    f'style="font-size:46px;font-weight:bold;font-family:sans-serif">{BAR_TITLE}</text>'
)
svg = svg.replace("</svg>", "".join(extra) + "</svg>")

# Save
with open(f"plot-{THEME}.svg", "w", encoding="utf-8") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png")

html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>heatmap-correlation - pygal</title>
    <style>
        html, body {{ margin: 0; height: 100%; background: {PAGE_BG}; }}
        body {{ display: flex; justify-content: center; align-items: center; }}
        .chart {{ margin: 0; width: 100vmin; height: 100vmin; }}
        .chart svg {{ display: block; width: 100%; height: 100%; }}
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
