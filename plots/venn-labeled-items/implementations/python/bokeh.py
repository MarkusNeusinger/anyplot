"""anyplot.ai
venn-labeled-items: Chartgeist-Style Venn Diagram with Labeled Items
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: circles take positions 1-3 in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
R = 1.0  # circle radius
SPACING = 1.1  # distance between circle centers: an equilateral triangle, apex pointing down
JOIN = " + "  # joins circle names in the name of a shared zone

# Columns: set these to your table's column names
ITEM = "Item"  # role: item
CIRCLE_A = "Overhyped"  # role: circle_a
CIRCLE_B = "Actually Useful"  # role: circle_b
CIRCLE_C = "Secretly Loved"  # role: circle_c
X = "x"  # role: extra
Y = "y"  # role: extra
ZONE = "Zone"  # role: extra
ITEMS = "things"  # role: extra
CIRCLES = "feelings"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("items.csv")
# One row per item; each circle column says whether the item belongs to that circle.
zones = (
    [(True, False, False)] * 3
    + [(False, True, False)] * 2
    + [(False, False, True)] * 2
    + [(True, True, False)] * 2
    + [(True, False, True)] * 2
    + [(False, True, True)] * 2
    + [(True, True, True)] * 2
)
df = pd.DataFrame(
    {
        ITEM: [
            "NFTs",
            "Metaverse",
            "Web3",
            "Google Maps",
            "Sticky Notes",
            "Karaoke",
            "Postcards",
            "Smartphones",
            "Email",
            "Crocs",
            "Pumpkin Spice",
            "Spotify",
            "Vinyl Records",
            "Sourdough",
            "TikTok",
        ],
        CIRCLE_A: [z[0] for z in zones],
        CIRCLE_B: [z[1] for z in zones],
        CIRCLE_C: [z[2] for z in zones],
        X: [-0.8, -1.0, -1.12, 0.8, 1.0, -0.3, 0.3, 0.00, 0.00, -0.6, -0.58, 0.6, 0.58, 0.00, 0.00],
        Y: [0.95, 0.35, -0.05, 0.95, 0.35, -1.3, -1.3, 0.72, 0.5, -0.05, -0.38, -0.05, -0.38, 0.1, -0.22],
    }
)

# Plot: reads only df and the constants above
# One circle per circle column; centers sit on an equilateral triangle
names = [CIRCLE_A, CIRCLE_B, CIRCLE_C]
df[ZONE] = df[names].apply(lambda row: JOIN.join(n for n in names if row[n]), axis=1)
h_low = SPACING * np.sqrt(3) / 6
centers = [(-SPACING / 2, h_low), (SPACING / 2, h_low), (0.0, -2 * h_low)]
source = ColumnDataSource(df)

title = "venn-labeled-items · python · bokeh · anyplot.ai"
p = figure(
    width=2400,
    height=2400,
    title=title,
    x_range=(-2.7, 2.7),
    y_range=(-2.7, 2.7),
    toolbar_location=None,
    min_border_bottom=110,
    min_border_left=110,
    min_border_top=110,
    min_border_right=110,
)

# Invisible scatter points for HoverTool: shows zone membership in the HTML artifact
item_renderer = p.scatter(x=X, y=Y, source=source, size=30, fill_alpha=0, line_color=None)
p.add_tools(HoverTool(renderers=[item_renderer], tooltips=[(ITEM, f"@{{{ITEM}}}"), (ZONE, f"@{{{ZONE}}}")]))

# Semi-transparent circles; each name sits outside its circle, away from the diagram's center
for i, (name, (cx, cy)) in enumerate(zip(names, centers, strict=False)):
    color = IMPRINT_PALETTE[i]
    p.ellipse(
        x=cx,
        y=cy,
        width=2 * R,
        height=2 * R,
        fill_color=color,
        fill_alpha=0.22,
        line_color=color,
        line_width=4,
        line_alpha=0.85,
    )
    side = 0 if abs(cx) < 0.3 else int(np.sign(cx))
    label_x, label_y = (cx + side * 0.85, cy + 1.15) if side else (cx, cy - R - 0.3)
    p.add_layout(
        Label(
            x=label_x,
            y=label_y,
            text=name,
            text_font="serif",
            text_font_size="52pt",
            text_font_style="italic",
            text_color=color,
            text_align={-1: "right", 0: "center", 1: "left"}[side],
            text_baseline="middle",
        )
    )

# Item labels: p.text() on the ColumnDataSource; the font is a literal value, not a column name
text_renderer = p.text(
    x=X,
    y=Y,
    text=ITEM,
    source=source,
    text_font_size="36pt",
    text_color=INK,
    text_align="center",
    text_baseline="middle",
)
text_renderer.glyph.text_font = {"value": "serif"}

# Editorial titles — witty header above diagram, subtitle below
p.add_layout(
    Label(
        x=0.0,
        y=2.25,
        text="Tech Vibes 2026",
        text_font="serif",
        text_font_size="70pt",
        text_font_style="italic",
        text_color=INK,
        text_align="center",
        text_baseline="middle",
    )
)
p.add_layout(
    Label(
        x=0.0,
        y=-2.45,
        text=f"A field guide to {len(df)} {ITEMS}, {len(names)} {CIRCLES}, and {2 ** len(names) - 1} overlapping truths",
        text_font="serif",
        text_font_size="28pt",
        text_font_style="italic",
        text_color=INK_MUTED,
        text_align="center",
        text_baseline="middle",
    )
)

# Chrome — gridless editorial style
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

p.title.text_font = "serif"
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.text_color = INK
p.title.align = "center"

p.axis.visible = False
p.grid.visible = False

# Save — HTML first, then PNG via headless Selenium (export_png is not used)
output_file(f"plot-{THEME}.html")
save(p)

W, H = 2400, 2400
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
# Compensate for headless Chrome viewport offset (window size != inner viewport)
inner_w = driver.execute_script("return window.innerWidth")
inner_h = driver.execute_script("return window.innerHeight")
driver.set_window_size(W + (W - inner_w), H + (H - inner_h))
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Pin the viewport exactly and paint the page in the theme color so no light edge line shows
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
