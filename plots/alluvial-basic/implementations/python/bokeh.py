"""anyplot.ai
alluvial-basic: Basic Alluvial Diagram
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-20
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, Label
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_DARK = "#1A1A17"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
FROM_POINT = "From quarter"  # role: time_point
TO_POINT = "To quarter"  # role: extra
SOURCE = "Plan at start"  # role: category
TARGET = "Plan at end"  # role: extra
FLOW = "Customers (thousands)"  # role: flow
STOCK = "Plan size at start (thousands)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
transitions = {
    ("Q1", "Q2"): [
        ("Free", "Free", 28),
        ("Free", "Basic", 8),
        ("Free", "Churned", 4),
        ("Basic", "Basic", 20),
        ("Basic", "Pro", 6),
        ("Basic", "Churned", 4),
        ("Pro", "Pro", 17),
        ("Pro", "Churned", 3),
    ],
    ("Q2", "Q3"): [
        ("Free", "Free", 20),
        ("Free", "Basic", 5),
        ("Free", "Churned", 3),
        ("Basic", "Basic", 19),
        ("Basic", "Pro", 5),
        ("Basic", "Churned", 4),
        ("Pro", "Pro", 20),
        ("Pro", "Churned", 3),
        ("Churned", "Churned", 11),
    ],
    ("Q3", "Q4"): [
        ("Free", "Free", 14),
        ("Free", "Basic", 4),
        ("Free", "Churned", 2),
        ("Basic", "Basic", 17),
        ("Basic", "Pro", 4),
        ("Basic", "Churned", 3),
        ("Pro", "Pro", 22),
        ("Pro", "Churned", 3),
        ("Churned", "Churned", 21),
    ],
}
df = pd.DataFrame(
    [
        {FROM_POINT: a, TO_POINT: b, SOURCE: src, TARGET: dst, FLOW: value}
        for (a, b), rows in transitions.items()
        for src, dst, value in rows
    ]
)
df[STOCK] = df.groupby([FROM_POINT, SOURCE])[FLOW].transform("sum")

# Plot: reads only df and the constants above
time_points = list(dict.fromkeys(df[FROM_POINT])) + [df[TO_POINT].iloc[-1]]
categories = list(dict.fromkeys(pd.concat([df[SOURCE], df[TARGET]])))
colors = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(categories)}

# Block heights: outflow at the first time point, inflow everywhere else
node_heights = []
for t_idx, point in enumerate(time_points):
    if t_idx == 0:
        sizes = df[df[FROM_POINT] == point].groupby(SOURCE)[STOCK].first()
    else:
        sizes = df[df[TO_POINT] == point].groupby(TARGET)[FLOW].sum()
    node_heights.append({cat: float(sizes.get(cat, 0)) for cat in categories})

node_width = 0.4
gap = 0.05 * max(sum(h.values()) for h in node_heights)

node_positions = []
for heights in node_heights:
    positions = {}
    y_cursor = 0.0
    for cat in categories:
        positions[cat] = (y_cursor, y_cursor + heights[cat])
        y_cursor += heights[cat] + gap
    node_positions.append(positions)

y_top = max(pos[cat][1] for pos in node_positions for cat in categories)
header_y = -0.03 * y_top
subtitle_y = y_top + 0.12 * y_top

W, H = 3200, 1800
p = figure(
    width=W,
    height=H,
    title="alluvial-basic · python · bokeh · anyplot.ai",
    x_range=(-1.5, len(time_points) - 1 + 1.5),
    y_range=(-0.14 * y_top, subtitle_y + 0.02 * y_top),
    tools="",
    toolbar_location=None,
    min_border_left=40,
    min_border_right=40,
    min_border_top=110,
    min_border_bottom=40,
)

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.xgrid.visible = False
p.ygrid.visible = False
p.xaxis.visible = False
p.yaxis.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

p.add_layout(
    Label(
        x=(len(time_points) - 1) / 2,
        y=subtitle_y,
        text="Customer Plan Migration Across Quarters (thousands of customers)",
        text_font_size="34pt",
        text_align="center",
        text_baseline="top",
        text_color=INK_SOFT,
    )
)

# Ribbons: cubic Bezier with horizontal tangents, so y follows a smoothstep in x
s = np.linspace(0, 1, 50)
ease = 3 * s**2 - 2 * s**3
ribbon_xs, ribbon_ys, ribbon_colors = [], [], []
for t_idx, point in enumerate(time_points[:-1]):
    x_start = t_idx + node_width / 2
    x_end = t_idx + 1 - node_width / 2
    xs_curve = x_start + (x_end - x_start) * s

    source_cursors = {cat: node_positions[t_idx][cat][0] for cat in categories}
    target_cursors = {cat: node_positions[t_idx + 1][cat][0] for cat in categories}

    for _, row in df[df[FROM_POINT] == point].iterrows():
        src, dst, value = row[SOURCE], row[TARGET], row[FLOW]
        src_bottom = source_cursors[src]
        source_cursors[src] += value
        dst_bottom = target_cursors[dst]
        target_cursors[dst] += value

        y_lo = src_bottom + (dst_bottom - src_bottom) * ease
        y_hi = y_lo + value
        ribbon_xs.append(np.concatenate([xs_curve, xs_curve[::-1]]))
        ribbon_ys.append(np.concatenate([y_hi, y_lo[::-1]]))
        ribbon_colors.append(colors[src])
ribbons = ColumnDataSource({"xs": ribbon_xs, "ys": ribbon_ys, "color": ribbon_colors})
p.patches(
    xs="xs",
    ys="ys",
    source=ribbons,
    fill_color="color",
    fill_alpha=0.5,
    line_color="color",
    line_alpha=0.7,
    line_width=1,
)


def on_block(color):
    """Label color that stays readable on a block of this fill."""
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return INK_DARK if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] > 0.18 else "#FFFFFF"


# Blocks: the end columns carry outside labels with values, the middle columns carry names inside the block
last = len(time_points) - 1
block_rows = []
for t_idx in range(len(time_points)):
    for cat in categories:
        y_start, y_end = node_positions[t_idx][cat]
        if y_end <= y_start:
            continue
        if t_idx == 0:
            x_text, align, text, color = (
                t_idx - node_width / 2 - 0.04,
                "right",
                f"{cat} ({y_end - y_start:g})",
                INK_SOFT,
            )
        elif t_idx == last:
            x_text, align, text, color = t_idx + node_width / 2 + 0.04, "left", f"{cat} ({y_end - y_start:g})", INK_SOFT
        else:
            x_text, align, text, color = t_idx, "center", cat, on_block(colors[cat])
        block_rows.append(
            {
                "left": t_idx - node_width / 2,
                "right": t_idx + node_width / 2,
                "bottom": y_start,
                "top": y_end,
                "fill": colors[cat],
                "x_text": x_text,
                "y_text": (y_start + y_end) / 2,
                "align": align,
                "text": text,
                "text_color": color,
            }
        )
blocks = ColumnDataSource(pd.DataFrame(block_rows))
p.quad(
    left="left",
    right="right",
    top="top",
    bottom="bottom",
    source=blocks,
    fill_color="fill",
    line_color=PAGE_BG,
    line_width=2,
)
p.text(
    x="x_text",
    y="y_text",
    text="text",
    source=blocks,
    text_align="align",
    text_color="text_color",
    text_baseline="middle",
    text_font_size="34pt",
)

# Column headers
headers = ColumnDataSource(
    {"x": list(range(len(time_points))), "y": [header_y] * len(time_points), "text": time_points}
)
p.text(
    x="x",
    y="y",
    text="text",
    source=headers,
    text_align="center",
    text_baseline="top",
    text_color=INK,
    text_font_size="34pt",
    text_font_style="bold",
)

output_file(f"plot-{THEME}.html")
save(p)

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
