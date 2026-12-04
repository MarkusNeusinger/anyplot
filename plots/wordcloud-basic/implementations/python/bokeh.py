""" anyplot.ai
wordcloud-basic: Basic Word Cloud
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-04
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


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"


# Imprint palette: one fixed color per topical category (color encodes category,
# size already shows frequency)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FRAME_W, FRAME_H = 3100, 1500  # plot frame in px; the word layout uses the same units
MIN_SIZE, MAX_SIZE = 40, 112  # font size in pt for the lowest and highest frequency
ROTATIONS = [0, 0, 90, -90]

# Columns: set these to your table's column names
WORD = "Word"  # role: word
FREQUENCY = "Frequency"  # role: frequency
CATEGORY = "Category"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("terms.csv")
df = pd.DataFrame(
    [
        ("Python", 100, "Tools & Libraries"),
        ("data", 95, "Data & Analytics"),
        ("machine", 92, "ML & Algorithms"),
        ("learning", 88, "ML & Algorithms"),
        ("analytics", 85, "Data & Analytics"),
        ("visualization", 82, "Infra & Pipeline"),
        ("statistics", 78, "Data & Analytics"),
        ("algorithm", 75, "ML & Algorithms"),
        ("model", 72, "ML & Algorithms"),
        ("neural", 70, "ML & Algorithms"),
        ("network", 68, "ML & Algorithms"),
        ("cloud", 65, "Infra & Pipeline"),
        ("API", 62, "Tools & Libraries"),
        ("framework", 60, "Tools & Libraries"),
        ("library", 58, "Tools & Libraries"),
        ("code", 55, "Tools & Libraries"),
        ("science", 52, "Data & Analytics"),
        ("analysis", 50, "Data & Analytics"),
        ("deep", 48, "ML & Algorithms"),
        ("tensor", 46, "ML & Algorithms"),
        ("deploy", 44, "Infra & Pipeline"),
        ("pipeline", 42, "Infra & Pipeline"),
        ("training", 40, "Infra & Pipeline"),
        ("metrics", 38, "Data & Analytics"),
        ("dataset", 36, "Data & Analytics"),
        ("vector", 34, "ML & Algorithms"),
        ("graph", 32, "Infra & Pipeline"),
        ("batch", 30, "Infra & Pipeline"),
        ("query", 28, "Tools & Libraries"),
        ("cache", 26, "Tools & Libraries"),
        ("index", 24, "Tools & Libraries"),
        ("schema", 22, "Tools & Libraries"),
        ("token", 20, "Tools & Libraries"),
        ("epoch", 18, "Infra & Pipeline"),
        ("layer", 16, "Infra & Pipeline"),
        ("cluster", 14, "Infra & Pipeline"),
        ("stream", 12, "Infra & Pipeline"),
        ("config", 10, "Tools & Libraries"),
    ],
    columns=[WORD, FREQUENCY, CATEGORY],
)

# Plot: reads only df and the constants above
df = df.sort_values(FREQUENCY, ascending=False).reset_index(drop=True)
categories = list(df[CATEGORY].unique())
category_color = {c: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, c in enumerate(categories)}

# Sub-linear (power 0.6) size curve keeps the smallest words legible
span = max(df[FREQUENCY].max() - df[FREQUENCY].min(), 1)
df["size"] = ((df[FREQUENCY] - df[FREQUENCY].min()) / span) ** 0.6 * (MAX_SIZE - MIN_SIZE) + MIN_SIZE
df["size"] = df["size"].astype(int)
df["angle_deg"] = [0 if i < 5 else ROTATIONS[i % len(ROTATIONS)] for i in range(len(df))]
df["color"] = df[CATEGORY].map(category_color)

# Spiral layout: each word takes the first free spot along an outward spiral.
# Boxes are generous (bold glyphs are wide) so neighbours never touch.
cx, cy = FRAME_W / 2, FRAME_H / 2
padding = 10
margin = 20
placed_boxes = []
x_pos, y_pos = [], []
for word, size, angle_deg in zip(df[WORD], df["size"], df["angle_deg"], strict=True):
    px_size = size * 1.333  # CSS pt to px
    box_long = len(word) * px_size * 0.62
    box_short = px_size * 1.3
    word_width, word_height = (box_long, box_short) if angle_deg == 0 else (box_short, box_long)

    found_x, found_y = cx, cy
    found_box = (cx - word_width / 2, cy - word_height / 2, word_width, word_height)
    spiral_angle, radius = 0.0, 0.0
    for _ in range(40000):
        test_x = cx + radius * 2.0 * np.cos(spiral_angle) - word_width / 2
        test_y = cy + radius * np.sin(spiral_angle) - word_height / 2
        spiral_angle += 0.08
        radius += 0.6
        if not (margin < test_x < FRAME_W - word_width - margin and margin < test_y < FRAME_H - word_height - margin):
            continue
        if any(
            not (
                test_x + word_width + padding < bx
                or bx + bw + padding < test_x
                or test_y + word_height + padding < by
                or by + bh + padding < test_y
            )
            for bx, by, bw, bh in placed_boxes
        ):
            continue
        found_x, found_y = test_x + word_width / 2, test_y + word_height / 2
        found_box = (test_x, test_y, word_width, word_height)
        break

    placed_boxes.append(found_box)
    x_pos.append(found_x)
    y_pos.append(found_y)

df["x"] = x_pos
df["y"] = y_pos
df["angle"] = np.radians(df["angle_deg"])
df["font_size"] = [f"{s:.0f}pt" for s in df["size"]]
df["hit_size"] = df["size"] * 0.8

p = figure(
    frame_width=FRAME_W,
    frame_height=FRAME_H,
    title="wordcloud-basic · python · bokeh · anyplot.ai",
    x_range=(0, FRAME_W),
    y_range=(0, FRAME_H),
    tools="hover",
    toolbar_location=None,
    min_border_top=130,
    min_border_bottom=170,
    min_border_left=50,
    min_border_right=50,
)

source = ColumnDataSource(df)

p.scatter(x="x", y="y", size="hit_size", source=source, fill_alpha=0, line_alpha=0)
hover = p.select_one(HoverTool)
hover.tooltips = [(WORD, f"@{{{WORD}}}"), (FREQUENCY, f"@{{{FREQUENCY}}}"), (CATEGORY, f"@{{{CATEGORY}}}")]
hover.mode = "mouse"

p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text=WORD,
        text_font_size="font_size",
        text_color="color",
        text_align="center",
        text_baseline="middle",
        text_font_style="bold",
        angle="angle",
        source=source,
    )
)

# Legend key: one off-canvas square per category so the legend names what color encodes
for c in categories:
    p.rect(x=[-1000], y=[-1000], width=44, height=44, color=category_color[c], legend_label=c)
p.legend.location = "bottom_center"
p.legend.orientation = "horizontal"
p.add_layout(p.legend[0], "below")
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 44
p.legend.glyph_width = 44
p.legend.label_standoff = 16
p.legend.spacing = 40
p.legend.padding = 20
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT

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
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
