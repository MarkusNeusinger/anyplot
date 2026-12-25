"""anyplot.ai
timeline-basic: Event Timeline
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-25
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, DatetimeTickFormatter, FixedTicker, HoverTool, LabelSet, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Save files in the directory where this script is located
os.chdir(Path(__file__).parent)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

MARKER_SIZE = 42

# Columns: set these to your table's column names
DATE = "Date"  # role: date
EVENT = "Event"  # role: event
KIND = "Kind"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("milestones.csv")
df = pd.DataFrame(
    {
        DATE: pd.to_datetime(
            [
                "2024-03-03",
                "2024-03-05",
                "2024-03-06",
                "2024-03-08",
                "2024-03-09",
                "2024-03-27",
                "2024-04-01",
                "2024-04-05",
                "2024-04-08",
                "2024-04-11",
                "2024-04-14",
            ]
        ),
        EVENT: [
            "First Tremor Felt",
            "Gas Emissions Rise",
            "Crater Lake Warms",
            "Villages Evacuated",
            "Summit Explosion",
            "Lava Reaches Valley",
            "Relief Camps Open",
            "Airport Closed",
            "Ash Cloud Peaks",
            "Eruption Ends",
            "Residents Return",
        ],
        KIND: [
            "Warning sign",
            "Warning sign",
            "Warning sign",
            "Response",
            "Eruption",
            "Eruption",
            "Response",
            "Response",
            "Eruption",
            "Eruption",
            "Response",
        ],
    }
)

# Plot: reads only df and the constants above
kinds = list(df[KIND].unique())
kind_color = {kind: IMPRINT_PALETTE[i] for i, kind in enumerate(kinds)}

# Labels alternate above (+) and below (-) the axis, on stepped heights where events crowd;
# every marker keeps its date
df = df.sort_values(DATE).reset_index(drop=True)
df["side"] = [1 if i % 2 == 0 else -1 for i in range(len(df))]
df["tier"] = [(i // 2) % 3 for i in range(len(df))]
df["level"] = df["side"] * (0.4 + 0.5 * df["tier"])
df["label_offset"] = df["side"] * 95
df["label_shift"] = df["tier"].map({0: 0, 1: -170, 2: 0}) - 110 * ((df["side"] < 0) & (df["tier"] == 0))
df["color"] = df[KIND].map(kind_color)
df["label"] = df[EVENT] + "\n" + df[DATE].dt.strftime("%d %b")
df["date_text"] = df[DATE].dt.strftime("%d %b %Y")

pad = pd.Timedelta(days=(df[DATE].max() - df[DATE].min()).days * 0.09)
week_ticks = [t.timestamp() * 1000 for t in pd.date_range(df[DATE].min(), df[DATE].max(), freq="7D")]
source = ColumnDataSource(df)

p = figure(
    width=3200,
    height=1800,
    title="Six Weeks of a Volcano's Eruption · timeline-basic · python · bokeh · anyplot.ai",
    x_axis_type="datetime",
    x_axis_label=DATE,
    x_range=Range1d(df[DATE].min() - pad, df[DATE].max() + pad),
    y_range=Range1d(-1.95, 2.25),
    tools="",
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=130,
    min_border_top=110,
    min_border_right=130,
)

# Central time axis
p.line(x=[df[DATE].min() - pad, df[DATE].max() + pad], y=[0, 0], line_width=6, line_color=INK_SOFT, line_alpha=0.6)

# Connectors from the axis to each marker
p.segment(x0=DATE, y0=0, x1=DATE, y1="level", source=source, line_width=3, line_color="color", line_alpha=0.8)

# Markers: one glyph per kind so the legend names each kind
marker_renderers = []
for kind in kinds:
    marker_renderers.append(
        p.scatter(
            x=DATE,
            y="level",
            source=ColumnDataSource(df[df[KIND] == kind]),
            size=MARKER_SIZE,
            color=kind_color[kind],
            marker="circle",
            line_color=PAGE_BG,
            line_width=4,
            legend_label=str(kind),
        )
    )

# Event names with their dates, beside the markers
p.add_layout(
    LabelSet(
        x=DATE,
        y="level",
        text="label",
        source=source,
        y_offset="label_offset",
        x_offset="label_shift",
        text_align="center",
        text_baseline="middle",
        text_font_size="34pt",
        text_color=INK,
    )
)

# Hover text with event, date and kind
p.add_tools(
    HoverTool(
        renderers=marker_renderers,
        tooltips=(f'<div style="font-size:34pt"><b>@{{{EVENT}}}</b><br>@date_text<br>@{{{KIND}}}</div>'),
    )
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"

p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.xaxis.ticker = FixedTicker(ticks=week_ticks)
p.xaxis.formatter = DatetimeTickFormatter(days="%d %b", months="%d %b", years="%d %b")
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.axis_line_width = 2
p.xaxis.major_tick_line_color = INK_SOFT
p.xaxis.major_tick_line_width = 2
p.xaxis.minor_tick_line_color = None

p.yaxis.visible = False
p.ygrid.visible = False
p.xgrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.legend.location = "top_center"
p.legend.title = KIND
p.legend.title_text_font_size = "34pt"
p.legend.title_text_color = INK
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.glyph_height = round(2.4 * MARKER_SIZE)
p.legend.glyph_width = round(2.4 * MARKER_SIZE)
p.legend.border_line_color = INK_SOFT
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.95
p.legend.padding = 20
p.legend.spacing = 10

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome via Selenium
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
