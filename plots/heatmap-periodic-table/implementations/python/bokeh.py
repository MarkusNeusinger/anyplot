"""anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import math
import os
import sys
import time
from itertools import pairwise
from pathlib import Path


# Remove this script's own directory from sys.path so `import bokeh` resolves
# to the installed package rather than this file (which shares its name).
_this_dir = str(Path(__file__).resolve().parent)
sys.path[:] = [p for p in sys.path if p != _this_dir]

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BasicTicker, ColorBar, ColumnDataSource, LinearColorMapper, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GREY_TILE = "#D9D6CB" if THEME == "light" else "#34332E"
AMBER = "#DDCC77"

# Imprint sequential ramp for fields (colored cells that fill the plot), as (position, hex) stops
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


# LinearColorMapper takes evenly spaced colors, so sample the stops at 256 even steps
IMPRINT_SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Constants
F_BLOCK_FROM = 8  # period values from here on are the detached lanthanide / actinide rows
F_BLOCK_OFFSET = 0.5  # extra gap that sets those rows apart from the main body
TEXT_DARK, TEXT_LIGHT = "#1A1A17", "#F0EFE8"


def luminance(hx):
    """Relative luminance of a #RRGGBB color (WCAG)."""
    lin = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in (int(hx[i : i + 2], 16) / 255.0 for i in (1, 3, 5))
    ]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def text_on(fill):
    """The tile text color (dark or light) with the higher contrast against the fill."""
    lum = luminance(fill)
    dark_contrast = (lum + 0.05) / (luminance(TEXT_DARK) + 0.05)
    light_contrast = (luminance(TEXT_LIGHT) + 0.05) / (lum + 0.05)
    return TEXT_DARK if dark_contrast >= light_contrast else TEXT_LIGHT


SYMBOL = "Symbol"  # role: symbol
NUMBER = "Atomic number"  # role: atomic_number
GROUP = "Group"  # role: group
PERIOD = "Period"  # role: period
VALUE = "First ionization energy (kJ/mol)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("elements.csv")
symbols = (
    "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr ".split()
    + "Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu ".split()
    + "Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr ".split()
    + "Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og".split()
)
# First ionization energies in kJ/mol for Z = 1..103; Z = 104..118 have no measured value
ionization = (
    "1312 2372 520 900 801 1086 1402 1314 1681 2081 496 738 578 786 1012 1000 1251 1521 419 590 633 659 651 653 ".split()
    + "717 762 760 737 746 906 579 762 947 941 1140 1351 403 550 600 640 652 685 702 711 720 805 731 868 558 709 ".split()
    + "834 869 1008 1170 376 503 538 534 527 533 540 545 547 593 566 573 581 589 597 603 524 659 761 770 760 840 ".split()
    + "880 870 890 1007 589 716 703 812 920 1037 393 509 499 587 568 598 605 585 578 581 601 608 619 627 635 642 470".split()
)
rows = []
for z, sym in enumerate(symbols, start=1):
    # (group, period) in the canonical 18-column layout; lanthanides sit in period 8, actinides in period 9
    if z <= 2:
        group, period = (1 if z == 1 else 18), 1
    elif z <= 4:
        group, period = z - 2, 2
    elif z <= 10:
        group, period = z + 8, 2
    elif z <= 12:
        group, period = z - 10, 3
    elif z <= 18:
        group, period = z, 3
    elif z <= 54:
        group, period = (z - 18, 4) if z <= 36 else (z - 36, 5)
    elif z <= 56:
        group, period = z - 54, 6
    elif z <= 71:
        group, period = z - 54, 8
    elif z <= 86:
        group, period = z - 68, 6
    elif z <= 88:
        group, period = z - 86, 7
    elif z <= 103:
        group, period = z - 86, 9
    else:
        group, period = z - 100, 7
    value = float(ionization[z - 1]) if z <= len(ionization) else float("nan")
    rows.append({SYMBOL: sym, NUMBER: z, GROUP: group, PERIOD: period, VALUE: value})
df = pd.DataFrame(rows)

# Plot
lo, hi = df[VALUE].min(), df[VALUE].max()
df["x"] = df[GROUP].astype(float)
df["y"] = -(df[PERIOD] + (df[PERIOD] >= F_BLOCK_FROM) * F_BLOCK_OFFSET)
df["fill"] = [
    GREY_TILE if math.isnan(v) else IMPRINT_SEQ256[min(255, round((v - lo) / (hi - lo) * 255))] for v in df[VALUE]
]
df["ink"] = [INK_MUTED if math.isnan(v) else text_on(f) for v, f in zip(df[VALUE], df["fill"], strict=False)]
df["number_text"] = df[NUMBER].astype(str)
df["value_text"] = ["" if math.isnan(v) else f"{v:.0f}" for v in df[VALUE]]

