""" anyplot.ai
scatter-constellation-diagram: Digital Modulation Constellation Diagram
Library: pygal 3.1.3 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
"""

import os
import re
import sys


# This file is named pygal.py and would shadow the installed pygal package.
# Remove this script's own directory from sys.path before importing pygal.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]
del _here

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 for the low-error pole, matte red for the high-error pole
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Ordered EVM tiers: imprint_div marks steps, green (good) -> grey midpoint -> red (error)
DIV_MID_MARKS = "#6B6A63" if THEME == "light" else "#686762"
TIER_COLORS = [IMPRINT_PALETTE[0], DIV_MID_MARKS, IMPRINT_PALETTE[4]]

# Constants
SNR_DB = 20  # signal-to-noise ratio of the example link
PHASE_OFFSET = 0.015  # slight carrier phase impairment
TIER_QUANTILES = (0.5, 0.85)  # tier edges of the per-symbol error vector magnitude

# Columns: set these to your table's column names
IN_PHASE = "In-Phase (I)"  # role: i
QUADRATURE = "Quadrature (Q)"  # role: q
IDEAL_I = "Ideal I"  # role: ideal_i
IDEAL_Q = "Ideal Q"  # role: ideal_q
SYMBOL_INDEX = "Symbol index"  # role: symbol_index

# Data: replace this block with your own table, for example df = pd.read_csv("symbols.csv")
# 16-QAM constellation with received symbols under additive Gaussian noise
np.random.seed(42)
levels = [-3, -1, 1, 3]
grid_i = np.array([a for a in levels for _ in levels])
grid_q = np.array([b for _ in levels for b in levels])
n_symbols = 1000
index = np.random.randint(0, 16, n_symbols)
power = np.mean(grid_i**2 + grid_q**2)
sigma = np.sqrt(power * 10 ** (-SNR_DB / 10) / 2)  # per component, so the total noise power is power / SNR
rx_i = grid_i[index] + np.random.normal(0, sigma, n_symbols)
rx_q = grid_q[index] + np.random.normal(0, sigma, n_symbols)
rotation = PHASE_OFFSET * np.hypot(grid_i[index], grid_q[index]) / np.hypot(grid_i, grid_q).max()
rx_i, rx_q = rx_i - rotation * rx_q, rx_q + rotation * rx_i
df = pd.DataFrame(
    {IN_PHASE: rx_i, QUADRATURE: rx_q, IDEAL_I: grid_i[index], IDEAL_Q: grid_q[index], SYMBOL_INDEX: index}
)

# Plot
df = df.astype(dict.fromkeys((IN_PHASE, QUADRATURE, IDEAL_I, IDEAL_Q), float))
error = np.hypot(df[IN_PHASE] - df[IDEAL_I], df[QUADRATURE] - df[IDEAL_Q])
ideal = df[[IDEAL_I, IDEAL_Q]].drop_duplicates().sort_values([IDEAL_I, IDEAL_Q])
ref_power = np.mean(ideal[IDEAL_I] ** 2 + ideal[IDEAL_Q] ** 2)
evm_percent = float(np.sqrt(np.mean(error**2) / ref_power) * 100)  # RMS error over RMS reference

# Tiers by per-symbol error, ordered low -> high
edges = (error / np.sqrt(ref_power) * 100).quantile(list(TIER_QUANTILES)).to_numpy()
evm = error / np.sqrt(ref_power) * 100
tiers = np.digitize(evm, edges, right=True)
tier_names = ["Low EVM", "Mid EVM", "High EVM"]
tier_dots = [5, 7, 9]

# Symmetric axes centred on the origin, decision boundaries midway between neighbouring ideal levels
lim = int(np.ceil(np.nanmax(df[[IN_PHASE, QUADRATURE]].abs().to_numpy(dtype=float))))
tick_step = max(1, round(lim / 5))
ticks = [{"value": v, "label": "0" if v == 0 else f"{v:+d}"} for v in range(-lim, lim + 1, tick_step)]
lv = np.sort(ideal[IDEAL_I].unique())
boundaries = (lv[:-1] + lv[1:]) / 2
reach = lim - 0.2

font = "DejaVu Sans, Helvetica, Arial, sans-serif"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    guide_stroke_dasharray="2, 6",
    colors=(*[INK_MUTED] * (2 * len(boundaries)), *TIER_COLORS, INK),
    font_family=font,
    title_font_family=font,
    title_font_size=54,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    legend_font_family=font,
    value_font_size=36,
    tooltip_font_size=30,
    tooltip_font_family=font,
    opacity=0.5,
    opacity_hover=0.95,
    stroke_opacity=1,
    stroke_opacity_hover=1,
)

