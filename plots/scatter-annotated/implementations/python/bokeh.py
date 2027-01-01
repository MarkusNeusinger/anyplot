""" anyplot.ai
scatter-annotated: Annotated Scatter Plot with Text Labels
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 82/100 | Updated: 2027-01-01
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LabelSet, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 is the single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
REVENUE = "Revenue (billion USD)"  # role: x
MARKET_CAP = "Market cap (billion USD)"  # role: y
COMPANY = "Company"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("companies.csv")
df = pd.DataFrame(
    {
        COMPANY: [
            "TechCorp",
            "DataSys",
            "CloudNet",
            "AIVenture",
            "NetFlow",
            "Corvane",
            "ByteWorks",
            "DigiCore",
            "Infolux",
            "WebScale",
            "AppLogic",
            "SoftPeak",
            "CyberLink",
            "Devara",
            "QuantumBit",
        ],
        REVENUE: [12.5, 8.3, 22.1, 5.7, 15.8, 9.2, 18.4, 6.9, 11.3, 25.6, 7.4, 14.2, 19.8, 4.5, 10.1],
        MARKET_CAP: [45.2, 28.1, 85.3, 32.5, 52.8, 35.6, 68.9, 25.4, 41.7, 98.2, 22.3, 55.4, 72.1, 18.9, 38.5],
    }
)

# Plot: reads only df and the constants above
W, H = 3200, 1800
x_max = df[REVENUE].max() * 1.12
y_max = df[MARKET_CAP].max() * 1.08

p = figure(
    width=W,
    height=H,
    title="scatter-annotated · python · bokeh · anyplot.ai",
    x_axis_label=REVENUE,
    y_axis_label=MARKET_CAP,
    x_range=Range1d(0, x_max),
    y_range=Range1d(0, y_max),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Label placement: points never move, only labels do, each joined to its point by a leader.
# Every label tries six positions around its point (measured in canvas pixels) and takes the
# first free one; the crowded points choose first.
PX_X = (W - 230) / x_max  # approximate pixels per data unit
PX_Y = (H - 270) / y_max
CHAR_W, TEXT_H, MARKER_R = 21, 38, 22
SPOTS = [(1, -1), (-1, 1), (1, 0), (-1, 0), (1, 1), (-1, -1)]  # (side, vertical) of the label
px = np.column_stack([df[REVENUE] * PX_X, df[MARKET_CAP] * PX_Y])


def hits(a, b):
    """Overlap area of two boxes (x0, y0, x1, y1)."""
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def turn(a, b, c):
    """Orientation of the triple a, b, c (sign = turn direction)."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def crosses(p1, p2, p3, p4):
    """True when segment p1-p2 crosses segment p3-p4."""
    return turn(p1, p2, p3) * turn(p1, p2, p4) < 0 and turn(p3, p4, p1) * turn(p3, p4, p2) < 0


dist = np.linalg.norm(px[:, None] - px[None], axis=2) + np.eye(len(px)) * 1e9
spot_of, boxes, leaders = {}, {}, {}
for i in np.argsort(dist.min(axis=1)):
    name, (cx, cy) = df[COMPANY][i], px[i]
    w = len(str(name)) * CHAR_W
    best = None
    for rank, (side, vert) in enumerate(SPOTS):
        ax, ay = cx + side * (44 if vert == 0 else 36), cy + vert * 46
        box = (
            ax if side > 0 else ax - w,
            ay - TEXT_H if vert <= 0 else ay,
            ax + w if side > 0 else ax,
            ay if vert <= 0 else ay + TEXT_H,
        )
        if vert == 0:
            box = (box[0], ay - TEXT_H / 2, box[2], ay + TEXT_H / 2)
        cost = rank * 0.01
        cost += 1e6 * (box[0] < 0 or box[2] > W - 230 or box[1] < 0 or box[3] > H - 270)
        for j, (ox, oy) in enumerate(px):
            marker = (ox - MARKER_R, oy - MARKER_R, ox + MARKER_R, oy + MARKER_R)
            cost += 10 * hits(box, marker) * (j != i)
            for t in np.linspace(0.15, 1, 8) * (j != i):  # leader passing over another marker
                cost += 1e4 * (t > 0 and np.hypot(cx + t * (ax - cx) - ox, cy + t * (ay - cy) - oy) < MARKER_R)
        for k, other in boxes.items():
            cost += 10 * hits(box, other) + 1e5 * crosses((cx, cy), (ax, ay), px[k], leaders[k])
            cost += 1e4 * any(
                other[0] < cx + t * (ax - cx) < other[2] and other[1] < cy + t * (ay - cy) < other[3]
                for t in np.linspace(0, 1, 12)
            )
        if best is None or cost < best[0]:
            best = (cost, box, (ax, ay), (side, vert))
    _, boxes[i], leaders[i], spot_of[i] = best
labels = df.assign(
    lx=[leaders[i][0] / PX_X for i in df.index],
    ly=[leaders[i][1] / PX_Y for i in df.index],
    align=[("left" if spot_of[i][0] > 0 else "right") for i in df.index],
    base=[("top" if spot_of[i][1] < 0 else "bottom" if spot_of[i][1] > 0 else "middle") for i in df.index],
)

# Leader lines first, so markers and text sit on top of them
p.segment(
    x0=REVENUE,
    y0=MARKET_CAP,
    x1="lx",
    y1="ly",
    source=ColumnDataSource(labels),
    line_color=INK_SOFT,
    line_width=2,
    line_alpha=0.45,
)

# Translucent markers at their exact data values
markers = p.scatter(
    x=REVENUE,
    y=MARKET_CAP,
    source=ColumnDataSource(df),
    size=34,
    color=IMPRINT_PALETTE[0],
    alpha=0.7,
    line_color=PAGE_BG,
    line_width=3,
)

p.add_tools(
    HoverTool(
        renderers=[markers],
        tooltips=[
            (COMPANY, f"@{{{COMPANY}}}"),
            (REVENUE, f"@{{{REVENUE}}}{{0.0}}"),
            (MARKET_CAP, f"@{{{MARKET_CAP}}}{{0.0}}"),
        ],
    )
)

# Text labels: one LabelSet per anchor so the text grows away from its point
for (align, base), rows in labels.groupby(["align", "base"]):
    p.add_layout(
        LabelSet(
            x="lx",
            y="ly",
            text=COMPANY,
            source=ColumnDataSource(rows),
            text_font_size="28pt",
            text_color=INK,
            text_align=align,
            text_baseline=base,
        )
    )

# Style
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

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None  # L-shaped frame: only the left and bottom axis lines remain
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Save HTML, then screenshot it with headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

opts = Options()
opts.binary_location = "/usr/bin/chromium"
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
