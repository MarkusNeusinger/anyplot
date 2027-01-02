""" anyplot.ai
scatter-shot-chart: Basketball Shot Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-02
"""

import math
import os
import re

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens — Imprint style guide
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Court structural colors (non-categorical, contextual)
COURT_LINE = "#B8A990" if THEME == "light" else "#7A6A5A"
COURT_BOARD = "#8C7E6E" if THEME == "light" else "#9A8A7A"
COURT_RIM = "#BD8233"  # Imprint ochre — approximates real orange rim, visible in both themes

# Imprint palette — semantic: made = good (green), missed = error (red)
MADE_COLOR = "#009E73"  # Imprint position 1 — brand green
MISSED_COLOR = "#AE3030"  # Imprint position 5 — matte red, semantic anchor for bad/loss/error

# Constants — NBA half-court dimensions in feet, origin at the basket center
THREE_PT_RADIUS = 23.75  # arc radius at the top of the key, centred on the rim
THREE_PT_CORNER_X = 22.0  # corner three-point line distance from the center line
COURT_HALF_WIDTH = 25.0  # the court is 50 ft wide
BASELINE_Y = -5.25  # baseline sits 5.25 ft behind the rim center
HALF_COURT_Y = BASELINE_Y + 47.0  # the court is 47 ft deep
BACKBOARD_Y = -1.25  # backboard is 4 ft in front of the baseline
PAINT_HALF_WIDTH = 8.0  # the paint is 16 ft wide
FT_LINE_Y = 13.75  # free-throw line, 15 ft from the backboard
FT_CIRCLE_RADIUS = 6.0
RESTRICTED_RADIUS = 4.0
RIM_RADIUS = 0.75
FREE_THROW_TYPE = "free-throw"  # shot_type value of free throws

# Columns: set these to your table's column names
X = "x"  # role: x
Y = "y"  # role: y
MADE = "made"  # role: made
SHOT_TYPE = "shot_type"  # role: shot_type
ZONE = "zone"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("shots.csv")
np.random.seed(42)
n_shots = 200
zones = np.random.choice(["paint", "midrange", "three", "free_throw"], n_shots, p=[0.30, 0.25, 0.35, 0.10])
xs = np.zeros(n_shots)
ys = np.zeros(n_shots)
outcomes = np.zeros(n_shots, dtype=bool)
types = []
for i in range(n_shots):
    if zones[i] == "paint":
        xs[i] = np.random.uniform(-8, 8)
        ys[i] = np.random.uniform(-1, 12)
        outcomes[i] = np.random.random() < 0.55
        types.append("2-pointer")
    elif zones[i] == "midrange":
        angle = np.random.uniform(0, math.pi)
        r = np.random.uniform(10, 22)
        xs[i] = r * math.cos(angle)
        ys[i] = r * math.sin(angle)
        outcomes[i] = np.random.random() < 0.40
        types.append("2-pointer")
    elif zones[i] == "three":
        angle = np.random.uniform(0.35, math.pi - 0.35)
        r = np.random.uniform(24, 26)
        xs[i] = r * math.cos(angle)
        ys[i] = r * math.sin(angle)
        if np.random.random() < 0.25:  # corner threes
            xs[i] = np.random.choice([-1, 1]) * (THREE_PT_CORNER_X + 0.4 + abs(np.random.normal(0, 0.5)))
            ys[i] = np.random.uniform(BASELINE_Y + 1, 8)
        outcomes[i] = np.random.random() < 0.36
        types.append("3-pointer")
    else:
        xs[i] = np.random.normal(0, 0.8)
        ys[i] = FT_LINE_Y + np.random.normal(0, 0.5)
        outcomes[i] = np.random.random() < 0.80
        types.append("free-throw")
df = pd.DataFrame({X: xs, Y: ys, MADE: outcomes, SHOT_TYPE: types, ZONE: zones})

