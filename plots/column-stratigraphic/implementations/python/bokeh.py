""" anyplot.ai
column-stratigraphic: Stratigraphic Column with Lithology Patterns
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-01
"""

import math
import os
import sys
import time
from pathlib import Path


# Prevent self-import: this file is named bokeh.py, which shadows the installed
# bokeh package when its directory sits at the front of sys.path.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, HoverTool, Label, Legend, LegendItem, Range1d, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — data colors stay identical across light/dark themes
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
IMPRINT_RED = IMPRINT_PALETTE[4]  # semantic anchor — K-Pg extinction event marker
HATCH_INK = "#211F1A"  # dark hatch reads on every (constant) Imprint fill

# Constants: FGDC-style symbols per lithology (redundant, colorblind-safe encoding) and the
# Imprint position each lithology keeps; unknown lithologies fall back to the next position
LITHOLOGY_HATCH = {"Sandstone": ".", "Shale": "-", "Limestone": "+", "Siltstone": "/", "Conglomerate": "o"}
LITHOLOGY_COLOR = {"Sandstone": 0, "Shale": 1, "Limestone": 2, "Siltstone": 3, "Conglomerate": 5}
HATCH_FALLBACK = ["x", "|", "\\", "*", "v", "@"]
# K-Pg boundary: contact between the Paleocene (above) and the Late Cretaceous (below)
KPG_ABOVE, KPG_BELOW = "Paleocene", "Late Cretaceous"

# Columns: set these to your table's column names
TOP = "Top (m)"  # role: top
BOTTOM = "Bottom (m)"  # role: bottom
LITHOLOGY = "Lithology"  # role: lithology
FORMATION = "Formation"  # role: formation
AGE = "Age"  # role: age

# Data: synthetic borehole section, depth increasing downward (law of superposition — youngest
# beds on top). Replace this block with your own table, for example df = pd.read_csv("section.csv")
df = pd.DataFrame(
    {
        TOP: [0, 22, 40, 66, 84, 100, 120, 150, 166, 184],
        BOTTOM: [22, 40, 66, 84, 100, 120, 150, 166, 184, 200],
        LITHOLOGY: ["Siltstone", "Sandstone", "Shale", "Conglomerate", "Sandstone"]
        + ["Sandstone", "Shale", "Limestone", "Shale", "Sandstone"],
        FORMATION: ["Uinta Fm", "Wasatch Fm", "Green River Fm", "Dawson Fm", "Fort Union Fm"]
        + ["Fox Hills Fm", "Pierre Fm", "Niobrara Fm", "Mancos Fm", "Dakota Fm"],
        AGE: ["Eocene"] * 3 + ["Paleocene"] * 2 + ["Late Cretaceous"] * 5,
    }
)

# Plot: reads only df and the constants above
lithologies = list(df[LITHOLOGY].unique())
style = {}
for i, lith in enumerate(lithologies):
    style[lith] = (
        IMPRINT_PALETTE[LITHOLOGY_COLOR.get(lith, i) % len(IMPRINT_PALETTE)],
        LITHOLOGY_HATCH.get(lith, HATCH_FALLBACK[i % len(HATCH_FALLBACK)]),
    )
# Legend order follows the Imprint order, so the brand green leads
legend_order = sorted(lithologies, key=lambda lith: IMPRINT_PALETTE.index(style[lith][0]))

# Column geometry (schematic width)
COL_LEFT, COL_RIGHT = 0.0, 2.4
col_center = (COL_LEFT + COL_RIGHT) / 2
depth_min, depth_max = df[TOP].min(), df[BOTTOM].max()
pad = (depth_max - depth_min) * 0.04

title = "column-stratigraphic · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    y_axis_label="Depth (m)",
    toolbar_location=None,
    x_range=Range1d(-1.8, 3.9),
    y_range=Range1d(depth_max + pad, depth_min - pad),
    min_border_left=180,
    min_border_top=110,
    min_border_bottom=70,
    min_border_right=40,
)

# Draw each layer as a depth interval with its lithology pattern
legend_renderers = {}
for lith in lithologies:
    color, hatch = style[lith]
    layers = df[df[LITHOLOGY] == lith].assign(left=COL_LEFT, right=COL_RIGHT, thickness=lambda d: d[BOTTOM] - d[TOP])
    legend_renderers[lith] = p.quad(
        left="left",
        right="right",
        top=TOP,
        bottom=BOTTOM,
        source=ColumnDataSource(layers),
        fill_color=color,
        line_color=INK,
        line_width=2.5,
        hatch_pattern=hatch,
        hatch_color=HATCH_INK,
        hatch_alpha=0.6,
        hatch_scale=20,
        hatch_weight=2.2,
    )

