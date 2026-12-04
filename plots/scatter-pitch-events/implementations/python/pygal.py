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

# White pitch (the spec allows it) so every Imprint color keeps its contrast; markings in muted ink
PITCH_BG = "#FFFFFF" if THEME == "light" else "#24241F"
PITCH_LINE = INK_MUTED

# Imprint palette — one color per event type, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]


def arc(cx, cy, r, a0, a1, n=24):
    """Points of a circular arc from angle a0 to a1 (radians)."""
    return [
        (cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)
    ]


def ngon(n, rot=0.0, inner=None):
    """Closed unit polygon with n corners; an inner radius alternates the corners into a star."""
    k = n if inner is None else 2 * n
    radii = [1.0 if inner is None or i % 2 == 0 else inner for i in range(k)]
    pts = [
        (r * math.cos(rot + 2 * math.pi * i / k), r * math.sin(rot + 2 * math.pi * i / k)) for i, r in enumerate(radii)
    ]
    return pts + pts[:1]


# Constants
PITCH_LENGTH, PITCH_WIDTH = 105.0, 68.0  # FIFA pitch in meters
GOAL_HALF = 3.66  # half the 7.32 m goal mouth
PLOT_ASPECT = 3160 / 1564  # plot area width / height in pixels, so one meter spans the same pixels on both axes
PAD = 4.0  # meters of margin around the pitch (room for the goals)
RING_GAP = 0.3  # meters between the concentric outlines that fill a solid marker
HEAD_LEN, HEAD_ANGLE = 2.0, math.radians(26)  # arrowhead size
# Marker per event type, by order of appearance: (solid glyph, hollow glyph, outline, radius in meters)
SHAPES = [
    ("●", "○", ngon(16), 1.0),
    ("★", "☆", ngon(5, math.pi / 2, 0.42), 1.9),
    ("▲", "△", ngon(3, math.pi / 2), 1.6),
    ("◆", "◇", ngon(4, math.pi / 2), 1.5),
]

# Pitch markings as polylines in meters; None separates them inside one series
lines = [
    [(0, 0), (PITCH_LENGTH, 0), (PITCH_LENGTH, PITCH_WIDTH), (0, PITCH_WIDTH), (0, 0)],
    [(PITCH_LENGTH / 2, 0), (PITCH_LENGTH / 2, PITCH_WIDTH)],
    arc(PITCH_LENGTH / 2, PITCH_WIDTH / 2, 9.15, 0, 2 * math.pi, 60),
    arc(PITCH_LENGTH / 2, PITCH_WIDTH / 2, 0.3, 0, 2 * math.pi, 8),
]
for corner_x, corner_y, start in [(0, 0, 0), (PITCH_LENGTH, 0, 1), (PITCH_LENGTH, PITCH_WIDTH, 2), (0, PITCH_WIDTH, 3)]:
    lines.append(arc(corner_x, corner_y, 1.0, start * math.pi / 2, (start + 1) * math.pi / 2, 10))
for goal_x, sign in [(0, 1), (PITCH_LENGTH, -1)]:
    mid = PITCH_WIDTH / 2
    lines.append(
        [
            (goal_x, mid - 20.16),
            (goal_x + sign * 16.5, mid - 20.16),
            (goal_x + sign * 16.5, mid + 20.16),
            (goal_x, mid + 20.16),
        ]
    )
    lines.append(
        [
            (goal_x, mid - 9.16),
            (goal_x + sign * 5.5, mid - 9.16),
            (goal_x + sign * 5.5, mid + 9.16),
            (goal_x, mid + 9.16),
        ]
    )
    lines.append(
        [
            (goal_x, mid - GOAL_HALF),
            (goal_x - sign * 2.4, mid - GOAL_HALF),
            (goal_x - sign * 2.4, mid + GOAL_HALF),
            (goal_x, mid + GOAL_HALF),
        ]
    )
    lines.append(arc(goal_x + sign * 11, mid, 0.3, 0, 2 * math.pi, 8))
    reach = math.acos(5.5 / 9.15)  # where the penalty arc leaves the penalty area
    centre = 0.0 if sign == 1 else math.pi
    lines.append(arc(goal_x + sign * 11, mid, 9.15, centre - reach, centre + reach, 24))
