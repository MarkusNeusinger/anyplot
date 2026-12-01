""" anyplot.ai
line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-01
"""

import io
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import FixedTicker, Label
from bokeh.plotting import figure
from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: annual subseries first, then the mean lines, then the trend
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GROUP_GAP = 5  # empty x units between two seasonal groups

# Columns: set these to your table's column names
MONTH = "Month"  # role: season
YEAR = "Year"  # role: cycle
TEMP = "Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("temperature.csv")
rng = np.random.default_rng(42)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
seasonal_base = [2.1, 3.4, 7.8, 13.2, 18.5, 22.8, 25.3, 24.9, 20.1, 14.0, 7.5, 3.2]
years = np.arange(2005, 2024)
warming_rate = 0.05  # °C per year, the long-term signal inside every month
df = pd.DataFrame(
    {
        MONTH: np.repeat(month_names, len(years)),
        YEAR: np.tile(years, len(month_names)),
        TEMP: np.repeat(seasonal_base, len(years))
        + warming_rate * np.tile(years - years.min(), len(month_names))
        + rng.normal(0, 0.8, len(years) * len(month_names)),
    }
)

# Plot: reads only df and the constants above
seasons = list(df[MONTH].unique())
cycle_pos = df[YEAR] - df[YEAR].min()  # position of each point inside its group
group_width = int(cycle_pos.max())
total_step = group_width + GROUP_GAP + 1
df["x"] = df[MONTH].map({s: i * total_step for i, s in enumerate(seasons)}) + cycle_pos

# Per-group geometry: subseries, mean line and linear trend line
sub_xs, sub_ys, mean_xs, mean_ys, trend_xs, trend_ys, slopes = [], [], [], [], [], [], []
for season in seasons:
    g = df[df[MONTH] == season].sort_values(YEAR)
    xs, ys = g["x"].to_numpy(dtype=float), g[TEMP].to_numpy()
    ok = ~np.isnan(ys)
    slope, intercept = np.polyfit(xs[ok], ys[ok], 1) if ok.sum() > 1 else (0.0, np.nanmean(ys))
    sub_xs.append(xs.tolist())
    sub_ys.append(ys.tolist())
    mean_xs.append([xs[0], xs[-1]])
    mean_ys.append([np.nanmean(ys)] * 2)
    trend_xs.append([xs[0], xs[-1]])
    trend_ys.append([slope * xs[0] + intercept, slope * xs[-1] + intercept])
    slopes.append(slope)
group_mids = [i * total_step + group_width // 2 for i in range(len(seasons))]
div_xs = [[i * total_step + group_width + (GROUP_GAP + 1) / 2.0] * 2 for i in range(len(seasons) - 1)]

# Shared y range: a little below the lowest value, room above for the annotation
span = df[TEMP].max() - df[TEMP].min()
y_lo, y_hi = df[TEMP].min() - 0.1 * span, df[TEMP].max() + 0.2 * span
div_ys = [[y_lo, y_hi]] * len(div_xs)

# Title — scale fontsize for long title
title_str = "Monthly Air Temperature · line-cycle-seasonal · python · bokeh · anyplot.ai"
n_chars = len(title_str)
title_fontsize = max(34, round(50 * 67 / n_chars)) if n_chars > 67 else 50

p = figure(
    width=3200,
    height=1800,
    title=title_str,
    x_axis_label=MONTH,
    y_axis_label=TEMP,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
    y_range=(y_lo, y_hi),
)

# Group dividers (drawn first, renders below data)
p.multi_line(div_xs, div_ys, line_color=INK_SOFT, line_alpha=0.38, line_width=1)

# Seasonal mean reference lines (thick, one consistent style, below the annual lines)
p.multi_line(
    mean_xs, mean_ys, line_color=IMPRINT_PALETTE[1], line_width=6, line_alpha=0.95, legend_label="Monthly mean"
)

# Annual subseries lines (brand green, one per month group)
p.multi_line(
    sub_xs, sub_ys, line_color=IMPRINT_PALETTE[0], line_width=2.5, line_alpha=0.8, legend_label="Annual values"
)

# Scatter markers for the individual annual data points
p.scatter(df["x"], df[TEMP], size=8, color=IMPRINT_PALETTE[0], line_color=PAGE_BG, line_width=0.5)

# Dashed trend lines per group — the within-season warming signal
p.multi_line(
    trend_xs,
    trend_ys,
    line_color=IMPRINT_PALETTE[3],
    line_width=2.5,
    line_alpha=0.85,
    line_dash="dashed",
    legend_label="Trend within month",
)
p.add_layout(
    Label(
        x=(df["x"].min() + df["x"].max()) / 2.0,
        y=y_hi - 0.06 * span,
        text=f"↑ mean warming trend: {np.nanmean(slopes):+.2f} °C/yr",
        text_font_size="28pt",
        text_color=IMPRINT_PALETTE[3],
        text_align="center",
    )
)

# X axis: month names at the middle of each group
p.xaxis.ticker = FixedTicker(ticks=group_mids)
p.xaxis.major_label_overrides = dict(zip(group_mids, seasons, strict=True))
p.xaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None

# Grid
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

# Style
p.outline_line_color = None
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.yaxis.minor_tick_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

p.title.text_font_size = f"{title_fontsize}pt"
p.title.text_color = INK
p.title.text_font_style = "bold"

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = None
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.location = "top_right"

# Save
output_file(f"plot-{THEME}.html")
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H + 200}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H + 200)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
raw = driver.get_screenshot_as_png()
driver.quit()
Image.open(io.BytesIO(raw)).crop((0, 0, W, H)).save(f"plot-{THEME}.png")
