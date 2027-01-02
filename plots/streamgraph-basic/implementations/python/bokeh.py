""" anyplot.ai
streamgraph-basic: Basic Stream Graph
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-02
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Legend, Range1d
from bokeh.plotting import figure
from scipy.interpolate import PchipInterpolator
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MONTH = "Month"  # role: time
GENRE = "Genre"  # role: category
HOURS = "Streaming hours"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("streams.csv")
# Monthly streaming hours by music genre over two years
np.random.seed(42)
months = pd.date_range(start="2022-01-01", periods=24, freq="MS")
base = np.linspace(0, 4 * np.pi, len(months))
genres = {
    "Pop": 45 + 18 * np.sin(base) + np.random.randn(len(months)) * 3,
    "Rock": 38 + 12 * np.sin(base + 0.8) + np.random.randn(len(months)) * 2.5,
    "Hip-Hop": 35 + 22 * np.sin(base + 1.6) + np.random.randn(len(months)) * 4,
    "Electronic": 28 + 14 * np.sin(base + 2.4) + np.random.randn(len(months)) * 2.5,
    "Jazz": 18 + 10 * np.sin(base + 3.2) + np.random.randn(len(months)) * 2,
    "Classical": 14 + 6 * np.sin(base + 4.0) + np.random.randn(len(months)) * 1.5,
}
df = pd.DataFrame(
    {
        MONTH: np.tile(months, len(genres)),
        GENRE: np.repeat(list(genres), len(months)),
        HOURS: np.maximum(np.concatenate(list(genres.values())), 5),
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=MONTH, columns=GENRE, values=HOURS, sort=False)
table = table.interpolate(limit_direction="both")  # a missing month is bridged, not drawn as zero
categories = list(table.columns)
values = table.to_numpy()

# Symmetric (silhouette) baseline: center the stack around zero
y_bottom = np.zeros_like(values)
y_top = np.zeros_like(values)
start = -np.nansum(values, axis=1) / 2
for i in range(len(categories)):
    y_bottom[:, i] = start if i == 0 else y_top[:, i - 1]
    y_top[:, i] = y_bottom[:, i] + values[:, i]

# Smooth interpolation for flowing curves.
# PCHIP (monotone cubic Hermite) is shape-preserving and does not overshoot at
# the series edges the way a high-degree polynomial fit (Runge phenomenon) does.
x_numeric = np.arange(len(table))
n_smooth = len(table) * 10
x_smooth = np.linspace(0, len(table) - 1, n_smooth)
months_smooth = pd.date_range(start=table.index.min(), end=table.index.max(), periods=n_smooth)
y_bottom_smooth = np.column_stack(
    [PchipInterpolator(x_numeric, y_bottom[:, i])(x_smooth) for i in range(len(categories))]
)
y_top_smooth = np.column_stack([PchipInterpolator(x_numeric, y_top[:, i])(x_smooth) for i in range(len(categories))])

# Small headroom above/below the widest point of the stack
y_limit = np.nanmax(np.nansum(values, axis=1) / 2) * 1.07

p = figure(
    width=3200,
    height=1800,
    title="streamgraph-basic · python · bokeh · anyplot.ai",
    x_axis_label=MONTH,
    y_axis_label=f"{HOURS} (layer thickness)",
    x_axis_type="datetime",
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)
p.y_range = Range1d(start=-y_limit, end=y_limit)
# The stream starts and ends exactly at its first and last month
p.x_range = Range1d(start=months_smooth[0], end=months_smooth[-1])
# Vertical position carries no value: only the layer thickness is read
p.yaxis.ticker = []
p.yaxis.axis_line_color = None

# Font sizes for 3200×1800 px canvas
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10

# Draw streamgraph patches
x_values = months_smooth.values
legend_items = []
hover_renderers = []

for i, cat in enumerate(categories):
    xs = np.concatenate([x_values, x_values[::-1]])
    ys = np.concatenate([y_top_smooth[:, i], y_bottom_smooth[:, i][::-1]])

    source = ColumnDataSource(data={"x": xs, "y": ys})
    renderer = p.patch(
        x="x", y="y", source=source, fill_color=IMPRINT_PALETTE[i], fill_alpha=0.85, line_color=PAGE_BG, line_width=1
    )
    legend_items.append((str(cat), [renderer]))

    # Invisible hit boxes along the layer, each naming genre, month and that month's hours
    month_idx = np.rint(x_smooth).astype(int)
    half_step = (x_values[1] - x_values[0]) / 2
    hits = ColumnDataSource(
        data={
            "left": x_values - half_step,
            "right": x_values + half_step,
            "bottom": y_bottom_smooth[:, i],
            "top": y_top_smooth[:, i],
            "genre": [cat] * n_smooth,
            "month": table.index[month_idx].strftime("%b %Y"),
            "hours": [f"{v:.1f}" for v in values[month_idx, i]],
        }
    )
    hover_renderers.append(
        p.quad(left="left", right="right", bottom="bottom", top="top", source=hits, fill_alpha=0, line_alpha=0)
    )

p.add_tools(
    HoverTool(
        renderers=hover_renderers,
        tooltips="<div style='font-size:34pt'>@genre, @month, @hours</div>",
        point_policy="follow_mouse",
    )
)

# Legend outside the plot area
legend = Legend(items=legend_items, location="center", title=GENRE)
legend.title_text_font_size = "34pt"
legend.title_text_color = INK
legend.label_text_font_size = "34pt"
legend.label_text_color = INK_SOFT
legend.glyph_height = 44
legend.glyph_width = 44
legend.spacing = 15
legend.background_fill_color = ELEVATED_BG
legend.border_line_color = INK_SOFT
p.add_layout(legend, "right")

# Save interactive HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome (export_png unavailable in this environment)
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
