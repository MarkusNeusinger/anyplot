"""anyplot.ai
alluvial-basic: Basic Alluvial Diagram
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-06
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
FROM_POINT = "From"  # role: time_point
TO_POINT = "To"  # role: extra
SOURCE = "Type at start"  # role: category
TARGET = "Type at end"  # role: extra
FLOW = "Galaxies"  # role: flow
VALUE = "Type size at start"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
# An invented group of 1,000 simulated galaxies; each column adds up to 1,000
transitions = {
    ("10 Gyr ago", "7 Gyr ago"): [
        ("Irregular", "Irregular", 380),
        ("Irregular", "Spiral", 170),
        ("Irregular", "Lenticular", 40),
        ("Irregular", "Elliptical", 30),
        ("Spiral", "Spiral", 180),
        ("Spiral", "Lenticular", 10),
        ("Spiral", "Elliptical", 10),
        ("Lenticular", "Lenticular", 70),
        ("Lenticular", "Elliptical", 20),
        ("Elliptical", "Elliptical", 90),
    ],
    ("7 Gyr ago", "4 Gyr ago"): [
        ("Irregular", "Irregular", 210),
        ("Irregular", "Spiral", 162),
        ("Irregular", "Lenticular", 8),
        ("Spiral", "Spiral", 338),
        ("Spiral", "Lenticular", 12),
        ("Lenticular", "Lenticular", 120),
        ("Elliptical", "Elliptical", 150),
    ],
    ("4 Gyr ago", "Today"): [
        ("Irregular", "Irregular", 100),
        ("Irregular", "Spiral", 92),
        ("Irregular", "Lenticular", 12),
        ("Irregular", "Elliptical", 6),
        ("Spiral", "Spiral", 488),
        ("Spiral", "Lenticular", 8),
        ("Spiral", "Elliptical", 4),
        ("Lenticular", "Lenticular", 140),
        ("Elliptical", "Elliptical", 150),
    ],
}
df = pd.DataFrame(
    [
        {FROM_POINT: a, TO_POINT: b, SOURCE: src, TARGET: dst, FLOW: value}
        for (a, b), rows in transitions.items()
        for src, dst, value in rows
    ]
)
# Each row also carries the size of its start type at its start time: the sum of that type's outflows
df[VALUE] = df.groupby([FROM_POINT, SOURCE])[FLOW].transform("sum")

# Plot: reads only df and the constants above
time_points = list(dict.fromkeys(df[FROM_POINT])) + [df[TO_POINT].iloc[-1]]
categories = list(dict.fromkeys(pd.concat([df[SOURCE], df[TARGET]])))
rank = {cat: i for i, cat in enumerate(categories)}
colors = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(categories)}

# Block heights: the stated category size at the first time point, inflow everywhere else
node_heights = []
for t_idx, point in enumerate(time_points):
    if t_idx == 0:
        sizes = df[df[FROM_POINT] == point].groupby(SOURCE)[VALUE].first()
    else:
        sizes = df[df[TO_POINT] == point].groupby(TARGET)[FLOW].sum()
    node_heights.append({cat: float(sizes.get(cat, 0)) for cat in categories})

total = sum(node_heights[0].values())
node_width = 0.12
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
    x_range=(-0.8, len(time_points) - 1 + 0.8),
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
# One fill for the whole canvas: a separate frame fill leaves an anti-aliased seam around the plot area
p.background_fill_color = None
p.border_fill_color = PAGE_BG

p.add_layout(
    Label(
        x=(len(time_points) - 1) / 2,
        y=subtitle_y,
        text=f"{total:,.0f} simulated galaxies by type",
        text_font_size="34pt",
        text_align="center",
        text_baseline="top",
        text_color=INK_SOFT,
    )
)

# Ribbons: cubic Bezier with horizontal tangents, so y follows a smoothstep in x
s = np.linspace(0, 1, 50)
ease = 3 * s**2 - 2 * s**3
ribbons = {"xs": [], "ys": [], "color": [], "src": [], "src_time": [], "dst": [], "dst_time": [], "count": []}
for t_idx, point in enumerate(time_points[:-1]):
    x_start = t_idx + node_width / 2
    x_end = t_idx + 1 - node_width / 2
    xs_curve = x_start + (x_end - x_start) * s

    rows = df[df[FROM_POINT] == point].assign(
        src_rank=lambda d: d[SOURCE].map(rank), dst_rank=lambda d: d[TARGET].map(rank)
    )
    # Bands inside one block are stacked in the order of the blocks they meet, so they never cross each other
    source_cursors = {cat: node_positions[t_idx][cat][0] for cat in categories}
    target_cursors = {cat: node_positions[t_idx + 1][cat][0] for cat in categories}
    src_bottom, dst_bottom = {}, {}
    for i, row in rows.sort_values(["src_rank", "dst_rank"]).iterrows():
        src_bottom[i] = source_cursors[row[SOURCE]]
        source_cursors[row[SOURCE]] += row[FLOW]
    for i, row in rows.sort_values(["dst_rank", "src_rank"]).iterrows():
        dst_bottom[i] = target_cursors[row[TARGET]]
        target_cursors[row[TARGET]] += row[FLOW]

    for i, row in rows.iterrows():
        src, dst, value = row[SOURCE], row[TARGET], row[FLOW]
        y_lo = src_bottom[i] + (dst_bottom[i] - src_bottom[i]) * ease
        y_hi = y_lo + value
        ribbons["xs"].append(np.concatenate([xs_curve, xs_curve[::-1]]).tolist())
        ribbons["ys"].append(np.concatenate([y_hi, y_lo[::-1]]).tolist())
        ribbons["color"].append(colors[src])
        ribbons["src"].append(src)
        ribbons["src_time"].append(row[FROM_POINT])
        ribbons["dst"].append(dst)
        ribbons["dst_time"].append(row[TO_POINT])
        ribbons["count"].append(f"{value:g}")
ribbon_glyphs = p.patches(
    "xs",
    "ys",
    source=ColumnDataSource(ribbons),
    fill_color="color",
    fill_alpha=0.5,
    line_color="color",
    line_alpha=0.7,
    line_width=1,
)

# Blocks, with a category label at every column
blocks = {"left": [], "right": [], "top": [], "bottom": [], "color": [], "type": [], "time": [], "count": []}
last = len(time_points) - 1
for t_idx in range(len(time_points)):
    for cat in categories:
        y_start, y_end = node_positions[t_idx][cat]
        if y_end <= y_start:
            continue
        blocks["left"].append(t_idx - node_width / 2)
        blocks["right"].append(t_idx + node_width / 2)
        blocks["top"].append(y_end)
        blocks["bottom"].append(y_start)
        blocks["color"].append(colors[cat])
        blocks["type"].append(cat)
        blocks["time"].append(time_points[t_idx])
        blocks["count"].append(f"{y_end - y_start:g}")
        text = f"{cat} ({y_end - y_start:g})"
        if t_idx == 0:
            label = Label(
                x=t_idx - node_width / 2 - 0.03,
                y=(y_start + y_end) / 2,
                text=text,
                text_align="right",
                text_color=INK_SOFT,
            )
        elif t_idx == last:
            label = Label(x=t_idx + node_width / 2 + 0.03, y=(y_start + y_end) / 2, text=text, text_color=INK_SOFT)
        else:
            # Middle columns: a translucent box outlined in the block's color keeps the name readable
            # while the bands it sits on still show through
            label = Label(
                x=t_idx + node_width / 2 + 0.03,
                y=(y_start + y_end) / 2,
                text=cat,
                text_color=INK,
                background_fill_color=PAGE_BG,
                background_fill_alpha=0.72,
                border_line_color=colors[cat],
                border_line_width=3,
                padding=6,
            )
        label.update(text_font_size="34pt", text_baseline="middle")
        p.add_layout(label)
block_glyphs = p.quad(
    left="left",
    right="right",
    top="top",
    bottom="bottom",
    source=ColumnDataSource(blocks),
    fill_color="color",
    line_color=PAGE_BG,
    line_width=2,
)

# Column headers
for t_idx, point in enumerate(time_points):
    p.add_layout(
        Label(
            x=t_idx,
            y=header_y,
            text=point,
            text_font_size="34pt",
            text_font_style="bold",
            text_align="center",
            text_baseline="top",
            text_color=INK,
        )
    )

# Hover text as large as the block labels: a block gives type, time and count, a band both of its ends
tip_style = "font-size: 34pt; font-family: Helvetica, Arial, sans-serif"
p.add_tools(
    HoverTool(
        renderers=[block_glyphs], tooltips=f'<div style="{tip_style}"><b>@type</b> · @time<br>@count galaxies</div>'
    ),
    HoverTool(
        renderers=[ribbon_glyphs],
        tooltips=(
            f'<div style="{tip_style}"><b>@src</b> · @src_time<br>→ <b>@dst</b> · @dst_time<br>@count galaxies</div>'
        ),
    ),
)

output_file(f"plot-{THEME}.html")
save(p)

# The interactive page: the page color behind the whole diagram, whatever the window size
html_path = Path(f"plot-{THEME}.html")
html_path.write_text(
    html_path.read_text(encoding="utf-8").replace(
        "</head>", f"<style>html, body {{ background: {PAGE_BG}; }}</style></head>", 1
    ),
    encoding="utf-8",
)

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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color, so no default white shows through the anti-aliased canvas edge
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
