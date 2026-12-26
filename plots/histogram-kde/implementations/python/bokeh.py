"""anyplot.ai
histogram-kde: Histogram with KDE Overlay
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import gaussian_kde


# Remove current directory from path to avoid importing bokeh.py instead of bokeh package
script_dir = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
if sys.path and sys.path[0] in ("", ".", script_dir):
    sys.path.pop(0)

# Change to script directory to save output files there
os.chdir(script_dir)

from bokeh.io import output_file, save  # noqa: E402
from bokeh.models import ColumnDataSource, HoverTool, Label, Span  # noqa: E402
from bokeh.plotting import figure  # noqa: E402
from selenium import webdriver  # noqa: E402
from selenium.webdriver.chrome.options import Options  # noqa: E402


# Theme setup
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (first series always #009E73)
HISTOGRAM_COLOR = "#009E73"  # Imprint palette position 1
KDE_COLOR = "#C475FD"  # Imprint palette position 2

# Columns: set this to your table's column name
RETURN = "Daily Return (%)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("returns.csv")
# Simulated stock returns: normal market days plus some fat-tail events
np.random.seed(42)
main_returns = np.random.normal(0.05, 2.5, 800)
tail_events = np.concatenate(
    [
        np.random.normal(-8, 1.5, 50),  # Negative tail events
        np.random.normal(10, 2, 50),  # Positive tail events
    ]
)
df = pd.DataFrame({RETURN: np.concatenate([main_returns, tail_events])})

# Plot: reads only df and the constants above
values = df[RETURN].dropna().to_numpy()

# Histogram computation (density-normalized)
bin_count = 40
hist, bin_edges = np.histogram(values, bins=bin_count, density=True)

# KDE computation using a Gaussian kernel (Scott's rule bandwidth)
x_kde = np.linspace(values.min() - 2, values.max() + 2, 500)
y_kde = gaussian_kde(values)(x_kde)
density_top = max(float(hist.max()), float(y_kde.max()))
mean_return = float(np.mean(values))

# Create figure — toolbar_location=None prevents extra height above the canvas
p = figure(
    width=3200,
    height=1800,
    title="histogram-kde · python · bokeh · anyplot.ai",
    x_axis_label=RETURN,
    y_axis_label="Density",
    toolbar_location=None,
    tools=[],
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

# Histogram using quad glyphs
hist_source = ColumnDataSource(
    data={"left": bin_edges[:-1], "right": bin_edges[1:], "top": hist, "bottom": [0] * len(hist)}
)

hist_glyph = p.quad(
    left="left",
    right="right",
    top="top",
    bottom="bottom",
    source=hist_source,
    fill_color=HISTOGRAM_COLOR,
    fill_alpha=0.5,
    line_color=HISTOGRAM_COLOR,
    line_alpha=0.8,
    line_width=3,
    legend_label="Histogram",
)

# KDE curve — subtle area fill beneath the line adds depth without hiding the histogram
kde_source = ColumnDataSource(data={"x": x_kde, "y": y_kde})
p.varea(x="x", y1=0, y2="y", source=kde_source, fill_color=KDE_COLOR, fill_alpha=0.12)
kde_line = p.line(x="x", y="y", source=kde_source, line_color=KDE_COLOR, line_width=4, legend_label="KDE")

# Mean marker — dashed reference line gives the reader an immediate focal point
mean_span = Span(location=mean_return, dimension="height", line_color=INK_SOFT, line_dash="dashed", line_width=2)
p.add_layout(mean_span)
mean_label = Label(
    x=mean_return,
    y=density_top * 1.03,
    text=f"Mean: {mean_return:.2f}%",
    text_font_size="32pt",
    text_color=INK_SOFT,
    x_offset=10,
)
p.add_layout(mean_label)

# Fat-tail annotation — calls out the positive tail bump to sharpen the
# visual story beyond the single mean-line focal point
tail_mask = x_kde > mean_return + 2 * np.std(values)
tail_idx = np.where(tail_mask)[0]
# Drawn only when the tail holds a bump: a peak inside the region, not at its edge
if len(tail_idx) > 2 and 0 < np.argmax(y_kde[tail_idx]) < len(tail_idx) - 1:
    tail_peak_idx = tail_idx[np.argmax(y_kde[tail_idx])]
    tail_label = Label(
        x=float(x_kde[tail_peak_idx]),
        y=float(y_kde[tail_peak_idx]) + float(y_kde.max()) * 0.08,
        text="Fat-tail events",
        text_font_size="30pt",
        text_font_style="italic",
        text_color=INK_SOFT,
        text_align="center",
    )
    p.add_layout(tail_label)

# One hover tool per data glyph, each bound to its own renderer so a box only shows columns
# its glyph has; the pale area under the curve carries none. Boxes sit on opposite sides of the
# pointer so neither hides the other where the curve crosses a bar.
hist_hover = HoverTool(
    renderers=[hist_glyph],
    tooltips=[("Range", "@left{0.00} - @right{0.00}"), ("Density", "@top{0.00}")],
    attachment="right",
)
kde_hover = HoverTool(
    renderers=[kde_line], tooltips=[(RETURN, "@x{0.00}"), ("Density", "@y{0.0000}")], attachment="left"
)
p.add_tools(hist_hover, kde_hover)

# Headroom so the mean label sits in free space above the tallest bar
p.y_range.start = 0
p.y_range.end = density_top * 1.2

# Title styling
p.title.text_font_size = "50pt"
p.title.text_color = INK

# Axis styling (canonical 3200x1800 sizing)
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Grid styling - horizontal only, subtle (vertical grid adds no value across histogram bins)
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12

# Legend styling
p.legend.label_text_font_size = "34pt"
p.legend.location = "top_right"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT

# Axis and border colors — no outline box, L-shaped frame via left/bottom axis lines only
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

# Save as HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome — Selenium 4 / Selenium Manager auto-resolves the driver
W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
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
# Paint the page in the theme colour so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
