""" anyplot.ai
marimekko-basic: Basic Marimekko Chart
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-02
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, LabelSet
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per y category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIN_LABEL_HEIGHT = 0.12  # a segment taller than this share of its bar carries a value label
MIN_LABEL_WIDTH = 0.08  # a bar wider than this share of the grand total carries value labels
BAR_GAP = 0.02  # gap between bars, as a share of the grand total


def label_color(fill):
    """White or near-black ink, whichever has more WCAG contrast on a hex fill."""
    chans = [int(fill[k : k + 2], 16) / 255 for k in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in chans]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return "white" if 1.05 / (lum + 0.05) > (lum + 0.05) / 0.06 else "#1A1A17"


# Columns: set these to your table's column names
REGION = "Region"  # role: x_category
PRODUCT = "Product line"  # role: y_category
REVENUE = "Revenue (billion USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
df = pd.DataFrame(
    {
        REGION: ["North America"] * 4 + ["Europe"] * 4 + ["Asia Pacific"] * 4 + ["Latin America"] * 4,
        PRODUCT: ["Electronics", "Apparel", "Home & Garden", "Food & Beverage"] * 4,
        REVENUE: [120, 80, 60, 140, 90, 110, 50, 100, 200, 150, 80, 170, 40, 35, 25, 50],
    }
)


# Plot: reads only df and the constants above
regions = list(df[REGION].unique())
products = list(df[PRODUCT].unique())
table = df.pivot_table(index=REGION, columns=PRODUCT, values=REVENUE, sort=False).reindex(
    index=regions, columns=products
)
totals = table.sum(axis=1)
usable = 1.0 - (len(regions) - 1) * BAR_GAP
bar_widths = totals / totals.sum() * usable
bar_lefts = bar_widths.cumsum() - bar_widths + BAR_GAP * pd.Series(range(len(regions)), index=regions)

shares = table.div(totals, axis=0)
tops = shares.cumsum(axis=1)

segments = pd.DataFrame(
    [
        {
            "region": region,
            "product": product,
            "value": table.loc[region, product],
            "share": shares.loc[region, product],
            "x": bar_lefts[region] + bar_widths[region] / 2,
            "y": tops.loc[region, product] - shares.loc[region, product] / 2,
            "width": bar_widths[region],
            "height": shares.loc[region, product],
            "fill": IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        }
        for region in regions
        for i, product in enumerate(products)
    ]
)
segments["percentage"] = [f"{share * 100:.1f}%" for share in segments["share"]]
segments["text"] = [f"${value:.0f}B" for value in segments["value"]]
segments["text_color"] = segments["fill"].map(label_color)

# Extra headroom above (legend) and below (region labels) the [0, 1] share band
# keeps both off the bar bodies.
p = figure(
    width=3200,
    height=1800,
    title="marimekko-basic · python · bokeh · anyplot.ai",
    x_range=(-0.02, 1.02),
    y_range=(-0.24, 1.30),
    tools="",
    toolbar_location=None,
    min_border_top=110,
    min_border_bottom=40,
    min_border_left=40,
    min_border_right=40,
)

# One renderer per y category so bokeh builds the legend from legend_label=
rect_renderers = []
for product in products:
    rows = segments[segments["product"] == product]
    rect_renderers.append(
        p.rect(
            x="x",
            y="y",
            width="width",
            height="height",
            fill_color="fill",
            source=ColumnDataSource(rows),
            line_color=PAGE_BG,
            line_width=3,
            legend_label=str(product),
        )
    )

p.add_tools(
    HoverTool(
        renderers=rect_renderers,
        tooltips=[(REGION, "@region"), (PRODUCT, "@product"), (REVENUE, "@value"), ("Share of bar", "@percentage")],
    )
)

# Value labels on segments large enough to hold them, ink chosen per fill
labelled = segments[(segments["height"] > MIN_LABEL_HEIGHT) & (segments["width"] > MIN_LABEL_WIDTH)]
p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="text",
        text_color="text_color",
        source=ColumnDataSource(labelled),
        text_align="center",
        text_baseline="middle",
        text_font_size="28pt",
        text_font_style="bold",
    )
)

# Category names with totals, centered under each variable-width bar
for region in regions:
    p.add_layout(
        Label(
            x=bar_lefts[region] + bar_widths[region] / 2,
            y=-0.04,
            text=f"{region}\n(${totals[region]:.0f}B)",
            text_align="center",
            text_baseline="top",
            text_color=INK,
            text_font_size="34pt",
        )
    )

# Style
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = PAGE_BG

p.title.text_font_size = "50pt"
p.title.align = "center"
p.title.text_color = INK

p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False

# Legend pinned in the headroom band above the bars
p.legend.title = PRODUCT
p.legend.title_text_font_size = "34pt"
p.legend.title_text_color = INK
p.legend.location = "top_center"
p.legend.orientation = "horizontal"
p.legend.click_policy = "hide"
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 24
p.legend.margin = 20
p.legend.padding = 16

# Save: interactive HTML, then a headless Chrome screenshot for the PNG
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
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
