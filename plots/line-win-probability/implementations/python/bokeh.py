"""anyplot.ai
line-win-probability: Win Probability Chart
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

import base64
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import (
    BoxAnnotation,
    ColumnDataSource,
    FixedTicker,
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


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: home team takes position 1, the away team position 3
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
HOME_COLOR = IMPRINT_PALETTE[0]
AWAY_COLOR = IMPRINT_PALETTE[2]

# Constants
BASELINE = 0.5  # a win probability of 50 percent: the two teams are even
QUARTERS = 4  # a game has four quarters
LABELLED_SWINGS = 4  # the biggest jumps at scoring events get a label

# Columns: set these to your table's column names
PLAY = "Play number"  # role: game_time
WIN_PROB = "Eagles win probability"  # role: win_probability
EVENT = "Event"  # role: event
HOME_TEAM = "Home team"  # role: extra
AWAY_TEAM = "Away team"  # role: extra
HOME_SCORE = "Home score"  # role: extra
AWAY_SCORE = "Away score"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
np.random.seed(42)
# (play, label, win probability after the play, home score, away score)
game_events = [
    (8, "FG Eagles 3-0", 0.62, 3, 0),
    (22, "TD Cowboys 3-7", 0.38, 3, 7),
    (35, "TD Eagles 10-7", 0.58, 10, 7),
    (48, "FG Cowboys 10-10", 0.50, 10, 10),
    (55, "TD Eagles 17-10", 0.68, 17, 10),
    (72, "TD Cowboys 17-17", 0.48, 17, 17),
    (85, "FG Eagles 20-17", 0.63, 20, 17),
    (95, "INT Eagles", 0.72, 20, 17),
    (105, "TD Cowboys 20-24", 0.30, 20, 24),
    (112, "TD Eagles 27-24", 0.88, 27, 24),
    (118, "Turnover on downs", 0.97, 27, 24),
]
by_play = {play: (label, prob, home, away) for play, label, prob, home, away in game_events}

plays = np.arange(0, 121)
raw_prob = np.full(121, 0.50)
labels = [""] * 121
home_score = np.zeros(121, dtype=int)
away_score = np.zeros(121, dtype=int)
current = 0.50
for i in range(1, 121):
    if i in by_play:
        labels[i], current, home_score[i], away_score[i] = by_play[i]
    else:
        current = np.clip(current + np.random.normal(0, 0.015), 0.03, 0.97)
        home_score[i], away_score[i] = home_score[i - 1], away_score[i - 1]
    raw_prob[i] = current
raw_prob[120] = 1.0

smooth_prob = np.convolve(raw_prob, np.ones(3) / 3, mode="same")
smooth_prob[0], smooth_prob[120] = 0.50, 1.0
for play in by_play:
    smooth_prob[play] = raw_prob[play]

df = pd.DataFrame(
    {
        PLAY: plays,
        WIN_PROB: smooth_prob,
        EVENT: labels,
        HOME_TEAM: "Eagles",
        AWAY_TEAM: "Cowboys",
        HOME_SCORE: home_score,
        AWAY_SCORE: away_score,
    }
)

# Plot: reads only df and the constants above
x = df[PLAY].to_numpy(float)
y = df[WIN_PROB].to_numpy(float)

# Insert the exact crossing of the 50% line so each fill switches where the line crosses
before = np.flatnonzero((y[:-1] - BASELINE) * (y[1:] - BASELINE) < 0)
cross_x = x[before] + (BASELINE - y[before]) / (y[before + 1] - y[before]) * (x[before + 1] - x[before])
fill_x = np.insert(x, before + 1, cross_x)
fill_y = np.insert(y, before + 1, BASELINE)
fills = ColumnDataSource(
    {
        "x": fill_x,
        "upper": np.maximum(fill_y, BASELINE),
        "lower": np.minimum(fill_y, BASELINE),
        "base": np.full(len(fill_x), BASELINE),
    }
)
source = ColumnDataSource(df)

home_team, away_team = df[HOME_TEAM].iloc[0], df[AWAY_TEAM].iloc[0]
final_score = f"Final: {home_team} {df[HOME_SCORE].iloc[-1]} — {away_team} {df[AWAY_SCORE].iloc[-1]}"
boundaries = np.linspace(x.min(), x.max(), QUARTERS + 1)

title = "line-win-probability · python · bokeh · anyplot.ai"

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=PLAY,
    y_axis_label=WIN_PROB,
    y_range=(-0.02, 1.02),
    x_range=(x.min() - 3, x.max() + 3),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Alternating quarter bands
for idx in range(1, QUARTERS, 2):
    p.add_layout(BoxAnnotation(left=boundaries[idx], right=boundaries[idx + 1], fill_color=INK, fill_alpha=0.04))

# Fills: home team above the 50% line, away team below
home_fill = p.varea(x="x", y1="base", y2="upper", source=fills, fill_color=HOME_COLOR, fill_alpha=0.45)
away_fill = p.varea(x="x", y1="lower", y2="base", source=fills, fill_color=AWAY_COLOR, fill_alpha=0.45)

p.line(x=PLAY, y=WIN_PROB, source=source, line_color=INK, line_width=5)

# Hover: an invisible scatter layer carries the vertical-line tooltip
hover_points = p.scatter(x=PLAY, y=WIN_PROB, source=source, size=22, fill_alpha=0, line_alpha=0)
hover = HoverTool(
    renderers=[hover_points],
    tooltips=f"""
    <div style="background:#242420; padding:12px 16px; border-radius:8px; color:#F0EFE8; font-size:16px; line-height:1.6;">
        <span style="font-weight:bold; font-size:18px;">Play @{{{PLAY}}}</span><br>
        <span style="color:#66E2B2;">{WIN_PROB}: @{{{WIN_PROB}}}{{0.0%}}</span>
    </div>
    """,
    mode="vline",
)
p.add_tools(hover)

# 50% reference line and quarter boundaries
p.add_layout(Span(location=BASELINE, dimension="width", line_color=INK_SOFT, line_width=4, line_dash=[16, 8]))
for edge in boundaries[1:-1]:
    p.add_layout(Span(location=edge, dimension="height", line_color=INK_MUTED, line_width=2, line_dash="dotted"))
for idx in range(QUARTERS):
    p.add_layout(
        Label(
            x=(boundaries[idx] + boundaries[idx + 1]) / 2,
            y=1.0,
            text=f"Q{idx + 1}",
            text_font_size="30pt",
            text_color=INK_MUTED,
            text_align="center",
            text_baseline="top",
            text_font_style="bold",
        )
    )

# Callouts: the scoring events with the biggest jump, on the side the line came from
jump = df[WIN_PROB].diff()
scoring = df[EVENT].fillna("") != ""
for idx in jump[scoring].abs().nlargest(LABELLED_SWINGS).index:
    rising = jump[idx] > 0
    p.scatter(x=[x[idx]], y=[y[idx]], size=18, fill_color=INK, line_color=PAGE_BG, line_width=3)
    p.add_layout(
        Label(
            x=x[idx],
            y=y[idx],
            text=df[EVENT][idx],
            text_font_size="28pt",
            text_color=INK,
            text_font_style="bold",
            text_align="right",
            text_baseline="bottom" if rising else "top",
            x_offset=-22,
            y_offset=-6 if rising else 6,
            background_fill_color=ELEVATED_BG,
            background_fill_alpha=0.9,
        )
    )

# Final score in the bottom-right corner, clear of the line and the fills
p.add_layout(
    Label(
        x=x.max(),
        y=0,
        text=final_score,
        text_font_size="30pt",
        text_color=INK,
        text_font_style="bold",
        text_align="right",
        text_baseline="bottom",
        x_offset=-10,
        y_offset=-24,
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.9,
    )
)

legend = Legend(
    items=[LegendItem(label=home_team, renderers=[home_fill]), LegendItem(label=away_team, renderers=[away_fill])],
    location="bottom_left",
    label_text_font_size="34pt",
    label_text_color=INK,
    glyph_height=40,
    glyph_width=40,
    label_standoff=16,
    spacing=12,
    padding=20,
    border_line_color=INK_SOFT,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.9,
)
p.add_layout(legend)

# Axes: percent ticks on y, quarter boundaries on x
p.yaxis.ticker = [0, 0.25, BASELINE, 0.75, 1.0]
p.yaxis.formatter = NumeralTickFormatter(format="0%")
p.xaxis.ticker = FixedTicker(ticks=boundaries.tolist())

# Style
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
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12
p.ygrid.grid_line_dash = [4, 4]
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = None
p.yaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Save: interactive HTML, then a headless Chrome screenshot of it
output_file(f"plot-{THEME}.html")
save(p)

W, H = 3200, 1800
opts = Options()
for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", f"--window-size={W},{H}"):
    opts.add_argument(arg)
opts.add_argument("--hide-scrollbars")
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
result = driver.execute_cdp_cmd("Page.captureScreenshot", {"format": "png"})
with open(f"plot-{THEME}.png", "wb") as fout:
    fout.write(base64.b64decode(result["data"]))
driver.quit()