# Chart — square canvas for equal aspect ratio (2400×2400 canonical)
chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="scatter-constellation-diagram · python · pygal · anyplot.ai",
    x_title=IN_PHASE,
    y_title=QUADRATURE,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=26,
    stroke=False,
    dots_size=5,
    show_x_guides=True,
    show_y_guides=True,
    x_labels=ticks,
    y_labels=ticks,
    x_value_formatter=lambda x: f"{x:+.1f}",
    value_formatter=lambda y: f"{y:+.1f}",
    margin_bottom=100,
    margin_left=156,
    margin_right=156,
    margin_top=40,
    range=(-lim, lim),
    xrange=(-lim, lim),
    print_values=False,
    print_zeroes=False,
    truncate_legend=-1,
    js=[],
)

# Decision boundaries: dashed lines, one vertical and one horizontal series per boundary
for b in boundaries:
    for line in ([(b, -reach), (b, reach)], [(-reach, b), (reach, b)]):
        chart.add(
            None,
            [{"value": pt} for pt in line],
            stroke=True,
            show_dots=False,
            stroke_style={"width": 2, "dasharray": "12, 8", "linecap": "butt"},
        )

# Received symbols per EVM tier (colour and size both encode severity)
for k, (name, size) in enumerate(zip(tier_names, tier_dots, strict=True)):
    members = df[tiers == k]
    points = [
        {"value": (float(x), float(y)), "label": f"I={x:+.2f}  Q={y:+.2f}  EVM={e:.1f}%"}
        for x, y, e in zip(members[IN_PHASE], members[QUADRATURE], evm[tiers == k], strict=True)
    ]
    chart.add(f"{name} (n={len(points)})", points, stroke=False, dots_size=size)

# Ideal constellation points — dots_size=15 → r="15" circles, replaced with crosses below
chart.add(
    "Ideal 16-QAM",
    [
        {"value": (float(x), float(y)), "label": f"Ideal ({x:+.0f}, {y:+.0f})"}
        for x, y in zip(ideal[IDEAL_I], ideal[IDEAL_Q], strict=True)
    ],
    stroke=False,
    dots_size=15,
)

svg_content = chart.render(is_unicode=True)


# Replace ideal point circles (r=15) with cross markers via SVG post-processing
def replace_circle_with_cross(m):
    coords = re.search(r'cx="([^"]+)".*?cy="([^"]+)"', m.group(0))
    cx, cy = float(coords.group(1)), float(coords.group(2))
    arm = 22
    return (
        f'<g><line x1="{cx - arm}" y1="{cy}" x2="{cx + arm}" y2="{cy}" '
        f'stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
        f'<line x1="{cx}" y1="{cy - arm}" x2="{cx}" y2="{cy + arm}" '
        f'stroke="{INK}" stroke-width="7" stroke-linecap="round"/></g>'
    )


svg_content = re.sub(r'<circle[^>]*r="15"[^>]*/>', replace_circle_with_cross, svg_content)


# The legend swatch of the ideal series becomes the same cross, at full opacity
def legend_cross(m):
    x, y, size = float(m.group(1)), float(m.group(2)), float(m.group(3))
    cx, cy, arm = x + size / 2, y + size / 2, size / 2
    return (
        f'<g><line x1="{cx - arm}" y1="{cy}" x2="{cx + arm}" y2="{cy}" stroke="{INK}" stroke-width="5"/>'
        f'<line x1="{cx}" y1="{cy - arm}" x2="{cx}" y2="{cy + arm}" stroke="{INK}" stroke-width="5"/></g>'
    )


ideal_class = 2 * len(boundaries) + len(tier_names)
svg_content = re.sub(
    rf'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="[\d.]+" class="color-{ideal_class} reactive" />',
    legend_cross,
    svg_content,
)
# pygal's own .dot rule pins the dot fill opaque; make the received symbols semi-transparent
svg_content = svg_content.replace(".dot{stroke-width:1px;fill-opacity:1;", ".dot{stroke-width:1px;fill-opacity:0.5;")

# Theme-adaptive EVM annotation box, in the empty top-left corner of the plot
evm_box = (
    f'<g transform="translate(330, 122)">'
    f'<rect x="0" y="0" width="400" height="74" rx="8" ry="8" '
    f'fill="{ELEVATED_BG}" fill-opacity="0.92" stroke="{INK_SOFT}" stroke-width="2"/>'
    f'<text x="200" y="52" font-size="46" font-family="{font}" '
    f'font-weight="bold" fill="{INK}" text-anchor="middle">'
    f"EVM = {evm_percent:.1f}%</text></g>"
)
svg_content = svg_content.replace("</svg>", f"{evm_box}</svg>")

# Save PNG and interactive HTML
cairosvg.svg2png(bytestring=svg_content.encode("utf-8"), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w") as f:
    f.write(f"<!DOCTYPE html><html><body style='margin:0;background:{PAGE_BG}'>{svg_content}</body></html>")
