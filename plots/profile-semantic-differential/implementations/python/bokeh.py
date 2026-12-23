""" anyplot.ai
profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, Label, Legend, LinearAxis, Range1d, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SCALE_MIN, SCALE_MAX, NEUTRAL = 1, 7, 4  # the semantic differential's seven-point scale
MARKERS = ["circle", "square", "triangle", "diamond", "inverted_triangle", "hex", "star", "plus"]

# Columns: set these to your table's column names
ITEM_ORDER = "Item order"  # role: item_order
LEFT_POLE = "Left word"  # role: left_pole
RIGHT_POLE = "Right word"  # role: right_pole
DISTRICT = "District"  # role: group
RATING = "Mean rating (1 = left word, 7 = right word)"  # role: mean_rating

# Data: replace this block with your own table, for example df = pd.read_csv("district_survey.csv")
pairs = [
    ("noisy", "quiet"),
    ("unsafe", "safe"),
    ("dirty", "clean"),
    ("crowded", "spacious"),
    ("expensive", "affordable"),
    ("poor transit", "good transit"),
    ("car-dependent", "walkable"),
    ("boring", "lively"),
    ("unfriendly", "friendly"),
    ("run-down", "well-kept"),
]
ratings = {
    "Harborview": [2.4, 4.6, 3.9, 2.2, 2.1, 6.3, 6.1, 6.5, 4.8, 5.2],
    "Old Mill Quarter": [3.6, 4.1, 3.2, 3.4, 4.9, 5.1, 5.7, 5.8, 5.9, 3.0],
    "Linden Heights": [6.2, 6.0, 5.8, 5.9, 2.9, 3.3, 2.8, 2.4, 4.6, 6.1],
}
df = pd.DataFrame(
    [
        {ITEM_ORDER: k + 1, LEFT_POLE: left, RIGHT_POLE: right, DISTRICT: district, RATING: values[k]}
        for district, values in ratings.items()
        for k, (left, right) in enumerate(pairs)
    ]
)

# Plot: reads only df and the constants above
rows = df.dropna(subset=[ITEM_ORDER]).drop_duplicates(ITEM_ORDER).sort_values(ITEM_ORDER)
orders = [int(v) for v in rows[ITEM_ORDER]]
districts = list(df[DISTRICT].unique())

title = "How Residents See Their District · profile-semantic-differential · python · bokeh · anyplot.ai"
title_size = max(34, round(50 * min(1.0, 67 / len(title))))

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=RATING,
    x_range=Range1d(SCALE_MIN - 0.25, SCALE_MAX + 0.25),
    y_range=Range1d(max(orders) + 0.6, min(orders) - 0.6),  # reversed: first item on top
    toolbar_location=None,
    min_border_bottom=170,
    min_border_left=360,
    min_border_right=380,
    min_border_top=120,
)

# Neutral middle of the scale: fainter than the profiles
p.add_layout(Span(location=NEUTRAL, dimension="height", line_color=INK_MUTED, line_width=3, line_dash=[14, 10]))
p.add_layout(
    Label(
        x=NEUTRAL,
        y=min(orders) - 0.6,
        text="neutral",
        text_align="center",
        text_baseline="top",
        y_offset=-6,
        text_font_size="28pt",
        text_font_style="italic",
        text_color=INK_MUTED,
        background_fill_color=PAGE_BG,
    )
)

# One profile per district: straight segments in item order, a marker per row
legend_items = []
for i, district in enumerate(districts):
    profile = ColumnDataSource(df[df[DISTRICT] == district].sort_values(ITEM_ORDER))
    line = p.line(x=RATING, y=ITEM_ORDER, source=profile, line_color=IMPRINT_PALETTE[i], line_width=5, line_alpha=0.9)
    marks = p.scatter(
        x=RATING,
        y=ITEM_ORDER,
        source=profile,
        marker=MARKERS[i],
        size=42,
        fill_color=IMPRINT_PALETTE[i],
        line_color=PAGE_BG,
        line_width=4,
    )
    legend_items.append((str(district), [line, marks]))

legend = Legend(
    items=legend_items,
    title=DISTRICT,
    orientation="horizontal",
    location="center",
    label_text_font_size="34pt",
    title_text_font_size="34pt",
    glyph_height=80,
    glyph_width=100,
    label_standoff=16,
    spacing=60,
    padding=20,
    margin=30,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=1.0,
    border_line_color=INK_SOFT,
    label_text_color=INK_SOFT,
    title_text_color=INK,
)
p.add_layout(legend, "below")

# Left words on the left axis, right words on a second axis at the high end
p.yaxis.ticker = FixedTicker(ticks=orders)
p.yaxis.major_label_overrides = dict(zip(orders, rows[LEFT_POLE].astype(str), strict=True))
p.extra_y_ranges = {"poles": p.y_range}
right_axis = LinearAxis(y_range_name="poles", ticker=FixedTicker(ticks=orders))
right_axis.major_label_overrides = dict(zip(orders, rows[RIGHT_POLE].astype(str), strict=True))
p.add_layout(right_axis, "right")

p.xaxis.ticker = FixedTicker(ticks=list(range(SCALE_MIN, SCALE_MAX + 1)))

# Style
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.title.text_color = INK
p.title.text_font_size = f"{title_size}pt"
p.title.text_font_style = "normal"
p.xaxis.axis_label_text_font_size = "40pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_style = "normal"
p.xaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
for axis in p.yaxis:
    axis.major_label_text_font_size = "36pt"
    axis.major_label_text_color = INK
    axis.axis_line_color = None
    axis.major_tick_line_color = None
    axis.minor_tick_line_color = None
    axis.major_label_standoff = 24
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.08

# Save
output_file(f"plot-{THEME}.html", title=title)
save(p)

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
