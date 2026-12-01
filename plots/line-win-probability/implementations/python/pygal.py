"""anyplot.ai
line-win-probability: Win Probability Chart
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Semantic exception: the home team takes brand green (position 1), the away team matte red (position 5)
HOME_COLOR = IMPRINT_PALETTE[0]
AWAY_COLOR = IMPRINT_PALETTE[4]
EVENT_COLOR = IMPRINT_PALETTE[5]

# Constants
BASELINE = 50.0  # a coin-flip game: the reference line between the two teams' fills
HOME_TEAM = "CIN Bengals"
AWAY_TEAM = "KC Chiefs"
GAME_TITLE = "Bengals vs Chiefs (20-23 OT)"

# Columns: set these to your table's column names
PLAY = "Game progression (play number)"  # role: game_time
HOME_WP = "Home win probability (%)"  # role: win_probability
EVENT = "Scoring event"  # role: event
PERIOD = "Period"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
# 2022 AFC Championship: CIN Bengals (home) vs KC Chiefs (KC wins 23-20 in OT)
np.random.seed(42)
n_plays = 140  # regulation (0-120) plus overtime (120-140)
waypoints = [
    (0, 0.50),
    (18, 0.38),
    (33, 0.62),
    (50, 0.41),
    (60, 0.45),
    (72, 0.64),
    (95, 0.26),
    (112, 0.72),
    (120, 0.50),
    (140, 0.04),
]
scoring = {
    18: "KC FG 3-0",
    33: "CIN TD 7-3",
    50: "KC TD 13-7",
    72: "CIN TD 14-13",
    95: "KC TD 20-14",
    112: "CIN TD 20-20",
    140: "KC FG 23-20",
}
home_wp = np.zeros(n_plays + 1)
for (p1, v1), (p2, v2) in zip(waypoints[:-1], waypoints[1:], strict=True):
    t = np.linspace(0, 1, p2 - p1, endpoint=False)
    smooth = v1 + (v2 - v1) * (3 * t**2 - 2 * t**3)
    noise = np.random.normal(0, 0.012, p2 - p1) * (1 - 0.6 * t)
    home_wp[p1:p2] = np.clip(smooth + noise, 0.02, 0.98)
for p, v in waypoints:
    home_wp[p] = v
home_wp[n_plays] = 0.04
plays = np.arange(n_plays + 1)
df = pd.DataFrame(
    {
        PLAY: plays,
        HOME_WP: np.round(home_wp * 100, 1),
        EVENT: [scoring.get(p) for p in plays],
        PERIOD: np.select([plays < 30, plays < 60, plays < 90, plays < 120], ["Q1", "Q2", "Q3", "Q4"], "OT"),
    }
)

# Plot: reads only df and the constants above
x = df[PLAY].to_numpy(dtype=float)
y = df[HOME_WP].to_numpy(dtype=float)

# Insert the exact crossing of the baseline between rows, so each fill changes colour where the line crosses
xs, ys = [x[0]], [y[0]]
for x0, x1, y0, y1 in zip(x[:-1], x[1:], y[:-1], y[1:], strict=True):
    if (y0 - BASELINE) * (y1 - BASELINE) < 0:
        xs.append(x0 + (x1 - x0) * (BASELINE - y0) / (y1 - y0))
        ys.append(BASELINE)
    xs.append(x1)
    ys.append(y1)
xs, ys = np.array(xs), np.array(ys)

# Period markers: first play of each period, from the Period column
period_start = df.groupby(PERIOD, sort=False)[PLAY].min()
x_labels = [{"value": float(start), "label": str(name)} for name, start in period_start.items()]
x_labels.append({"value": float(x[-1]), "label": "Final"})

events = df.dropna(subset=[EVENT])
event_points = [
    {"value": (float(px), float(py)), "label": str(name), "formatter": lambda _, name=str(name): name}
    for px, py, name in zip(events[PLAY], events[HOME_WP], events[EVENT], strict=True)
]

# Title font shrinks with the length of the mandated title
title = f"{GAME_TITLE} · line-win-probability · python · pygal · anyplot.ai"
title_font_size = max(44, round(66 * 67 / len(title)))
FONT = "DejaVu Sans, Helvetica, Arial, sans-serif"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    # Series order: home fill, away fill, win-probability line, 50% line, events
    colors=(HOME_COLOR, AWAY_COLOR, INK, INK_MUTED, EVENT_COLOR),
    font_family=FONT,
    title_font_family=FONT,
    label_font_family=FONT,
    major_label_font_family=FONT,
    legend_font_family=FONT,
    value_font_family=FONT,
    tooltip_font_family=FONT,
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=42,
    value_colors=(INK,) * 5,
    value_label_font_size=42,
    stroke_width=7,
    tooltip_font_size=36,
    opacity=0.75,
    opacity_hover=0.9,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title=title,
    x_title=PLAY,
    y_title=HOME_WP,
    style=custom_style,
    zero=BASELINE,
    range=(0, 100),
    xrange=(float(x[0]) - 3, float(x[-1]) + 20),
    x_labels=x_labels,
    y_labels=[0, 25, 50, 75, 100],
    show_dots=False,
    show_x_guides=True,
    show_y_guides=True,
    legend_at_bottom=True,
    legend_box_size=32,
    value_formatter=lambda v: f"{v:.0f}",
    x_value_formatter=lambda v: f"{v:.0f}",
    margin_bottom=40,
    margin_left=60,
    margin_right=60,
    tooltip_fancy_mode=True,
    print_values=True,
    print_labels=False,
    print_values_position="top",
)

# Fills run from the 50% baseline to the line: home color above it, away color below it
chart.add(
    HOME_TEAM,
    list(zip(xs, np.maximum(ys, BASELINE), strict=True)),
    fill=True,
    stroke_style={"width": 0},
    print_values=False,
)
chart.add(
    AWAY_TEAM,
    list(zip(xs, np.minimum(ys, BASELINE), strict=True)),
    fill=True,
    stroke_style={"width": 0},
    print_values=False,
)
chart.add("Win probability", list(zip(x, y, strict=True)), stroke_style={"width": 8}, print_values=False)
chart.add(
    f"{BASELINE:.0f}% reference",
    [(x[0], BASELINE), (x[-1], BASELINE)],
    stroke_style={"width": 6, "dasharray": "24,12"},
    print_values=False,
)
chart.add("Scoring events", event_points, stroke=False, show_dots=True, dots_size=18, print_values=True)

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
