""" anyplot.ai
bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FactorRange, LabelSet, Legend, LegendItem, NumeralTickFormatter, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per component in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
REGION = "Region"  # role: category
YEAR = "Year"  # role: group
ACCOMMODATION = "Accommodation type"  # role: component
STAYS = "Overnight stays (thousand nights)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("overnight_stays.csv")
regions = ["Coast", "Alpine valleys", "Lake district", "Historic cities"]
years = ["2023", "2024", "2025"]
stays = {
    "Hotels": [[820, 860, 905], [690, 720, 735], [310, 330, 355], [1180, 1260, 1340]],
    "Holiday rentals": [[640, 710, 790], [380, 400, 430], [220, 250, 275], [420, 470, 505]],
    "Campsites": [[410, 430, 455], [150, 140, 145], [260, 280, 300], [0, 0, 0]],
    "Hostels": [[60, 65, 70], [45, 50, 48], [30, 35, 40], [210, 230, 255]],
}
df = pd.DataFrame(
    [
        {REGION: region, YEAR: year, ACCOMMODATION: kind, STAYS: values[r][y]}
        for r, region in enumerate(regions)
        for y, year in enumerate(years)
        for kind, values in stays.items()
    ]
)

# Plot: reads only df and the constants above
categories = [str(c) for c in df[REGION].unique()]
groups = [str(g) for g in df[YEAR].unique()]
components = list(df[ACCOMMODATION].unique())
factors = [(c, g) for c in categories for g in groups]

table = df.astype({REGION: str, YEAR: str}).pivot_table(
    index=[REGION, YEAR], columns=ACCOMMODATION, values=STAYS, sort=False, aggfunc="sum", dropna=False
)
table = table.reindex(index=pd.MultiIndex.from_tuples(factors), columns=components)
tops = table.cumsum(axis=1, skipna=True)
bottoms = tops - table
totals = table.sum(axis=1, min_count=1)
ymax = float(totals.max())

title = "Tourist Overnight Stays · bar-stacked-grouped · python · bokeh · anyplot.ai"
title_size = max(34, round(50 * min(1.0, 67 / len(title))))

p = figure(
    width=3200,
    height=1800,
    x_range=FactorRange(*factors, group_padding=1.8, factor_padding=0.08, range_padding=0.04),
    y_range=Range1d(0, ymax * 1.1),
    title=title,
    x_axis_label=f"{YEAR} within {REGION}",
    y_axis_label=STAYS,
    toolbar_location=None,
    tools="",
    min_border_bottom=190,
    min_border_left=200,
    min_border_top=120,
    min_border_right=60,
)

legend_items = []
for i, kind in enumerate(components):
    has_segment = table[kind].to_numpy() > 0
    seg = ColumnDataSource(
        {
            "x": [f for f, keep in zip(factors, has_segment, strict=True) if keep],
            "bottom": bottoms[kind].to_numpy()[has_segment],
            "top": tops[kind].to_numpy()[has_segment],
        }
    )
    bars = p.vbar(
        x="x",
        bottom="bottom",
        top="top",
        width=0.9,
        source=seg,
        fill_color=IMPRINT_PALETTE[i],
        line_color=PAGE_BG,
        line_width=3,
    )
    legend_items.append(LegendItem(label=str(kind), renderers=[bars]))

# Stack totals, summed from the segments
total_source = ColumnDataSource(
    {"x": factors, "y": totals.to_numpy(), "text": [f"{v:,.0f}" if pd.notna(v) else "" for v in totals]}
)
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        source=total_source,
        text_align="center",
        text_baseline="bottom",
        y_offset=10,
        text_font_size="26pt",
        text_color=INK_SOFT,
    )
)

# Legend: top component listed first, matching the stacking order
legend = Legend(items=legend_items[::-1], location="top_left", title=ACCOMMODATION)
p.add_layout(legend, "right")

# Style
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = f"{title_size}pt"
p.title.text_color = INK
p.title.text_font_style = "bold"

p.yaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_font_style = "normal"
p.yaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_color = INK_SOFT
p.yaxis.formatter = NumeralTickFormatter(format="0,0")
p.yaxis.axis_line_color = INK_SOFT
p.yaxis.major_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_style = "normal"
p.xaxis.major_label_text_font_size = "32pt"
p.xaxis.major_label_text_color = INK_SOFT
p.xaxis.group_text_font_size = "38pt"
p.xaxis.group_text_color = INK
p.xaxis.group_text_font_style = "bold"
p.xaxis.major_label_orientation = 0
p.xaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = None
p.xaxis.separator_line_color = None

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 48
p.legend.glyph_width = 48
p.legend.label_standoff = 16
p.legend.spacing = 14
p.legend.padding = 24
p.legend.margin = 30
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

# Save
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
