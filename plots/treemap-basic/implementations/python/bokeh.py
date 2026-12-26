""" anyplot.ai
treemap-basic: Basic Treemap
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-26
"""

import os
import time
from pathlib import Path

import pandas as pd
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

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
CATEGORY = "Department"  # role: category
SUBCATEGORY = "Project"  # role: subcategory
VALUE = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {
        CATEGORY: [
            "Engineering",
            "Engineering",
            "Engineering",
            "Sales",
            "Sales",
            "Marketing",
            "Marketing",
            "Marketing",
            "HR",
            "HR",
            "Finance",
            "Finance",
        ],
        SUBCATEGORY: [
            "Backend",
            "Frontend",
            "DevOps",
            "Enterprise",
            "SMB",
            "Digital",
            "Brand",
            "Events",
            "Recruiting",
            "Training",
            "Accounting",
            "Planning",
        ],
        VALUE: [220, 180, 90, 200, 120, 150, 80, 60, 70, 50, 60, 40],
    }
)


# Plot: reads only df and the constants above
def worst_ratio(areas, side):
    """Worst aspect ratio of a row of rectangles laid along a side."""
    total = sum(areas)
    return max(max(side * side * a / (total * total), total * total / (side * side * a)) for a in areas)


def squarify(sizes, x, y, w, h):
    """Tile the box with rectangles (x, y, w, h), areas proportional to sizes (largest first)."""
    areas = [s * w * h / sum(sizes) for s in sizes]
    rects = []
    while areas:
        side = min(w, h)
        n = 1
        while n < len(areas) and worst_ratio(areas[: n + 1], side) <= worst_ratio(areas[:n], side):
            n += 1
        row, areas = areas[:n], areas[n:]
        thick = sum(row) / side
        pos = y if w >= h else x
        for a in row:
            rects.append((x, pos, thick, a / thick) if w >= h else (pos, y, a / thick, thick))
            pos += a / thick
        if w >= h:
            x, w = x + thick, w - thick
        else:
            y, h = y + thick, h - thick
    return rects


def luminance(color):
    """Relative luminance of a #RRGGBB color."""
    r, g, b = (
        (v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
        for v in (int(color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    )
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def label_ink(fill):
    """Dark or light label ink, whichever has the higher contrast against the fill."""
    return max(
        ("#1A1A17", "#FAF8F1"),
        key=lambda ink: (max(luminance(ink), luminance(fill)) + 0.05) / (min(luminance(ink), luminance(fill)) + 0.05),
    )


# Two levels: categories tile the canvas by total, subcategories tile their category
totals = df.groupby(CATEGORY, sort=False)[VALUE].sum().sort_values(ascending=False)
categories = list(totals.index)
blocks = squarify(list(totals), 0, 0, 100, 100)

leaves = []
for cat, (bx, by, bw, bh) in zip(categories, blocks, strict=False):
    rows = df[df[CATEGORY] == cat].sort_values(VALUE, ascending=False)
    for (_, row), (x, y, w, h) in zip(rows.iterrows(), squarify(list(rows[VALUE]), bx, by, bw, bh), strict=True):
        text = row[SUBCATEGORY] if w > 6 and h > 4 else ""
        if w > 10 and h > 8:
            text = f"{row[SUBCATEGORY]}\n${row[VALUE]:,.0f}K"
        leaves.append(
            {
                CATEGORY: cat,
                SUBCATEGORY: row[SUBCATEGORY],
                VALUE: row[VALUE],
                "share": round(100 * row[VALUE] / df[VALUE].sum(), 1),
                "x": x + w / 2,
                "y": y + h / 2,
                "w": w,
                "h": h,
                "label": text,
                "ink": label_ink(IMPRINT_PALETTE[categories.index(cat) % len(IMPRINT_PALETTE)]),
            }
        )
leaves = pd.DataFrame(leaves)

p = figure(
    width=3200,
    height=1800,
    title="treemap-basic · python · bokeh · anyplot.ai",
    x_range=(0, 100),
    y_range=(0, 100),
    tools=[],
    toolbar_location=None,
    min_border_top=150,
    min_border_left=50,
    min_border_bottom=50,
    min_border_right=50,
)
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False

# One rect glyph per category: its fill carries the category color and its legend entry
tiles = []
for i, cat in enumerate(categories):
    tile = p.rect(
        x="x",
        y="y",
        width="w",
        height="h",
        source=ColumnDataSource(leaves[leaves[CATEGORY] == cat]),
        fill_color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        line_color=PAGE_BG,
        line_width=2,
        hover_line_color=INK,
        legend_label=cat,
    )
    tiles.append(tile)

# Only the tile glyphs answer the hover; the block-outline rect has no tooltip columns
p.add_tools(
    HoverTool(
        renderers=tiles,
        tooltips=[
            (CATEGORY, f"@{{{CATEGORY}}}"),
            (SUBCATEGORY, f"@{{{SUBCATEGORY}}}"),
            (VALUE, f"@{{{VALUE}}}{{0,0}}"),
            ("Share of total", "@share%"),
        ],
    )
)

# A heavier page-colored gap around each category block marks the hierarchy boundary
p.rect(
    x=[bx + bw / 2 for bx, _, bw, _ in blocks],
    y=[by + bh / 2 for _, by, _, bh in blocks],
    width=[bw for _, _, bw, _ in blocks],
    height=[bh for _, _, _, bh in blocks],
    fill_alpha=0,
    line_color=PAGE_BG,
    line_width=10,
)

p.add_layout(
    LabelSet(
        x="x",
        y="y",
        text="label",
        source=ColumnDataSource(leaves),
        text_align="center",
        text_baseline="middle",
        text_font_size="32pt",
        text_color="ink",
    )
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"

p.legend.title = CATEGORY
p.legend.title_text_font_size = "34pt"
p.legend.title_text_color = INK
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.location = "center"
p.add_layout(p.legend[0], "right")

# Save HTML and PNG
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
# Pin the viewport exactly: headless --window-size sets the outer window and loses height
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so no white edge shows through the canvas
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
