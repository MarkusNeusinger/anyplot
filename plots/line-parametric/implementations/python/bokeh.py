""" anyplot.ai
line-parametric: Parametric Curve Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-01
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.layouts import gridplot
from bokeh.models import BasicTicker, ColorBar, ColumnDataSource, LinearColorMapper
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (curves are told apart by panel; the ramp below colors the parameter t)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (lines on the page), as (position, hex) stops, low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


# Constants
def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


SEQ256 = [ramp_color(SEQ_MARKS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
CURVE = "Curve"  # role: extra
FORMULA = "Parametrization"  # role: extra
T = "t (rad)"  # role: t
X = "x(t)"  # role: x
Y = "y(t)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("curves.csv")
n_points = 1000
t_liss = np.linspace(0, 2 * np.pi, n_points)
t_spiral = np.linspace(0, 4 * np.pi, n_points)
df = pd.concat(
    [
        pd.DataFrame(
            {
                CURVE: "Lissajous figure",
                FORMULA: "x = sin 3t,  y = sin 2t",
                T: t_liss,
                X: np.sin(3 * t_liss),
                Y: np.sin(2 * t_liss),
            }
        ),
        pd.DataFrame(
            {
                CURVE: "Archimedean spiral",
                FORMULA: "x = t cos t,  y = t sin t",
                T: t_spiral,
                X: t_spiral * np.cos(t_spiral),
                Y: t_spiral * np.sin(t_spiral),
            }
        ),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
curves = list(df[CURVE].unique())
panel_w = 3200 // len(curves)
panel_h = 1800
panels = []
for name in curves:
    rows = df[df[CURVE] == name]
    t, x, y = rows[T].to_numpy(), rows[X].to_numpy(), rows[Y].to_numpy()
    t_lo, t_hi = np.nanmin(t), np.nanmax(t)

    # One two-point segment per step, colored by the parameter t at its start
    frac = np.nan_to_num((t[:-1] - t_lo) / (t_hi - t_lo))
    segments = ColumnDataSource(
        {
            "xs": np.column_stack([x[:-1], x[1:]]).tolist(),
            "ys": np.column_stack([y[:-1], y[1:]]).tolist(),
            "color": [SEQ256[int(f * 255)] for f in frac],
        }
    )
    ends = ColumnDataSource({"x": [x[0], x[-1]], "y": [y[0], y[-1]]})

    p = figure(
        width=panel_w,
        height=panel_h,
        title=f"{name} · line-parametric · python · bokeh · anyplot.ai",
        x_axis_label=X,
        y_axis_label=Y,
        toolbar_location=None,
        match_aspect=True,
        min_border_bottom=170,
        min_border_left=190,
        min_border_top=120,
        min_border_right=60,
    )
    p.multi_line(xs="xs", ys="ys", source=segments, line_color="color", line_width=9)
    p.scatter(
        x=x[0],
        y=y[0],
        size=34,
        fill_color=SEQ256[0],
        line_color=PAGE_BG,
        line_width=4,
        legend_label=f"Start  {T.split(' ')[0]} = {t_lo:.2f}",
    )
    p.scatter(
        x=x[-1],
        y=y[-1],
        size=34,
        marker="square",
        fill_color=SEQ256[-1],
        line_color=PAGE_BG,
        line_width=4,
        legend_label=f"End  {T.split(' ')[0]} = {t_hi:.2f}",
    )

    p.add_layout(
        ColorBar(
            color_mapper=LinearColorMapper(palette=SEQ256, low=t_lo, high=t_hi),
            ticker=BasicTicker(desired_num_ticks=5),
            title=T,
            title_text_font_size="30pt",
            title_text_color=INK,
            major_label_text_font_size="26pt",
            major_label_text_color=INK_SOFT,
            label_standoff=14,
            width=44,
            padding=60,
            title_standoff=24,
            background_fill_color=PAGE_BG,
            border_line_color=INK_SOFT,
            margin=40,
        ),
        "right",
    )

    # Theme-adaptive chrome
    p.background_fill_color = PAGE_BG
    p.border_fill_color = PAGE_BG
    p.outline_line_color = None
    p.title.text_color = INK
    p.title.text_font_size = "36pt"
    p.title.text_font_style = "normal"
    p.axis.axis_label_text_color = INK
    p.axis.axis_label_text_font_size = "34pt"
    p.axis.axis_label_text_font_style = "italic"
    p.axis.major_label_text_color = INK_SOFT
    p.axis.major_label_text_font_size = "28pt"
    p.axis.axis_line_color = INK_SOFT
    p.axis.major_tick_line_color = INK_SOFT
    p.axis.minor_tick_line_color = None
    p.grid.grid_line_color = INK
    p.grid.grid_line_alpha = 0.12

    p.legend.title = rows[FORMULA].iloc[0]
    p.legend.title_text_font_size = "26pt"
    p.legend.title_text_color = INK
    p.legend.title_text_font_style = "italic"
    p.legend.background_fill_color = ELEVATED_BG
    p.legend.border_line_color = INK_SOFT
    p.legend.label_text_color = INK_SOFT
    p.legend.label_text_font_size = "28pt"
    p.legend.glyph_width = 40
    p.legend.glyph_height = 40
    p.legend.label_standoff = 16
    p.legend.spacing = 12
    p.legend.padding = 20
    p.legend.location = "top_right"
    panels.append(p)

grid = gridplot([panels], merge_tools=False, toolbar_location=None)

# Save interactive HTML
html_path = Path(f"plot-{THEME}.html")
output_file(str(html_path))
save(grid)

# Screenshot with headless Chrome at the canvas size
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
driver.get(f"file://{html_path.resolve()}")
# Pin the viewport exactly (headless Chrome reserves a phantom title-bar height)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so no light line shows along the canvas edge
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
