""" anyplot.ai
line-win-probability: Win Probability Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-04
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

# Imprint palette: home team takes position 1, the away team the semantic matte red
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
HOME_COLOR = IMPRINT_PALETTE[0]
AWAY_COLOR = IMPRINT_PALETTE[4]

# Constants
BASELINE = 50.0  # a win probability of 50 % is an even game
PERIOD_MARKS = {0: "Kickoff", 30: "Q2", 60: "Halftime", 90: "Q4", 120: "OT", 140: "Final"}

# Columns: set these to your table's column names
PLAY = "Game progression (play number)"  # role: game_time
WIN_PROB = "Home win probability (%)"  # role: win_probability
EVENT = "Scoring event"  # role: event

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
# A fictional game, Harbor Gulls (home) vs Summit Wolves (away): 120 regulation plays, then overtime
rng = np.random.default_rng(42)
n_plays = 140
# (play, home win probability, event): running score is home-away
key_moments = [
    (0, 0.50, ""),
    (18, 0.38, "SUM FG 0-3"),
    (33, 0.62, "HAR TD 7-3"),
    (50, 0.41, "SUM TD 7-10"),
    (60, 0.45, ""),
    (72, 0.64, "HAR TD 14-10"),
    (95, 0.26, "SUM TD 14-17"),
    (112, 0.55, "HAR FG 17-17"),
    (120, 0.50, ""),
    (140, 0.0, "SUM FG 17-20"),
]
win_prob = np.zeros(n_plays + 1)
for (p1, v1, _), (p2, v2, _) in zip(key_moments[:-1], key_moments[1:], strict=True):
    t = np.linspace(0, 1, p2 - p1, endpoint=False)
    smooth = v1 + (v2 - v1) * (3 * t**2 - 2 * t**3)
    win_prob[p1:p2] = np.clip(smooth + rng.normal(0, 0.012, p2 - p1) * (1 - 0.6 * t), 0.02, 0.98)
events = [""] * (n_plays + 1)
for play, prob, label in key_moments:
    win_prob[play] = prob
    events[play] = label
df = pd.DataFrame({PLAY: np.arange(n_plays + 1), WIN_PROB: np.round(win_prob * 100, 1), EVENT: events})

# Plot
plays = df[PLAY].to_numpy(dtype=float)
prob = df[WIN_PROB].to_numpy(dtype=float)

# Split the line at each crossing of the baseline so the fill changes color exactly there
cross_x, cross_y = [plays[0]], [prob[0]]
for i in range(len(plays) - 1):
    a, b = prob[i] - BASELINE, prob[i + 1] - BASELINE
    if a * b < 0:
        cross_x.append(plays[i] + (plays[i + 1] - plays[i]) * a / (a - b))
        cross_y.append(BASELINE)
    cross_x.append(plays[i + 1])
    cross_y.append(prob[i + 1])
home_fill = [(x, max(y, BASELINE)) for x, y in zip(cross_x, cross_y, strict=True)]
away_fill = [(x, min(y, BASELINE)) for x, y in zip(cross_x, cross_y, strict=True)]

# Event labels sit above a local peak and below a local trough, clear of the line
marked = df.index[df[EVENT] != ""]
labels_above, labels_below, dots = [], [], []
for i in marked:
    lo, hi = max(i - 6, 0), min(i + 6, len(df) - 1)
    is_peak = prob[i] > prob[lo : hi + 1].mean()
    text = df.loc[i, EVENT]
    half_width = 0.61 * len(text)  # label width in plays at the 40 px value-label size
    # pygal prints a label starting 40 px right of and about 4 points below its anchor
    x_text = plays[i] - 2 - half_width
    y_text = prob[i] + 11 if is_peak else prob[i] - 3
    if not is_peak and prob[i] < 20:  # a trough near the axis floor: label left of the point
        x_text, y_text = plays[i] - 13 - 2 * half_width, 10
    (labels_above if is_peak else labels_below).append({"value": (x_text, y_text), "label": text})
    dots.append((plays[i], prob[i]))

final_score = df.loc[marked[-1], EVENT].split()[-1] if len(marked) else "-"
corner = {"value": (plays.max() * 0.72, 94), "label": f"Final (OT): {final_score}"}

title = f"Gulls vs Wolves ({final_score} OT) · line-win-probability · python · pygal · anyplot.ai"
title_font_size = max(44, round(66 * 67 / len(title)))
font = "DejaVu Sans, Helvetica, Arial, sans-serif"

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(HOME_COLOR, AWAY_COLOR, INK, INK_MUTED, INK, "transparent", "transparent", "transparent"),
    font_family=font,
    title_font_family=font,
    label_font_family=font,
    major_label_font_family=font,
    legend_font_family=font,
    value_font_family=font,
    tooltip_font_family=font,
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=40,
    tooltip_font_size=36,
    value_label_font_size=40,
    value_label_colors=(INK,) * 8,
    value_colors=(INK,) * 8,
    value_label_font_family=font,
    stroke_width="8",
    opacity=0.45,
    opacity_hover=0.6,
    stroke_opacity=1.0,
    stroke_opacity_hover=1.0,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    guide_stroke_dasharray="3,6",
    major_guide_stroke_dasharray="3,6",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    title=title,
    x_title=PLAY,
    y_title=WIN_PROB,
    style=custom_style,
    zero=BASELINE,
    range=(0, 100),
    xrange=(0, float(plays.max())),
    x_labels=list(PERIOD_MARKS),
    x_value_formatter=lambda x: PERIOD_MARKS.get(round(x), ""),
    y_labels=list(range(0, 101, 10)),
    value_formatter=lambda y: f"{y:.0f}%",
    show_x_guides=True,
    show_y_guides=True,
    show_dots=False,
    legend_at_bottom=True,
    legend_at_bottom_columns=5,
    legend_box_size=30,
    margin_top=50,
    margin_left=80,
    margin_right=80,
    margin_bottom=60,
    truncate_label=-1,
    tooltip_fancy_mode=True,
    print_labels=True,
    # pygal's two stylesheets, plus: no outline on the fills, which would stroke a vertical edge at the last play
    css=["file://style.css", "file://graph.css", "inline:.serie-0 .line, .serie-1 .line {stroke-width: 0 !important}"],
)

# Fills between the line and the 50% baseline: home color above it, away color below
chart.add("Home team ahead", home_fill, fill=True)
chart.add("Away team ahead", away_fill, fill=True)
# The win probability line itself
chart.add("Win probability", list(zip(plays, prob, strict=True)))
# The 50% reference line
chart.add("50% baseline", [(0, BASELINE), (plays.max(), BASELINE)])
# Scoring events: dots on the line, labels above peaks and below troughs
chart.add("Scoring events", dots, stroke=False, show_dots=True, dots_size=17)
chart.add(None, labels_above, stroke=False, show_dots=True, dots_size=0.01)
chart.add(None, labels_below, stroke=False, show_dots=True, dots_size=0.01)
chart.add(None, [corner], stroke=False, show_dots=True, dots_size=0.01)

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
