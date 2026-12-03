"""anyplot.ai
polar-scatter: Polar Scatter Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import math
import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SPOKE_STEP = 45  # degrees between angular ticks

# Columns: set these to your table's column names
THETA = "Wind direction (°)"  # role: theta
RADIUS = "Wind speed (m/s)"  # role: radius
PERIOD = "Time of day"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("wind.csv")
np.random.seed(42)
n_morning, n_afternoon, n_evening = 35, 40, 35

# Morning: winds around 315°, afternoon around 45°, evening around 180°
morning_angles = np.random.normal(315, 30, n_morning) % 360
morning_speeds = np.random.uniform(6, 15, n_morning)
afternoon_angles = np.random.normal(45, 35, n_afternoon) % 360
afternoon_speeds = np.random.uniform(8, 18, n_afternoon)
evening_angles = np.random.normal(180, 25, n_evening) % 360
evening_speeds = np.random.uniform(5, 12, n_evening)

df = pd.DataFrame(
    {
        THETA: np.concatenate([morning_angles, afternoon_angles, evening_angles]),
        RADIUS: np.concatenate([morning_speeds, afternoon_speeds, evening_speeds]),
        PERIOD: ["Morning"] * n_morning + ["Afternoon"] * n_afternoon + ["Evening"] * n_evening,
    }
)

# Plot: polar frame (rings and spokes) and markers are all XY series
raw_step = df[RADIUS].max() / 4
magnitude = 10 ** math.floor(math.log10(raw_step))
ring_step = magnitude * min(m for m in (1, 2, 5, 10) if m * magnitude >= raw_step)  # about four rings
rim = (math.floor(df[RADIUS].max() / ring_step) + 1) * ring_step
reach = rim * 1.16  # room outside the rim for the degree labels
rings = [ring_step * k for k in range(1, round(rim / ring_step) + 1)]
spokes = list(range(0, 360, SPOKE_STEP))
groups = list(dict.fromkeys(df[PERIOD]))


def to_xy(theta_deg, radius):
    """Polar to Cartesian: angle in degrees, 0° to the right, counter-clockwise."""
    t = math.radians(theta_deg)
    return (radius * math.cos(t), radius * math.sin(t))


circle = np.arange(0, 361, 2)
frame_colors = [INK_MUTED] * (len(rings) + len(spokes))

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(["transparent"] + IMPRINT_PALETTE[: len(groups)] + frame_colors + [INK_MUTED]),
    title_font_size=64,
    label_font_size=40,
    major_label_font_size=40,
    legend_font_size=48,
    value_font_size=44,
    value_label_font_size=44,
    value_colors=tuple([INK_MUTED] * (len(groups) + 1 + len(frame_colors) + 1)),
    opacity="0.72",
    opacity_hover="1",
    stroke_width=3,
)

chart = pygal.XY(
    style=style,
    width=2400,
    height=2400,
    title="polar-scatter · python · pygal · anyplot.ai",
    x_title=f"{RADIUS} · {THETA}",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4.5,
    legend_box_size=34,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_minor_x_labels=False,
    show_minor_y_labels=False,
    print_labels=True,
    xrange=(-reach, reach),
    range=(-reach, reach),
    stroke=False,
    dots_size=15,
    margin=40,
    margin_left=150,
    margin_right=150,
)

# Empty first entry: pygal left-aligns its legend columns, so one blank column centers the three names
chart.add(" ", [])
for group in groups:
    sub = df[df[PERIOD] == group]
    chart.add(group, [to_xy(t, r) for t, r in zip(sub[THETA], sub[RADIUS], strict=True)])

# Frame: rings, spokes (no legend entry: title None) and their labels
for ring in rings:
    chart.add(None, [to_xy(t, ring) for t in circle], stroke=True, show_dots=False, stroke_style={"width": 2})
for spoke in spokes:
    chart.add(None, [to_xy(spoke, 0), to_xy(spoke, rim)], stroke=True, show_dots=False, stroke_style={"width": 2})

chart.add(
    None,
    [{"value": to_xy(s, rim * 1.07), "label": f"{s}°"} for s in spokes]
    + [{"value": to_xy(112.5, ring), "label": f"{ring:g}"} for ring in rings],
    stroke=False,
    dots_size=0.01,
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
