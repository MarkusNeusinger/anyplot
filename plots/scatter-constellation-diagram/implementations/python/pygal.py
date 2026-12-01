"""anyplot.ai
scatter-constellation-diagram: Digital Modulation Constellation Diagram
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-18
"""

import os
import sys


# This file is named pygal.py and would shadow the installed pygal package.
# Remove this script's own directory from sys.path before importing pygal.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]
del _here

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, plus amber (caution) outside the categorical pool
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"

# Columns: set these to your table's column names
I_COMP = "In-Phase (I)"  # role: i
Q_COMP = "Quadrature (Q)"  # role: q
IDEAL_I = "Ideal in-phase"  # role: ideal_i
IDEAL_Q = "Ideal quadrature"  # role: ideal_q

# Data: replace this block with your own table, for example df = pd.read_csv("symbols.csv")
# 16-QAM at SNR 20 dB: one row per received symbol with its ideal point and a slight phase offset
np.random.seed(42)
levels = np.array([-3, -1, 1, 3])
grid_i, grid_q = np.meshgrid(levels, levels, indexing="ij")
grid_i, grid_q = grid_i.ravel(), grid_q.ravel()
sent = np.random.randint(0, len(grid_i), 1000)
sym_power = np.mean(grid_i**2 + grid_q**2)
noise_std = np.sqrt(sym_power * 10 ** (-20 / 10))
rx_i = grid_i[sent] + np.random.normal(0, noise_std, len(sent))
rx_q = grid_q[sent] + np.random.normal(0, noise_std, len(sent))
radius = np.hypot(grid_i[sent], grid_q[sent])
rx_i += -0.015 * rx_q * (radius / radius.max())
rx_q += 0.015 * rx_i * (radius / radius.max())
df = pd.DataFrame({I_COMP: rx_i, Q_COMP: rx_q, IDEAL_I: grid_i[sent], IDEAL_Q: grid_q[sent]})

# Plot: reads only df and the constants above
ideal = df[[IDEAL_I, IDEAL_Q]].drop_duplicates()
rms = np.sqrt(np.mean(ideal[IDEAL_I] ** 2 + ideal[IDEAL_Q] ** 2))
evm = np.hypot(df[I_COMP] - df[IDEAL_I], df[Q_COMP] - df[IDEAL_Q]) / rms * 100
evm_mean = evm.mean()
tier = np.digitize(evm, np.percentile(evm, [50, 85]))
tier_names = ["Low EVM", "Mid EVM", "High EVM"]
tier_colors = [IMPRINT_PALETTE[0], ANYPLOT_AMBER, IMPRINT_PALETTE[4]]
tier_dots = [7, 9, 11]

# Symmetric square axes, boundaries midway between neighbouring ideal levels
peak = float(np.nanmax(np.abs(ideal.to_numpy(dtype=float))))
step = peak / 3
lim = 5 * step
ticks = [{"value": k * step, "label": "0" if k == 0 else f"{k * step:+g}"} for k in range(-5, 6)]
edges = np.unique(ideal[IDEAL_I])
mid_i = (edges[:-1] + edges[1:]) / 2
edges_q = np.unique(ideal[IDEAL_Q])
mid_q = (edges_q[:-1] + edges_q[1:]) / 2
span = lim * 0.96

# Boundary lines: one two-point series per line (pygal draws a series as one polyline)
boundaries = [[(x, -span), (x, span)] for x in mid_i] + [[(-span, y), (span, y)] for y in mid_q]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    guide_stroke_dasharray="2, 6",
    colors=(*[INK_MUTED] * len(boundaries), *tier_colors, INK, INK),
    # Ideal points: hollow rings drawn over the symbol clouds
    custom_css=f".serie-{len(boundaries) + len(tier_names)} circle.dot {{fill: none; stroke: {INK}; stroke-width: 7; stroke-opacity: 1}}",
    value_colors=(INK,) * (len(boundaries) + len(tier_names) + 2),
    title_font_size=54,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=48,
    value_label_font_size=56,
    tooltip_font_size=30,
    opacity=0.52,
    opacity_hover=0.95,
    stroke_opacity=1,
    stroke_opacity_hover=1,
)

chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="scatter-constellation-diagram · python · pygal · anyplot.ai",
    x_title=I_COMP,
    y_title=Q_COMP,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=26,
    stroke=False,
    show_x_guides=True,
    show_y_guides=True,
    x_labels=ticks,
    y_labels=ticks,
    range=(-lim, lim),
    xrange=(-lim, lim),
    print_values=False,
    print_labels=True,
    truncate_legend=-1,
    margin_bottom=100,
    margin_left=60,
    margin_right=60,
    js=[],
)

dashes = {"width": 2, "dasharray": "12, 8", "linecap": "butt"}
for seg in boundaries:
    chart.add(None, seg, stroke=True, show_dots=False, stroke_style=dashes)

# Received symbols per EVM tier: colour and size encode severity
for k, name in enumerate(tier_names):
    rows = df[tier == k]
    chart.add(
        f"{name} (n={len(rows)})",
        list(zip(rows[I_COMP], rows[Q_COMP], strict=True)),
        stroke=False,
        dots_size=tier_dots[k],
    )

chart.add("Ideal 16-QAM", [tuple(p) for p in ideal.to_numpy()], stroke=False, dots_size=16)

# EVM label: one point at the top left, clear of the symbol clouds, drawn as printed text
chart.add(
    "Mean EVM", [{"value": (-lim * 0.94, lim * 0.88), "label": f"EVM = {evm_mean:.1f}%"}], stroke=False, dots_size=0.1
)

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
