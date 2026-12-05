""" anyplot.ai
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

# Soccer pitch background — semantic green (grass), adapts saturation per theme
PITCH_BG = "#276b2e" if THEME == "light" else "#1b3b1f"

# Imprint palette — 8 event series in canonical order, first = brand green
IMPRINT_EVENTS = (
    "#009E73",  # Pass ✓ — brand green, first data series
    "#C475FD",  # Pass ✗ — lavender
    "#4467A3",  # Shot ✓ — blue
    "#BD8233",  # Shot ✗ — ochre
    "#AE3030",  # Tackle ✓ — matte red (semantic: defensive stop)
    "#2ABCCD",  # Tackle ✗ — cyan
    "#954477",  # Intercept ✓ — rose
    "#99B314",  # Intercept ✗ — lime
)

# Constants
# Pitch markings — FIFA standard coordinates, the same pitch for any match
pitch_outline = [(0, 0), (105, 0), (105, 68), (0, 68), (0, 0)]
halfway_line = [(52.5, 0), (52.5, 68)]
left_penalty = [(0, 13.84), (16.5, 13.84), (16.5, 54.16), (0, 54.16)]
right_penalty = [(105, 13.84), (88.5, 13.84), (88.5, 54.16), (105, 54.16)]
left_goal_area = [(0, 24.84), (5.5, 24.84), (5.5, 43.16), (0, 43.16)]
right_goal_area = [(105, 24.84), (99.5, 24.84), (99.5, 43.16), (105, 43.16)]

center_circle_angles = np.linspace(0, 2 * math.pi, 60)
center_circle = [(52.5 + 9.15 * math.cos(a), 34 + 9.15 * math.sin(a)) for a in center_circle_angles]

left_arc_angles = np.linspace(-0.65, 0.65, 20)
left_penalty_arc = [(11 + 9.15 * math.cos(a), 34 + 9.15 * math.sin(a)) for a in left_arc_angles]

right_arc_angles = np.linspace(math.pi - 0.65, math.pi + 0.65, 20)
right_penalty_arc = [(94 + 9.15 * math.cos(a), 34 + 9.15 * math.sin(a)) for a in right_arc_angles]

corner_angles_bl = np.linspace(0, math.pi / 2, 10)
corner_bl = [(math.cos(a), math.sin(a)) for a in corner_angles_bl]
corner_angles_br = np.linspace(math.pi / 2, math.pi, 10)
corner_br = [(105 + math.cos(a), math.sin(a)) for a in corner_angles_br]
corner_angles_tr = np.linspace(math.pi, 3 * math.pi / 2, 10)
corner_tr = [(105 + math.cos(a), 68 + math.sin(a)) for a in corner_angles_tr]
corner_angles_tl = np.linspace(3 * math.pi / 2, 2 * math.pi, 10)
corner_tl = [(math.cos(a), 68 + math.sin(a)) for a in corner_angles_tl]

# Goal posts — thin rectangles extending outward from each goal mouth
goal_y_min = 34 - 3.66  # 30.34
goal_y_max = 34 + 3.66  # 37.66
left_goal_post = [(-2.4, goal_y_min), (0, goal_y_min), (0, goal_y_max), (-2.4, goal_y_max), (-2.4, goal_y_min)]
right_goal_post = [(107.4, goal_y_min), (105, goal_y_min), (105, goal_y_max), (107.4, goal_y_max), (107.4, goal_y_min)]

# Outcome order within each event type: the successful series first
OUTCOMES = ["successful", "unsuccessful"]

# Legend name, hover label, dot size and line style per (event type, outcome) of the spec;
# any other event type falls back to its own name. A label with "to_end" shows the end position.
EVENT_STYLE = {
    ("pass", "successful"): {
        "name": "Pass ✓",
        "label": "Pass",
        "to_end": True,
        "dots_size": 7,
        "stroke_style": {"width": 2, "linecap": "round", "opacity": "0.85"},
    },
    ("pass", "unsuccessful"): {
        "name": "Pass ✗",
        "label": "Pass ✗",
        "to_end": True,
        "dots_size": 7,
        "stroke_style": {"width": 2, "linecap": "round", "dasharray": "8,6", "opacity": "0.75"},
    },
    ("shot", "successful"): {
        "name": "Shot ✓ (goal)",
        "label": "⚽ Goal!",
        "dots_size": 22,
        "stroke_style": {"width": 7, "linecap": "round", "opacity": "0.65"},
    },
    ("shot", "unsuccessful"): {
        "name": "Shot ✗",
        "label": "Shot missed",
        "dots_size": 14,
        "stroke_style": {"width": 5, "linecap": "round", "dasharray": "6,4", "opacity": "0.65"},
    },
    ("tackle", "successful"): {"name": "Tackle ✓", "label": "Tackle won", "dots_size": 18},
    ("tackle", "unsuccessful"): {"name": "Tackle ✗", "label": "Tackle lost", "dots_size": 12},
    ("interception", "successful"): {"name": "Intercept ✓", "label": "Interception", "dots_size": 16},
    ("interception", "unsuccessful"): {"name": "Intercept ✗", "label": "Intercept missed", "dots_size": 11},
}
DEFAULT_STROKE = {"width": 3, "linecap": "round", "opacity": "0.75"}

# Columns: set these to your table's column names
X = "Pitch x (m)"  # role: x
Y = "Pitch y (m)"  # role: y
EVENT = "Event type"  # role: event_type
OUTCOME = "Outcome"  # role: outcome
END_X = "End x (m)"  # role: end_x
END_Y = "End y (m)"  # role: end_y

# Data: replace this block with your own events, for example df = pd.read_csv("match_events.csv")
# Synthetic match events on a FIFA 105 m × 68 m pitch; tackles and interceptions have no end position
np.random.seed(42)

n_passes = 35
n_shots = 12
n_tackles = 18
n_interceptions = 14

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
        pd.DataFrame(
            {X: pass_x, Y: pass_y, EVENT: "pass", OUTCOME: pass_outcome, END_X: pass_end_x, END_Y: pass_end_y}
        ),
        pd.DataFrame(
            {X: shot_x, Y: shot_y, EVENT: "shot", OUTCOME: shot_outcome, END_X: shot_end_x, END_Y: shot_end_y}
        ),
        pd.DataFrame({X: tackle_x, Y: tackle_y, EVENT: "tackle", OUTCOME: tackle_outcome}),
        pd.DataFrame({X: interception_x, Y: interception_y, EVENT: "interception", OUTCOME: interception_outcome}),
    ],
    ignore_index=True,
)

# Plot: event series are grouped from df by event type and outcome
# Style — 16 white pitch-marking colors + 8 Imprint event colors
PITCH_LINE = "#ffffffcc"
COLORS = tuple([PITCH_LINE] * 16) + IMPRINT_EVENTS

font = "DejaVu Sans, Helvetica, Arial, sans-serif"
title = "scatter-pitch-events · python · pygal · anyplot.ai"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PITCH_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    colors=COLORS,
    font_family=font,
    title_font_family=font,
    title_font_size=66,
    label_font_size=56,
    major_label_font_size=44,
    legend_font_size=44,
    legend_font_family=font,
    value_font_size=36,
    tooltip_font_size=30,
    tooltip_font_family=font,
    opacity=0.9,
    opacity_hover=1.0,
    stroke_opacity=0.9,
    stroke_opacity_hover=1,
)

# Chart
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
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    xrange=(-5, 110),
    range=(-5, 73),
    margin_bottom=120,
    margin_left=20,
    margin_right=20,
    margin_top=60,
    print_values=False,
    print_zeroes=False,
    tooltip_border_radius=8,
    tooltip_fancy_mode=True,
    js=[],
)

# Pitch markings as line series (None title = excluded from legend)
thin = {"width": 4, "linecap": "round", "linejoin": "round"}

chart.add(
    None,
    pitch_outline,
    stroke=True,
    show_dots=False,
    stroke_style={"width": 6, "linecap": "round", "linejoin": "round"},
)
chart.add(None, halfway_line, stroke=True, show_dots=False, stroke_style=thin)
chart.add(None, left_penalty, stroke=True, show_dots=False, stroke_style=thin)
chart.add(None, right_penalty, stroke=True, show_dots=False, stroke_style=thin)
chart.add(None, left_goal_area, stroke=True, show_dots=False, stroke_style=thin)
chart.add(None, right_goal_area, stroke=True, show_dots=False, stroke_style=thin)
chart.add(None, center_circle, stroke=True, show_dots=False, stroke_style=thin)
chart.add(None, [(52.5, 34)], stroke=False, dots_size=6)
chart.add(None, left_penalty_arc, stroke=True, show_dots=False, stroke_style=thin)
chart.add(None, right_penalty_arc, stroke=True, show_dots=False, stroke_style=thin)
chart.add(None, corner_bl, stroke=True, show_dots=False, stroke_style={"width": 3, "linecap": "round"})
chart.add(None, corner_br, stroke=True, show_dots=False, stroke_style={"width": 3, "linecap": "round"})
chart.add(None, corner_tr, stroke=True, show_dots=False, stroke_style={"width": 3, "linecap": "round"})
chart.add(None, corner_tl, stroke=True, show_dots=False, stroke_style={"width": 3, "linecap": "round"})
chart.add(
    None,
    left_goal_post,
    stroke=True,
    show_dots=False,
    stroke_style={"width": 5, "linecap": "round", "linejoin": "round"},
)
chart.add(
    None,
    right_goal_post,
    stroke=True,
    show_dots=False,
    stroke_style={"width": 5, "linecap": "round", "linejoin": "round"},
)

# Event series: one per event type (data order) and outcome (OUTCOMES order). A group with
# end positions draws each event as a directional line (pygal None-break technique), any
# other group as scatter dots.
outcome_order = sorted(
    df[OUTCOME].dropna().unique(), key=lambda o: OUTCOMES.index(o) if o in OUTCOMES else len(OUTCOMES)
)
for event in df[EVENT].dropna().unique():
    for outcome in outcome_order:
        group = df[(df[EVENT] == event) & (df[OUTCOME] == outcome)]
        if group.empty:
            continue
        style = EVENT_STYLE.get(
            (event, outcome), {"name": f"{event} ({outcome})", "label": str(event), "dots_size": 12}
        )
        if group[END_X].notna().any():
            lines = []
            for sx, sy, ex, ey in zip(
                group[X].tolist(), group[Y].tolist(), group[END_X].tolist(), group[END_Y].tolist(), strict=True
            ):
                label = f"{style['label']} → ({ex:.0f}, {ey:.0f})" if style.get("to_end") else style["label"]
                lines.append({"value": (sx, sy), "label": label})
                lines.append((ex, ey))
                lines.append(None)
            chart.add(
                style["name"],
                lines,
                stroke=True,
                show_dots=True,
                dots_size=style["dots_size"],
                stroke_style=style.get("stroke_style", DEFAULT_STROKE),
            )
        else:
            points = [
                {"value": (x, y), "label": style["label"]}
                for x, y in zip(group[X].tolist(), group[Y].tolist(), strict=True)
            ]
            chart.add(style["name"], points, stroke=False, dots_size=style["dots_size"])

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
