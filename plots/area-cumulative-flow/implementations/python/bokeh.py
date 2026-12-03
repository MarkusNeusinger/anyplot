""" anyplot.ai
area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-03
"""

import os
import sys
import time
from pathlib import Path


# Remove the script's own directory from sys.path so "bokeh" resolves to the
# installed package, not this file.
_this_dir = str(Path(__file__).parent.resolve())
sys.path = [p for p in sys.path if os.path.abspath(p) != _this_dir and p != ""]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, DatetimeTickFormatter, Legend, LegendItem, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
STAGE = "Stage"  # role: stage
COUNT = "Cumulative Items"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("flow.csv")
# (one row per date and stage; the stages in workflow order, earliest first)
np.random.seed(42)
days = 90
dates = pd.date_range("2024-01-15", periods=days, freq="D")

# Items enter the backlog at a Poisson rate (~3/day) starting from 15 committed items
daily_intake = np.random.poisson(3, days)
backlog_cum = np.maximum.accumulate(np.cumsum(daily_intake) + 15)

# Each downstream stage lags the upstream by a delay and has a throughput rate.
# Development is deliberately throttled (lower rate, longer lag into Testing) so
# the diagram tells a genuine bottleneck story through the data itself.
analysis_cum = np.zeros(days, dtype=int)
analysis_cum[5:] = (backlog_cum[:-5] * 0.88).astype(int)
analysis_cum = np.maximum.accumulate(analysis_cum)

dev_cum = np.zeros(days, dtype=int)
dev_cum[7:] = (analysis_cum[:-7] * 0.92).astype(int)
dev_cum = np.maximum.accumulate(dev_cum)

testing_cum = np.zeros(days, dtype=int)
testing_cum[10:] = (dev_cum[:-10] * 0.75).astype(int)
testing_cum = np.maximum.accumulate(testing_cum)

done_cum = np.zeros(days, dtype=int)
done_cum[4:] = (testing_cum[:-4] * 0.97).astype(int)
done_cum = np.maximum.accumulate(done_cum)

flow = {
    "Backlog": backlog_cum,
    "Analysis": analysis_cum,
    "Development": dev_cum,
    "Testing": testing_cum,
    "Done": done_cum,
}
df = pd.DataFrame(
    {DATE: np.tile(dates, len(flow)), STAGE: np.repeat(list(flow), days), COUNT: np.concatenate(list(flow.values()))}
)

# Plot: reads only df and the constants above
# Band height = WIP in a stage = its cumulative count minus the next stage's count
table = df.pivot_table(index=DATE, columns=STAGE, values=COUNT, sort=False)
stages = list(table.columns)[::-1]  # bottom of the stack first (latest stage)
bands = pd.DataFrame(index=table.index)
for i, stage in enumerate(stages):
    below = table[stages[i - 1]] if i else 0
    bands[stage] = (table[stage] - below).clip(lower=0).astype(float)
source = ColumnDataSource(bands.reset_index())
bounds = ColumnDataSource(bands.cumsum(axis=1).reset_index())
# The in-progress stage whose WIP peaks highest is the bottleneck and gets the focal fill
# (the bottom stage is finished work, not WIP)
bottleneck = bands[stages[1:] or stages].max().idxmax()

# Plot — `width`/`height` are the total canvas; min_border_* reserve room for
# the native-pixel tick + axis-label stack at this size.
p = figure(
    width=3200,
    height=1800,
    tools="",
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Stacked areas — each color corresponds to the matching stacker
renderers = p.varea_stack(
    stackers=stages,
    x=DATE,
    color=[IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(stages))],
    alpha=0.70,
    source=source,
)

# The bottleneck renders near-opaque while the other bands stay dimmer,
# so it reads as a focal point at a glance.
for stage, renderer in zip(stages, renderers, strict=True):
    renderer.glyph.fill_alpha = 0.95 if stage == bottleneck else 0.68

# Subtle boundary lines at each stage transition
for stage in stages:
    p.line(x=DATE, y=stage, source=bounds, line_width=1.5, line_color=INK_SOFT, line_alpha=0.40)

# Legend — top to bottom: Backlog → Done (matches visual band order)
legend_items = [
    LegendItem(label=stage, renderers=[renderer]) for stage, renderer in zip(stages[::-1], renderers[::-1], strict=True)
]
legend = Legend(
    items=legend_items,
    location="top_left",
    background_fill_color=ELEVATED_BG,
    border_line_color=INK_SOFT,
    label_text_color=INK_SOFT,
    label_text_font_size="34pt",
    padding=20,
    spacing=10,
)
p.add_layout(legend)

# Title + subtitle — typographic hierarchy via a bold headline over a lighter,
# smaller descriptive line (no data annotations — this is a "basic" spec variant).
p.add_layout(
    Title(
        text="Five delivery stages, 90 days of cumulative Kanban flow",
        text_font_size="26pt",
        text_font_style="normal",
        text_color=INK_SOFT,
    ),
    "above",
)
p.add_layout(
    Title(
        text="area-cumulative-flow · python · bokeh · anyplot.ai",
        text_font_size="50pt",
        text_font_style="bold",
        text_color=INK,
    ),
    "above",
)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.xaxis.axis_label = DATE
p.yaxis.axis_label = COUNT
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10

p.xaxis.formatter = DatetimeTickFormatter(days="%b %d", months="%b %Y")

# Save HTML then screenshot with headless Chrome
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
# Headless Chrome's --window-size sets the OUTER window, which still reserves a
# phantom title-bar height even headless — pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme's page color so the anti-aliased canvas edge shows no light line.
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
