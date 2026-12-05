""" anyplot.ai
scatter-pitch-events: Soccer Pitch Event Map
Library: pygal 3.1.3 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-05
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

# Pitch surface: pale grass on the light page, deep grass on the dark page, so the
# event colors keep their contrast against it; markings contrast with the grass
PITCH_BG = "#E4EDDC" if THEME == "light" else "#1F2A20"
PITCH_LINE = "#7E9C76" if THEME == "light" else "#C9D6C3"

# Imprint palette — one color per event type in canonical order, first = brand green
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
# Pitch markings — FIFA standard coordinates (105 m × 68 m), the same pitch for any match
PITCH_LENGTH, PITCH_WIDTH = 105, 68
PITCH_PAD_X, PITCH_PAD_Y = 5, 3.5  # grass around the lines (m); 115 × 75 m keeps the canvas ratio
pitch_outline = [(0, 0), (105, 0), (105, 68), (0, 68), (0, 0)]
halfway_line = [(52.5, 0), (52.5, 68)]
left_penalty = [(0, 13.84), (16.5, 13.84), (16.5, 54.16), (0, 54.16)]
right_penalty = [(105, 13.84), (88.5, 13.84), (88.5, 54.16), (105, 54.16)]
left_goal_area = [(0, 24.84), (5.5, 24.84), (5.5, 43.16), (0, 43.16)]
right_goal_area = [(105, 24.84), (99.5, 24.84), (99.5, 43.16), (105, 43.16)]

center_circle = [(52.5 + 9.15 * math.cos(a), 34 + 9.15 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 72)]
left_penalty_arc = [(11 + 9.15 * math.cos(a), 34 + 9.15 * math.sin(a)) for a in np.linspace(-0.93, 0.93, 24)]
right_penalty_arc = [
    (94 + 9.15 * math.cos(a), 34 + 9.15 * math.sin(a)) for a in np.linspace(math.pi - 0.93, math.pi + 0.93, 24)
]

corner_arcs = [
    [(cx + math.cos(a), cy + math.sin(a)) for a in np.linspace(start, start + math.pi / 2, 10)]
    for cx, cy, start in [(0, 0, 0), (105, 0, math.pi / 2), (105, 68, math.pi), (0, 68, 3 * math.pi / 2)]
]

# Goal posts — 7.32 m goal mouth, 2 m deep net box behind each goal line
left_goal = [(0, 30.34), (-2, 30.34), (-2, 37.66), (0, 37.66)]
right_goal = [(105, 30.34), (107, 30.34), (107, 37.66), (105, 37.66)]

# Marking line widths (px)
PITCH_MARKINGS = [
    (pitch_outline, 6),
    (halfway_line, 4),
    (left_penalty, 4),
    (right_penalty, 4),
    (left_goal_area, 4),
    (right_goal_area, 4),
    (center_circle, 4),
    (left_penalty_arc, 4),
    (right_penalty_arc, 4),
    *[(arc, 3) for arc in corner_arcs],
    (left_goal, 5),
    (right_goal, 5),
]
SPOTS = [(52.5, 34), (11, 34), (94, 34)]  # center spot and penalty spots

# Marker shape per event type, in the order the event types appear; a circle is
# pygal's own dot, the other shapes are SVG marker glyphs (points around 0, 0)
STAR = [
    ((19 if k % 2 == 0 else 8.5) * math.sin(k * math.pi / 5), -(19 if k % 2 == 0 else 8.5) * math.cos(k * math.pi / 5))
    for k in range(10)
]
SHAPES = [
    ("circle", None),
    ("star", STAR),
    ("triangle", [(0, -17), (15, 11), (-15, 11)]),
    ("diamond", [(0, -17), (13, 0), (0, 17), (-13, 0)]),
    ("square", [(-12, -12), (12, -12), (12, 12), (-12, 12)]),
]
HOLLOW_SCALE = 0.5  # a hollow glyph is its shape with this inner share cut out in the pitch color
SHAPE_GLYPH = {"circle": "●○", "star": "★☆", "triangle": "▲△", "diamond": "◆◇", "square": "■□"}
DOT_RADIUS = 10  # circle marker radius (px)

# Outcome order within each event type; the successful outcome is drawn filled,
# any other outcome hollow and dashed
OUTCOMES = ["successful", "unsuccessful"]
EVENT_NAMES = {"pass": "Pass", "shot": "Shot", "tackle": "Tackle", "interception": "Interception"}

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

# Plot: event series are grouped from df by event type (color, shape) and outcome (fill)
event_types = list(df[EVENT].dropna().unique())
outcome_order = sorted(
    df[OUTCOME].dropna().unique(), key=lambda o: OUTCOMES.index(o) if o in OUTCOMES else len(OUTCOMES)
)
groups = [
    (i, event, outcome)
    for i, event in enumerate(event_types)
    for outcome in outcome_order
    if ((df[EVENT] == event) & (df[OUTCOME] == outcome)).any()
]

# Series colors: the pitch markings first, then each event series in its event type's color
n_markings = len(PITCH_MARKINGS) + 1
colors = [PITCH_LINE] * n_markings + [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, _, _ in groups]

font = "DejaVu Sans, Helvetica, Arial, sans-serif"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PITCH_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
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
    tooltip_font_family=font,
    opacity=1,
    opacity_hover=1,
    stroke_opacity=0.9,
    stroke_opacity_hover=1,
    dot_opacity=1,
)

# Marker glyphs (filled or hollow) and arrowheads per event series, attached to the
# segments pygal draws through CSS marker-start / marker-end. Line widths go in the same
# way: pygal's own .reactive rule would hold every line at 1 px
defs = []
css = [
    f"inline:.serie-{index} .line {{ stroke-width: {width}px !important; }}"
    for index, (_, width) in enumerate(PITCH_MARKINGS)
]
for k, (i, event, outcome) in enumerate(groups):
    index = n_markings + k
    color = colors[index]
    filled = outcome == outcome_order[0]
    shape, points = SHAPES[i % len(SHAPES)]
    defs.append(
        f'<marker id="arrow-{index}" markerUnits="userSpaceOnUse" viewBox="-24 -12 26 24" refX="0" refY="0" '
        f'markerWidth="26" markerHeight="24" orient="auto"><path d="M 0 0 L -22 -9 L -16 0 L -22 9 Z" '
        f'fill="{color}" stroke="none"/></marker>'
    )
    if points:
        outer = " ".join(f"{px:.1f},{py:.1f}" for px, py in points)
        inner = " ".join(f"{px * HOLLOW_SCALE:.1f},{py * HOLLOW_SCALE:.1f}" for px, py in points)
        cutout = "" if filled else f'<polygon points="{inner}" fill="{PITCH_BG}" stroke="none"/>'
        defs.append(
            f'<marker id="glyph-{index}" markerUnits="userSpaceOnUse" viewBox="-21 -21 42 42" refX="0" refY="0" '
            f'markerWidth="42" markerHeight="42" orient="0"><polygon points="{outer}" fill="{color}" '
            f'stroke="none"/>{cutout}</marker>'
        )
    has_end = ((df[EVENT] == event) & (df[OUTCOME] == outcome) & df[END_X].notna()).any()
    starts = f"marker-start: url(#glyph-{index});" if points else ""
    ends = f"marker-end: url(#arrow-{index});" if has_end else ""
    width = 3.5 if has_end else 0
    dashes = "" if filled else "stroke-dasharray: 10, 7;"
    css.append(f"inline:.serie-{index} .line {{ stroke-width: {width}px !important; {dashes} {starts} {ends} }}")
    if not filled:
        css.append(
            f"inline:#activate-serie-{index} rect "
            f"{{ fill: {PAGE_BG} !important; stroke: {color} !important; stroke-width: 5px !important; }}"
        )

# Chart: plot area kept at the pitch's metres-per-pixel on both axes (115 × 75 m view)
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="scatter-pitch-events · python · pygal · anyplot.ai",
    show_legend=True,
    legend_at_bottom=False,
    legend_box_size=36,
    truncate_legend=-1,
    stroke=True,
    allow_interruptions=True,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    xrange=(-PITCH_PAD_X, PITCH_LENGTH + PITCH_PAD_X),
    range=(-PITCH_PAD_Y, PITCH_WIDTH + PITCH_PAD_Y),
    margin_top=105,
    margin_bottom=115,
    margin_left=40,
    margin_right=40,
    print_values=False,
    tooltip_border_radius=8,
    tooltip_fancy_mode=True,
    defs=defs,
    css=["file://style.css", "file://graph.css", *css],
    js=[],
)

# Pitch markings as unlabeled line series (None title = excluded from legend)
for line, _ in PITCH_MARKINGS:
    chart.add(None, line, show_dots=False, stroke_style={"linecap": "round", "linejoin": "round"})
chart.add(None, SPOTS, stroke=False, dots_size=6)

# Event series: each event is one segment of a None-broken line, from its position to its
# end position, or a zero-length segment where the data gives none; the first point's
# dot carries the hover label and, for circle-shaped types, is the visible marker
for k, (i, event, outcome) in enumerate(groups):
    color = colors[n_markings + k]
    filled = outcome == outcome_order[0]
    shape, points = SHAPES[i % len(SHAPES)]
    name = EVENT_NAMES.get(event, str(event).capitalize())
    glyph = SHAPE_GLYPH[shape][0 if filled else 1]
    # an event without a start position cannot be placed on the pitch
    group = df[(df[EVENT] == event) & (df[OUTCOME] == outcome)].dropna(subset=[X, Y])

    if points is None:
        dot_style = f"fill: {color if filled else PITCH_BG}; stroke: {color}; stroke-width: 4"
    else:
        dot_style = "fill-opacity: 0; stroke-opacity: 0"
    values = []
    for sx, sy, ex, ey in zip(
        group[X].tolist(), group[Y].tolist(), group[END_X].tolist(), group[END_Y].tolist(), strict=True
    ):
        ends = not (pd.isna(ex) or pd.isna(ey))
        label = f"{name} ({outcome})" + (f" → ({ex:.0f}, {ey:.0f})" if ends else "")
        values.append({"value": (sx, sy), "label": label, "node": {"r": DOT_RADIUS, "style": dot_style}})
        values.append({"value": (ex, ey) if ends else (sx, sy), "node": {"r": 0}})
        values.append(None)

    chart.add(f"{glyph} {name} – {outcome}", values, stroke=True, show_dots=True, stroke_style={"linecap": "round"})

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