p.add_tools(
    HoverTool(
        renderers=list(legend_renderers.values()),
        tooltips=[
            (LITHOLOGY, f"@{{{LITHOLOGY}}}"),
            (FORMATION, f"@{{{FORMATION}}}"),
            (AGE, f"@{{{AGE}}}"),
            (TOP, f"@{{{TOP}}}{{0.0}}"),
            (BOTTOM, f"@{{{BOTTOM}}}{{0.0}}"),
            ("Thickness (m)", "@thickness{0.0}"),
        ],
    )
)

# Formation labels — to the right of the column
for top, bottom, name in zip(df[TOP], df[BOTTOM], df[FORMATION], strict=True):
    p.add_layout(
        Label(
            x=COL_RIGHT + 0.18,
            y=(top + bottom) / 2,
            text=str(name),
            text_font_size="30pt",
            text_font_style="bold",
            text_align="left",
            text_baseline="middle",
            text_color=INK,
        )
    )

# Geological age brackets on the left — rotated period names + bracket lines
bracket_x = -0.6
bracket_inset = (depth_max - depth_min) * 0.0075
ages = df.groupby(AGE, sort=False).agg(top=(TOP, "min"), bottom=(BOTTOM, "max"))
for age, (top, bottom) in zip(ages.index, ages[["top", "bottom"]].to_numpy(), strict=True):
    p.add_layout(
        Label(
            x=-1.25,
            y=(top + bottom) / 2,
            text=str(age),
            text_font_size="30pt",
            text_font_style="italic",
            text_align="center",
            text_baseline="middle",
            text_color=INK,
            angle=math.pi / 2,
        )
    )
    p.line(x=[bracket_x, bracket_x], y=[top + bracket_inset, bottom - bracket_inset], line_color=INK_SOFT, line_width=3)
    for y in (top + bracket_inset, bottom - bracket_inset):
        p.line(x=[bracket_x - 0.12, bracket_x], y=[y, y], line_color=INK_SOFT, line_width=3)

# K-Pg boundary emphasis — dashed red rule + labelled event marker, drawn only when df has the contact
above = df.loc[df[AGE] == KPG_ABOVE, BOTTOM]
below = df.loc[df[AGE] == KPG_BELOW, TOP]
if not above.empty and not below.empty and above.max() == below.min():
    kpg_depth = above.max()
    p.add_layout(Span(location=kpg_depth, dimension="width", line_color=IMPRINT_RED, line_width=5, line_dash="dashed"))
    p.add_layout(
        Label(
            x=col_center,
            y=kpg_depth,
            text="K–Pg Boundary  (~66 Ma)",
            text_font_size="30pt",
            text_font_style="bold",
            text_color=IMPRINT_RED,
            text_align="center",
            text_baseline="bottom",
            y_offset=10,
            background_fill_color=ELEVATED_BG,
            background_fill_alpha=0.92,
            border_line_color=IMPRINT_RED,
            border_line_alpha=0.5,
            padding=6,
        )
    )

# Legend — lithology key on the right panel (fills the wide landscape canvas)
legend = Legend(
    items=[LegendItem(label=str(lith), renderers=[legend_renderers[lith]]) for lith in legend_order],
    title=LITHOLOGY,
    location="center",
    label_text_font_size="34pt",
    label_text_color=INK,
    title_text_font_size="36pt",
    title_text_font_style="bold",
    title_text_color=INK,
    glyph_height=46,
    glyph_width=46,
    spacing=18,
    padding=24,
    margin=20,
    background_fill_color=ELEVATED_BG,
    border_line_color=INK_SOFT,
)
p.add_layout(legend, "right")

# Typography + chrome
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.offset = 8
p.yaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_style = "bold"
p.yaxis.axis_label_text_color = INK
p.yaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_color = INK_SOFT
p.yaxis.ticker = FixedTicker(ticks=sorted(set(df[TOP]) | set(df[BOTTOM])))
p.yaxis.axis_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.yaxis.minor_tick_line_color = None

p.xaxis.visible = False
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save — interactive HTML, then screenshot it with headless Chrome
output_file(f"plot-{THEME}.html", title=title)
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
# CDP override forces an exact W×H viewport regardless of outer window chrome
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme colour so the anti-aliased canvas edge shows no light line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
