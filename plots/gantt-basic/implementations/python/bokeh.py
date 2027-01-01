"""anyplot.ai
gantt-basic: Basic Gantt Chart
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-25
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FactorRange, FixedTicker, HoverTool, Range1d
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

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
CATEGORY = "Phase"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("schedule.csv")
df = pd.DataFrame(
    {
        TASK: [
            "Layout planning",
            "Old line removal",
            "Floor works",
            "Power upgrade",
            "Equipment delivery",
            "Machine setup",
            "Conveyor setup",
            "Wiring",
            "Dry-run testing",
            "Safety inspection",
            "Operator training",
            "Ramp-up",
        ],
        START: pd.to_datetime(
            [
                "2026-01-05",
                "2026-01-19",
                "2026-02-02",
                "2026-02-16",
                "2026-03-02",
                "2026-03-16",
                "2026-04-06",
                "2026-04-20",
                "2026-05-11",
                "2026-05-25",
                "2026-06-01",
                "2026-06-15",
            ]
        ),
        END: pd.to_datetime(
            [
                "2026-01-19",
                "2026-02-09",
                "2026-03-02",
                "2026-03-09",
                "2026-03-16",
                "2026-04-13",
                "2026-04-27",
                "2026-05-18",
                "2026-05-25",
                "2026-06-01",
                "2026-06-15",
                "2026-07-10",
            ]
        ),
        CATEGORY: [
            "Preparation",
            "Preparation",
            "Preparation",
            "Preparation",
            "Installation",
            "Installation",
            "Installation",
            "Installation",
            "Testing and Start-up",
            "Testing and Start-up",
            "Testing and Start-up",
            "Testing and Start-up",
        ],
    }
)

# Plot: reads only df and the constants above
df = df.sort_values([START, CATEGORY]).reset_index(drop=True)
categories = list(df[CATEGORY].unique())
pad = pd.Timedelta(days=4)

title = "New Packaging Line · gantt-basic · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_type="datetime",
    x_axis_label="Timeline (2026)",
    x_range=Range1d(df[START].min() - pad, df[END].max() + pad),
    y_range=FactorRange(*reversed(list(df[TASK]))),  # first task on top
    tools="",
    toolbar_location=None,
    min_border_bottom=200,
    min_border_left=430,
    min_border_top=110,
    min_border_right=60,
)

# One bar per task, one renderer per category so the legend names each color
bars = []
for i, cat in enumerate(categories):
    rows = ColumnDataSource(df[df[CATEGORY] == cat])
    bars.append(
        p.hbar(
            y=TASK,
            left=START,
            right=END,
            height=0.62,
            source=rows,
            fill_color=IMPRINT_PALETTE[i],
            line_color=PAGE_BG,
            line_width=2,
            legend_label=str(cat),
        )
    )

# Hover box in theme colors; the :host variables must sit inside the text's div
row_style = f"font-size:30pt; color:{INK}; font-family:sans-serif; padding:4px 10px"
tooltip_css = (
    f":host {{ --tooltip-color: {ELEVATED_BG}; --tooltip-border: {INK_SOFT}; "
    f"--tooltip-arrow-color: {INK_SOFT}; --tooltip-arrow-inner-color: {INK_SOFT}; }}"
)
p.add_tools(
    HoverTool(
        renderers=bars,
        tooltips=(
            f'<div style="{row_style}"><style>{tooltip_css}</style><b>@{{{TASK}}}</b><br>'
            f"{CATEGORY}: @{{{CATEGORY}}}<br>"
            f"@{{{START}}}{{%b %d, %Y}} to @{{{END}}}{{%b %d, %Y}}</div>"
        ),
        formatters={f"@{{{START}}}": "datetime", f"@{{{END}}}": "datetime"},
    )
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.xaxis.formatter.days = "%b %d"
p.xaxis.formatter.months = "%b %d"
p.xaxis.formatter.years = "%b %d"
fortnights = pd.date_range(df[START].min(), df[END].max(), freq="14D")
p.xaxis.ticker = FixedTicker(ticks=[int(t.timestamp() * 1000) for t in fortnights])
p.yaxis.major_label_text_font_size = "30pt"
p.yaxis.major_label_text_color = INK
p.yaxis.axis_line_color = None
p.yaxis.major_tick_line_color = None
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.legend.title = CATEGORY
p.legend.title_text_font_size = "30pt"
p.legend.title_text_color = INK
p.legend.label_text_font_size = "30pt"
p.legend.label_text_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.95
p.legend.border_line_color = INK_SOFT
p.legend.location = "top_right"
p.legend.glyph_height = 40
p.legend.glyph_width = 50
p.legend.spacing = 14
p.legend.padding = 20
p.legend.margin = 30

# Save HTML and screenshot it with headless Chrome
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
