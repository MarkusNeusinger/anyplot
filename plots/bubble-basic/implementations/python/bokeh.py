""" anyplot.ai
bubble-basic: Basic Bubble Chart
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 86/100 | Created: 2027-01-02
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool, Label, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — first series is always brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
SIZE_MAX_PX = 84  # diameter in px of the largest bubble; area is proportional to the value, counted from zero
W, H = 3200, 1800
BORDER_LEFT, BORDER_RIGHT, BORDER_TOP, BORDER_BOTTOM = 180, 50, 110, 160
LEGEND_W_PX = 650  # width of the size legend box in px

# Columns: set these to your table's column names
DENSITY = "Population Density (people/km²)"  # role: x
INCOME = "Median Income (thousands USD)"  # role: y
GREEN_SPACE = "Green Space (m²/capita)"  # role: size

# Data: replace this block with your own table, for example df = pd.read_csv("cities.csv")
np.random.seed(42)
n_cities = 55
density = np.random.uniform(500, 12000, n_cities)
income = 30 + density / 400 + np.random.normal(0, 4, n_cities)
# Denser cities tend to have less green space, but with a wide independent spread
green_space = 62 - (density - 500) / 11500 * 28 + np.random.normal(0, 22, n_cities)
df = pd.DataFrame({DENSITY: density, INCOME: income, GREEN_SPACE: np.clip(green_space, 10, 100)})

# Plot: reads only df and the constants above
green_hi = df[GREEN_SPACE].max()


def bubble_px(values):
    """Diameter in px for size values: area is proportional to the value, counted from zero."""
    return SIZE_MAX_PX * np.sqrt(values / green_hi)


DIAMETER = "Bubble diameter (px)"
bubbles = df.copy()
bubbles[DIAMETER] = bubble_px(df[GREEN_SPACE])
source = ColumnDataSource(bubbles)

# Modest axis padding — the size legend lives in the naturally sparse
# bottom-right corner (high density + low income is rare given the
# positive density-income correlation), so no extra headroom is reserved.
x_pad = (df[DENSITY].max() - df[DENSITY].min()) * 0.07
y_pad = (df[INCOME].max() - df[INCOME].min()) * 0.07
x_start = df[DENSITY].min() - x_pad * 1.3
x_end = df[DENSITY].max() + x_pad * 1.3
y_start = df[INCOME].min() - y_pad
y_end = df[INCOME].max() + y_pad * 2.2

x_range = x_end - x_start
y_range = y_end - y_start

title = "bubble-basic · python · bokeh · anyplot.ai"
p = figure(
    width=W,
    height=H,
    title=title,
    x_axis_label=DENSITY,
    y_axis_label=INCOME,
    toolbar_location=None,
    min_border_bottom=BORDER_BOTTOM,
    min_border_left=BORDER_LEFT,
    min_border_top=BORDER_TOP,
    min_border_right=BORDER_RIGHT,
)
p.x_range = Range1d(start=x_start, end=x_end)
p.y_range = Range1d(start=y_start, end=y_end)

main_renderer = p.scatter(
    x=DENSITY,
    y=INCOME,
    size=DIAMETER,
    source=source,
    fill_color=BRAND,
    fill_alpha=0.65,
    line_color=PAGE_BG,
    line_width=2,
    # Bokeh-specific hover_* vectorized props auto-build a hover glyph: the
    # bubble under the cursor snaps to full opacity with an ink outline, no
    # custom JS required.
    hover_fill_alpha=1.0,
    hover_line_color=INK,
    hover_line_width=3,
)

# Hover tool — scoped to the main data renderer only (skip the legend swatches)
hover = HoverTool(
    renderers=[main_renderer],
    tooltips=[
        (DENSITY, f"@{{{DENSITY}}}{{,0}}"),
        (INCOME, f"@{{{INCOME}}}{{0.0}}"),
        (GREEN_SPACE, f"@{{{GREEN_SPACE}}}{{0.0}}"),
    ],
    mode="mouse",
)
p.add_tools(hover)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.outline_line_alpha = 0

p.title.text_font_size = "50pt"
p.title.text_color = INK

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK

p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.xaxis.axis_line_color = None
p.yaxis.axis_line_color = None
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12

# Size legend — anchored in the bottom-right corner, which the positive
# density-income correlation leaves naturally sparse. Reference bubbles use
# the same fill, outline and translucency as the data marks so they read as
# miniatures of the real thing.
dx = x_range / (W - BORDER_LEFT - BORDER_RIGHT)  # data units per px
dy = y_range / (H - BORDER_TOP - BORDER_BOTTOM)

# Round reference values (largest, about half, about a tenth of the maximum) at one decimal power
unit = 10 ** np.floor(np.log10(green_hi))
ref_green = np.round(green_hi * np.array([0.1, 0.55, 1.0]) / unit) * unit
ref_sizes = bubble_px(ref_green)
ref_labels = [f"{v:g} m²/capita" for v in ref_green]

box_right = x_end - 30 * dx
box_left = box_right - LEGEND_W_PX * dx
box_bottom = y_start + 40 * dy
box_top = box_bottom + 400 * dy

p.add_layout(
    BoxAnnotation(
        left=box_left,
        right=box_right,
        top=box_top,
        bottom=box_bottom,
        fill_color=ELEVATED_BG,
        fill_alpha=0.9,
        line_color=INK_SOFT,
        line_alpha=0.4,
        level="underlay",
    )
)

p.add_layout(
    Label(
        x=(box_left + box_right) / 2,
        y=box_top - 28 * dy,
        text="Green Space",
        text_font_size="38pt",
        text_font_style="bold",
        text_color=INK,
        text_align="center",
        text_baseline="top",
    )
)

for i, (sz, lbl) in enumerate(zip(ref_sizes, ref_labels, strict=True)):
    ly = box_top - (130 + 95 * i) * dy
    p.scatter(
        x=[box_left + 160 * dx], y=[ly], size=[sz], fill_color=BRAND, fill_alpha=0.65, line_color=PAGE_BG, line_width=2
    )
    p.add_layout(
        Label(x=box_left + 240 * dx, y=ly, text=lbl, text_font_size="34pt", text_baseline="middle", text_color=INK_SOFT)
    )

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Save PNG via headless Chrome — pin the viewport exactly via CDP, since
# --window-size sets the OUTER window and still reserves a phantom title-bar
# height even headless, which would shrink the screenshot below H.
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
# Paint the page in the theme's page color so the anti-aliased canvas edge
# doesn't show the browser's default white as a 1 px line.
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
