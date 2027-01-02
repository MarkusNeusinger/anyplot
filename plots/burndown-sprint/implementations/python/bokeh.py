"""anyplot.ai
burndown-sprint: Agile Sprint Burndown Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool, Label, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: canonical order, theme-independent
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # actual remaining (green)
IDEAL_CLR = INK_SOFT  # ideal burndown: theme's soft ink, stays visible on both pages
# Red for scope change and "behind"; lighter on the dark page to keep 3:1 contrast
SCOPE_CLR = IMPRINT_PALETTE[4] if THEME == "light" else "#D06060"

# Constants
WEEKEND_FIRST = 5  # weekday number of Saturday: non-working days start here
DAY_MS = 86_400_000

# Columns: set these to your table's column names
DAY = "Sprint day"  # role: day
REMAINING = "Remaining story points"  # role: remaining
IDEAL = "Ideal remaining"  # role: ideal
SCOPE_CHANGE = "Scope change"  # role: scope_change

# Data: replace this block with your own table, for example df = pd.read_csv("sprint.csv")
# 10-working-day sprint Jun 1-12 2026 with 40 points; +8 points added on Jun 8 (22 -> 30)
df = pd.DataFrame(
    {
        DAY: pd.date_range("2026-06-01", "2026-06-12"),
        REMAINING: [40, 36, 32, 25, 22, 22, 22, 30, 22, 14, 7, 0],
        SCOPE_CHANGE: [0, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0, 0],
    }
)
df[IDEAL] = df[REMAINING].iloc[0] * (1 - df.index / (len(df) - 1))

# Plot: reads only df and the constants above
TITLE = "Sprint Burndown · burndown-sprint · python · bokeh · anyplot.ai"
top = df[[REMAINING, IDEAL]].max().max()
day_ms = df[DAY].astype("datetime64[ns]").astype("int64") // 1_000_000

p = figure(
    width=3200,
    height=1800,
    x_axis_type="datetime",
    title=TITLE,
    x_axis_label=DAY,
    y_axis_label=REMAINING,
    toolbar_location=None,
    min_border_bottom=220,
    min_border_left=180,
    min_border_top=110,
    min_border_right=80,
)
p.y_range.start = 0

# Weekend shading: each run of consecutive non-working days is one band
weekend = df[DAY].dt.day_of_week >= WEEKEND_FIRST
for _, run in df[weekend].groupby((~weekend).cumsum()):
    left = run[DAY].iloc[0].value // 1_000_000
    p.add_layout(BoxAnnotation(left=left, right=left + len(run) * DAY_MS, fill_color=INK, fill_alpha=0.10))
    p.add_layout(
        Label(
            x=left + len(run) * DAY_MS / 2,
            y=0.93 * top,
            text="Weekend",
            text_align="center",
            text_color=INK_SOFT,
            text_font_size="28pt",
            text_font_style="italic",
        )
    )

source = ColumnDataSource(df)

# Ideal burndown: straight dashed reference line
p.line(
    x=DAY, y=IDEAL, source=source, line_color=IDEAL_CLR, line_width=7, line_dash=[28, 18], legend_label="Ideal Burndown"
)

# Actual remaining: step series that drops at each day-end, with a dot per day
p.step(
    x=DAY, y=REMAINING, source=source, mode="after", line_color=BRAND, line_width=10, legend_label="Actual Remaining"
)
dots = p.scatter(x=DAY, y=REMAINING, source=source, size=30, color=BRAND, line_color=PAGE_BG, line_width=2.5)
p.add_tools(
    HoverTool(
        renderers=[dots],
        tooltips=[(DAY, f"@{{{DAY}}}{{%b %d}}"), (REMAINING, f"@{{{REMAINING}}}"), (IDEAL, f"@{{{IDEAL}}}{{0.0}}")],
        formatters={f"@{{{DAY}}}": "datetime"},
    )
)

# Scope changes: a vertical line and a label on every day the total scope shifts
for _, change in df[df[SCOPE_CHANGE] != 0].iterrows():
    at = change[DAY].value // 1_000_000
    p.add_layout(Span(location=at, dimension="height", line_color=SCOPE_CLR, line_width=6, line_dash="dotdash"))
    p.add_layout(
        Label(
            x=at + 3_600_000,
            y=change[REMAINING] + 0.08 * top,
            text=f"{change[SCOPE_CHANGE]:+g} pts scope added",
            text_color=SCOPE_CLR,
            text_font_size="28pt",
            text_font_style="italic",
        )
    )

# Ahead / behind reading: below the ideal line is ahead, above it is behind
p.add_layout(
    Label(
        x=day_ms.iloc[0] + 0.3 * DAY_MS,
        y=0.12 * top,
        text="Below the ideal line: ahead of schedule",
        text_color=BRAND,
        text_font_size="28pt",
        text_font_style="italic",
    )
)
p.add_layout(
    Label(
        x=day_ms.iloc[-1],
        y=0.65 * top,
        text="Above the ideal line: behind schedule",
        text_align="right",
        text_color=SCOPE_CLR,
        text_font_size="28pt",
        text_font_style="italic",
    )
)

# Style: theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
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

p.legend.location = "top_right"
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 110
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20

# Save: interactive HTML, then a headless Chrome screenshot at the exact canvas size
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