pitch_points = [p for line in lines for p in (*line, None)]

# Columns: set these to your table's column names
EVENT = "Event type"  # role: event_type
OUTCOME = "Outcome"  # role: outcome
X = "x (m)"  # role: x
Y = "y (m)"  # role: y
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

no_end = np.full(n_tackles + n_interceptions, np.nan)
df = pd.DataFrame(
    {
        EVENT: ["pass"] * n_passes + ["shot"] * n_shots + ["tackle"] * n_tackles + ["interception"] * n_interceptions,
        OUTCOME: np.concatenate([pass_outcome, shot_outcome, tackle_outcome, interception_outcome]),
        X: np.concatenate([pass_x, shot_x, tackle_x, interception_x]),
        Y: np.concatenate([pass_y, shot_y, tackle_y, interception_y]),
        END_X: np.concatenate([pass_end_x, shot_end_x, no_end]),
        END_Y: np.concatenate([pass_end_y, shot_end_y, no_end]),
    }
)

# Plot: the pitch is one series, each event type and outcome another
events = list(df[EVENT].dropna().unique())
outcomes = sorted(df[OUTCOME].dropna().unique())  # "successful" sorts first and is drawn solid
colors = [PITCH_LINE] + [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(events)) for _ in outcomes]

title = "scatter-pitch-events · python · pygal · anyplot.ai"
font = "DejaVu Sans, Helvetica, Arial, sans-serif"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PITCH_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    colors=tuple(colors),
    font_family=font,
    title_font_family=font,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    legend_font_family=font,
    value_font_size=36,
    tooltip_font_size=30,
    opacity=1.0,
    stroke_width=7,
    stroke_opacity=1.0,
    opacity_hover=1.0,
)

y_span = PITCH_WIDTH + 2 * PAD
x_span = y_span * PLOT_ASPECT
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=32,
    stroke=True,
    dots_size=0,
    show_dots=False,
    allow_interruptions=True,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    xrange=(PITCH_LENGTH / 2 - x_span / 2, PITCH_LENGTH / 2 + x_span / 2),
    range=(PITCH_WIDTH / 2 - y_span / 2, PITCH_WIDTH / 2 + y_span / 2),
    margin_bottom=20,
    margin_left=20,
    margin_right=20,
    margin_top=20,
    js=[],
)

chart.add(None, pitch_points, stroke_style={"width": 7, "linecap": "round", "linejoin": "round"})

for i, event in enumerate(events):
    glyph_solid, glyph_hollow, outline, radius = SHAPES[i % len(SHAPES)]
    for j, outcome in enumerate(outcomes):
        rows = df[(df[EVENT] == event) & (df[OUTCOME] == outcome)]
        solid = j == 0
        # A solid marker is the outline repeated at shrinking scales, a hollow one the outline alone
        scales = [1 - k * RING_GAP / radius for k in range(int(radius / RING_GAP))] if solid else [1.0]
        points = []
        for x, y, end_x, end_y in zip(rows[X], rows[Y], rows[END_X], rows[END_Y], strict=True):
            for s in scales:
                points += [(float(x + s * radius * px), float(y + s * radius * py)) for px, py in outline] + [None]
            if not (math.isnan(end_x) or math.isnan(end_y)):
                angle = math.atan2(end_y - y, end_x - x)
                lead = min(radius, 0.5 * math.hypot(end_x - x, end_y - y))
                head = [
                    (
                        end_x - HEAD_LEN * math.cos(angle + sign * HEAD_ANGLE),
                        end_y - HEAD_LEN * math.sin(angle + sign * HEAD_ANGLE),
                    )
                    for sign in (1, -1)
                ]
                points += [
                    (float(x + lead * math.cos(angle)), float(y + lead * math.sin(angle))),
                    (float(end_x), float(end_y)),
                    None,
                ]
                points += [
                    (float(head[0][0]), float(head[0][1])),
                    (float(end_x), float(end_y)),
                    (float(head[1][0]), float(head[1][1])),
                    None,
                ]
        name = f"{glyph_solid if solid else glyph_hollow} {str(event).title()} {'✓' if solid else '✗'}"
        chart.add(
            name,
            points,
            stroke_style={"width": 7, "linecap": "round", "linejoin": "round", "opacity": "1" if solid else "0.8"},
        )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
