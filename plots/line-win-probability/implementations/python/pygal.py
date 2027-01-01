"""anyplot.ai
line-win-probability: Win Probability Chart
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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
LABEL_CHAR_PLAYS = 1.12  # width of one label character, in plays on the x axis
LABEL_GAP = 2.0  # plays between the end of a label and its dot
LABEL_CLEARANCE = 7.0  # percentage points a label keeps from the 50% line and the axis floor
PERIOD_MARKS = {0: "Kickoff", 30: "Q2", 60: "Halftime", 90: "Q4", 120: "OT", 140: "Final"}

# Columns: set these to your table's column names
PLAY = "Game progression (play number)"  # role: game_time
WIN_PROB = "Gulls (home) win probability (%)"  # role: win_probability
EVENT = "Scoring event"  # role: event

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
# A fictional game, Gulls (home) vs Wolves (away): 120 regulation plays, then overtime
rng = np.random.default_rng(42)
n_plays = 140
regulation_plays = 120
steepness = 1.38  # how strongly a lead, per square root of the plays left, moves the probability
# (play, event, Gulls lead after the score)
scores = [
    (18, "Wolves FG 0-3", -3),
    (33, "Gulls TD 7-3", 4),
    (50, "Wolves TD 7-10", -3),
    (72, "Gulls TD 14-10", 4),
    (95, "Wolves TD 14-17", -3),
    (112, "Gulls FG 17-17", 0),
    (140, "Wolves FG 17-20", -3),
]
play_no = np.arange(n_plays + 1)
lead = np.zeros(n_plays + 1)
events = [""] * (n_plays + 1)
for play, label, lead_after in scores:
    lead[play:] = lead_after
    events[play] = label
# Logistic curve of the lead over the square root of the regulation plays left, with little noise
logit = steepness * lead / np.sqrt(np.maximum(regulation_plays - play_no, 1))
logit = logit * (1 + rng.normal(0, 0.04, n_plays + 1) * (np.array(events) == ""))
win_prob = 1 / (1 + np.exp(-logit))
win_prob[-1] = 0.0  # the overtime field goal ends the game: the Gulls lose
df = pd.DataFrame({PLAY: play_no, WIN_PROB: np.round(win_prob * 100, 1), EVENT: events})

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

# Event labels sit left of their dots, lifted off the 50% line and the axis floor where the dot is near them
marked = df.index[df[EVENT] != ""]
labels, dots = [], []
event_at = dict(zip(df[PLAY], df[EVENT], strict=True))
for i in marked:
    text = df.loc[i, EVENT]
    width = LABEL_CHAR_PLAYS * len(text)  # label width in plays at the 40 px value-label size
    y_label, gap = prob[i], LABEL_GAP
    if abs(y_label - BASELINE) < LABEL_CLEARANCE:  # lifted above the dot, so the label may end at its x
        y_label, gap = BASELINE + LABEL_CLEARANCE, 0.3
    y_label = max(y_label, LABEL_CLEARANCE)
    # pygal starts a label 40 px (about 2 plays) right of its anchor and prints it about 3 points below it
    labels.append({"value": (plays[i] - gap - width - 2, y_label + 3), "label": text})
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
chart.add("Gulls favored", home_fill, fill=True)
chart.add("Wolves favored", away_fill, fill=True)
# The win probability line itself
chart.add("Win probability", list(zip(plays, prob, strict=True)))
# The 50% reference line
chart.add("50% baseline", [(0, BASELINE), (plays.max(), BASELINE)])
# Scoring events: dots on the line, labels above peaks and below troughs
chart.add(
    "Scoring events",
    dots,
    stroke=False,
    show_dots=True,
    dots_size=17,
    formatter=lambda p: f"Play {p[0]:.0f}: {p[1]:.0f}%, {event_at[round(p[0])]}",
)
chart.add(None, labels, stroke=False, show_dots=True, dots_size=0.01)
chart.add(None, [corner], stroke=False, show_dots=True, dots_size=0.01)

# Save
chart.render_to_file(f"plot-{THEME}.html")
chart.render_to_png(f"plot-{THEME}.png")
