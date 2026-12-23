""" anyplot.ai
heatmap-missingness: Missing Data Matrix (Nullity Matrix)
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os
import textwrap
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, Legend, LinearAxis, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: present cells take position 1; missing cells take the amber warning anchor
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
PRESENT_COLOR = IMPRINT_PALETTE[0]
MISSING_COLOR = "#DDCC77"

# Constants
HALF_CELL = 0.5  # axis padding: half a cell beyond the outer column and record centers

# Columns: set these to your table's column names
RECORD = "Record"  # role: record
VARIABLES = [
    "Timestamp (UTC)",
    "Wind speed (m/s)",
    "Wind direction (°)",
    "Air temperature (°C)",
    "Relative humidity (%)",
    "Air pressure (hPa)",
    "Rotor speed (rpm)",
    "Active power (kW)",
    "Nacelle temperature (°C)",
    "Turbine state",
]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("turbine_log.csv")
# An invented hourly log of one wind turbine; a SCADA link outage blanks the turbine-side
# channels for 20 consecutive hours, and each sensor drops single readings now and then
np.random.seed(42)
n_records = 200
wind = np.clip(np.random.weibull(2.0, n_records) * 8.5, 0, None)
rotor = np.where(wind > 3, np.clip(wind * 1.6, 0, 16), 0.0)
power = np.where(wind > 3, np.clip((wind - 3) ** 3 * 9, 0, 3000), 0.0)
log = pd.DataFrame(
    {
        VARIABLES[0]: pd.date_range("2026-02-01", periods=n_records, freq="h"),
        VARIABLES[1]: wind.round(1),
        VARIABLES[2]: np.random.uniform(180, 300, n_records).round(0),
        VARIABLES[3]: np.random.normal(4, 3, n_records).round(1),
        VARIABLES[4]: np.random.uniform(60, 98, n_records).round(0),
        VARIABLES[5]: np.random.normal(1012, 8, n_records).round(1),
        VARIABLES[6]: rotor.round(1),
        VARIABLES[7]: power.round(0),
        VARIABLES[8]: np.random.normal(28, 4, n_records).round(1),
        VARIABLES[9]: np.where(wind > 3, "running", "idle"),
    }
).astype({VARIABLES[9]: object})
dropout_rates = [0.0, 0.03, 0.06, 0.02, 0.10, 0.015, 0.04, 0.05, 0.08, 0.025]
for column, rate in zip(VARIABLES, dropout_rates, strict=True):
    log.loc[np.random.rand(n_records) < rate, column] = None
log.loc[111:130, VARIABLES[6:]] = None
log.insert(0, RECORD, np.arange(1, n_records + 1))
df = log

# Plot: reads only df and the constants above
present = df[VARIABLES].notna()
share_present = present.mean()
column_positions = list(range(len(VARIABLES)))
cells = present.set_axis(column_positions, axis=1).set_axis(df[RECORD]).stack().rename("present").reset_index()
cells.columns = ["record", "column", "present"]
present_cells = ColumnDataSource(cells[cells["present"]])
missing_cells = ColumnDataSource(cells[~cells["present"]])

record_low, record_high = df[RECORD].min(), df[RECORD].max()

title = "heatmap-missingness · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_range=Range1d(-HALF_CELL, len(VARIABLES) - HALF_CELL),
    y_range=Range1d(record_high + HALF_CELL, record_low - HALF_CELL),
    y_axis_label=f"{RECORD} (row in table order)",
    toolbar_location=None,
    min_border_bottom=200,
    min_border_left=200,
    min_border_top=60,
    min_border_right=60,
)

# A stroke in the cell's own color closes the hairline seams between adjacent records
present_glyph = p.rect(
    x="column",
    y="record",
    width=0.86,
    height=1.0,
    source=present_cells,
    fill_color=PRESENT_COLOR,
    line_color=PRESENT_COLOR,
    line_width=1,
)
missing_glyph = p.rect(
    x="column",
    y="record",
    width=0.86,
    height=1.0,
    source=missing_cells,
    fill_color=MISSING_COLOR,
    line_color=MISSING_COLOR,
    line_width=1,
)

# Variable names below each column, share of present values above it
p.xaxis.ticker = FixedTicker(ticks=column_positions)
p.xaxis.major_label_overrides = {i: textwrap.fill(var, 12) for i, var in enumerate(VARIABLES)}
share_axis = LinearAxis(
    ticker=FixedTicker(ticks=column_positions),
    # Rounded down, so only a column without a single gap reads 100%
    major_label_overrides={i: f"{np.floor(share_present[var] * 100):.0f}%" for i, var in enumerate(VARIABLES)},
    axis_label="Share of present values",
)
p.add_layout(share_axis, "above")

legend = Legend(
    items=[("Present", [present_glyph]), ("Missing", [missing_glyph])],
    title="Cell state",
    orientation="horizontal",
    location="center",
)
p.add_layout(legend, "below")

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "left"
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

for axis in (*p.xaxis, *p.yaxis):
    axis.axis_label_text_font_size = "42pt"
    axis.axis_label_text_color = INK
    axis.axis_label_text_font_style = "normal"
    axis.major_label_text_font_size = "34pt"
    axis.major_label_text_color = INK_SOFT
    axis.axis_line_color = None
    axis.major_tick_line_color = None
    axis.minor_tick_line_color = None
share_axis.major_label_text_color = INK
share_axis.major_label_text_font_style = "bold"

p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 80
p.legend.label_standoff = 16
p.legend.spacing = 60
p.legend.padding = 20
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

# Save: interactive HTML, then a headless-Chrome screenshot at the exact canvas size
output_file(f"plot-{THEME}.html", title=title)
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
