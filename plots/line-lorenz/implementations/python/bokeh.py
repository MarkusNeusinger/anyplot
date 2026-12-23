"""anyplot.ai
line-lorenz: Lorenz Curve with Gini Coefficient
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Created: 2026-12-23
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, NumeralTickFormatter, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per depot in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SHARE_TICKS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]  # both axes are shares from 0 to 100 percent

# Columns: set these to your table's column names
DEPOT = "Depot"  # role: group
ROUTE_SHARE = "Cumulative share of delivery routes, lightest first"  # role: population_share
PARCEL_SHARE = "Cumulative share of parcels delivered"  # role: income_share

# Data: replace this block with your own table, for example df = pd.read_csv("route_loads.csv")
np.random.seed(42)
daily_parcels = {
    "Kestrel Park (city)": np.random.gamma(shape=7.0, scale=30.0, size=64),
    "Ashford Quay (port)": np.random.lognormal(mean=5.0, sigma=0.6, size=48),
    "Moorland Ridge (rural)": np.random.lognormal(mean=4.2, sigma=1.05, size=80),
}
frames = []
for depot, loads in daily_parcels.items():
    ordered = np.sort(loads)
    frames.append(
        pd.DataFrame(
            {
                DEPOT: depot,
                ROUTE_SHARE: np.arange(len(ordered) + 1) / len(ordered),
                PARCEL_SHARE: np.concatenate([[0.0], np.cumsum(ordered) / ordered.sum()]),
            }
        )
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
title = "Parcel Load Across Delivery Routes · line-lorenz · python · bokeh · anyplot.ai"
title_size = max(34, round(50 * min(1.0, 67 / len(title))))

p = figure(
    width=2400,
    height=2400,
    title=title,
    x_axis_label=ROUTE_SHARE,
    y_axis_label=PARCEL_SHARE,
    x_range=Range1d(-0.01, 1.01),
    y_range=Range1d(-0.01, 1.01),
    toolbar_location=None,
    min_border_left=200,
    min_border_right=80,
    min_border_top=120,
    min_border_bottom=160,
)

p.line(x=[0, 1], y=[0, 1], line_color=INK_SOFT, line_width=4, line_dash=[24, 14], legend_label="Line of equality")

curves = []
for i, (depot, rows) in enumerate(df.groupby(DEPOT, sort=False)):
    rows = rows.dropna(subset=[ROUTE_SHARE, PARCEL_SHARE]).sort_values([ROUTE_SHARE, PARCEL_SHARE])
    gini = 1 - 2 * np.trapezoid(rows[PARCEL_SHARE], rows[ROUTE_SHARE])
    curves.append((ColumnDataSource(rows), IMPRINT_PALETTE[i], f"{depot} · Gini {gini:.2f}", gini))

# Each curve is shaded only up to the next curve above it (the diagonal for the least unequal one),
# so the bands never overlap and every tint is a single translucent layer of its own curve's color.
# Fills are drawn before the curves, so no band dims a line.
ranked = sorted(curves, key=lambda c: c[3])
for rank, (source, color, label, _) in enumerate(ranked):
    lower_x = np.asarray(source.data[ROUTE_SHARE])
    lower_y = np.asarray(source.data[PARCEL_SHARE])
    if rank == 0:
        upper_x, upper_y = np.array([0.0, 1.0]), np.array([0.0, 1.0])
    else:
        upper_x = np.asarray(ranked[rank - 1][0].data[ROUTE_SHARE])
        upper_y = np.asarray(ranked[rank - 1][0].data[PARCEL_SHARE])
    band_x = np.union1d(lower_x, upper_x)
    band_lower = np.interp(band_x, lower_x, lower_y)
    band_upper = np.interp(band_x, upper_x, upper_y)
    p.patch(
        x=np.concatenate([band_x, band_x[::-1]]),
        y=np.concatenate([band_lower, band_upper[::-1]]),
        fill_color=color,
        fill_alpha=0.2,
        line_alpha=0,
        legend_label=label,
    )

curve_renderers = [
    p.line(x=ROUTE_SHARE, y=PARCEL_SHARE, source=source, line_color=color, line_width=6, legend_label=label)
    for source, color, label, _ in curves
]

p.add_tools(
    HoverTool(
        renderers=curve_renderers,
        tooltips=[
            (DEPOT, f"@{{{DEPOT}}}"),
            (ROUTE_SHARE, f"@{{{ROUTE_SHARE}}}{{0.0%}}"),
            (PARCEL_SHARE, f"@{{{PARCEL_SHARE}}}{{0.0%}}"),
        ],
        mode="mouse",
    )
)

# Style
p.title.text_font_size = f"{title_size}pt"
p.title.text_color = INK
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

for axis in (p.xaxis, p.yaxis):
    axis.ticker = SHARE_TICKS
    axis.formatter = NumeralTickFormatter(format="0%")
    axis.axis_label_text_font_size = "40pt"
    axis.axis_label_text_color = INK
    axis.axis_label_text_font_style = "normal"
    axis.major_label_text_font_size = "34pt"
    axis.major_label_text_color = INK_SOFT
    axis.axis_line_color = INK_SOFT
    axis.major_tick_line_color = INK_SOFT
    axis.minor_tick_line_color = None

for grid in (p.xgrid, p.ygrid):
    grid.grid_line_color = INK
    grid.grid_line_alpha = 0.15

p.legend.location = "top_left"
p.legend.title = DEPOT
p.legend.label_text_font_size = "32pt"
p.legend.title_text_font_size = "32pt"
p.legend.title_text_color = INK
p.legend.label_text_color = INK_SOFT
p.legend.glyph_height = 44
p.legend.glyph_width = 70
p.legend.label_standoff = 18
p.legend.spacing = 14
p.legend.padding = 26
p.legend.margin = 40
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.92
p.legend.border_line_color = INK_SOFT

# Save
output_file(f"plot-{THEME}.html", title=title)
save(p)

W, H = 2400, 2400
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
