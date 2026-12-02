"""anyplot.ai
wordcloud-basic: Basic Word Cloud
Library: bokeh 3.9.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-04
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, LabelSet
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIN_SIZE, MAX_SIZE = 40, 120  # font size range in pt
ROTATIONS = [0, 0, 90, -90]  # cycle of word angles in degrees

# Columns: set these to your table's column names
WORD = "Word"  # role: word
FREQUENCY = "Frequency"  # role: frequency
CATEGORY = "Category"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("terms.csv")
df = pd.DataFrame(
    [
        ("Python", 100, "Tools & Libraries"),
        ("Data", 95, "Data & Analytics"),
        ("Machine", 92, "ML & Algorithms"),
        ("Learning", 88, "ML & Algorithms"),
        ("Analytics", 85, "Data & Analytics"),
        ("Visualization", 82, "Infra & Pipeline"),
        ("Statistics", 78, "Data & Analytics"),
        ("Algorithm", 75, "ML & Algorithms"),
        ("Model", 72, "ML & Algorithms"),
        ("Neural", 70, "ML & Algorithms"),
        ("Network", 68, "ML & Algorithms"),
        ("Cloud", 65, "Infra & Pipeline"),
        ("API", 62, "Tools & Libraries"),
        ("Framework", 60, "Tools & Libraries"),
        ("Library", 58, "Tools & Libraries"),
        ("Code", 55, "Tools & Libraries"),
        ("Science", 52, "Data & Analytics"),
        ("Analysis", 50, "Data & Analytics"),
        ("Deep", 48, "ML & Algorithms"),
        ("Tensor", 46, "ML & Algorithms"),
        ("Deploy", 44, "Infra & Pipeline"),
        ("Pipeline", 42, "Infra & Pipeline"),
        ("Training", 40, "Infra & Pipeline"),
        ("Metrics", 38, "Data & Analytics"),
        ("Dataset", 36, "Data & Analytics"),
        ("Vector", 34, "ML & Algorithms"),
        ("Graph", 32, "Infra & Pipeline"),
        ("Batch", 30, "Infra & Pipeline"),
        ("Query", 28, "Tools & Libraries"),
        ("Cache", 26, "Tools & Libraries"),
        ("Index", 24, "Tools & Libraries"),
        ("Schema", 22, "Tools & Libraries"),
        ("Token", 20, "Tools & Libraries"),
        ("Epoch", 18, "Infra & Pipeline"),
        ("Layer", 16, "Infra & Pipeline"),
        ("Cluster", 14, "Infra & Pipeline"),
        ("Stream", 12, "Infra & Pipeline"),
        ("Config", 10, "Tools & Libraries"),
    ],
    columns=[WORD, FREQUENCY, CATEGORY],
)

# Plot: reads only df and the constants above
canvas_width = 3200
canvas_height = 1800
legend_reserve = 150  # bottom band kept free for the category key

# Color encodes topical category (a second dimension besides size = frequency);
# the heaviest category takes the first Imprint position.
categories = list(df.groupby(CATEGORY)[FREQUENCY].sum().sort_values(ascending=False).index)
category_color = {category: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, category in enumerate(categories)}

min_freq = df[FREQUENCY].min()
max_freq = df[FREQUENCY].max()

x_pos, y_pos, sizes, angles = [], [], [], []
placed_boxes = []

for i, word in enumerate(df[WORD]):
    freq = df[FREQUENCY].iloc[i]
    # Sub-linear (power 0.6) curve keeps the lowest-frequency words legible
    # while the highest-frequency word tops out at MAX_SIZE.
    freq_normalized = (freq - min_freq) / (max_freq - min_freq) if max_freq > min_freq else 1.0
    size = int(MIN_SIZE + freq_normalized**0.6 * (MAX_SIZE - MIN_SIZE))

    angle_deg = 0 if i < 5 else ROTATIONS[i % len(ROTATIONS)]

    # bokeh text_font_size is CSS pt; headless Chrome renders 1pt ~ 1.333 px.
    px_size = size * 1.333
    base_width = len(str(word)) * px_size * 0.58
    base_height = px_size * 1.2
    if angle_deg != 0:
        word_width, word_height = base_height, base_width
    else:
        word_width, word_height = base_width, base_height

    cx, cy = canvas_width / 2, (canvas_height + legend_reserve) / 2
    spiral_angle = 0
    radius = 0
    padding = 7
    found_x, found_y = cx, cy
    found_box = (cx - word_width / 2, cy - word_height / 2, word_width, word_height)

    for _ in range(25000):
        test_x = cx + radius * 2.0 * np.cos(spiral_angle) - word_width / 2
        test_y = cy + radius * np.sin(spiral_angle) - word_height / 2

        margin_x = 20
        margin_top = 35
        if (
            margin_x < test_x < canvas_width - word_width - margin_x
            and legend_reserve < test_y < canvas_height - word_height - margin_top
        ):
            overlap = False
            for px, py, pw, ph in placed_boxes:
                if not (
                    test_x + word_width + padding < px
                    or px + pw + padding < test_x
                    or test_y + word_height + padding < py
                    or py + ph + padding < test_y
                ):
                    overlap = True
                    break

            if not overlap:
                found_x = test_x + word_width / 2
                found_y = test_y + word_height / 2
                found_box = (test_x, test_y, word_width, word_height)
                break

        spiral_angle += 0.08
        radius += 0.8

    placed_boxes.append(found_box)
    x_pos.append(found_x)
    y_pos.append(found_y)
    sizes.append(size)
    angles.append(np.radians(angle_deg))

p = figure(
    width=canvas_width,
    height=canvas_height,
    title="wordcloud-basic · python · bokeh · anyplot.ai",
    x_range=(0, canvas_width),
    y_range=(0, canvas_height),
    tools="hover",
    toolbar_location=None,
)

source = ColumnDataSource(
    df.assign(
        x=x_pos,
        y=y_pos,
        size=[f"{s}pt" for s in sizes],
        hit_size=[s * 0.8 for s in sizes],
        color=df[CATEGORY].map(category_color),
        angle=angles,
    )
)

p.scatter(x="x", y="y", size="hit_size", source=source, fill_alpha=0, line_alpha=0)

hover = p.select_one(HoverTool)
hover.tooltips = [(WORD, f"@{{{WORD}}}"), (FREQUENCY, f"@{{{FREQUENCY}}}"), (CATEGORY, f"@{{{CATEGORY}}}")]
hover.mode = "mouse"

labels = LabelSet(
    x="x",
    y="y",
    text=WORD,
    text_font_size="size",
    text_color="color",
    text_align="center",
    text_baseline="middle",
    text_font_style="bold",
    angle="angle",
    source=source,
)
p.add_layout(labels)

# Category key: one square glyph per category, placed outside the visible range
# so only its legend entry shows
for category in categories:
    p.scatter(
        x=[-1000], y=[-1000], size=34, marker="square", color=category_color[category], legend_label=str(category)
    )

p.legend.title = CATEGORY
p.legend.orientation = "horizontal"
p.legend.location = "bottom_center"
p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 40
p.legend.padding = 20
p.legend.margin = 30
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

output_file(f"plot-{THEME}.html")
save(p)

W, H = canvas_width, canvas_height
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
