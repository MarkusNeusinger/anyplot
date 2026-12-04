"""anyplot.ai
recurrence-basic: Recurrence Plot for Nonlinear Time Series
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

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


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (marks: dots on the page), per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
RECURRENCE_RATE = 0.15  # share of all pairs counted as recurrent
EMBED_DIM, EMBED_DELAY = 3, 5  # Takens embedding
N_BINS = 5  # distance classes for the color scale

# Columns: set these to your table's column names
TIME = "Time index"  # role: time
VALUE = "Lorenz x"  # role: value
THRESHOLD = "Distance threshold"  # role: threshold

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
df = pd.DataFrame({TIME: np.arange(len(x_series)), VALUE: x_series})

# Plot: time-delay embedding, distance matrix, recurrent pairs in distance bins
values = df[VALUE].to_numpy()
n_pts = len(values) - (EMBED_DIM - 1) * EMBED_DELAY
embedded = np.column_stack([values[d * EMBED_DELAY : d * EMBED_DELAY + n_pts] for d in range(EMBED_DIM)])
dist_matrix = cdist(embedded, embedded, metric="euclidean")
epsilon = np.nanquantile(dist_matrix, RECURRENCE_RATE)

rows, cols = np.nonzero(dist_matrix <= epsilon)
dist = dist_matrix[rows, cols]
bin_idx = np.minimum((dist / epsilon * N_BINS).astype(int), N_BINS - 1)
times = df[TIME].to_numpy()

bin_colors = [ramp_color(SEQ_MARKS, (b + 0.5) / N_BINS) for b in range(N_BINS)]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(bin_colors),
    title_font_size=66,
    label_font_size=48,
    major_label_font_size=48,
    legend_font_size=36,
    value_font_size=36,
    stroke_width=2.5,
    font_family="sans-serif",
)

chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="recurrence-basic · python · pygal · anyplot.ai",
    x_title=TIME,
    y_title=TIME,
    stroke=False,
    dots_size=4,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=N_BINS,
    legend_box_size=30,
    show_x_guides=True,
    show_y_guides=True,
    margin_left=60,
    margin_right=60,
    margin_bottom=70,
)

for b in range(N_BINS):
    keep = bin_idx == b
    lo, hi = b * epsilon / N_BINS, (b + 1) * epsilon / N_BINS
    points = [
        {"value": (float(times[j]), float(times[i])), "label": f"t{times[j]}–t{times[i]} · {THRESHOLD} {epsilon:.2f}"}
        for i, j in zip(rows[keep], cols[keep], strict=True)
    ]
    chart.add(f"Distance {lo:.1f}–{hi:.1f}", points)

# Save
chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
