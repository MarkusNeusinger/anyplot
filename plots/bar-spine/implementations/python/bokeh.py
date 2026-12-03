"""anyplot.ai
bar-spine: Spine Plot for Two-Variable Proportions
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import sys
import time
from pathlib import Path


# Prevent this file (bokeh.py) from shadowing the installed bokeh package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.normpath(p or ".") != os.path.normpath(_here)]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, HoverTool, NumeralTickFormatter, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (Imprint style guide)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per fill category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Semantic status colors (Imprint "Semantic exception"): pass/warning/fail labels take the
# traffic-light association; any other category falls back to its palette position.
SEMANTIC_COLOR = {"On Time": "#009E73", "Delayed": "#DDCC77", "Cancelled": "#AE3030"}
# The amber anchor is light in both themes, so it takes dark ink; other fills take white.
SEMANTIC_LABEL = {"Delayed": "#1A1A17"}
MIN_LABEL_SHARE = 0.08  # segments thinner than this share of a bar stay unlabeled
CALLOUT_Y = 1.09  # callout text height in the headroom above the 100% line
HEADROOM = 1.3  # top of the y range, leaves room for the callout and legend

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: x_category
STATUS = "Status"  # role: fill_category
PROJECTS = "Project count"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("projects.csv")
departments = ["Engineering", "Marketing", "Sales", "Operations"]
statuses = ["On Time", "Delayed", "Cancelled"]
counts = [
    [85, 35, 10],  # Engineering: 130 projects
    [50, 15, 5],  # Marketing:    70 projects
    [110, 30, 10],  # Sales:       150 projects
    [68, 10, 2],  # Operations:   80 projects
]
df = pd.DataFrame(
    {
        DEPARTMENT: [d for d in departments for _ in statuses],
        STATUS: statuses * len(departments),
        PROJECTS: [c for row in counts for c in row],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=DEPARTMENT, columns=STATUS, values=PROJECTS, aggfunc="sum", sort=False)
departments = list(table.index)
statuses = list(table.columns)

# Marginal totals and normalised bar widths
dept_totals = table.sum(axis=1).to_numpy()
bar_widths = dept_totals / dept_totals.sum()
bar_lefts = np.concatenate([[0.0], np.cumsum(bar_widths[:-1])])
bar_rights = bar_lefts + bar_widths
x_centers = (bar_lefts + bar_rights) / 2

# Conditional proportions within each bar
cond_props = table.to_numpy() / dept_totals[:, np.newaxis]

# Best performer on the first fill category — the callout annotation below
best_idx = int(np.nanargmax(cond_props[:, 0]))
best_pct = float(cond_props[best_idx, 0])
BAR_TOP = 1.0  # every bar spans the full proportion axis; the connector starts above it

# Build figure — canonical 3200x1800 landscape canvas (see prompts/library/bokeh.md)
p = figure(
    width=3200,
    height=1800,
    x_range=Range1d(-0.01, 1.01),
    y_range=Range1d(-0.01, HEADROOM),
    title="Project Completion Status by Department · bar-spine · python · bokeh · anyplot.ai",
    toolbar_location=None,  # bokeh's default toolbar shrinks the saved PNG below the target height
    min_border_bottom=160,  # room for 34pt x-tick labels + 42pt x-axis label
    min_border_left=180,  # room for 34pt y-tick labels + 42pt y-axis label
    min_border_top=110,  # room for 50pt title
    min_border_right=50,
)

# Draw one quad call per status so legend_label works correctly.
# line_color=None keeps adjacent bars/segments visually seamless — the spec
# requires "no gaps", and a background-colored stroke reads as a visible gap.
for j, status in enumerate(statuses):
    source = ColumnDataSource(
        data={
            "left": bar_lefts,
            "right": bar_rights,
            "bottom": cond_props[:, :j].sum(axis=1),
            "top": cond_props[:, : j + 1].sum(axis=1),
            DEPARTMENT: departments,
            STATUS: [status] * len(departments),
            PROJECTS: table[status].to_numpy(),
            "pct": [f"{v:.1%}" for v in cond_props[:, j]],
        }
    )

    p.quad(
        left="left",
        right="right",
        bottom="bottom",
        top="top",
        color=SEMANTIC_COLOR.get(status, IMPRINT_PALETTE[j]),
        line_color=None,
        alpha=0.95,
        legend_label=str(status),
        source=source,
    )

# Hover tool
hover = HoverTool(
    tooltips=[
        (DEPARTMENT, f"@{{{DEPARTMENT}}}"),
        (STATUS, f"@{{{STATUS}}}"),
        (PROJECTS, f"@{{{PROJECTS}}}"),
        ("Share", "@pct"),
    ]
)
p.add_tools(hover)

# Percentage labels for segments above the minimum share
label_x, label_y, label_text, label_color = [], [], [], []
for i in range(len(departments)):
    for j, status in enumerate(statuses):
        prop = float(cond_props[i, j])
        if prop >= MIN_LABEL_SHARE:
            bottom = float(cond_props[i, :j].sum())
            label_x.append(float(x_centers[i]))
            label_y.append(bottom + prop / 2)
            label_text.append(f"{prop:.0%}")
            label_color.append(SEMANTIC_LABEL.get(status, "#FFFFFF"))

p.text(
    x=label_x,
    y=label_y,
    text=label_text,
    text_align="center",
    text_baseline="middle",
    text_font_size="28pt",
    text_font_style="bold",
    text_color=label_color,
)

# Focal-point callout on the best on-time performer: a short connector line
# from the bar top (clear of the segment labels) up to a "★ Best" label in the reserved headroom.
p.line(
    x=[x_centers[best_idx], x_centers[best_idx]],
    y=[BAR_TOP + 0.01, CALLOUT_Y - 0.035],
    line_color=INK_SOFT,
    line_width=2,
    line_dash="dashed",
)
p.text(
    x=[x_centers[best_idx]],
    y=[CALLOUT_Y],
    text=[f"★ Best: {best_pct:.0%} {str(statuses[0]).lower().replace(' ', '-')}"],
    text_align="center",
    text_baseline="middle",
    text_font_size="26pt",
    text_font_style="bold",
    text_color=SEMANTIC_COLOR.get(statuses[0], IMPRINT_PALETTE[0]),
)

# X-axis: fixed ticks centred on each bar, labelled with department name
p.xaxis.ticker = FixedTicker(ticks=[float(c) for c in x_centers])
p.xaxis.major_label_overrides = {float(x_centers[i]): departments[i] for i in range(len(departments))}

# Y-axis formatted as percentages, capped display range at 100%
p.yaxis.ticker = FixedTicker(ticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
p.yaxis.formatter = NumeralTickFormatter(format="0%")

# Axis labels
p.xaxis.axis_label = f"{DEPARTMENT}  (bar width ∝ {PROJECTS.lower()})"
p.yaxis.axis_label = "Proportion of projects"

# Text sizes — canonical bokeh 3200x1800 values (prompts/library/bokeh.md)
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT
p.title.text_color = INK
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12

# Legend styling — top_left keeps it clear of the "Best" callout at top_right
p.legend.location = "top_left"
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.title = STATUS
p.legend.title_text_color = INK
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.padding = 20
p.legend.spacing = 12

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome via Selenium — window size matches the
# figure exactly, and the CDP viewport override pins innerHeight to avoid
# the phantom chrome-bar shortfall that clipped the x-axis in earlier renders.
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
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
