""" anyplot.ai
line-load-duration: Load Duration Curve for Energy Systems
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Legend, NumeralTickFormatter, Span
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

# Imprint palette (all eight positions, canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Semantic roles for the load tiers: base = brand green, intermediate = Imprint blue,
# peak = the amber caution anchor (scarce high-demand hours)
COLOR_BASE = IMPRINT_PALETTE[0]
COLOR_INTER = IMPRINT_PALETTE[2]
COLOR_PEAK = "#DDCC77"

# Constants: generation capacity tiers (MW) that define the three load regions
PEAK_CAPACITY = 1200
INTERMEDIATE_CAPACITY = 900
BASE_CAPACITY = 500

# Columns: set these to your table's column names
HOUR = "Hours of the Year"  # role: hour
LOAD = "Power Demand (MW)"  # role: load_mw

# Data: replace this block with your own table, for example df = pd.read_csv("load.csv")
# Synthetic annual hourly load profile for a mid-sized utility, ranked from highest to lowest
np.random.seed(42)
hours_in_year = 8760
time_idx = np.arange(hours_in_year)
seasonal = 150 * np.sin(2 * np.pi * time_idx / hours_in_year - np.pi / 3)
daily = 100 * np.sin(2 * np.pi * time_idx / 24 - np.pi / 2)
noise = np.random.normal(0, 40, hours_in_year)
load_raw = np.clip(700 + seasonal + daily + noise, 400, PEAK_CAPACITY)
df = pd.DataFrame({HOUR: time_idx, LOAD: np.sort(load_raw)[::-1]})

# Plot: reads only df and the constants above
n_hours = len(df)
load_mw = df[LOAD].to_numpy()
peak_end = int(np.searchsorted(-load_mw, -INTERMEDIATE_CAPACITY))
intermediate_end = int(np.searchsorted(-load_mw, -BASE_CAPACITY))

# Hover columns: region, cumulative energy and share of the year per ranked hour
curve = df.assign(
    region=np.select([df.index < peak_end, df.index < intermediate_end], ["Peak", "Intermediate"], "Base"),
    cumulative_gwh=(df[LOAD].cumsum() / 1000).round(1),
    pct=(df[HOUR] / n_hours * 100).round(),
)
total_energy_gwh = np.trapezoid(load_mw) / 1000
load_factor = total_energy_gwh * 1000 / (load_mw.max() * n_hours) * 100
x_pad = n_hours * 0.0115
y_top = max(PEAK_CAPACITY, load_mw.max()) * 1.06

# Figure: 3200x1800 landscape (hard canvas contract)
p = figure(
    width=3200,
    height=1800,
    title="line-load-duration · python · bokeh · anyplot.ai",
    x_axis_label=HOUR,
    y_axis_label=LOAD,
    x_range=(df[HOUR].min() - x_pad, df[HOUR].max() + x_pad),
    y_range=(0, y_top),
    toolbar_location=None,  # the default toolbar would shorten the PNG below 1800 px
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Shaded regions under the curve (zero baseline: the area reads as energy)
r_peak = p.varea(
    x=HOUR, y1=0, y2=LOAD, source=ColumnDataSource(curve.iloc[: peak_end + 1]), fill_color=COLOR_PEAK, fill_alpha=0.30
)
r_inter = p.varea(
    x=HOUR,
    y1=0,
    y2=LOAD,
    source=ColumnDataSource(curve.iloc[peak_end : intermediate_end + 1]),
    fill_color=COLOR_INTER,
    fill_alpha=0.35,
)
r_base = p.varea(
    x=HOUR,
    y1=0,
    y2=LOAD,
    source=ColumnDataSource(curve.iloc[intermediate_end:]),
    fill_color=COLOR_BASE,
    fill_alpha=0.28,
)

# The ranked curve in neutral ink, with a hover inspection view in the HTML
curve_line = p.line(x=HOUR, y=LOAD, source=ColumnDataSource(curve), line_width=4.0, color=INK)
p.add_tools(
    HoverTool(
        renderers=[curve_line],
        tooltips=[
            ("Hour Rank", f"@{{{HOUR}}}{{0,0}}"),
            ("Load", f"@{{{LOAD}}}{{0,0}} MW"),
            ("Region", "@region"),
            ("Cumulative Energy", "@cumulative_gwh{0,0.0} GWh"),
            ("Duration", "@pct% of year"),
        ],
        mode="vline",
        line_policy="nearest",
    )
)

# Dashed capacity tiers with direct labels; the intermediate label starts where the curve has
# dropped below 900 MW, so the curve never runs through it
tiers = [
    (PEAK_CAPACITY, COLOR_PEAK, INK, "Peak Capacity", n_hours * 0.0342),
    (INTERMEDIATE_CAPACITY, COLOR_INTER, COLOR_INTER, "Intermediate Capacity", peak_end + n_hours * 0.008),
    (BASE_CAPACITY, COLOR_BASE, COLOR_BASE, "Base Load Capacity", n_hours * 0.0342),
]
for capacity, line_color, text_color, name, label_x in tiers:
    p.add_layout(Span(location=capacity, dimension="width", line_color=line_color, line_dash="dashed", line_width=2.5))
    p.add_layout(
        Label(
            x=label_x,
            y=capacity + 14,
            text=f"{name}: {capacity:,} MW",
            text_font_size="22pt",
            text_color=text_color,
            text_font_style="bold",
        )
    )

# Region labels inside each shaded area
region_labels = [
    (peak_end / 2, load_mw[0] * 0.68, "Peak\nLoad", INK),
    ((peak_end + intermediate_end) / 2, load_mw[0] * 0.36, "Intermediate\nLoad", INK),
    ((intermediate_end + n_hours) / 2, load_mw[min(intermediate_end, n_hours - 1)] * 0.42, "Base Load", COLOR_BASE),
]
for x, y, text, color in region_labels:
    p.add_layout(
        Label(x=x, y=y, text=text, text_font_size="28pt", text_color=color, text_font_style="bold", text_align="center")
    )

# Total energy and load factor, both computed from the curve
p.add_layout(
    Label(
        x=n_hours / 2,
        y=y_top * 0.85,
        text=f"Total Energy: {total_energy_gwh:,.0f} GWh/year",
        text_font_size="26pt",
        text_color=INK,
        text_font_style="bold",
        text_align="center",
    )
)
p.add_layout(
    Label(
        x=n_hours / 2,
        y=y_top * 0.77,
        text=f"Load Factor: {load_factor:.1f}%",
        text_font_size="22pt",
        text_color=INK_MUTED,
        text_font_style="italic",
        text_align="center",
    )
)

# Legend panel on the right
legend = Legend(
    items=[("Peak Load", [r_peak]), ("Intermediate Load", [r_inter]), ("Base Load", [r_base])], location="top_right"
)
legend.label_text_font_size = "28pt"
legend.label_text_color = INK_SOFT
legend.glyph_height = 32
legend.glyph_width = 32
legend.spacing = 14
legend.padding = 18
legend.background_fill_color = ELEVATED_BG
legend.border_line_color = INK_SOFT
p.add_layout(legend, "right")

# Style
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.formatter = NumeralTickFormatter(format="0,0")
p.yaxis.formatter = NumeralTickFormatter(format="0,0")

# L-shaped frame: left and bottom axis lines only
p.outline_line_color = None
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save: interactive HTML, then a headless Chrome screenshot for the PNG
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
