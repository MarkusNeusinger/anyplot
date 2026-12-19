"""anyplot.ai
map-tilegrid: Tile Grid Map for Equal-Area Geographic Comparison
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-19
"""

import os
import time
from itertools import pairwise
from pathlib import Path

from bokeh.io import output_file, save
from bokeh.models import (
    BasicTicker,
    ColorBar,
    ColumnDataSource,
    HoverTool,
    LinearColorMapper,
    NumeralTickFormatter,
    Range1d,
    Title,
)
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
LABEL_LIGHT = "#F0EFE8"  # text on dark tiles, same in both themes
LABEL_DARK = "#1A1A17"  # text on light tiles, same in both themes (tile colors do not flip)

# Data — renewable energy share of European countries, tile positions
# approximate each country's real-world location (row 0 = north, col 0 = west)
countries = [
    {"code": "IS", "row": 0, "col": 0, "value": 85},
    {"code": "NO", "row": 0, "col": 3, "value": 71},
    {"code": "SE", "row": 0, "col": 5, "value": 65},
    {"code": "FI", "row": 0, "col": 7, "value": 47},
    {"code": "IE", "row": 1, "col": 0, "value": 36},
    {"code": "UK", "row": 1, "col": 1, "value": 42},
    {"code": "DK", "row": 1, "col": 4, "value": 43},
    {"code": "EE", "row": 1, "col": 8, "value": 38},
    {"code": "BE", "row": 2, "col": 0, "value": 26},
    {"code": "NL", "row": 2, "col": 1, "value": 37},
    {"code": "DE", "row": 2, "col": 4, "value": 46},
    {"code": "PL", "row": 2, "col": 6, "value": 21},
    {"code": "LV", "row": 2, "col": 8, "value": 43},
    {"code": "FR", "row": 3, "col": 1, "value": 22},
    {"code": "CH", "row": 3, "col": 3, "value": 30},
    {"code": "CZ", "row": 3, "col": 5, "value": 19},
    {"code": "SK", "row": 3, "col": 6, "value": 21},
    {"code": "LT", "row": 3, "col": 8, "value": 29},
    {"code": "PT", "row": 4, "col": 0, "value": 34},
    {"code": "ES", "row": 4, "col": 1, "value": 24},
    {"code": "AT", "row": 4, "col": 4, "value": 34},
    {"code": "HU", "row": 4, "col": 6, "value": 15},
    {"code": "RO", "row": 4, "col": 7, "value": 30},
    {"code": "IT", "row": 5, "col": 2, "value": 20},
    {"code": "SI", "row": 5, "col": 4, "value": 27},
    {"code": "HR", "row": 5, "col": 5, "value": 32},
    {"code": "BG", "row": 5, "col": 7, "value": 24},
    {"code": "GR", "row": 6, "col": 5, "value": 22},
    {"code": "MT", "row": 7, "col": 4, "value": 13},
]
num_rows = max(c["row"] for c in countries) + 1
max_col = max(c["col"] for c in countries)

COUNTRY_NAMES = {
    "IS": "Iceland", "NO": "Norway", "SE": "Sweden", "FI": "Finland",
    "IE": "Ireland", "UK": "United Kingdom", "DK": "Denmark", "EE": "Estonia",
    "BE": "Belgium", "NL": "Netherlands", "DE": "Germany", "PL": "Poland",
    "LV": "Latvia", "FR": "France", "CH": "Switzerland", "CZ": "Czechia",
    "SK": "Slovakia", "LT": "Lithuania", "PT": "Portugal", "ES": "Spain",
    "AT": "Austria", "HU": "Hungary", "RO": "Romania", "IT": "Italy",
    "SI": "Slovenia", "HR": "Croatia", "BG": "Bulgaria", "GR": "Greece",
    "MT": "Malta",
}  # fmt: skip


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def _luminance(hex_color):
    r, g, b = (int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# Continuous Imprint ramp (fields: colored tiles fill the plot) — unipolar data, no midpoint
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
ANYPLOT_SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]
low = min(c["value"] for c in countries)
high = max(c["value"] for c in countries)
leaders = [COUNTRY_NAMES[c["code"]] for c in sorted(countries, key=lambda c: -c["value"])[:4]]
subtitle = f"{', '.join(leaders[:-1])} and {leaders[-1]} lead Europe's renewable transition"

xs, ys, values, codes, names, label_colors = [], [], [], [], [], []
for c in countries:
    xs.append(c["col"])
    ys.append(num_rows - 1 - c["row"])  # flip so row 0 (north) renders at top
    values.append(c["value"])
    codes.append(c["code"])
    names.append(COUNTRY_NAMES[c["code"]])
    t = (c["value"] - low) / (high - low)
    tile_color = ANYPLOT_SEQ256[min(255, int(round(t * 255)))]
    label_colors.append(LABEL_DARK if _luminance(tile_color) > 0.4 else LABEL_LIGHT)

source = ColumnDataSource(
    data={"x": xs, "y": ys, "value": values, "code": codes, "name": names, "label_color": label_colors}
)
mapper = LinearColorMapper(palette=ANYPLOT_SEQ256, low=low, high=high)

# Title — compute fontsize per the length-scaling formula (default 50pt / floor 34pt)
title = "Renewable Energy Share in Europe · map-tilegrid · python · bokeh · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_font_size = f"{max(34, round(50 * ratio))}pt"

# Plot
p = figure(
    width=2400,
    height=2400,
    title=title,
    toolbar_location=None,  # bokeh's default toolbar shrinks the PNG below `height=`
    x_range=Range1d(-0.75, max_col + 0.75),
    y_range=Range1d(-0.75, num_rows - 1 + 0.75),
    frame_width=round(215 * (max_col + 1.5)),  # 215 px per grid unit on both axes keeps tiles square
    frame_height=round(215 * (num_rows + 0.5)),
    min_border_top=330,
    min_border_bottom=60,
    min_border_left=60,
    min_border_right=60,
)
tile_renderer = p.rect(
    x="x",
    y="y",
    width=0.88,
    height=0.88,
    source=source,
    fill_color={"field": "value", "transform": mapper},
    line_color=PAGE_BG,
    line_width=6,
)
hover = HoverTool(renderers=[tile_renderer], tooltips=[("Country", "@name"), ("Renewable share", "@value{0}%")])
p.add_tools(hover)
p.text(
    x="x",
    y="y",
    text="code",
    source=source,
    text_align="center",
    text_baseline="middle",
    text_font_size="34pt",
    text_font_style="bold",
    text_color="label_color",
)

# Colorbar
color_bar = ColorBar(
    color_mapper=mapper,
    ticker=BasicTicker(desired_num_ticks=5),
    formatter=NumeralTickFormatter(format="0"),
    title="Renewable share (%)",
    title_text_font_size="34pt",
    title_text_color=INK,
    major_label_text_font_size="30pt",
    major_label_text_color=INK_SOFT,
    background_fill_color=ELEVATED_BG,
    border_line_color=INK_SOFT,
    label_standoff=12,
    width=40,
    location=(0, 0),
)
p.add_layout(color_bar, "right")

# Style — theme-adaptive chrome; no axes for a schematic tile grid
p.title.text_font_size = title_font_size
p.title.text_color = INK

# Subtitle callout — sharpens the color-gradient insight into an explicit takeaway
p.add_layout(Title(text=subtitle, text_font_size="26pt", text_font_style="italic", text_color=INK_SOFT), "above")

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.axis.visible = False
p.grid.visible = False

# Save (HTML + PNG via headless Chrome — see prompts/library/bokeh.md)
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
