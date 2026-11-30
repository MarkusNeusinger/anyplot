""" anyplot.ai
sequence-logo-basic: Sequence Logo for Motif Visualization
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-11-30
"""

import sys


# Script is named bokeh.py; move its directory to end of path so the
# real bokeh package in site-packages is found first.
if sys.path and sys.path[0] != "":
    sys.path.append(sys.path.pop(0))

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Legend, LegendItem, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per letter in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# DNA letters keep their conventional hues (A green, C blue, G ochre, T red); other letters take the palette in order
SEMANTIC = {"A": IMPRINT_PALETTE[0], "C": IMPRINT_PALETTE[2], "G": IMPRINT_PALETTE[3], "T": IMPRINT_PALETTE[4]}
INFO_LABEL = "Information content (bits)"
COLUMN_WIDTH = 0.9  # share of a position's width that a letter fills

# Columns: set these to your table's column names
POSITION = "Position"  # role: position
LETTER = "Letter"  # role: letter
FREQUENCY = "Frequency"  # role: frequency

# Data: CREB1 transcription factor binding site motif (10 positions); replace with your own table
frequencies = [
    [0.25, 0.15, 0.35, 0.25],  # Pos 1: weak preference
    [0.10, 0.10, 0.10, 0.70],  # Pos 2: strong T
    [0.05, 0.05, 0.85, 0.05],  # Pos 3: strong G
    [0.80, 0.05, 0.10, 0.05],  # Pos 4: strong A
    [0.05, 0.80, 0.05, 0.10],  # Pos 5: strong C
    [0.05, 0.05, 0.80, 0.10],  # Pos 6: strong G
    [0.15, 0.10, 0.10, 0.65],  # Pos 7: strong T
    [0.05, 0.80, 0.10, 0.05],  # Pos 8: strong C
    [0.70, 0.10, 0.10, 0.10],  # Pos 9: strong A
    [0.30, 0.20, 0.25, 0.25],  # Pos 10: weak preference
]
df = pd.DataFrame(
    {
        POSITION: [pos for pos in range(1, len(frequencies) + 1) for _ in "ACGT"],
        LETTER: list("ACGT") * len(frequencies),
        FREQUENCY: [f for row in frequencies for f in row],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=POSITION, columns=LETTER, values=FREQUENCY, sort=False)
letters = list(table.columns)
positions = list(table.index)
freqs = table.to_numpy(dtype=float)
freqs = freqs / np.nansum(freqs, axis=1, keepdims=True)

# Information content per position: IC = log2(n letters) - Shannon entropy
safe = np.where(freqs > 0, freqs, 1.0)
entropy = -np.nansum(np.where(freqs > 0, freqs * np.log2(safe), 0.0), axis=1)
information_content = np.log2(len(letters)) - entropy
y_top = float(np.nanmax(information_content)) * 1.08
letter_color = {ch: SEMANTIC.get(ch, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, ch in enumerate(letters)}

# Letter outlines in a unit box (outer ring, holes), stretched later to each letter's slot;
# a letter without a drawn outline falls back to a solid block
theta = np.radians(np.linspace(40, 350, 60))
arc_out = np.column_stack([0.5 + 0.5 * np.cos(theta), 0.5 + 0.5 * np.sin(theta)])
arc_in = np.column_stack([0.5 + 0.3 * np.cos(theta), 0.5 + 0.36 * np.sin(theta)])[::-1]
bar_g = np.array([[1.0, 0.56], [0.52, 0.56], [0.52, 0.42]])
OUTLINES = {
    "A": (
        np.array([[0, 0], [0.22, 0], [0.29, 0.2], [0.71, 0.2], [0.78, 0], [1, 0], [0.6, 1], [0.4, 1]]),
        [np.array([[0.36, 0.38], [0.64, 0.38], [0.5, 0.78]])],
    ),
    "C": (np.vstack([arc_out, arc_in]), []),
    "G": (np.vstack([arc_out, bar_g, arc_in]), []),
    "T": (np.array([[0, 1], [1, 1], [1, 0.83], [0.6, 0.83], [0.6, 0], [0.4, 0], [0.4, 0.83], [0, 0.83]]), []),
}
BLOCK = (np.array([[0, 0], [1, 0], [1, 1], [0, 1]], dtype=float), [])
outline = {ch: OUTLINES.get(str(ch), BLOCK) for ch in letters}

# One stretched glyph per letter and position, most frequent on top
glyph_xs, glyph_ys, glyph_color, glyph_letter, glyph_pos, glyph_freq, glyph_ic = [], [], [], [], [], [], []
for i, pos in enumerate(positions):
    y_bottom = 0.0
    for idx in np.argsort(freqs[i]):
        height = freqs[i, idx] * information_content[i]
        if not height > y_top * 1e-3:
            continue
        outer, holes = outline[letters[idx]]
        rings = [outer, *holes]
        left = pos - COLUMN_WIDTH / 2
        xs = [[(r[:, 0] * COLUMN_WIDTH + left).tolist() for r in rings]]
        ys = [[(r[:, 1] * height + y_bottom).tolist() for r in rings]]
        glyph_xs.append(xs)
        glyph_ys.append(ys)
        glyph_color.append(letter_color[letters[idx]])
        glyph_letter.append(str(letters[idx]))
        glyph_pos.append(str(pos))
        glyph_freq.append(f"{freqs[i, idx]:.0%}")
        glyph_ic.append(f"{height:.3f}")
        y_bottom += height

# Title — scale fontsize down for the long title (floor 34pt per bokeh prompt)
title_text = "CREB1 Binding Motif · sequence-logo-basic · python · bokeh · anyplot.ai"
title_fontsize = f"{max(34, round(50 * 67 / len(title_text)))}pt"

p = figure(
    width=3200,
    height=1800,
    title=title_text,
    x_axis_label=POSITION,
    y_axis_label=INFO_LABEL,
    toolbar_location=None,
    x_range=Range1d(min(positions) - 0.7, max(positions) + 0.7),
    y_range=Range1d(0, y_top),
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=80,
)

glyph_source = ColumnDataSource(
    data={
        "xs": glyph_xs,
        "ys": glyph_ys,
        "color": glyph_color,
        "base": glyph_letter,
        "pos": glyph_pos,
        "freq": glyph_freq,
        "ic": glyph_ic,
    }
)
glyphs = p.multi_polygons(
    xs="xs", ys="ys", source=glyph_source, fill_color="color", line_color="color", line_width=0.5, fill_alpha=1.0
)
p.add_tools(
    HoverTool(
        renderers=[glyphs],
        tooltips=[(POSITION, "@pos"), (LETTER, "@base"), (FREQUENCY, "@freq"), ("IC contribution", "@ic bits")],
    )
)

# Legend — off-screen dummy glyphs map each letter to its color
legend_items = []
for ch in letters:
    src = ColumnDataSource(data={"x": [-9999], "y": [-9999]})
    r = p.rect(
        x="x", y="y", width=0.01, height=0.01, source=src, fill_color=letter_color[ch], line_color=letter_color[ch]
    )
    legend_items.append(LegendItem(label=str(ch), renderers=[r]))

legend = Legend(
    items=legend_items,
    location="top_right",
    label_text_font_size="34pt",
    label_text_color=INK_SOFT,
    glyph_width=50,
    glyph_height=50,
    spacing=14,
    padding=20,
    margin=20,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.9,
    border_line_color=None,
)
p.add_layout(legend, "right")

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = title_fontsize
p.title.text_font_style = "bold"
p.title.text_color = INK

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK

p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xaxis.ticker = positions
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

# Save interactive HTML (catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome — Selenium 4 auto-resolves driver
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
# Pin the viewport exactly: headless Chrome reserves a phantom title-bar height otherwise
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so no white edge shows through the anti-aliased canvas border
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
