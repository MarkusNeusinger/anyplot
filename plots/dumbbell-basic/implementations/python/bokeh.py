""" anyplot.ai
dumbbell-basic: Basic Dumbbell Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
"""

import os
import sys
import time
from pathlib import Path

import pandas as pd


# Remove script's own directory from sys.path to prevent self-shadowing
# (this file is named bokeh.py; without this, `import bokeh` would find itself)
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _here]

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

# Imprint palette: the dumbbell uses positions 1 and 2 (Before, After)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
BEFORE = "Before policy changes"  # role: start_value
AFTER = "After policy changes"  # role: end_value
CHANGE = "Change (pts)"  # role: extra
SCORE_LABEL = "Satisfaction Score"

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
# Employee satisfaction scores before and after policy changes
df = pd.DataFrame(
    {
        DEPARTMENT: [
            "Engineering",
            "Marketing",
            "Sales",
            "Customer Support",
            "Human Resources",
            "Finance",
            "Operations",
            "Research & Development",
        ],
        BEFORE: [62, 58, 71, 55, 68, 78, 60, 65],
        AFTER: [78, 74, 82, 70, 85, 72, 73, 88],
    }
)

# Plot
# Sort ascending by change so the largest improvements sit at the top
df[CHANGE] = df[AFTER] - df[BEFORE]
df = df.sort_values(CHANGE, kind="stable").reset_index(drop=True)
df["label_x"] = (df[BEFORE] + df[AFTER]) / 2
df["label_text"] = df[CHANGE].map(lambda d: f"{d:+g}")

TITLE = "dumbbell-basic · python · bokeh · anyplot.ai"
lo, hi = min(df[BEFORE].min(), df[AFTER].min()), max(df[BEFORE].max(), df[AFTER].max())
pad = 0.3 * (hi - lo)
p = figure(
    width=3200,
    height=1800,
    y_range=list(df[DEPARTMENT]),
    x_range=(lo - pad, hi + pad),
    title=TITLE,
    x_axis_label=SCORE_LABEL,
    y_axis_label=DEPARTMENT,
    background_fill_color=PAGE_BG,
    border_fill_color=PAGE_BG,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=280,
    min_border_top=110,
    min_border_right=60,
)

source = ColumnDataSource(df)

# One neutral, subtle connecting segment per department
p.segment(
    x0=BEFORE, x1=AFTER, y0=DEPARTMENT, y1=DEPARTMENT, source=source, line_color=INK_SOFT, line_alpha=0.5, line_width=6
)

# Plain change labels above each segment midpoint
p.add_layout(
    LabelSet(
        x="label_x",
        y=DEPARTMENT,
        text="label_text",
        source=source,
        text_align="center",
        text_baseline="bottom",
        text_font_size="26pt",
        text_color=INK_SOFT,
        y_offset=24,
    )
)

# Dots: Before = Imprint position 1, After = position 2; page-colored outline keeps them crisp
dots = [
    p.scatter(
        x=col,
        y=DEPARTMENT,
        source=source,
        size=28,
        fill_color=IMPRINT_PALETTE[i],
        line_color=PAGE_BG,
        line_width=3,
        legend_label=col,
    )
    for i, col in enumerate([BEFORE, AFTER])
]

# Hover tooltip: department, both scores and the change together
p.add_tools(
    HoverTool(
        renderers=dots,
        tooltips=[
            (DEPARTMENT, f"@{{{DEPARTMENT}}}"),
            (BEFORE, f"@{{{BEFORE}}}"),
            (AFTER, f"@{{{AFTER}}}"),
            (CHANGE, f"@{{{CHANGE}}}"),
        ],
    )
)

# Typography — canonical sizes for 3200×1800 per bokeh.md
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "normal"
p.title.align = "center"

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_label_standoff = 18
p.yaxis.axis_label_standoff = 18

# Spines — keep x-axis, remove y-axis for a cleaner look
p.outline_line_color = None
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = None
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Grid — subtle vertical guides only
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_color = None

# Legend
p.legend.location = "bottom_left"
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.95
p.legend.border_line_color = INK_SOFT
p.legend.border_line_alpha = 0.4
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 60
p.legend.glyph_width = 60
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.margin = 24

# Save interactive HTML (required catalog artifact)
html_path = Path(f"plot-{THEME}.html")
output_file(str(html_path), title=TITLE)
save(p)

# Inject body background CSS to prevent thin border artifact in headless-Chrome screenshot
html_content = html_path.read_text()
body_style = f"<style>body{{margin:0;padding:0;background:{PAGE_BG};}}</style>"
html_content = html_content.replace("</head>", f"{body_style}\n</head>", 1)
html_path.write_text(html_content)

# Screenshot via headless Chrome — use CDP to set exact viewport to match figure dimensions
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{html_path.resolve()}")
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