# Tiles are square: the figure's frame holds 18.2 x 9.6 table units at one pixel size per unit
W, H = 3200, 1800
top_border, bottom_border, side_border = 130, 40, 55
x_span = df["x"].max() - df["x"].min() + 1.2
y_span = df["y"].max() - df["y"].min() + 1.1
unit = (H - top_border - bottom_border) / y_span
side = (W - unit * x_span) / 2

title_str = "heatmap-periodic-table · python · bokeh · anyplot.ai"
title_pt = f"{max(34, round(50 * 67 / len(title_str)))}pt"

p = figure(
    width=W,
    height=H,
    title=title_str,
    toolbar_location=None,
    x_range=Range1d(df["x"].min() - 0.6, df["x"].max() + 0.6),
    y_range=Range1d(df["y"].min() - 0.55, df["y"].max() + 0.55),
    min_border_top=top_border,
    min_border_bottom=bottom_border,
    min_border_left=round(side),
    min_border_right=round(side),
)

source = ColumnDataSource(df)
tile = 0.9
p.rect(x="x", y="y", width=tile, height=tile, source=source, fill_color="fill", line_color=PAGE_BG, line_width=2)

# Amber outlines on the elements with the highest and the lowest value
extremes = ColumnDataSource(df.loc[[df[VALUE].idxmax(), df[VALUE].idxmin()]])
p.rect(x="x", y="y", width=tile, height=tile, source=extremes, fill_alpha=0, line_color=AMBER, line_width=5)

# Symbol (bold, centered), atomic number (top-left), value (bottom)
p.text(
    x="x",
    y="y",
    text=SYMBOL,
    source=source,
    text_align="center",
    text_baseline="middle",
    text_color="ink",
    text_font_size="34pt",
    text_font_style="bold",
    y_offset=2,
)
p.text(
    x="x",
    y="y",
    text="number_text",
    source=source,
    text_align="left",
    text_baseline="top",
    text_color="ink",
    text_font_size="19pt",
    x_offset=-tile / 2 * unit + 9,
    y_offset=-tile / 2 * unit + 6,
)
p.text(
    x="x",
    y="y",
    text="value_text",
    source=source,
    text_align="center",
    text_baseline="bottom",
    text_color="ink",
    text_font_size="19pt",
    y_offset=tile / 2 * unit - 8,
)

# Color bar in the empty upper middle of the table (groups 3-12, periods 1-3)
mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=lo, high=hi)
color_bar = ColorBar(
    color_mapper=mapper,
    ticker=BasicTicker(desired_num_ticks=8),
    orientation="horizontal",
    location="top_center",
    width=round(unit * 8),
    height=round(unit * 0.32),
    title=VALUE,
    title_text_color=INK,
    title_text_font_size="30pt",
    title_text_font_style="normal",
    title_standoff=16,
    major_label_text_color=INK_SOFT,
    major_label_text_font_size="26pt",
    label_standoff=14,
    major_tick_line_color=INK_SOFT,
    major_tick_line_width=2,
    major_tick_out=8,
    bar_line_color=None,
    background_fill_color=PAGE_BG,
    background_fill_alpha=0,
    border_line_color=None,
    margin=round(unit * 0.15),
    padding=0,
)
p.add_layout(color_bar, "center")

# Key for the grey tiles and the amber outlines, in the notch below the color bar
key_x = (df["x"].min() + df["x"].max()) / 2
key_y = -(df[PERIOD].min() + 1.5)
key = ColumnDataSource(
    {
        "x": [key_x - 3.5, key_x - 0.2],
        "y": [key_y, key_y],
        "fill": [GREY_TILE, PAGE_BG],
        "line": [GREY_TILE, AMBER],
        "label": ["No measured value", "Highest / lowest value"],
    }
)
p.rect(x="x", y="y", width=0.7, height=0.7, source=key, fill_color="fill", line_color="line", line_width=5)
p.text(
    x="x",
    y="y",
    text="label",
    source=key,
    text_align="left",
    text_baseline="middle",
    text_color=INK_SOFT,
    text_font_size="26pt",
    x_offset=0.55 * unit,
)

# Chrome (theme-adaptive)
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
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
# Pin the viewport exactly and paint the page in the theme color, so no light edge line shows
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
