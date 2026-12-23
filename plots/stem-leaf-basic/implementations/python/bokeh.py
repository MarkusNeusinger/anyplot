""" anyplot.ai
stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import math
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Range1d, Title
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIN_HALF_WIDTH = 18  # character cells on each side of the stem, so short rows keep a steady digit spacing
BACK_TO_BACK = 2  # the back-to-back form has exactly two sides, one per group

# Columns: set these to your table's column names
HEART_RATE = "Resting heart rate (bpm)"  # role: value
ACTIVITY = "Activity level"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("heart_rates.csv")
np.random.seed(42)
sedentary = np.random.normal(77, 8, 26).round()
active = np.random.normal(60, 7, 24).round()
df = pd.DataFrame(
    {
        HEART_RATE: np.concatenate([sedentary, active]),
        ACTIVITY: ["Sedentary adults"] * len(sedentary) + ["Regularly active adults"] * len(active),
    }
)

# Plot: reads only df and the constants above
rows = df.dropna(subset=[HEART_RATE])
groups = list(rows[ACTIVITY].dropna().unique()) if ACTIVITY in rows else [None]
values = rows[HEART_RATE].astype(float)

# Leaf unit: a power of ten that gives about one to ten stems over the data's span
span = float(values.max() - values.min())
exponent = math.floor(math.log10(span)) - 1 if span > 0 else math.floor(math.log10(abs(values.max()) or 1)) - 1
if exponent < 0 and np.allclose(values, values.round()):
    exponent = 0
unit = 10.0**exponent
units = np.round(values / unit).astype(int)  # values finer than the leaf unit are rounded to it first
stems_of = units // 10
leaves_of = units % 10
stems = list(range(int(stems_of.min()), int(stems_of.max()) + 1))  # empty stems stay as rows

stem_width = max(len(str(s)) for s in stems)
rule_x = stem_width / 2 + 0.5  # distance from the stem centre to each dividing line
sides = [-1, 1] if len(groups) == BACK_TO_BACK else [1]

leaf_x, leaf_y, leaf_text, leaf_color, leaf_value, leaf_group = [], [], [], [], [], []
longest = 1
for side, group in zip(sides, groups, strict=False):
    in_group = rows[ACTIVITY].eq(group).fillna(False).to_numpy(bool) if group is not None else np.ones(len(rows), bool)
    for stem in stems:
        on_stem = in_group & (stems_of.to_numpy() == stem)
        order = np.argsort(leaves_of.to_numpy()[on_stem], kind="stable")
        leaves = leaves_of.to_numpy()[on_stem][order]
        originals = values.to_numpy()[on_stem][order]
        longest = max(longest, len(leaves))
        for j, (leaf, original) in enumerate(zip(leaves, originals, strict=True)):
            leaf_x.append(side * (rule_x + 0.9 + j))  # smallest leaf next to the stem, outward from there
            leaf_y.append(stem)
            leaf_text.append(str(leaf))
            leaf_color.append(IMPRINT_PALETTE[groups.index(group)])
            leaf_value.append(f"{original:g}")
            leaf_group.append(str(group) if group is not None else "")

half = max(MIN_HALF_WIDTH, rule_x + 0.9 + longest + 0.5)
left = -half if len(sides) == BACK_TO_BACK else -(rule_x + 3)
right = half

title = "stem-leaf-basic · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_range=Range1d(left, right),
    y_range=Range1d(stems[-1] + 0.7, stems[0] - 1.6),  # smallest stem on top, header row above it
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=80,
    min_border_top=110,
    min_border_right=80,
)

digit_size = f"{round(min(64, 520 / (len(stems) + 2.3)))}pt"

leaf_source = ColumnDataSource(
    data={"x": leaf_x, "y": leaf_y, "text": leaf_text, "color": leaf_color, "value": leaf_value, "group": leaf_group}
)
leaf_glyphs = p.text(
    x="x",
    y="y",
    text="text",
    source=leaf_source,
    text_color="color",
    text_font={"value": "monospace"},
    text_font_size=digit_size,
    text_font_style="bold",
    text_align="center",
    text_baseline="middle",
)
p.add_tools(HoverTool(renderers=[leaf_glyphs], tooltips=[(ACTIVITY, "@group"), (HEART_RATE, "@value")], mode="mouse"))

# Stem column and the dividing lines
p.text(
    x=[0] * len(stems),
    y=stems,
    text=[str(s) for s in stems],
    text_color=INK,
    text_font={"value": "monospace"},
    text_font_size=digit_size,
    text_font_style="bold",
    text_align="center",
    text_baseline="middle",
)
line_top, line_bottom = stems[0] - 0.55, stems[-1] + 0.55
for side in sides:
    p.line(x=[side * rule_x] * 2, y=[line_top, line_bottom], line_color=INK_SOFT, line_width=4)

# Group names above their side
for side, group in zip(sides, groups, strict=False):
    if group is None:
        continue
    p.text(
        x=[side * (rule_x + 0.9) - side * 0.5],
        y=[stems[0] - 1.05],
        text=[str(group)],
        text_color=IMPRINT_PALETTE[groups.index(group)],
        text_font_size="40pt",
        text_font_style="bold",
        text_align="right" if side < 0 else "left",
        text_baseline="middle",
    )

# Reading key from the smallest value in the data
first = int(np.argmin(units.to_numpy()))
key_stem, key_leaf = int(stems_of.iloc[first]), int(leaves_of.iloc[first])
key_value = (key_stem * 10 + key_leaf) * unit
key = f"Key: {key_stem} | {key_leaf} = {key_value:g}   ·   {HEART_RATE}, leaf unit {unit:g}"
p.add_layout(
    Title(text=key, align="center", text_font_size="36pt", text_color=INK_SOFT, text_font_style="normal"), "below"
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

# Save
output_file(f"plot-{THEME}.html", title=title)
save(p)

W, H = 3200, 1800
opts = Options()
for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", f"--window-size={W},{H}"):
    opts.add_argument(arg)
opts.add_argument("--hide-scrollbars")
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