# Plot: court geometry and shot series derive from the constants and df
a0 = math.acos(THREE_PT_CORNER_X / THREE_PT_RADIUS)
corner_y = THREE_PT_RADIUS * math.sin(a0)  # where the corner line meets the arc
three_pt_angles = np.linspace(a0, math.pi - a0, 80)
three_pt_arc = [(THREE_PT_RADIUS * math.cos(a), THREE_PT_RADIUS * math.sin(a)) for a in three_pt_angles]
three_pt_left_corner = [(-THREE_PT_CORNER_X, BASELINE_Y), (-THREE_PT_CORNER_X, corner_y)]
three_pt_right_corner = [(THREE_PT_CORNER_X, BASELINE_Y), (THREE_PT_CORNER_X, corner_y)]
paint = [
    (-PAINT_HALF_WIDTH, BASELINE_Y),
    (-PAINT_HALF_WIDTH, FT_LINE_Y),
    (PAINT_HALF_WIDTH, FT_LINE_Y),
    (PAINT_HALF_WIDTH, BASELINE_Y),
]
ft_top = np.linspace(0, math.pi, 40)
ft_circle_top = [(FT_CIRCLE_RADIUS * math.cos(a), FT_LINE_Y + FT_CIRCLE_RADIUS * math.sin(a)) for a in ft_top]
ft_bottom = np.linspace(math.pi, 2 * math.pi, 40)
ft_circle_bottom = [(FT_CIRCLE_RADIUS * math.cos(a), FT_LINE_Y + FT_CIRCLE_RADIUS * math.sin(a)) for a in ft_bottom]
restricted_arc = [
    (RESTRICTED_RADIUS * math.cos(a), RESTRICTED_RADIUS * math.sin(a)) for a in np.linspace(0, math.pi, 30)
]
backboard = [(-3, BACKBOARD_Y), (3, BACKBOARD_Y)]
rim = [(RIM_RADIUS * math.cos(a), RIM_RADIUS * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 30)]
baseline = [(-COURT_HALF_WIDTH, BASELINE_Y), (COURT_HALF_WIDTH, BASELINE_Y)]
sideline_left = [(-COURT_HALF_WIDTH, BASELINE_Y), (-COURT_HALF_WIDTH, HALF_COURT_Y)]
sideline_right = [(COURT_HALF_WIDTH, BASELINE_Y), (COURT_HALF_WIDTH, HALF_COURT_Y)]
half_court_line = [(-COURT_HALF_WIDTH, HALF_COURT_Y), (COURT_HALF_WIDTH, HALF_COURT_Y)]

# Axis limits follow the court (and the data, if it reaches beyond)
PAD = 0.6  # feet of room around the court outline
x_limit = max(COURT_HALF_WIDTH, df[X].abs().max()) + PAD
y_low = min(BASELINE_Y, df[Y].min()) - PAD
y_high = max(HALF_COURT_Y, df[Y].max()) + PAD

# FG% statistics by zone for legend labels
is_ft = df[SHOT_TYPE] == FREE_THROW_TYPE
is_lane = ~is_ft & (df[X].abs() <= PAINT_HALF_WIDTH) & (df[Y] <= FT_LINE_Y)  # field goals inside the lane outline
groups = [  # (mask, legend name, percentage label, marker radius, legend dot size)
    (is_lane, "Inside", "FG", 14, 15),
    (~is_lane & ~is_ft, "Perimeter", "FG", 9, 10),
    (is_ft, "Free Throws", "FT", 14, 15),
]

# Style — colors tuple covers court lines (1–10) + shot series (11–14)
# Court lines are structural/contextual, not categorical data
font = "DejaVu Sans, Helvetica, Arial, sans-serif"
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=PAGE_BG,  # guides off, colour matches bg for safety
    colors=(
        COURT_LINE,  # 1: baseline
        COURT_LINE,  # sideline left
        COURT_LINE,  # sideline right
        COURT_LINE,  # half-court line
        COURT_LINE,  # 2: three-point arc
        COURT_LINE,  # 3: corner left
        COURT_LINE,  # 4: corner right
        COURT_LINE,  # 5: paint rectangle
        COURT_LINE,  # 6: free-throw circle top
        COURT_LINE,  # 7: free-throw circle bottom (dashed)
        COURT_LINE,  # 8: restricted arc
        COURT_BOARD,  # 9: backboard (darker)
        COURT_RIM,  # 10: rim (Imprint ochre ≈ real orange)
        MADE_COLOR,  # Made Inside — Imprint green, large markers
        MISSED_COLOR,  # Missed Inside — Imprint red, large markers
        MADE_COLOR,  # Made Perimeter — Imprint green, smaller markers
        MISSED_COLOR,  # Missed Perimeter — Imprint red, smaller markers
        MADE_COLOR,  # Made Free Throws — Imprint green, large markers
        MISSED_COLOR,  # Missed Free Throws — Imprint red, large markers
    ),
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
    opacity=0.82,
    opacity_hover=1.0,
)

title = "scatter-shot-chart · python · pygal · anyplot.ai"

