"""anyplot.ai
audiogram-clinical: Clinical Audiogram
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, ColumnDataSource, FixedTicker, HoverTool, Label, Scatter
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Clinical ear colors (semantic exception): red = right ear, blue = left ear (Imprint positions 5 and 3)
COLOR_RIGHT = IMPRINT_PALETTE[4]
COLOR_LEFT = IMPRINT_PALETTE[2]
Y_LABEL = "Hearing Level (dB HL)"
# Severity bands in dB HL: (start, end, label, opaque tint on the light page, opaque tint on the dark page).
# Ordered steps from Imprint green (normal) through ochre to red (profound).
SEVERITY_BANDS = [
    (-10, 25, "Normal", "#D4EADE", "#162B23"),
    (25, 40, "Mild", "#E1E6D5", "#272B1D"),
    (40, 55, "Moderate", "#ECDFCA", "#33291A"),
    (55, 70, "Mod. Severe", "#E9D2BF", "#3F2A1C"),
    (70, 90, "Severe", "#E5C4B7", "#48261E"),
    (90, 120, "Profound", "#E0B4AF", "#562221"),
]

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
RIGHT = "Right Ear (O)"  # role: threshold_right
LEFT = "Left Ear (X)"  # role: threshold_left

# Data: replace this block with your own table, for example df = pd.read_csv("audiogram.csv")
# High-frequency sensorineural notch (typical noise-induced pattern), thresholds in dB HL
df = pd.DataFrame(
    {
        FREQUENCY: [125, 250, 500, 1000, 2000, 4000, 8000],
        RIGHT: [15, 20, 25, 30, 45, 75, 80],
        LEFT: [10, 15, 20, 25, 40, 70, 75],
    }
)

# Plot: reads only df and the constants above
band_top = min(band[0] for band in SEVERITY_BANDS)
band_bottom = max(band[1] for band in SEVERITY_BANDS)
x_low, x_high = df[FREQUENCY].min() / 1.25, df[FREQUENCY].max() * 1.25
ticks = [float(f) for f in df[FREQUENCY]]
tick_labels = {f: (f"{f / 1000:g}k" if f >= 1000 else f"{f:g}") for f in ticks}

p = figure(
    width=2400,
    height=2400,
    title="audiogram-clinical · python · bokeh · anyplot.ai",
    x_axis_label=FREQUENCY,
    y_axis_label=Y_LABEL,
    x_axis_type="log",
    x_range=(x_low, x_high),
    y_range=(band_bottom + 5, band_top - 5),  # inverted: 0 dB (best hearing) at the top, loss increases down
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=200,
    min_border_top=120,
    min_border_right=120,
)

# Severity band shading and labels at the right edge of each band
last_row = df.loc[df[FREQUENCY].idxmax()]
for start, end, band_label, tint_light, tint_dark in SEVERITY_BANDS:
    tint = tint_light if THEME == "light" else tint_dark
    # level="image" draws the opaque band below the grid, lines and symbols
    p.add_layout(BoxAnnotation(bottom=start, top=end, fill_color=tint, fill_alpha=1.0, line_color=None, level="image"))
    y_mid = (start + end) / 2
    if min(abs(last_row[RIGHT] - y_mid), abs(last_row[LEFT] - y_mid)) < 4:
        y_mid += 4  # step clear of the markers at the highest test frequency
    p.add_layout(
        Label(
            x=x_high * 0.92,
            y=y_mid,
            x_units="data",
            y_units="data",
            text=band_label,
            text_font_size="26pt",
            text_color=INK_MUTED,
            text_align="right",
            text_baseline="middle",
        )
    )

source = ColumnDataSource(df)

# Right ear: open circles (O) + solid connecting line
p.line(x=FREQUENCY, y=RIGHT, source=source, line_color=COLOR_RIGHT, line_width=6)
p.scatter(
    x=FREQUENCY,
    y=RIGHT,
    source=source,
    marker="circle",
    size=42,
    fill_color=PAGE_BG,
    fill_alpha=1.0,
    line_color=COLOR_RIGHT,
    line_width=7,
    legend_label=RIGHT,
)

# Left ear: X markers + dashed connecting line
p.line(x=FREQUENCY, y=LEFT, source=source, line_color=COLOR_LEFT, line_width=6, line_dash=[24, 14])
p.scatter(
    x=FREQUENCY, y=LEFT, source=source, marker="x", size=42, line_color=COLOR_LEFT, line_width=7, legend_label=LEFT
)

# Hover: the ear, its frequency and its threshold
p.add_tools(
    HoverTool(
        renderers=[r for r in p.renderers if isinstance(r.glyph, Scatter)],
        tooltips=[
            ("Frequency", f"@{{{FREQUENCY}}} Hz"),
            ("Right ear", f"@{{{RIGHT}}} dB HL"),
            ("Left ear", f"@{{{LEFT}}} dB HL"),
        ],
    )
)

# X-axis: ticks at the test frequencies with kHz shorthand; y-axis gridlines every 10 dB
p.xaxis.ticker = FixedTicker(ticks=ticks)
p.xgrid.ticker = FixedTicker(ticks=ticks)
p.xaxis.major_label_overrides = tick_labels
p.yaxis.ticker = FixedTicker(ticks=list(range(band_top, band_bottom + 10, 10)))

# Text sizes (bokeh 'pt' → CSS pt → ~1.333 source-px)
p.title.text_font_size = "50pt"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 80
p.legend.glyph_width = 80
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.title.text_color = INK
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
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15

p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.location = "bottom_left"

# Save interactive HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome with the viewport pinned to the canvas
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
