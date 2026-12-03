"""anyplot.ai
icicle-basic: Basic Icicle Chart
Library: bokeh 3.9.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-13
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per hierarchy level in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FILL_INK_DARK = "#1A1A17"  # label ink on light fills
FILL_INK_LIGHT = "#FAF8F1"  # label ink on dark fills

# Columns: set these to your table's column names
NAME = "Name"  # role: name
PARENT = "Parent"  # role: parent
SIZE = "Size (MB)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("folders.csv")
df = pd.DataFrame(
    {
        NAME: [
            "Root",
            "Documents",
            "Media",
            "Code",
            "Reports",
            "Contracts",
            "Notes",
            "Images",
            "Videos",
            "Audio",
            "Python",
            "JavaScript",
            "Data",
        ],
        PARENT: [None, "Root", "Root", "Root"] + ["Documents"] * 3 + ["Media"] * 3 + ["Code"] * 3,
        SIZE: [0, 0, 0, 0, 350, 250, 150, 500, 800, 300, 400, 350, 200],
    }
)

# Plot: reads only df and the constants above
names = df[NAME].tolist()
parent_of = {n: (p if p in names else None) for n, p in zip(df[NAME], df[PARENT], strict=True)}  # unknown parent = root
depth = {}
for name in names:
    level, ancestor = 0, parent_of[name]
    while pd.notna(ancestor):
        level, ancestor = level + 1, parent_of[ancestor]
    depth[name] = level
max_depth = max(depth.values())

# A node spans its own value plus everything below it: add each node to its parent, deepest first
span = dict(zip(df[NAME], df[SIZE].fillna(0), strict=True))
for name in sorted(names, key=depth.get, reverse=True):
    if pd.notna(parent_of[name]):
        span[parent_of[name]] += span[name]

# Siblings sit side by side inside their parent's extent, parents before children
x_start = {}
next_free = {}
for name in sorted(names, key=depth.get):
    parent = parent_of[name]
    x_start[name] = 0.0 if pd.isna(parent) else next_free[parent]
    if pd.notna(parent):
        next_free[parent] += span[name]
    next_free[name] = x_start[name]
total = max(max(span.values()), 1)


def label_ink(fill):
    """Dark or light ink, whichever reads better on the fill (relative luminance, WCAG)."""
    channels = [int(fill[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return FILL_INK_DARK if (lum + 0.05) / 0.0722 > 1.05 / (lum + 0.05) else FILL_INK_LIGHT


W, H = 3200, 1800
LABEL_PT = 28
LEFT_SHARE = 0.17  # share of the x range kept free for the level names
px_per_unit = (W - 80) / (total * (1 + LEFT_SHARE))  # canvas minus the 40 px borders
glyph_px = LABEL_PT * 1.333 * 0.56  # average character width of the label font

rows = []
for name in names:
    fill = IMPRINT_PALETTE[depth[name]]
    width_px = span[name] * px_per_unit
    short = str(name)
    text = f"{short} ({span[name]:g} MB)" if depth[name] > 0 else short
    if len(text) * glyph_px > width_px - 24:
        text = short
    if len(text) * glyph_px > width_px - 24:
        text = ""
    rows.append(
        {
            "x": x_start[name] + span[name] / 2,
            "y": max_depth - depth[name] + 0.5,
            "width": span[name],
            "fill": fill,
            "ink": label_ink(fill),
            "label": text,
        }
    )
source = ColumnDataSource(pd.DataFrame(rows))
level_source = ColumnDataSource(
    {
        "x": [-0.012 * total] * (max_depth + 1),
        "y": [max_depth - d + 0.5 for d in range(max_depth + 1)],
        "label": [f"Level {d + 1}" for d in range(max_depth + 1)],
    }
)

p = figure(
    width=W,
    height=H,
    title="icicle-basic · python · bokeh · anyplot.ai",
    x_range=(-LEFT_SHARE * total, total),
    y_range=(0, max_depth + 1),
    tools="",
    toolbar_location=None,
    min_border_top=110,
    min_border_bottom=40,
    min_border_left=40,
    min_border_right=40,
)

p.rect(x="x", y="y", width="width", height=0.96, source=source, fill_color="fill", line_color=PAGE_BG, line_width=3)
p.text(
    x="x",
    y="y",
    text="label",
    source=source,
    text_color="ink",
    text_align="center",
    text_baseline="middle",
    text_font_size=f"{LABEL_PT}pt",
)
p.text(
    x="x",
    y="y",
    text="label",
    source=level_source,
    text_color=INK_SOFT,
    text_align="right",
    text_baseline="middle",
    text_font_size="30pt",
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome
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
