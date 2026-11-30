"""anyplot.ai
recurrence-basic: Recurrence Plot for Nonlinear Time Series
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import math
import os
import sys
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp
from scipy.spatial.distance import cdist


# File is named pygal.py — remove local dir so Python finds the installed package
_local = str(Path(__file__).parent)
if _local in sys.path:
    sys.path.remove(_local)

import pygal
from pygal.style import Style


# Theme tokens (Imprint palette + adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored points on the page), (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
N_BINS = 5  # distance bins between 0 and the threshold
EMB_DIM, EMB_DELAY = 3, 5  # time-delay embedding (Takens)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0) if math.isfinite(t) else 0.0
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
TIME = "Time Index"  # role: time
VALUE = "State variable x"  # role: value
THRESHOLD = "Recurrence rate"  # role: threshold

# Data: replace this block with your own table, for example df = pd.read_csv("series.csv")
sol = solve_ivp(
    lambda t, s: [10.0 * (s[1] - s[0]), s[0] * (28.0 - s[2]) - s[1], s[0] * s[1] - (8.0 / 3.0) * s[2]],
    [0, 40],
    [1.0, 1.0, 1.0],
    t_eval=np.linspace(0, 40, 4000),
    method="RK45",
)
x_raw = sol.y[0, 1000:]
x_series = x_raw[:: max(1, len(x_raw) // 220)][:220]
df = pd.DataFrame({TIME: np.arange(len(x_series)), VALUE: x_series, THRESHOLD: 0.15})

# Plot: time-delay embedding, distance matrix, threshold for the recurrence rate
values = df[VALUE].to_numpy()
n_pts = len(values) - (EMB_DIM - 1) * EMB_DELAY
embedded = np.stack([values[d * EMB_DELAY : d * EMB_DELAY + n_pts] for d in range(EMB_DIM)], axis=1)
dist_matrix = cdist(embedded, embedded, metric="euclidean")
epsilon = np.sort(dist_matrix.ravel())[int(np.clip(df[THRESHOLD].iloc[0], 0, 1) * (dist_matrix.size - 1))]

# Group recurrent pairs into distance bins; flip y so time 0 sits at the top-left
rows, cols = np.nonzero(dist_matrix <= epsilon)
bin_idx = np.minimum((dist_matrix[rows, cols] / epsilon * N_BINS).astype(int), N_BINS - 1)

title = "recurrence-basic · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(ramp_color(SEQ_MARKS, (b + 0.5) / N_BINS) for b in range(N_BINS)),
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=40,
    value_font_size=36,
    stroke_width=2.5,
    font_family="sans-serif",
)

chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    x_title=TIME,
    y_title=TIME,
    stroke=False,
    dots_size=4,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=N_BINS,
    show_x_guides=True,
    show_y_guides=True,
    xrange=(0, n_pts - 1),
    range=(0, n_pts - 1),
)

for b in range(N_BINS):
    pick = bin_idx == b
    points = [(int(j), n_pts - 1 - int(i)) for i, j in zip(rows[pick], cols[pick], strict=True)]
    chart.add(f"Distance {b * epsilon / N_BINS:.1f}–{(b + 1) * epsilon / N_BINS:.1f}", points)

# Save
chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
