"""anyplot.ai
scatter-pitch-events: Soccer Pitch Event Map
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

import math
import os
import sys


# Remove script's own directory from sys.path so 'pygal' resolves to the
# installed package, not this file.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.realpath(p) != os.path.realpath(_here)]

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Pitch surface and markings — a pale (light) or dark (dark) grass tint that keeps every Imprint color readable
PITCH_BG = "#E6EFDC" if THEME == "light" else "#222F20"
PITCH_LINE = "#4C7A55" if THEME == "light" else "#9DBF9F"

# Imprint palette — one position per event type, in canonical order, first = brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants — FIFA pitch geometry (meters) and marker conventions that hold for any match data
PITCH_L, PITCH_W = 105.0, 68.0
SUCCESS = "successful"  # outcome value drawn as a filled marker; every other outcome is hollow
MARKERS = [("circle", 0.9), ("star", 2.0), ("triangle", 1.35), ("diamond", 1.3)]  # (shape, radius in m) by event order
FILL_STEP = 0.3  # spacing (m) of the nested outlines that fill a marker
HEAD_LEN, HEAD_ANGLE = 2.0, math.radians(25)  # arrowhead barb length (m) and half-opening
UNIT_SHAPES = {
    "circle": [(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)],
    "star": [
        (
            (1.0 if k % 2 == 0 else 0.42) * math.cos(math.pi / 2 + k * math.pi / 5),
            (1.0 if k % 2 == 0 else 0.42) * math.sin(math.pi / 2 + k * math.pi / 5),
        )
        for k in range(11)
    ],
    "triangle": [(0, 1.1), (-0.95, -0.6), (0.95, -0.6), (0, 1.1)],
    "diamond": [(0, 1), (0.75, 0), (0, -1), (-0.75, 0), (0, 1)],
}


def arc(cx, cy, r, a0, a1, n=24):
    """Points of a circular arc from angle a0 to a1 (radians)."""
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(a0, a1, n)]


def ring(shape, cx, cy, r):
    """Closed outline of a marker shape with radius r around (cx, cy)."""
    return [(cx + r * u, cy + r * v) for u, v in UNIT_SHAPES[shape]]


# Columns: set these to your table's column names
X = "x (m)"  # role: x
Y = "y (m)"  # role: y
EVENT_TYPE = "Event type"  # role: event_type
OUTCOME = "Outcome"  # role: outcome
END_X = "End x (m)"  # role: end_x
END_Y = "End y (m)"  # role: end_y

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv")
np.random.seed(42)

n_passes, n_shots, n_tackles, n_interceptions = 35, 12, 18, 14

pass_x = np.random.uniform(10, 95, n_passes)
pass_y = np.random.uniform(5, 63, n_passes)
pass_end_x = np.clip(pass_x + np.random.uniform(-15, 25, n_passes), 0, 105)
pass_end_y = np.clip(pass_y + np.random.normal(0, 10, n_passes), 0, 68)
pass_outcome = np.random.choice(["successful", "unsuccessful"], n_passes, p=[0.75, 0.25])

shot_x = np.random.uniform(70, 104, n_shots)
shot_y = np.random.uniform(18, 50, n_shots)
shot_end_x = np.full(n_shots, 105.0)
shot_end_y = np.random.uniform(28, 40, n_shots)
shot_outcome = np.random.choice(["successful", "unsuccessful"], n_shots, p=[0.35, 0.65])

tackle_x = np.random.uniform(15, 85, n_tackles)
tackle_y = np.random.uniform(5, 63, n_tackles)
tackle_outcome = np.random.choice(["successful", "unsuccessful"], n_tackles, p=[0.6, 0.4])

interception_x = np.random.uniform(20, 80, n_interceptions)
interception_y = np.random.uniform(8, 60, n_interceptions)
interception_outcome = np.random.choice(["successful", "unsuccessful"], n_interceptions, p=[0.7, 0.3])

df = pd.concat(
    [
        pd.DataFrame({X: px, Y: py, EVENT_TYPE: name, OUTCOME: out, END_X: ex, END_Y: ey})
        for name, px, py, out, ex, ey in [
            ("Pass", pass_x, pass_y, pass_outcome, pass_end_x, pass_end_y),
            ("Shot", shot_x, shot_y, shot_outcome, shot_end_x, shot_end_y),
            ("Tackle", tackle_x, tackle_y, tackle_outcome, np.nan, np.nan),
            ("Interception", interception_x, interception_y, interception_outcome, np.nan, np.nan),
        ]
    ],
    ignore_index=True,
)

# Plot: pitch markings, then arrows, then markers, each one pygal series with None-breaks between shapes
half_goal = 3.66
box_y = (PITCH_W - 40.32) / 2
six_y = (PITCH_W - 18.32) / 2
spot_gap = math.acos((16.5 - 11) / 9.15)
mid = PITCH_W / 2
pitch_points = []
for part in [
    [(0, 0), (PITCH_L, 0), (PITCH_L, PITCH_W), (0, PITCH_W), (0, 0)],
    [(PITCH_L / 2, 0), (PITCH_L / 2, PITCH_W)],
    [(0, box_y), (16.5, box_y), (16.5, PITCH_W - box_y), (0, PITCH_W - box_y)],
    [(PITCH_L, box_y), (PITCH_L - 16.5, box_y), (PITCH_L - 16.5, PITCH_W - box_y), (PITCH_L, PITCH_W - box_y)],
    [(0, six_y), (5.5, six_y), (5.5, PITCH_W - six_y), (0, PITCH_W - six_y)],
    [(PITCH_L, six_y), (PITCH_L - 5.5, six_y), (PITCH_L - 5.5, PITCH_W - six_y), (PITCH_L, PITCH_W - six_y)],
    [
        (-2.4, mid - half_goal),
        (0, mid - half_goal),
        (0, mid + half_goal),
        (-2.4, mid + half_goal),
        (-2.4, mid - half_goal),
    ],
    [
        (PITCH_L + 2.4, mid - half_goal),
        (PITCH_L, mid - half_goal),
        (PITCH_L, mid + half_goal),
        (PITCH_L + 2.4, mid + half_goal),
        (PITCH_L + 2.4, mid - half_goal),
    ],
    arc(PITCH_L / 2, mid, 9.15, 0, 2 * math.pi, 60),
    ring("circle", PITCH_L / 2, mid, 0.35),
    ring("circle", 11, mid, 0.35),
    ring("circle", PITCH_L - 11, mid, 0.35),
    arc(11, mid, 9.15, -spot_gap, spot_gap),
    arc(PITCH_L - 11, mid, 9.15, math.pi - spot_gap, math.pi + spot_gap),
    arc(0, 0, 1, 0, math.pi / 2, 10),
    arc(PITCH_L, 0, 1, math.pi / 2, math.pi, 10),
    arc(PITCH_L, PITCH_W, 1, math.pi, 1.5 * math.pi, 10),
    arc(0, PITCH_W, 1, 1.5 * math.pi, 2 * math.pi, 10),
]:
    pitch_points += part + [None]

series = [{"title": None, "points": pitch_points, "color": PITCH_LINE}]
event_types = list(df[EVENT_TYPE].unique())
glyphs = {"circle": "●", "star": "★", "triangle": "▲", "diamond": "◆"}
arrow_series, marker_series = [], []
for i, event in enumerate(event_types):
    shape, radius = MARKERS[i % len(MARKERS)]
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    rows = df[df[EVENT_TYPE] == event]
    for filled in (True, False):
        part = rows[(rows[OUTCOME] == SUCCESS) == filled]
        arrows, markers = [], []
        for x, y, ex, ey in zip(part[X], part[Y], part[END_X], part[END_Y], strict=True):
            for r in np.arange(radius, 0, -FILL_STEP) if filled else [radius]:
                markers += ring(shape, x, y, r) + [None]
            if np.isfinite(ex) and np.isfinite(ey) and math.hypot(ex - x, ey - y) > radius + HEAD_LEN:
                heading = math.atan2(ey - y, ex - x)
                start = (x + radius * math.cos(heading), y + radius * math.sin(heading))
                barbs = [
                    (
                        ex - HEAD_LEN * math.cos(heading + s * HEAD_ANGLE),
                        ey - HEAD_LEN * math.sin(heading + s * HEAD_ANGLE),
                    )
                    for s in (1, -1)
                ]
                arrows += [start, (ex, ey), barbs[0], (ex, ey), barbs[1], None]
        label = f"{event} {glyphs[shape]}" if filled else None
        if arrows:
            arrow_series.append({"title": None, "points": arrows, "color": color})
        marker_series.append({"title": label, "points": markers, "color": color})
series += arrow_series + marker_series

# Style
font = "DejaVu Sans, Helvetica, Arial, sans-serif"
title = "scatter-pitch-events · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PITCH_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(s["color"] for s in series),
    font_family=font,
    title_font_family=font,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    legend_font_family=font,
    value_font_size=36,
    tooltip_font_size=30,
    tooltip_font_family=font,
    opacity=1.0,
    opacity_hover=1.0,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
    stroke_width=7,  # one stroke width for every line, pitch markings, arrows and marker outlines alike
)

# Equal scale on both axes: the plot area keeps the 105:68 pitch ratio plus the same margin on each side
PAD = 4.5
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title="Filled marker = successful · hollow marker = unsuccessful · arrows show pass and shot direction",
    show_legend=True,
    legend_at_bottom=False,
    legend_box_size=32,
    stroke=True,
    dots_size=0,
    show_dots=False,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    xrange=(-PAD, PITCH_L + PAD),
    range=(-PAD, PITCH_W + PAD),
    margin_bottom=20,
    margin_left=280,
    margin_right=240,
    margin_top=20,
    print_values=False,
    js=[],
)
for s in series:
    chart.add(
        s["title"],
        s["points"],
        stroke=True,
        show_dots=False,
        allow_interruptions=True,
        stroke_style={"linecap": "round", "linejoin": "round"},
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
