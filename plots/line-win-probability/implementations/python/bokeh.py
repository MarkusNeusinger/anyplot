"""anyplot.ai
line-win-probability: Win Probability Chart
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import (
    BoxAnnotation,
    ColumnDataSource,
    HoverTool,
    Label,
    Legend,
    LegendItem,
    NumeralTickFormatter,
    Span,
)
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint palette / theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: home team takes position 1, away team position 3
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
HOME_COLOR = IMPRINT_PALETTE[0]
AWAY_COLOR = IMPRINT_PALETTE[2]

# Constants
QUARTERS = 4  # a football game is four equal periods
BASELINE = 0.5  # even odds
ANNOTATED_EVENTS = 4  # label the scoring plays with the biggest probability swings

# Columns: set these to your table's column names
PLAY = "Play Number"  # role: game_time
WIN_PROB = "Win Probability (%)"  # role: win_probability
EVENT = "Event"  # role: event
HOME = "Eagles"  # role: extra
AWAY = "Cowboys"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
# Simulated NFL game, Eagles vs Cowboys: (play, label, Eagles points, Cowboys points, win probability after the play)
np.random.seed(42)
scoring_plays = [
    (8, "FG", 3, 0, 0.62),
    (22, "TD", 0, 7, 0.38),
    (35, "TD", 7, 0, 0.58),
    (48, "FG", 0, 3, 0.50),
    (55, "TD", 7, 0, 0.68),
    (72, "TD", 0, 7, 0.48),
    (85, "FG", 3, 0, 0.63),
    (105, "TD", 0, 7, 0.30),
    (112, "TD", 7, 0, 0.88),
]
n_plays = 121
plays = np.arange(n_plays)
prob = np.full(n_plays, 0.50)
home_pts = np.zeros(n_plays, dtype=int)
away_pts = np.zeros(n_plays, dtype=int)
event = [None] * n_plays
by_play = {play: (kind, hp, ap, p) for play, kind, hp, ap, p in scoring_plays}
current = 0.50
for i in range(1, n_plays):
    home_pts[i], away_pts[i] = home_pts[i - 1], away_pts[i - 1]
    if i in by_play:
        kind, hp, ap, current = by_play[i]
        home_pts[i] += hp
        away_pts[i] += ap
        who = "Eagles" if hp else "Cowboys"
        event[i] = f"{kind} {who} {home_pts[i]}-{away_pts[i]}"
    else:
        current = np.clip(current + np.random.normal(0, 0.015), 0.03, 0.97)
    prob[i] = current
prob[-1] = 1.0
smooth = np.convolve(prob, np.ones(3) / 3, mode="same")
smooth[0], smooth[-1] = 0.50, 1.0
for play in by_play:
    smooth[play] = prob[play]
df = pd.DataFrame({PLAY: plays, WIN_PROB: smooth, EVENT: event, HOME: home_pts, AWAY: away_pts})

# Plot
x = df[PLAY].to_numpy(dtype=float)
y = df[WIN_PROB].to_numpy(dtype=float)

# Insert the exact crossings of the 50% line so each fill changes color where the line crosses
side = y - BASELINE
cross = np.where(side[:-1] * side[1:] < 0)[0]
x_cross = x[cross] + (BASELINE - y[cross]) * (x[cross + 1] - x[cross]) / (y[cross + 1] - y[cross])
x_fill = np.sort(np.concatenate([x, x_cross]))
y_fill = np.interp(x_fill, x, y)
fill = ColumnDataSource(
    {
        "x": x_fill,
        "baseline": np.full(len(x_fill), BASELINE),
        "upper": np.maximum(y_fill, BASELINE),
        "lower": np.minimum(y_fill, BASELINE),
    }
)
source = ColumnDataSource(df)

# Title — well under the 67 character baseline, no scaling needed
title = "line-win-probability · python · bokeh · anyplot.ai"

# 3200×1800 landscape; toolbar_location=None keeps the canvas at the exact height
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=PLAY,
    y_axis_label=WIN_PROB,
    y_range=(-0.02, 1.02),
    x_range=(x.min() - 3, x.max() + 6),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Quarter boundaries come from the length of the game
q_edges = np.linspace(x.min(), x.max(), QUARTERS + 1)
for idx in range(1, QUARTERS, 2):
    p.add_layout(BoxAnnotation(left=q_edges[idx], right=q_edges[idx + 1], fill_color=INK, fill_alpha=0.03))

# Area fills — home team above 50%, away team below
home_fill = p.varea(x="x", y1="baseline", y2="upper", source=fill, fill_color=HOME_COLOR, fill_alpha=0.3)
away_fill = p.varea(x="x", y1="lower", y2="baseline", source=fill, fill_color=AWAY_COLOR, fill_alpha=0.3)

# Main probability line
p.line(x=PLAY, y=WIN_PROB, source=source, line_color=INK, line_width=4)

# Invisible scatter layer for hover targeting
hover_scatter = p.scatter(x=PLAY, y=WIN_PROB, source=source, size=22, fill_alpha=0, line_alpha=0)
hover = HoverTool(
    renderers=[hover_scatter],
    tooltips=[(PLAY, f"@{{{PLAY}}}"), ("Win probability", f"@{{{WIN_PROB}}}{{0.0%}}")],
    mode="vline",
)
p.add_tools(hover)

# 50% reference line
p.add_layout(Span(location=BASELINE, dimension="width", line_color=INK_MUTED, line_width=3, line_dash=[12, 6]))

# Quarter boundary lines and labels
for edge in q_edges[1:-1]:
    p.add_layout(Span(location=edge, dimension="height", line_color=INK_MUTED, line_width=2, line_dash="dotted"))
for q in range(QUARTERS):
    p.add_layout(
        Label(
            x=(q_edges[q] + q_edges[q + 1]) / 2,
            y=0.97,
            text=f"Q{q + 1}",
            text_font_size="22pt",
            text_color=INK_MUTED,
            text_align="center",
            text_font_style="bold",
        )
    )

# Annotate the scoring plays that caused the biggest swings, each beside its marker
swing = df[WIN_PROB].diff().abs().where(df[EVENT].notna())
key_plays = df.loc[swing.dropna().nlargest(ANNOTATED_EVENTS).index]
p.scatter(
    x=PLAY, y=WIN_PROB, source=ColumnDataSource(key_plays), size=14, fill_color=INK, line_color=PAGE_BG, line_width=3
)
for _, row in key_plays.iterrows():
    late = row[PLAY] > x.max() * 0.85
    rose = row.name > 0 and row[WIN_PROB] >= df[WIN_PROB].loc[row.name - 1]
    p.add_layout(
        Label(
            x=row[PLAY],
            y=row[WIN_PROB],
            text=row[EVENT],
            text_font_size="19pt",
            text_color=INK,
            text_font_style="bold",
            text_align="right" if late else "left",
            x_offset=-18 if late else 18,
            y_offset=-24 if rose else -4,
            background_fill_color=ELEVATED_BG,
            background_fill_alpha=0.88,
        )
    )

# Final score in the lower middle, clear of the line
final = df.iloc[-1]
p.add_layout(
    Label(
        x=(x.min() + x.max()) / 2,
        y=0.07,
        text=f"Final: {HOME} {final[HOME]} — {AWAY} {final[AWAY]}",
        text_font_size="26pt",
        text_color=INK,
        text_align="center",
        text_font_style="bold",
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.9,
    )
)

# Legend
legend = Legend(
    items=[LegendItem(label=HOME, renderers=[home_fill]), LegendItem(label=AWAY, renderers=[away_fill])],
    location="top_left",
    label_text_font_size="34pt",
    label_text_color=INK_SOFT,
    glyph_height=40,
    glyph_width=40,
    label_standoff=16,
    spacing=12,
    border_line_color=INK_SOFT,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.85,
    padding=20,
)
p.add_layout(legend)

# Y-axis as percentages
p.yaxis.ticker = [0, 0.25, 0.50, 0.75, 1.0]
p.yaxis.formatter = NumeralTickFormatter(format="0%")

# Text sizing — canonical values for 3200×1800
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Grid — subtle horizontal emphasis
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.08
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12
p.ygrid.grid_line_dash = [4, 4]

# Chrome — theme-adaptive
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = None
p.yaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Save — HTML (interactive) + PNG via headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Pin the viewport exactly: the headless window still reserves phantom title-bar height
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
