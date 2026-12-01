"""anyplot.ai
line-parametric: Parametric Curve Plot
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — canonical order
IMPRINT_PALETTE = (
    "#009E73",  # 1 brand green   — Lissajous start
    "#C475FD",  # 2 lavender      — Lissajous 2nd quarter
    "#4467A3",  # 3 blue          — Lissajous 3rd quarter
    "#BD8233",  # 4 ochre         — Lissajous end
    "#AE3030",  # 5 matte red     — Spiral start
    "#2ABCCD",  # 6 cyan          — Spiral 2nd quarter
    "#954477",  # 7 rose          — Spiral 3rd quarter
    "#99B314",  # 8 lime          — Spiral end
)

# Columns: set these to your table's column names
CURVE = "Curve"  # role: extra
T = "Parameter t (rad)"  # role: t
X = "Horizontal Position  x(t)"  # role: x
Y = "Vertical Position  y(t)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("curves.csv")
n_points = 800
t = np.linspace(0, 2 * np.pi, n_points)
df = pd.concat(
    [
        # Lissajous (3, 2): x = sin(3t), y = sin(2t) -- a closed curve
        pd.DataFrame({CURVE: "Lissajous", T: t, X: np.sin(3 * t), Y: np.sin(2 * t)}),
        # Archimedean spiral, radius normalised to 1 at t = 2pi
        pd.DataFrame({CURVE: "Spiral", T: t, X: t / (2 * np.pi) * np.cos(t), Y: t / (2 * np.pi) * np.sin(t)}),
    ],
    ignore_index=True,
)

# Plot
N_SEGMENTS = len(IMPRINT_PALETTE) // df[CURVE].nunique()  # one color per quarter of each curve
df = df.dropna(subset=[T, X, Y])  # a missing value draws nothing
curves = list(dict.fromkeys(df[CURVE]))
limit = 1.2 * df[[X, Y]].abs().to_numpy().max()  # equal range on both axes

font = "DejaVu Sans, Helvetica, Arial, sans-serif"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(*IMPRINT_PALETTE, INK, INK),  # the last two color the start and end markers
    font_family=font,
    title_font_family=font,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    tooltip_font_size=36,
    tooltip_font_family=font,
    opacity=1.0,
    stroke_opacity=1.0,
    stroke_width=10,
)

chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="line-parametric · python · pygal · anyplot.ai",
    x_title=X,
    y_title=Y,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=24,
    stroke=True,
    show_dots=False,
    show_x_guides=True,
    show_y_guides=True,
    x_value_formatter=lambda v: f"{v:.1f}",
    value_formatter=lambda v: f"{v:.1f}",
    js=[],
    xrange=(-limit, limit),
    range=(-limit, limit),
    print_values=False,
    min_scale=3,
    margin_bottom=130,
    margin_left=260,
    margin_right=240,
    margin_top=60,
    truncate_legend=-1,
    truncate_label=-1,
)

# Each curve is cut into quarters of its parameter range; the color runs with increasing t
for c, curve in enumerate(curves):
    rows = df[df[CURVE] == curve].reset_index(drop=True)
    edges = np.linspace(0, len(rows) - 1, N_SEGMENTS + 1).astype(int)
    stroke = {"width": 10, "linecap": "round", "linejoin": "round"}
    if c > 0:
        stroke["dasharray"] = "16, 8"  # dashes tell the families apart without color
    for k in range(N_SEGMENTS):
        seg = rows.iloc[edges[k] : edges[k + 1] + 1]
        lo, hi = seg[T].iloc[0] / np.pi, seg[T].iloc[-1] / np.pi
        chart.add(
            f"{curve}  t = {lo:.1f}\u03c0 to {hi:.1f}\u03c0",
            list(zip(seg[X], seg[Y], strict=True)),
            stroke_style=stroke,
            show_dots=False,
        )

# Traversal markers on the true first and last points of the curves
first, last = df.iloc[0], df[df[CURVE] == curves[-1]].iloc[-1]
chart.add("\u25cf Start  t = 0", [(first[X], first[Y])], show_dots=True, dots_size=22)
chart.add(f"\u25c6 {curves[-1]} end  t = 2\u03c0", [(last[X], last[Y])], show_dots=True, dots_size=22)

# Save: PNG + interactive HTML, both theme-suffixed
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
