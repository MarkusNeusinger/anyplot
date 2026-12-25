""" anyplot.ai
pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-25
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"

# Imprint palette: all eight positions, the largest slice first, the merged slice next
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_BAR = 4  # how many of the smallest categories move into the bar
OTHER_NAME = "Other"
EXPLODE = 0.06  # how far the merged slice is pulled out, in pie radii


def luminance(hex_color):
    """WCAG relative luminance of a hex colour."""
    rgb = np.array([int(hex_color[i : i + 2], 16) for i in (1, 3, 5)]) / 255
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(lin @ [0.2126, 0.7152, 0.0722])


def shade(hex_color, amount):
    """Mix a hex colour toward white (amount > 0) or black (amount < 0)."""
    rgb = np.array([int(hex_color[i : i + 2], 16) for i in (1, 3, 5)], dtype=float)
    target = 255.0 if amount > 0 else 0.0
    mixed = rgb + (target - rgb) * abs(amount)
    return "#" + "".join(f"{round(c):02X}" for c in mixed)


def label_ink(fill):
    """The theme ink that contrasts more with a fill."""
    lum = luminance(fill)
    on_dark = (luminance(LIGHT_INK) + 0.05) / (lum + 0.05)
    on_light = (lum + 0.05) / (luminance(DARK_INK) + 0.05)
    return LIGHT_INK if on_dark > on_light else DARK_INK


# Columns: set these to your table's column names
SERVICE = "Cloud service"  # role: category
COST = "Monthly cost (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("cloud_bill.csv")
df = pd.DataFrame(
    {
        SERVICE: [
            "Compute instances",
            "Managed databases",
            "Object storage",
            "Data transfer",
            "Load balancing",
            "Monitoring & logs",
            "Container registry",
        ],
        COST: [41.6, 22.4, 14.8, 6.3, 4.4, 3.1, 1.7],
    }
)

# Plot: reads only df and the constants above
ranked = df.dropna(subset=[COST]).sort_values(COST, ascending=False, kind="stable").reset_index(drop=True)
total = ranked[COST].sum()
ranked["share"] = ranked[COST] / total
# The bar takes N_BAR categories, or more when the pie would leave no free palette color for "Other"
n_bar = min(max(N_BAR, len(ranked) - len(IMPRINT_PALETTE) + 1), len(ranked) - 1)
cutoff = ranked[COST].iloc[-n_bar]
in_bar = ranked[COST] <= cutoff  # a tie with the last moved category moves too
pie = ranked[~in_bar].reset_index(drop=True)
bar = ranked[in_bar].reset_index(drop=True)
other_share = bar["share"].sum()
other_color = IMPRINT_PALETTE[len(pie)]

# Merged slice: centred on angle 0, pointing straight at the bar
half = np.pi * other_share
corner_x = EXPLODE + np.cos(half)
corner_y = np.sin(half)

# Remaining slices run clockwise from the merged slice's lower edge, largest first
ends = -half - np.concatenate([[0.0], np.cumsum(pie["share"].to_numpy() * 2 * np.pi)[:-1]])
pie["end"] = ends
pie["start"] = ends - pie["share"] * 2 * np.pi
pie["mid"] = (pie["start"] + pie["end"]) / 2
pie["color"] = [IMPRINT_PALETTE[i] for i in range(len(pie))]
pie["ink"] = [label_ink(c) for c in pie["color"]]
pie["label"] = [f"{name}\n{share:.1%}" for name, share in zip(pie[SERVICE], pie["share"], strict=True)]
pie["lx"] = 0.62 * np.cos(pie["mid"])
pie["ly"] = 0.62 * np.sin(pie["mid"])
pie["value_text"] = [f"{v:g}" for v in pie[COST]]

# Bar: taller than the merged slice's corner span, never taller than the pie
bar_height = min(2.0, max(1.5, 2.4 * corner_y))
bar_left, bar_width = 1.75, 0.5
heights = bar["share"].to_numpy() / other_share * bar_height
bar["top"] = bar_height / 2 - np.concatenate([[0.0], np.cumsum(heights)[:-1]])
bar["bottom"] = bar["top"] - heights
bar["mid"] = (bar["top"] + bar["bottom"]) / 2
bar["color"] = [shade(other_color, a) for a in np.linspace(-0.32, 0.32, len(bar))]
bar["ink"] = [label_ink(c) for c in bar["color"]]
bar["label"] = [f"{name}\n{share:.1%}" for name, share in zip(bar[SERVICE], bar["share"], strict=True)]
bar["value_text"] = [f"{v:g}" for v in bar[COST]]
fits = heights >= 0.19  # room for the two-line label inside the segment

merged = pd.DataFrame(
    {
        "start": [-half],
        "end": [half],
        "color": [other_color],
        "label": [f"{OTHER_NAME}\n{other_share:.1%}"],
        "value_text": [f"{bar[COST].sum():g}"],
        SERVICE: [OTHER_NAME],
        "share": [other_share],
    }
)

title = "Monthly Cloud Bill · pie-breakout-bar · python · bokeh · anyplot.ai"
title_size = f"{max(34, round(50 * min(1.0, 67 / len(title))))}pt"

# Frame is 3040 × 1520 px, so x spans twice the y range and the pie stays round
p = figure(
    width=3200,
    height=1800,
    title=title,
    toolbar_location=None,
    x_range=Range1d(-1.5, 3.1),
    y_range=Range1d(-1.15, 1.15),
    min_border_top=200,
    min_border_bottom=80,
    min_border_left=80,
    min_border_right=80,
)

pie_source = ColumnDataSource(pie)
pie_wedges = p.wedge(
    x=0,
    y=0,
    radius=1.0,
    start_angle="start",
    end_angle="end",
    fill_color="color",
    line_color=PAGE_BG,
    line_width=5,
    source=pie_source,
)
merged_wedge = p.wedge(
    x=EXPLODE,
    y=0,
    radius=1.0,
    start_angle="start",
    end_angle="end",
    fill_color="color",
    line_color=PAGE_BG,
    line_width=5,
    source=ColumnDataSource(merged),
)

# Connector lines from the merged slice's rim corners to the bar's near corners
p.segment(
    x0=[corner_x, corner_x],
    y0=[corner_y, -corner_y],
    x1=[bar_left, bar_left],
    y1=[bar_height / 2, -bar_height / 2],
    line_color=INK_MUTED,
    line_width=3,
)

bar_source = ColumnDataSource(bar)
bar_quads = p.quad(
    left=bar_left,
    right=bar_left + bar_width,
    top="top",
    bottom="bottom",
    fill_color="color",
    line_color=PAGE_BG,
    line_width=4,
    source=bar_source,
)
# Thin ink outline keeps the lightest and darkest shades apart from either page
p.quad(
    left=bar_left,
    right=bar_left + bar_width,
    top=bar_height / 2,
    bottom=-bar_height / 2,
    fill_color=None,
    line_color=INK_MUTED,
    line_width=2,
)

# Labels: name and share of the whole pie on every slice and segment
p.text(
    x="lx",
    y="ly",
    text="label",
    text_color="ink",
    text_font_size="34pt",
    text_align="center",
    text_baseline="middle",
    text_line_height=1.15,
    source=pie_source,
)
merged_r = 0.66 if other_share > 0.12 else 1.18
p.text(
    x=[EXPLODE + merged_r],
    y=[0.0],
    text=[merged["label"].iloc[0]],
    text_color=[label_ink(other_color) if merged_r < 1 else INK],
    text_font_size="34pt",
    text_font_style="bold",
    text_align="center" if merged_r < 1 else "left",
    text_baseline="middle",
    text_line_height=1.15,
)

inside = bar[fits]
p.text(
    x=bar_left + bar_width / 2,
    y="mid",
    text="label",
    text_color="ink",
    text_font_size="30pt",
    text_align="center",
    text_baseline="middle",
    text_line_height=1.15,
    source=ColumnDataSource(inside),
)

# Segments too small for their text: label right of the bar, with a short leader line
outside = bar[~fits].copy()
outside["one_line"] = [f"{name} {share:.1%}" for name, share in zip(outside[SERVICE], outside["share"], strict=True)]
outside_source = ColumnDataSource(outside)
p.segment(
    x0=bar_left + bar_width + 0.02,
    y0="mid",
    x1=bar_left + bar_width + 0.12,
    y1="mid",
    line_color=INK_SOFT,
    line_width=3,
    source=outside_source,
)
p.text(
    x=bar_left + bar_width + 0.15,
    y="mid",
    text="one_line",
    text_color=INK,
    text_font_size="30pt",
    text_align="left",
    text_baseline="middle",
    source=outside_source,
)

p.add_tools(
    HoverTool(
        renderers=[pie_wedges, merged_wedge, bar_quads],
        tooltips=[(SERVICE, f"@{{{SERVICE}}}"), (COST, "@value_text"), ("Share of total", "@share{0.0%}")],
    )
)

# Style: no axes, ticks, grid or legend on either part
p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.title.text_color = INK
p.title.text_font_size = title_size
p.title.text_font_style = "bold"
p.title.align = "center"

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
