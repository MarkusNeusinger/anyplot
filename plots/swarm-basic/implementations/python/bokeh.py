""" anyplot.ai
swarm-basic: Basic Swarm Plot
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-01
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool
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
CANVAS_W, CANVAS_H = 3200, 1800
BORDER_L, BORDER_R, BORDER_T, BORDER_B = 180, 50, 110, 160  # room for tick labels, axis labels and title
MARKER_SIZE = 30
MIN_GAP_PX = MARKER_SIZE + 1  # marker diameter + a hairline so edges never touch
MAX_OFFSET = 0.42  # stays clear of the neighboring category's column

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Performance Score"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
departments = ["Engineering", "Marketing", "Sales", "HR"]
n_per_group = [45, 38, 52, 35]
rows = []
for dept, n in zip(departments, n_per_group, strict=False):
    if dept == "Engineering":
        scores = np.random.normal(82, 8, n)
    elif dept == "Marketing":
        scores = np.random.normal(75, 12, n)
    elif dept == "Sales":
        scores = np.concatenate([np.random.normal(65, 8, n // 2), np.random.normal(88, 6, n - n // 2)])
    else:  # HR
        scores = np.random.normal(78, 10, n)
        scores[0] = 45
        scores[1] = 98
    rows.append(pd.DataFrame({DEPARTMENT: dept, SCORE: np.clip(scores, 30, 100)}))
df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
groups = list(df[DEPARTMENT].unique())
y_pad = (df[SCORE].max() - df[SCORE].min()) * 0.1
y_range = (df[SCORE].min() - y_pad, df[SCORE].max() + y_pad)
x_range = (-0.6, len(groups) - 0.4)
px_per_x = (CANVAS_W - BORDER_L - BORDER_R) / (x_range[1] - x_range[0])
px_per_y = (CANVAS_H - BORDER_T - BORDER_B) / (y_range[1] - y_range[0])


def swarm_dodge(dept_values, px_per_x, px_per_y, min_gap_px, max_offset):
    """Greedy beeswarm: place points low to high, each at the smallest offset that clears all placed points."""
    order = np.argsort(dept_values)
    offsets = np.zeros(len(dept_values))
    placed = []  # (offset, value) of points already positioned
    step = min_gap_px / px_per_x

    for idx in order:
        y = dept_values[idx]
        k = 0
        chosen = None
        while chosen is None:
            candidates = [0.0] if k == 0 else [k * step, -k * step]
            for c in candidates:
                if abs(c) > max_offset:
                    continue
                if all((c - ox) ** 2 * px_per_x**2 + (y - oy) ** 2 * px_per_y**2 >= min_gap_px**2 for ox, oy in placed):
                    chosen = c
                    break
            if chosen is None:
                k += 1
                if k * step > max_offset:
                    # Column denser than the gap allows: fall back to the farthest offset, alternating sides.
                    chosen = max_offset if len(placed) % 2 == 0 else -max_offset
        offsets[idx] = chosen
        placed.append((chosen, y))
    return offsets


plot_df = df.copy()
plot_df["x"] = 0.0
plot_df["color"] = ""
for i, group in enumerate(groups):
    mask = (plot_df[DEPARTMENT] == group).to_numpy(dtype=bool, na_value=False)
    offsets = swarm_dodge(plot_df.loc[mask, SCORE].to_numpy(), px_per_x, px_per_y, MIN_GAP_PX, MAX_OFFSET)
    plot_df.loc[mask, "x"] = i + offsets
    plot_df.loc[mask, "color"] = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
source = ColumnDataSource(plot_df)

p = figure(
    width=CANVAS_W,
    height=CANVAS_H,
    title="swarm-basic · python · bokeh · anyplot.ai",
    x_axis_label=DEPARTMENT,
    y_axis_label=f"{SCORE} (bar = median)",
    x_range=x_range,
    y_range=y_range,
    tools=[],
    toolbar_location=None,
    min_border_bottom=BORDER_B,
    min_border_left=BORDER_L,
    min_border_top=BORDER_T,
    min_border_right=BORDER_R,
)

points = p.scatter(
    x="x", y=SCORE, source=source, size=MARKER_SIZE, color="color", alpha=0.75, line_color=PAGE_BG, line_width=1.2
)
p.add_tools(
    HoverTool(renderers=[points], tooltips=[(DEPARTMENT, f"@{{{DEPARTMENT}}}"), (SCORE, f"@{{{SCORE}}}{{0.0}}")])
)

# Median marker for each category, with a hover tool of its own that shows only the fields its source has
for i, group in enumerate(groups):
    median_val = df.loc[df[DEPARTMENT] == group, SCORE].median()
    median_source = ColumnDataSource({"x": [i - 0.32, i + 0.32], "y": [median_val] * 2, "group": [group] * 2})
    median_line = p.line(x="x", y="y", source=median_source, line_width=4, line_color=INK, line_alpha=0.65)
    p.add_tools(
        HoverTool(
            renderers=[median_line],
            tooltips=[(DEPARTMENT, "@group"), (f"Median {SCORE}", "@y{0.0}")],
            line_policy="interp",
        )
    )

# X-axis category labels
p.xaxis.ticker = list(range(len(groups)))
p.xaxis.major_label_overrides = dict(enumerate(groups))

# Style — theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_color = INK
p.title.text_font_size = "50pt"
p.title.align = "center"

p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"

p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.visible = False
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.10

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome (Selenium 4 / Selenium Manager)
W, H = CANVAS_W, CANVAS_H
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
# Pin viewport exactly via CDP — headless --window-size still reserves a
# phantom title-bar height, which would otherwise shrink the screenshot below H.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line.
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