# Chart — 2400×2400 square for 1:1 court aspect ratio
chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title=title,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=36,
    stroke=True,
    dots_size=0,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    xrange=(-x_limit, x_limit),
    range=(y_low, y_high),
    margin_bottom=-330,
    margin_left=145,
    margin_right=145,
    margin_top=150,
    print_values=False,
    print_zeroes=False,
    tooltip_border_radius=8,
    tooltip_fancy_mode=True,
    truncate_legend=-1,
    value_formatter=lambda val: f"{val:.1f} ft",
    # pygal's base CSS pins `.reactive` paths to a 1px stroke, so court-line widths need a rule that outranks it
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.series .line.reactive{stroke-width:7px !important}"
        ".series.serie-11 .line.reactive{stroke-width:12px !important}"
        ".series.serie-12 .line.reactive{stroke-width:8px !important}",
    ],
)

# Court markings — drawn as stroke series (no dots)
line_style = {"width": 7, "linecap": "round", "linejoin": "round"}
thin_style = {"width": 6, "linecap": "round", "linejoin": "round"}

chart.add(None, baseline, stroke=True, show_dots=False, stroke_style={"width": 8, "linecap": "round"})
chart.add(None, sideline_left, stroke=True, show_dots=False, stroke_style=line_style)
chart.add(None, sideline_right, stroke=True, show_dots=False, stroke_style=line_style)
chart.add(None, half_court_line, stroke=True, show_dots=False, stroke_style=line_style)
chart.add(None, three_pt_arc, stroke=True, show_dots=False, stroke_style=line_style)
chart.add(None, three_pt_left_corner, stroke=True, show_dots=False, stroke_style=line_style)
chart.add(None, three_pt_right_corner, stroke=True, show_dots=False, stroke_style=line_style)
chart.add(None, paint, stroke=True, show_dots=False, stroke_style=line_style)
chart.add(None, ft_circle_top, stroke=True, show_dots=False, stroke_style=thin_style)
chart.add(
    None,
    ft_circle_bottom,
    stroke=True,
    show_dots=False,
    stroke_style={"width": 6, "linecap": "round", "dasharray": "20,14"},
)
chart.add(None, restricted_arc, stroke=True, show_dots=False, stroke_style=thin_style)
chart.add(None, backboard, stroke=True, show_dots=False, stroke_style={"width": 12, "linecap": "round"})
chart.add(None, rim, stroke=True, show_dots=False, stroke_style={"width": 8, "linecap": "round"})


# Shot data — 4 series preserve zone-specific FG% in legend
# Inside shots: larger markers (paint / free-throw zone); perimeter: smaller markers
def shot_points(rows, made_flag, radius):
    outcome = "Made" if made_flag else "Missed"
    return [
        {"value": (float(r[X]), float(r[Y])), "label": f"{r[SHOT_TYPE]} ({r[ZONE]}) — {outcome}", "node": {"r": radius}}
        for _, r in rows.iterrows()
    ]


def point_formatter(val):
    return f"({val[0]:.1f}, {val[1]:.1f}) ft" if isinstance(val, (list, tuple)) else str(val)


# One legend row per group (made, missed); a group without shots has no entry
for mask, group, pct_label, radius, dots in groups:
    rows = df[mask]
    if rows.empty:
        continue
    made_rows = rows[rows[MADE]]
    missed_rows = rows[~rows[MADE]]
    pct = len(made_rows) / len(rows) * 100
    for made_flag, subset in ((True, made_rows), (False, missed_rows)):
        if subset.empty:
            continue
        if made_flag:
            name = f"Made {group} — {pct:.0f}% {pct_label} ({len(made_rows)}/{len(rows)})"
        else:
            name = f"Missed {group} ({len(missed_rows)})"
        chart.add(name, shot_points(subset, made_flag, radius), stroke=False, dots_size=dots, formatter=point_formatter)

# Legend keys: pygal draws equal squares, so each key becomes a circle the size of its series' dots
svg = chart.render().decode()
for serie, (_, _, _, radius, _) in enumerate(groups):
    for offset in (13 + 2 * serie, 14 + 2 * serie):
        pattern = re.compile(
            r'<rect x="([\d.]+)" y="([\d.]+)" width="36" height="36" class="color-%d reactive" />' % offset
        )
        svg = pattern.sub(
            lambda m, r=radius, c=offset: (
                f'<circle cx="{float(m[1]) + 18}" cy="{float(m[2]) + 18}" r="{r}" class="color-{c} reactive" />'
            ),
            svg,
        )

# Save — theme-suffixed for pipeline (light + dark runs)
cairosvg.svg2png(bytestring=svg.encode(), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(svg)
