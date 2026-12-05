""" anyplot.ai
line-win-probability: Win Probability Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-05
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
    CustomJS,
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

# Imprint palette: home team takes position 1, away team a later position
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
QUARTERS = 4  # periods of the game, shown as bands and boundary lines
CALLOUTS = 4  # the largest probability swings at scoring events get a label

# Columns: set these to your table's column names
PLAY = "Play number"  # role: game_time
WIN_PROB = "Win probability"  # role: win_probability
EVENT = "Event"  # role: event
HOME_TEAM = "Home team"  # role: extra
AWAY_TEAM = "Away team"  # role: extra
HOME_PTS = "Home points"  # role: extra
AWAY_PTS = "Away points"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
# Simulated NFL game, Eagles (home) vs Cowboys, one row per play
np.random.seed(42)
n_plays = 121
scoring = {  # play: (event, win probability after it, home points, away points)
    8: ("FG Eagles", 0.62, 3, 0),
    22: ("TD Cowboys", 0.38, 3, 7),
    35: ("TD Eagles", 0.58, 10, 7),
    48: ("FG Cowboys", 0.50, 10, 10),
    55: ("TD Eagles", 0.68, 17, 10),
    72: ("TD Cowboys", 0.48, 17, 17),
    85: ("FG Eagles", 0.63, 20, 17),
    95: ("INT Eagles", 0.72, 20, 17),
    105: ("TD Cowboys", 0.30, 20, 24),
    112: ("TD Eagles", 0.88, 27, 24),
    118: ("Turnover on downs", 0.97, 27, 24),
}
raw_prob = np.full(n_plays, 0.50)
events = [None] * n_plays
home_pts = np.zeros(n_plays, dtype=int)
away_pts = np.zeros(n_plays, dtype=int)
level = 0.50
for i in range(1, n_plays):
    home_pts[i], away_pts[i] = home_pts[i - 1], away_pts[i - 1]
    if i in scoring:
        events[i], level, home_pts[i], away_pts[i] = scoring[i]
    else:
        level = np.clip(level + np.random.normal(0, 0.015), 0.03, 0.97)
    raw_prob[i] = level
raw_prob[-1] = 1.0

smooth_prob = np.convolve(raw_prob, np.ones(3) / 3, mode="same")
smooth_prob[0], smooth_prob[-1] = 0.50, 1.0
for i in scoring:
    smooth_prob[i] = raw_prob[i]

df = pd.DataFrame(
    {
        PLAY: np.arange(n_plays),
        WIN_PROB: smooth_prob,
        EVENT: events,
        HOME_TEAM: "Eagles",
        AWAY_TEAM: "Cowboys",
        HOME_PTS: home_pts,
        AWAY_PTS: away_pts,
    }
)

# Plot: reads only df and the constants above
HOME_COLOR, AWAY_COLOR = IMPRINT_PALETTE[0], IMPRINT_PALETTE[2]
home, away = df[HOME_TEAM].iloc[0], df[AWAY_TEAM].iloc[0]
x = df[PLAY].to_numpy(dtype=float)
y = df[WIN_PROB].to_numpy()
x_end = x.max()

# Insert the exact 50% crossings so each fill switches where the line crosses
side = y - 0.5
flip = np.where(side[:-1] * side[1:] < 0)[0]
cross_x = x[flip] + (x[flip + 1] - x[flip]) * (0.5 - y[flip]) / (y[flip + 1] - y[flip])
fill_x = np.sort(np.concatenate([x, cross_x]))
fill_y = np.interp(fill_x, x, y)
fill_source = ColumnDataSource(
    {
        "x": fill_x,
        "upper": np.maximum(fill_y, 0.5),
        "lower": np.minimum(fill_y, 0.5),
        "baseline": np.full(len(fill_x), 0.5),
    }
)
source = ColumnDataSource(df)

# Callout targets: the largest swings among the rows that carry an event
swing = df[WIN_PROB].diff()
picked = swing[df[EVENT].notna()].abs().nlargest(CALLOUTS).index.sort_values()

# 3200x1800 landscape; toolbar_location=None keeps the canvas at its exact height
p = figure(
    width=3200,
    height=1800,
    title="line-win-probability · python · bokeh · anyplot.ai",
    x_axis_label=PLAY,
    y_axis_label=f"{WIN_PROB} (%)",
    y_range=(-0.02, 1.02),
    x_range=(x.min() - 3, x_end + 6),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Quarter bands (every second one tinted), boundary lines and labels
edges = np.linspace(x.min(), x_end, QUARTERS + 1)
for q, (q_start, q_end) in enumerate(zip(edges[:-1], edges[1:], strict=True)):
    if q % 2 == 1:
        p.add_layout(BoxAnnotation(left=q_start, right=q_end, fill_color=INK, fill_alpha=0.04, line_color=None))
    if q > 0:
        p.add_layout(Span(location=q_start, dimension="height", line_color=INK_MUTED, line_width=2, line_dash="dotted"))
    p.add_layout(
        Label(
            x=(q_start + q_end) / 2,
            y=0.97,
            text=f"Q{q + 1}",
            text_font_size="28pt",
            text_color=INK_MUTED,
            text_align="center",
            text_font_style="bold",
        )
    )

# Fills: home color above 50%, away color below
home_fill = p.varea(x="x", y1="baseline", y2="upper", source=fill_source, fill_color=HOME_COLOR, fill_alpha=0.5)
away_fill = p.varea(x="x", y1="lower", y2="baseline", source=fill_source, fill_color=AWAY_COLOR, fill_alpha=0.5)

# 50% reference line and the win probability line
p.add_layout(Span(location=0.5, dimension="width", line_color=INK_SOFT, line_width=4, line_dash=[16, 8]))
p.line(x=PLAY, y=WIN_PROB, source=source, line_color=INK, line_width=5)

# Invisible scatter layer as hover target
hover_scatter = p.scatter(x=PLAY, y=WIN_PROB, source=source, size=22, fill_alpha=0, line_alpha=0)
hover = HoverTool(
    renderers=[hover_scatter],
    tooltips=f"""
    <div style="background:{ELEVATED_BG}; padding:12px 16px; border-radius:8px; color:{INK}; font-size:16px; line-height:1.6;">
        <span style="font-weight:bold; font-size:18px;">{PLAY} @{{{PLAY}}}</span><br>
        <span style="color:{INK_SOFT};">{WIN_PROB}: @{{{WIN_PROB}}}{{0.0%}}</span>
    </div>
    """,
    mode="vline",
)
p.add_tools(hover)

# Crosshair that follows the hover in the HTML
crosshair = Span(location=x.min(), dimension="height", line_color=HOME_COLOR, line_width=2, line_alpha=0.4)
p.add_layout(crosshair)
hover.callback = CustomJS(args={"span": crosshair}, code="span.location = cb_data.geometry.x;")

# Scoring-event callouts, on the side the line came from (left), above a rise and below a fall
p.scatter(x=x[picked], y=y[picked], size=16, fill_color=INK, line_color=PAGE_BG, line_width=3, alpha=0.9)
for i in picked:
    rose = swing[i] > 0
    p.add_layout(
        Label(
            x=x[i],
            y=y[i],
            text=f"{df[EVENT][i]} ({df[HOME_PTS][i]}-{df[AWAY_PTS][i]})",
            text_font_size="28pt",
            text_color=INK,
            text_font_style="bold",
            text_align="right",
            text_baseline="bottom" if rose else "top",
            x_offset=-20,
            y_offset=6 if rose else -6,
            background_fill_color=ELEVATED_BG,
            background_fill_alpha=0.88,
        )
    )

# Final score in the bottom-right corner, clear of the line
p.add_layout(
    Label(
        x=x_end,
        y=0.02,
        text=f"Final: {home} {df[HOME_PTS].iloc[-1]} — {away} {df[AWAY_PTS].iloc[-1]}",
        text_font_size="30pt",
        text_color=INK,
        text_font_style="bold",
        text_align="right",
        x_offset=-10,
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.90,
    )
)

# Legend, bottom left where the line never goes
p.add_layout(
    Legend(
        items=[LegendItem(label=home, renderers=[home_fill]), LegendItem(label=away, renderers=[away_fill])],
        location="bottom_left",
        label_text_font_size="34pt",
        label_text_color=INK_SOFT,
        glyph_height=40,
        glyph_width=40,
        label_standoff=16,
        spacing=12,
        padding=20,
        border_line_color=INK_SOFT,
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.85,
    )
)

# Axes
p.yaxis.ticker = [0, 0.25, 0.50, 0.75, 1.0]
p.yaxis.formatter = NumeralTickFormatter(format="0%")
p.title.text_font_size = "50pt"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.title.text_color = INK
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = None
p.yaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.08
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12
p.ygrid.grid_line_dash = [4, 4]

# Save: HTML (interactive) + PNG via headless Chrome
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
# Pin the viewport exactly: the headless window reserves a phantom title bar
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
result = driver.execute_cdp_cmd(
    "Page.captureScreenshot", {"format": "png", "clip": {"x": 0, "y": 0, "width": W, "height": H, "scale": 1}}
)
Path(f"plot-{THEME}.png").write_bytes(base64.b64decode(result["data"]))
driver.quit()
