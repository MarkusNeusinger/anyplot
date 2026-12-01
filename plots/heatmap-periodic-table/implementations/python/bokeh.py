"""anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: bokeh 3.9.1 | Python 3.13.13
Quality: pending | Created: 2026-06-15
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BasicTicker, ColorBar, ColumnDataSource, LinearColorMapper, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GREY_TILE = "#C8C6BE" if THEME == "light" else "#3C3B36"

# Imprint palette (positions in canonical order) and the amber semantic anchor
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
AMBER = "#DDCC77"

# Imprint sequential ramp for colored fields, as (position, hex) stops, low -> high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def luminance(hx):
    """Relative luminance of a hex color (sRGB linearised)."""

    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return sum(
        w * lin(int(hx[i : i + 2], 16) / 255.0) for w, i in zip((0.2126, 0.7152, 0.0722), (1, 3, 5), strict=True)
    )


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Constants
F_BLOCK_DROP = 2.5  # the detached lanthanide and actinide rows sit this far below periods 6 and 7
TILE = 0.88  # tile side in table cells, leaving a small gap between tiles
DARK_TEXT_LUMINANCE = 0.35  # tiles at least this bright carry dark text

FRAME_WIDTH = 2240  # plot area width in pixels; its height follows from the table so the tiles stay square

# Columns: set these to your table's column names
SYMBOL = "Symbol"  # role: symbol
ATOMIC_NUMBER = "Atomic number"  # role: atomic_number
GROUP = "Group"  # role: group
PERIOD = "Period"  # role: period
IONIZATION = "First Ionization Energy (kJ/mol)"  # role: value
F_BLOCK = "F-block"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("elements.csv")
symbols = " ".join(
    [
        "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar",
        "K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr",
        "Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe",
        "Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu",
        "Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn",
        "Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr",
        "Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og",
    ]
).split()
# First ionization energies (kJ/mol) for Z = 1..103; Z = 104..118 have no measured value
energies = [
    1312, 2372, 520, 900, 801, 1086, 1402, 1314, 1681, 2081, 496, 738, 578, 786, 1012, 1000, 1251, 1521, 419, 590,
    633, 659, 651, 653, 717, 762, 760, 737, 746, 906, 579, 762, 947, 941, 1140, 1351, 403, 550, 600, 640,
    652, 685, 702, 711, 720, 805, 731, 868, 558, 709, 834, 869, 1008, 1170, 376, 503, 538, 534, 527, 533,
    540, 545, 547, 593, 566, 573, 581, 589, 597, 603, 524, 659, 761, 770, 760, 840, 880, 870, 890, 1007,
    589, 716, 703, 812, 920, 1037, 393, 509, 499, 587, 568, 598, 605, 585, 578, 581, 601, 608, 619, 627,
    635, 642, 470,
]  # fmt: skip
period_starts = [1, 3, 11, 19, 37, 55, 87]  # first element of each period


def table_position(z):
    """Return (group, period, in_f_block) of element z in the canonical 18-column layout."""
    period = max(i for i, start in enumerate(period_starts, 1) if z >= start)
    if 57 <= z <= 71 or 89 <= z <= 103:  # lanthanides and actinides, under groups 3 to 17
        return z - (57 if z <= 71 else 89) + 3, period, True
    offset = z - period_starts[period - 1]
    if period == 1:
        return (1 if offset == 0 else 18), period, False
    if period in (2, 3):
        return (offset + 1 if offset < 2 else offset + 11), period, False
    if period in (4, 5):
        return offset + 1, period, False
    return (offset + 1 if offset < 2 else z - (68 if period == 6 else 100)), period, False


positions = [table_position(z) for z in range(1, 119)]
df = pd.DataFrame(
    {
        SYMBOL: symbols,
        ATOMIC_NUMBER: range(1, 119),
        GROUP: [g for g, _, _ in positions],
        PERIOD: [p for _, p, _ in positions],
        IONIZATION: energies + [np.nan] * (len(symbols) - len(energies)),
        F_BLOCK: [f for _, _, f in positions],
    }
)

# Plot: reads only df and the constants above
ie_min, ie_max = df[IONIZATION].min(), df[IONIZATION].max()
table = df.assign(
    row=-(df[PERIOD] + F_BLOCK_DROP * df[F_BLOCK]),  # period 1 at the top, the f-block rows below the body
    fill=[
        SEQ256[min(255, round((v - ie_min) / (ie_max - ie_min) * 255))] if math.isfinite(v) else GREY_TILE
        for v in df[IONIZATION]
    ],
)
table["text"] = [
    (INK_MUTED if not math.isfinite(v) else "#1A1A17" if luminance(fc) >= DARK_TEXT_LUMINANCE else "#F0EFE8")
    for v, fc in zip(table[IONIZATION], table["fill"], strict=True)
]
table["value_text"] = [f"{v:.0f}" if math.isfinite(v) else "" for v in table[IONIZATION]]
table["number_x"] = table[GROUP] - TILE * 0.42
table["number_y"] = table["row"] + TILE * 0.42
table["value_y"] = table["row"] - TILE * 0.31
table["number_text"] = table[ATOMIC_NUMBER].astype(str)

# Focal tiles: the highest and the lowest first ionization energy
focal = table.loc[[table[IONIZATION].idxmax(), table[IONIZATION].idxmin()]]

title_str = "heatmap-periodic-table · python · bokeh · anyplot.ai"
title_pt = f"{max(34, round(50 * 67 / len(title_str)))}pt"

# Equal scale on both axes keeps the tiles square: the y span follows the x span by the aspect of the plot area
x_low, x_high = table[GROUP].min() - 0.7, table[GROUP].max() + 0.7
y_span = table["row"].max() - table["row"].min() + 2.1
frame_height = round(FRAME_WIDTH * y_span / (x_high - x_low))
y_mid = (table["row"].min() + table["row"].max()) / 2

# Square canvas (2400x2400) for the symmetric grid layout
p = figure(
    frame_width=FRAME_WIDTH,
    frame_height=frame_height,
    title=title_str,
    toolbar_location=None,
    x_range=Range1d(x_low, x_high),
    y_range=Range1d(y_mid - y_span / 2, y_mid + y_span / 2),
    min_border_bottom=450,
    min_border_left=80,
    min_border_top=480,
    min_border_right=80,
)

mapper = LinearColorMapper(palette=SEQ256, low=ie_min, high=ie_max)
src = ColumnDataSource(table)

# Tile rectangles: precomputed fill colors, borders in the page color
p.rect(x=GROUP, y="row", width=TILE, height=TILE, source=src, fill_color="fill", line_color=PAGE_BG, line_width=2)

# Amber outlines on the two focal tiles
p.rect(
    x=GROUP,
    y="row",
    width=TILE,
    height=TILE,
    source=ColumnDataSource(focal),
    fill_alpha=0,
    line_color=AMBER,
    line_width=3,
)

# Element symbol: bold, centered
p.text(
    x=GROUP,
    y="row",
    text=SYMBOL,
    source=src,
    text_align="center",
    text_baseline="middle",
    text_color="text",
    text_font_size="20pt",
    text_font_style="bold",
)
# Atomic number: small, top-left of the tile
p.text(
    x="number_x",
    y="number_y",
    text="number_text",
    source=src,
    text_align="left",
    text_baseline="top",
    text_color="text",
    text_font_size="13pt",
)
# Property value: bottom of the tile (empty for grey tiles)
p.text(
    x=GROUP,
    y="value_y",
    text="value_text",
    source=src,
    text_align="center",
    text_baseline="bottom",
    text_color="text",
    text_font_size="15pt",
)

# Colorbar: horizontal, below the plot area
color_bar = ColorBar(
    color_mapper=mapper,
    ticker=BasicTicker(desired_num_ticks=9),
    label_standoff=14,
    border_line_color=None,
    orientation="horizontal",
    title=IONIZATION,
    title_text_color=INK,
    title_text_font_size="28pt",
    title_standoff=14,
    major_label_text_color=INK_SOFT,
    major_label_text_font_size="22pt",
    background_fill_color=PAGE_BG,
    bar_line_color=None,
    height=60,
    padding=20,
)
p.add_layout(color_bar, "below")

# Style
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.outline_line_alpha = 0  # fully suppress the dark-mode frame outline artifact

p.title.text_color = INK
p.title.text_font_size = title_pt
p.title.text_font_style = "normal"
p.title.align = "center"

p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

# Save interactive HTML, then screenshot via headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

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
# CDP override forces the exact W x H viewport regardless of outer window chrome
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
