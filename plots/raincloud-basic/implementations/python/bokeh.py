"""anyplot.ai
raincloud-basic: Basic Raincloud Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import base64
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure
from scipy.stats import gaussian_kde
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BOX_FILL = "#FFFDF6" if THEME == "light" else "#242420"
GRID_ALPHA = 0.15 if THEME == "light" else 0.20

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
GROUP = "Apple variety"  # role: category
VALUE = "Apple weight (g)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("apples.csv")
rng = np.random.default_rng(42)
samples = {
    "Little Wren": 75 + 45 * rng.beta(2.5, 2.5, 60),
    "Tindle Russet": 105 + 85 * rng.beta(2.2, 2.8, 110),
    "Merrow Gold": np.concatenate([rng.normal(155, 12, 85), rng.normal(230, 14, 85)]),
    "Copperbell": 135 + 140 * rng.beta(1.8, 3.2, 80),
}
df = pd.DataFrame(
    {
        GROUP: np.repeat(list(samples), [len(v) for v in samples.values()]),
        VALUE: np.round(np.concatenate(list(samples.values())), 1),
    }
)

# Plot: reads only df and the constants above
categories = [str(c) for c in df[GROUP].unique()]
x_lo, x_hi = df[VALUE].min(), df[VALUE].max()
x_pad = 0.12 * (x_hi - x_lo)

W, H = 3200, 1800

p = figure(
    width=W,
    height=H,
    title="raincloud-basic · python · bokeh · anyplot.ai",
    x_axis_label=VALUE,
    y_axis_label=GROUP,
    y_range=(-0.55, len(categories) - 0.30),
    x_range=(x_lo - x_pad, x_hi + x_pad),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=220,
    min_border_top=110,
    min_border_right=80,
    tools="",
)

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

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
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = None
p.xgrid.grid_line_alpha = GRID_ALPHA

p.yaxis.ticker = list(range(len(categories)))
p.yaxis.major_label_overrides = dict(enumerate(categories))

# Hover text as large as the tick labels
TIP = "font-size:34pt"

jitter = np.random.default_rng(7)

for idx, cat in enumerate(categories):
    color = IMPRINT_PALETTE[idx % len(IMPRINT_PALETTE)]
    y_base = idx
    group = df[df[GROUP] == cat].dropna(subset=[VALUE])
    values = group[VALUE].to_numpy()
    n = len(values)
    box_h = 0.06

    # Cloud: half-violin from the top edge of the flat box, spanning the observed range
    if n >= 5:
        q1, q2, q3 = np.percentile(values, [25, 50, 75])
        x_kde = np.linspace(values.min(), values.max(), 256)
        y_kde = gaussian_kde(values, bw_method="silverman")(x_kde)
        y_kde_scaled = y_kde / y_kde.max() * 0.40
        violin_x = np.concatenate([x_kde, x_kde[::-1]])
        violin_y = np.concatenate([y_base + box_h + y_kde_scaled, np.full(len(x_kde), y_base + box_h)])
        p.patch(x=violin_x, y=violin_y, fill_color=color, fill_alpha=0.55, line_color=color, line_width=2)

        # Box plot: whiskers end at the last observation within 1.5 box lengths
        iqr = q3 - q1
        whisker_low = values[values >= q1 - 1.5 * iqr].min()
        whisker_high = values[values <= q3 + 1.5 * iqr].max()
        p.line(x=[whisker_low, q1], y=[y_base, y_base], line_color=INK, line_width=3)
        p.line(x=[q3, whisker_high], y=[y_base, y_base], line_color=INK, line_width=3)
        for end in (whisker_low, whisker_high):
            p.line(x=[end, end], y=[y_base - box_h / 2, y_base + box_h / 2], line_color=INK, line_width=3)
        p.patch(
            x=[q1, q3, q3, q1],
            y=[y_base - box_h, y_base - box_h, y_base + box_h, y_base + box_h],
            fill_color=BOX_FILL,
            fill_alpha=0.95,
            line_color=INK,
            line_width=3,
        )
        p.line(x=[q2, q2], y=[y_base - box_h, y_base + box_h], line_color=color, line_width=6)

    # Rain: jittered points in a band that starts a visible gap below the box
    rows = group.assign(
        y=y_base + jitter.uniform(-0.44, -0.17, n),
        mean=f"{group[VALUE].mean():.0f} g",
        median=f"{group[VALUE].median():.0f} g",
        std=f"{group[VALUE].std(ddof=0):.0f} g",
        n=str(n),
    )
    scatter_glyph = p.scatter(
        x=VALUE,
        y="y",
        source=ColumnDataSource(rows),
        size=18,
        fill_color=color,
        fill_alpha=0.7,
        line_color=PAGE_BG,
        line_width=1.0,
    )

    p.add_tools(
        HoverTool(
            renderers=[scatter_glyph],
            tooltips=[
                (f"<span style='{TIP}'>{GROUP}</span>", f"<span style='{TIP}'>@{{{GROUP}}}</span>"),
                (f"<span style='{TIP}'>{VALUE}</span>", f"<span style='{TIP}'>@{{{VALUE}}}{{0}} g</span>"),
                (f"<span style='{TIP}'>Mean</span>", f"<span style='{TIP}'>@mean</span>"),
                (f"<span style='{TIP}'>Median</span>", f"<span style='{TIP}'>@median</span>"),
                (f"<span style='{TIP}'>Std</span>", f"<span style='{TIP}'>@std</span>"),
                (f"<span style='{TIP}'>n</span>", f"<span style='{TIP}'>@n</span>"),
            ],
            point_policy="follow_mouse",
        )
    )

# Save HTML (catalog artifact) + PNG via headless Chrome
output_file(f"plot-{THEME}.html", title="raincloud-basic · python · bokeh · anyplot.ai")
save(p)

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
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)

shot = driver.execute_cdp_cmd(
    "Page.captureScreenshot",
    {"clip": {"x": 0, "y": 0, "width": W, "height": H, "scale": 1}, "captureBeyondViewport": True},
)
Path(f"plot-{THEME}.png").write_bytes(base64.b64decode(shot["data"]))
driver.quit()
