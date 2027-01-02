"""anyplot.ai
bar-3d-categorical: 3D Bar Chart for Categorical Comparison
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os
import sys


# Prevent this file (bokeh.py) from shadowing the installed bokeh package
_this_dir = os.path.dirname(os.path.abspath(__file__))
if _this_dir in sys.path:
    sys.path.remove(_this_dir)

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

# Imprint palette: all eight positions, one per series in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
PRODUCT = "Product category"  # role: x_category
QUARTER = "Quarter"  # role: y_category
SALES = "Sales (k units)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        PRODUCT: np.repeat(["Electronics", "Apparel", "Food & Bev", "Books", "Sports"], 4),
        QUARTER: ["Q1", "Q2", "Q3", "Q4"] * 5,
        SALES: [118, 92, 105, 134, 72, 88, 78, 65, 60, 68, 74, 58, 42, 38, 44, 52, 85, 76, 92, 80],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=PRODUCT, columns=QUARTER, values=SALES, sort=False).astype(float)
products = list(table.index)
quarters = list(table.columns)
n_prod, n_qtr = len(products), len(quarters)
v_max = np.nanmax(table.to_numpy())

H_SCALE = 2.5  # height of the tallest bar in projected coordinate units
DX = 0.45  # oblique x-offset per depth unit
DY = 0.52  # oblique y-offset per depth unit
bar_w = 0.72
gap = (1.0 - bar_w) / 2.0


def project(x, y, z):
    return x + y * DX, z + y * DY


def hex_darken(hex_color, f=0.60):
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"#{int(r * f):02x}{int(g * f):02x}{int(b * f):02x}"


def hex_lighten(hex_color, f=1.35):
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"#{min(255, int(r * f)):02x}{min(255, int(g * f)):02x}{min(255, int(b * f)):02x}"


# Base-plane grid lines as thin quads
grid_thick = 0.012
grid_xs, grid_ys = [], []
for j in range(n_qtr + 1):
    quad = [project(0, j, 0), project(n_prod, j, 0), project(n_prod, j + grid_thick, 0), project(0, j + grid_thick, 0)]
    grid_xs.append([c[0] for c in quad])
    grid_ys.append([c[1] for c in quad])
for i in range(n_prod + 1):
    quad = [project(i, 0, 0), project(i, n_qtr, 0), project(i + grid_thick, n_qtr, 0), project(i + grid_thick, 0, 0)]
    grid_xs.append([c[0] for c in quad])
    grid_ys.append([c[1] for c in quad])

# Bar patches: painter's algorithm, back (large j) to front (small j)
bar_xs, bar_ys, bar_cs = [], [], []
bar_prod, bar_qtr, bar_val = [], [], []
lids = []


def add_patch(corners, color, i, j, v):
    bar_xs.append([project(*c)[0] for c in corners])
    bar_ys.append([project(*c)[1] for c in corners])
    bar_cs.append(color)
    bar_prod.append(products[i])
    bar_qtr.append(quarters[j])
    bar_val.append(v)


def inside(px, py, xs, ys):
    # points inside a convex quad (vertices in order), as a boolean array
    cross = np.array(
        [(xs[(a + 1) % 4] - xs[a]) * (py - ys[a]) - (ys[(a + 1) % 4] - ys[a]) * (px - xs[a]) for a in range(4)]
    )
    return (cross >= 0).all(axis=0) | (cross <= 0).all(axis=0)


def uncovered(k, px, py):
    # points on patch k that no later (nearer) patch paints over
    free = inside(px, py, bar_xs[k], bar_ys[k])
    for m in range(k + 1, len(bar_xs)):
        free &= ~inside(px, py, bar_xs[m], bar_ys[m])
    return free


for j in range(n_qtr - 1, -1, -1):
    color = IMPRINT_PALETTE[j]
    for i in range(n_prod):
        v = table.iloc[i, j]
        if np.isnan(v):
            continue
        h = v / v_max * H_SCALE
        x0, x1 = i + gap, i + gap + bar_w
        y0, y1 = j + gap, j + gap + bar_w
        add_patch([(x1, y0, 0), (x1, y1, 0), (x1, y1, h), (x1, y0, h)], hex_darken(color), i, j, v)  # side
        add_patch([(x0, y0, 0), (x1, y0, 0), (x1, y0, h), (x0, y0, h)], color, i, j, v)  # front
        add_patch([(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)], hex_lighten(color), i, j, v)  # top
        lids.append((len(bar_xs) - 1, x0, x1, y0, y1, h, f"{v:g}"))

# Value-axis ticks at a round step
raw_step = v_max / 4
mag = 10 ** np.floor(np.log10(raw_step))
step = min((1, 2, 5, 10), key=lambda m: abs(m * mag - raw_step)) * mag
ticks = np.arange(0, v_max, step)

# Figure ranges derived from the projected scene
x_left = -1.9
x_right = n_prod + n_qtr * DX + 1.1
y_bottom = -1.0
y_top = H_SCALE + n_qtr * DY + 0.45

p = figure(
    width=3200,
    height=1800,
    title="Retail Sales by Product & Quarter  ·  bar-3d-categorical · python · bokeh · anyplot.ai",
    x_range=(x_left, x_right),
    y_range=(y_bottom, y_top),
    toolbar_location=None,
    min_border_left=20,
    min_border_right=20,
    min_border_top=20,
    min_border_bottom=20,
)

# Value labels on the visible part of each lid, left out where nearer bars cover it
FONT_PX = 30 * 4 / 3  # value-label font size in canvas pixels
units_per_px_x = (x_right - x_left) / 3160
units_per_px_y = (y_top - y_bottom) / 1650
value_labels = []
for k, x0, x1, y0, y1, h, text in lids:
    uu, vv = np.meshgrid(np.linspace(x0, x1, 24), np.linspace(y0, y1, 24))
    fx, fy = project(uu.ravel(), vv.ravel(), h)
    seen = uncovered(k, fx, fy)
    if not seen.any():
        continue
    cx, cy = fx[seen].mean(), fy[seen].mean()
    half_w = 0.5 * len(text) * 0.62 * FONT_PX * units_per_px_x * 1.15
    half_h = 0.5 * 0.85 * FONT_PX * units_per_px_y
    ox, oy = np.meshgrid(np.linspace(-half_w, half_w, 7), np.linspace(-half_h, half_h, 3))
    uu, vv = np.meshgrid(np.linspace(x0, x1, 41), np.linspace(y0, y1, 25))
    cand_x, cand_y = project(uu.ravel(), vv.ravel(), h)
    probe_x = (cand_x[:, None] + ox.ravel()[None, :]).ravel()
    probe_y = (cand_y[:, None] + oy.ravel()[None, :]).ravel()
    clear = uncovered(k, probe_x, probe_y).reshape(len(cand_x), -1).all(axis=1)
    fits = [(abs(qx - cx) + abs(qy - cy), qx, qy) for qx, qy in zip(cand_x[clear], cand_y[clear], strict=True)]
    if fits:
        _, qx, qy = min(fits)
        value_labels.append((qx, qy, text))

# Base-plane grid behind the bars
p.patches(grid_xs, grid_ys, color=INK, alpha=0.15 if THEME == "light" else 0.18, line_color=None)

# Bars
src_bars = ColumnDataSource({"xs": bar_xs, "ys": bar_ys, "cs": bar_cs})
p.patches("xs", "ys", source=src_bars, color="cs", line_color=PAGE_BG, line_width=1.5, alpha=1.0)

# Hover layer: each face cut into small cells; only cells that no nearer bar covers are kept,
# so the pointer meets exactly one bar, the one in sight
hov_xs, hov_ys, hov_prod, hov_qtr, hov_val = [], [], [], [], []
edges = np.linspace(0, 1, 17)
cs_, ct_ = np.meshgrid(edges[:-1], edges[:-1])
cs_, ct_ = cs_.ravel(), ct_.ravel()
step_ = edges[1] - edges[0]
for k in range(len(bar_xs)):
    fx, fy = np.array(bar_xs[k]), np.array(bar_ys[k])
    ux, uy = fx[1] - fx[0], fy[1] - fy[0]
    vx, vy = fx[3] - fx[0], fy[3] - fy[0]
    seen = uncovered(
        k,
        fx[0] + (cs_ + step_ / 2) * ux + (ct_ + step_ / 2) * vx,
        fy[0] + (cs_ + step_ / 2) * uy + (ct_ + step_ / 2) * vy,
    )
    for s0, t0 in zip(cs_[seen], ct_[seen], strict=True):
        corners = [(s0, t0), (s0 + step_, t0), (s0 + step_, t0 + step_), (s0, t0 + step_)]
        hov_xs.append([fx[0] + s * ux + t * vx for s, t in corners])
        hov_ys.append([fy[0] + s * uy + t * vy for s, t in corners])
        hov_prod.append(bar_prod[k])
        hov_qtr.append(bar_qtr[k])
        hov_val.append(bar_val[k])
src_hover = ColumnDataSource({"xs": hov_xs, "ys": hov_ys, PRODUCT: hov_prod, QUARTER: hov_qtr, SALES: hov_val})
hover_cells = p.patches("xs", "ys", source=src_hover, fill_alpha=0, line_alpha=0)
p.add_tools(
    HoverTool(
        renderers=[hover_cells],
        tooltips=f"<b>@{{{PRODUCT}}}</b><br>{QUARTER}: @{{{QUARTER}}}<br>{SALES}: <b>@{{{SALES}}}{{0}}</b>",
    )
)

# Value labels on the lids, dark ink in both themes (the lids are mid-tone colors)
for lx, ly, text in value_labels:
    p.add_layout(
        Label(
            x=lx,
            y=ly,
            text=text,
            text_align="center",
            text_baseline="middle",
            text_color="#1A1A17",
            text_font_size="30pt",
            text_font_style="bold",
        )
    )

# Value axis line, ticks and labels
# The axis stands in the plane of the front faces, so 0 is level with the foot of the front row
ax_x0, ax_y0 = project(0, gap, 0)
ax_x1, ax_y1 = project(0, gap, ticks[-1] / v_max * H_SCALE)
p.line([ax_x0, ax_x1], [ax_y0, ax_y1], line_color=INK_SOFT, line_width=3)
for v_tick in ticks:
    tx, ty = project(0, gap, v_tick / v_max * H_SCALE)
    p.line([tx - 0.12, tx], [ty, ty], line_color=INK_SOFT, line_width=3)
    p.add_layout(
        Label(
            x=tx - 0.18,
            y=ty,
            text=f"{v_tick:g}",
            text_align="right",
            text_baseline="middle",
            text_color=INK_SOFT,
            text_font_size="34pt",
        )
    )

# Value axis title, rotated
p.add_layout(
    Label(
        x=x_left + 0.9,
        y=project(0, gap, H_SCALE / 2)[1],
        text=SALES,
        angle=np.pi / 2,
        text_align="center",
        text_baseline="middle",
        text_color=INK,
        text_font_size="42pt",
    )
)

# Product labels along the front edge
for i, prod in enumerate(products):
    px, py = project(i + 0.5, 0, 0)
    p.add_layout(
        Label(
            x=px,
            y=py - 0.2,
            text=prod,
            text_align="center",
            text_baseline="top",
            text_color=INK_SOFT,
            text_font_size="34pt",
        )
    )
px, py = project(n_prod / 2, 0, 0)
p.add_layout(
    Label(
        x=px, y=py - 0.62, text=PRODUCT, text_align="center", text_baseline="top", text_color=INK, text_font_size="42pt"
    )
)

# Quarter labels along the depth axis, colored per series
for j, qtr in enumerate(quarters):
    px, py = project(n_prod + 0.25, j + 0.5, 0)
    p.add_layout(
        Label(
            x=px,
            y=py,
            text=str(qtr),
            text_align="left",
            text_baseline="middle",
            text_color=IMPRINT_PALETTE[j],
            text_font_size="34pt",
            text_font_style="bold",
        )
    )
px, py = project(n_prod + 0.25, n_qtr + 0.15, 0)
p.add_layout(
    Label(x=px, y=py, text=QUARTER, text_align="left", text_baseline="bottom", text_color=INK, text_font_size="42pt")
)

# Theme chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_color = INK
p.title.text_font_size = f"{round(50 * 67 / len(p.title.text))}pt"
p.title.text_font_style = "normal"
p.title.align = "center"

p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome via Selenium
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
