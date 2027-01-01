"""anyplot.ai
scatter-complex-plane: Complex Plane Visualization (Argand Diagram)
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Arrow, ColumnDataSource, HoverTool, Label, Legend, LegendItem, NormalHead, Range1d, Span
from bokeh.plotting import figure
from PIL import Image
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ARROW_ALPHA = [0.75, 0.55, 0.65, 0.70, 0.70]  # arrow opacity per category position, cycled
UNIT_RADIUS = 1.0  # the reference circle of the complex plane
MARKER_SIZE = 26  # marker diameter in px
MARKER_EDGE = 2.5  # marker rim width in px
LABEL_PX = 32  # 24pt point labels in px
FRAME = 2130  # square plot frame in px, so one unit is equally long on both axes
STEP = 6  # spacing of the sample points that stand in for lines when placing labels
EXTENT_PAD = 0.75  # free space around the data extent, in data units, for labels
PAD = 9  # free space kept around every label, in px
CHAR_WIDTH = {"i": 0.24, ".": 0.28, "+": 0.6, "−": 0.6, "-": 0.6}  # label glyph widths, in em; digits 0.56


def fmt_z(re, im):
    """Rectangular form a+bi, trimmed of trailing zeros."""
    r = f"{re:.2f}".rstrip("0").rstrip(".")
    b = f"{abs(im):.2f}".rstrip("0").rstrip(".")
    if abs(im) < 1e-10:
        return r
    if abs(re) < 1e-10:
        return f"{b}i" if im > 0 else f"−{b}i"
    return f"{r}{'+' if im > 0 else '−'}{b}i"


# Columns: set these to your table's column names
REAL = "Real Axis"  # role: real
IMAGINARY = "Imaginary Axis"  # role: imaginary
CATEGORY = "Category"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("complex_numbers.csv")
roots = [np.exp(2j * np.pi * k / 5) for k in range(5)]  # 5th roots of unity
arbitrary = [2.5 + 1.2j, -1.8 + 2.2j, -0.5 - 2.5j, -2.3 - 1.0j]  # all four quadrants
z_base = 1.5 + 2j
conjugates = [z_base, z_base.conjugate()]  # symmetric about the real axis
product = [z_base * np.exp(1j * np.pi / 4)]  # multiplication rotates z_base by 45 degrees
z_sum = [arbitrary[0] + arbitrary[1]]  # complex addition
points = roots + arbitrary + conjugates + product + z_sum
df = pd.DataFrame(
    {
        REAL: [z.real for z in points],
        IMAGINARY: [z.imag for z in points],
        CATEGORY: ["5th Root of Unity"] * 5 + ["Arbitrary"] * 4 + ["Conjugate Pair"] * 2 + ["Product", "Sum"],
    }
)

# Plot: reads only df and the constants above
df = df.dropna(subset=[REAL, IMAGINARY]).reset_index(drop=True)
categories = list(df[CATEGORY].unique())
color_of = {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(categories)}
alpha_of = {cat: ARROW_ALPHA[i % len(ARROW_ALPHA)] for i, cat in enumerate(categories)}
z = df[REAL].to_numpy() + 1j * df[IMAGINARY].to_numpy()
df["label"] = [fmt_z(re, im) for re, im in zip(df[REAL], df[IMAGINARY], strict=True)]
df["magnitude"] = np.abs(z)
df["angle_deg"] = np.degrees(np.angle(z))
x_min, x_max = min(df[REAL].min(), -UNIT_RADIUS), max(df[REAL].max(), UNIT_RADIUS)  # data extent, unit circle included
y_min, y_max = min(df[IMAGINARY].min(), -UNIT_RADIUS), max(df[IMAGINARY].max(), UNIT_RADIUS)
limit = max(x_max - x_min, y_max - y_min) / 2 + EXTENT_PAD  # half-span of both axes: square frame, equal ranges
x_lo, y_lo = (x_min + x_max) / 2 - limit, (y_min + y_max) / 2 - limit  # ranges centered on the data extent
px_per_unit = FRAME / (2 * limit)  # the same on both axes: square frame, equal ranges

# Square canvas for the equal-aspect complex plane (2400 x 2400)
W, H = 2400, 2400

p = figure(
    width=W,
    height=H,
    frame_width=FRAME,
    frame_height=FRAME,
    title="scatter-complex-plane · python · bokeh · anyplot.ai",
    x_axis_label=REAL,
    y_axis_label=IMAGINARY,
    match_aspect=True,
    toolbar_location=None,  # a toolbar would shorten the canvas
    min_border_bottom=160,  # room for 34pt x-tick labels + 42pt x-axis label
    min_border_left=180,  # room for 34pt y-tick labels + 42pt y-axis label
    min_border_top=110,  # room for 50pt title
    min_border_right=W - 180 - FRAME,
)
p.x_range = Range1d(x_lo, x_lo + 2 * limit)
p.y_range = Range1d(y_lo, y_lo + 2 * limit)

# Unit circle: dashed geometric reference
theta = np.linspace(0, 2 * np.pi, 300)
unit_circle = p.line(
    UNIT_RADIUS * np.cos(theta),
    UNIT_RADIUS * np.sin(theta),
    line_color=INK_MUTED,
    line_dash="dashed",
    line_width=5,
    line_alpha=0.85,
)

# Axes through the origin
p.add_layout(Span(location=0, dimension="width", line_color=INK_SOFT, line_width=2, line_alpha=0.7))
p.add_layout(Span(location=0, dimension="height", line_color=INK_SOFT, line_width=2, line_alpha=0.7))

# Everything a point label must stay clear of, in px from the origin (y up): sample points
# along the lines, and boxes for the legend and the callout
fx0, fx1 = x_lo * px_per_unit, (x_lo + 2 * limit) * px_per_unit  # frame edges in px from the origin
fy0, fy1 = y_lo * px_per_unit, (y_lo + 2 * limit) * px_per_unit
hline_px = np.linspace(fx0, fx1, int(FRAME / STEP))
vline_px = np.linspace(fy0, fy1, int(FRAME / STEP))
circle_px = np.linspace(0, 2 * np.pi, int(2 * np.pi * UNIT_RADIUS * px_per_unit / STEP))
marker_px = np.column_stack([df[REAL], df[IMAGINARY]]) * px_per_unit
obstacle_pts = [
    np.column_stack([hline_px, np.zeros_like(hline_px)]),
    np.column_stack([np.zeros_like(vline_px), vline_px]),
    UNIT_RADIUS * px_per_unit * np.column_stack([np.cos(circle_px), np.sin(circle_px)]),
]
obstacle_pts += [np.linspace(0, 1, max(int(np.hypot(*m) / STEP), 2))[:, None] * m for m in marker_px]
obstacle_boxes = [(fx0 + 270, fy1 - 200, 540, 400)]  # legend, top-left: (center x, center y, width, height)

# Callout for the largest conjugate pair found in df: dotted link plus a label
upper = df[df[IMAGINARY] > 1e-10]
partner = upper.apply(
    lambda row: ((df[REAL] - row[REAL]).abs() + (df[IMAGINARY] + row[IMAGINARY]).abs() < 1e-10).any(), axis=1
)
pairs = upper[partner]
if not pairs.empty:
    top = pairs.loc[pairs["magnitude"].idxmax()]
    p.line(
        [top[REAL], top[REAL]],
        [top[IMAGINARY], -top[IMAGINARY]],
        line_color=IMPRINT_PALETTE[2],
        line_dash="dotted",
        line_width=3,
        line_alpha=0.5,
    )
    link_px = np.linspace(-top[IMAGINARY], top[IMAGINARY], max(int(2 * top[IMAGINARY] * px_per_unit / STEP), 2))
    obstacle_pts.append(np.column_stack([np.full_like(link_px, top[REAL]), link_px]) * px_per_unit)
    obstacle_boxes.append(
        ((top[REAL] + 0.15) * px_per_unit + 310, top[IMAGINARY] * 0.1 * px_per_unit + 30, 620, 64)  # callout
    )
    p.add_layout(
        Label(
            x=top[REAL] + 0.15,
            y=top[IMAGINARY] * 0.1,
            text="Conjugate pair: symmetric about Re-axis",
            text_font_size="21pt",
            text_color=IMPRINT_PALETTE[2],
            text_font_style="italic",
            background_fill_color=ELEVATED_BG,
            background_fill_alpha=0.85,
            border_line_color=IMPRINT_PALETTE[2],
            border_line_alpha=0.65,
            padding=10,
        )
    )

# Vectors from the origin to each point
gap_px = MARKER_SIZE / 2 + MARKER_EDGE / 2  # the arrow tip stops at the marker's edge
for cat, re, im, mag in zip(df[CATEGORY], df[REAL], df[IMAGINARY], df["magnitude"], strict=True):
    col = color_of[cat]
    reach = max(mag * px_per_unit - gap_px, 0) / (mag * px_per_unit) if mag > 0 else 0
    p.add_layout(
        Arrow(
            end=NormalHead(size=18, fill_color=col, line_color=col),
            x_start=0,
            y_start=0,
            x_end=re * reach,
            y_end=im * reach,
            line_color=col,
            line_width=2.5,
            line_alpha=alpha_of[cat],
        )
    )

# Points by category, one source each for the hover tooltips
legend_items = []
point_renderers = []
for cat in categories:
    r = p.scatter(
        x=REAL,
        y=IMAGINARY,
        source=ColumnDataSource(df[df[CATEGORY] == cat]),
        size=MARKER_SIZE,
        color=color_of[cat],
        line_color="white",
        line_width=MARKER_EDGE,
        alpha=0.95,
    )
    point_renderers.append(r)
    legend_items.append(LegendItem(label=str(cat), renderers=[r]))
p.add_tools(  # the hover box opens over the points only
    HoverTool(
        renderers=point_renderers,
        tooltips=[
            ("Point", "@label"),
            (CATEGORY, f"@{{{CATEGORY}}}"),
            ("|z|", "@magnitude{0.00}"),
            ("arg(z)", "@angle_deg{0.0}°"),
        ],
        mode="mouse",
    )
)

# Point labels, offset radially from the origin (screen pixels); marks stay at their values
obstacles = np.vstack(obstacle_pts)
turns = np.arange(-180, 181, 15)  # degrees away from the outward direction
reaches = np.arange(20, 500, 8)  # px from the point to the label's center
for (mx, my), lbl in zip(marker_px, df["label"], strict=True):
    hw = sum(CHAR_WIDTH.get(c, 0.56) for c in lbl) * LABEL_PX / 2 + PAD  # half width and half height of the label box
    hh = LABEL_PX * 0.65 + PAD / 2
    angles = np.arctan2(my, mx) + np.radians(turns)[:, None] + np.zeros(len(reaches))
    cx = mx + reaches * np.cos(angles)
    cy = my + reaches * np.sin(angles)
    cost = reaches + 1.2 * np.abs(turns)[:, None]
    chosen = None
    for k in np.argsort(cost, axis=None):  # nearest and most outward candidate first, the first free one wins
        x, y = cx.flat[k], cy.flat[k]
        if x - hw < fx0 + PAD or x + hw > fx1 - PAD or y - hh < fy0 + PAD or y + hh > fy1 - PAD:
            continue  # would leave the frame
        if np.any((np.abs(obstacles[:, 0] - x) < hw) & (np.abs(obstacles[:, 1] - y) < hh)):
            continue  # a line runs through the label
        if any(abs(x - bx) < hw + bw / 2 and abs(y - by) < hh + bh / 2 for bx, by, bw, bh in obstacle_boxes):
            continue  # another label, the legend or the callout is in the way
        if np.any(
            np.hypot(np.maximum(np.abs(marker_px[:, 0] - x) - hw, 0), np.maximum(np.abs(marker_px[:, 1] - y) - hh, 0))
            < gap_px + PAD
        ):
            continue  # a marker is in the way
        chosen = (x, y)
        break
    if chosen is None:  # nothing free: keep the nearest outward spot
        chosen = (cx[turns == 0, 0][0], cy[turns == 0, 0][0])
    obstacle_boxes.append((chosen[0], chosen[1], 2 * hw, 2 * hh))
    p.add_layout(
        Label(
            x=chosen[0] / px_per_unit,
            y=chosen[1] / px_per_unit,
            text=lbl,
            text_align="center",
            text_baseline="middle",
            text_font_size="24pt",
            text_color=INK_SOFT,
        )
    )

# Legend, top-left
legend = Legend(
    items=[LegendItem(label="Unit Circle", renderers=[unit_circle])] + legend_items,
    location="top_left",
    label_text_font_size="30pt",
    label_text_color=INK_SOFT,
    glyph_width=36,
    glyph_height=36,
    spacing=10,
    padding=20,
    margin=20,
    background_fill_alpha=0.92,
    background_fill_color=ELEVATED_BG,
    border_line_color=INK_SOFT,
)
p.add_layout(legend)

# Style
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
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
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save: interactive HTML, then a PNG screenshot through headless Chrome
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()

# Pin the PNG to the exact canvas size
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (W, H):
    canvas = Image.new("RGB", (W, H), PAGE_BG)
    canvas.paste(img, ((W - img.size[0]) // 2, (H - img.size[1]) // 2))
    canvas.save(f"plot-{THEME}.png")
