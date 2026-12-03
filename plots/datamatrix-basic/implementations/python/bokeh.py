""" anyplot.ai
datamatrix-basic: Basic Data Matrix 2D Barcode
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-03
"""

import sys


sys.path.pop(0)  # prevent this file from shadowing the installed bokeh package

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette (a Data Matrix is black on white, so only the position-1 brand green is declared)
BRAND = "#009E73"

# Symbol colors: black modules on a white-ish tile in both themes, as a scanner expects
MODULE_INK = "#1A1A17"
TILE_BG = "#FAF8F1"

# Constants
PAGE_MARGIN = 1.5  # page-colored modules between the tile and the frame, so the tile clears the title
QUIET_ZONE = 2  # blank modules around the symbol on every side
DATA_MATRIX_SIZES = [  # (symbol side in modules, data codewords, ECC codewords), ISO/IEC 16022 ECC 200
    (10, 3, 5),
    (12, 5, 7),
    (14, 8, 10),
    (16, 12, 12),
    (18, 18, 14),
    (20, 22, 18),
    (22, 30, 20),
    (24, 36, 24),
    (26, 44, 28),
]

# Column constants
CONTENT = "Content"  # role: content
MODULE_ROW = "Module row"  # role: extra
MODULE_COL = "Module column"  # role: extra
MODULE_X = "Module x"  # role: extra
MODULE_Y = "Module y"  # role: extra
MODULE_TYPE = "Module type"  # role: extra

# Data: replace this block with your own table, for example df = pd.DataFrame({CONTENT: ["https://example.com/p/ABC123"]})
df = pd.DataFrame({CONTENT: ["SERIAL:12345678"]})

# Plot
# Encode the text as an ECC 200 Data Matrix: ASCII + digit pairs, pads, Reed-Solomon codewords, module placement
content = str(df[CONTENT].iloc[0])
codewords = []
pos = 0
while pos < len(content):
    if pos + 1 < len(content) and content[pos : pos + 2].isdigit():
        codewords.append(130 + int(content[pos : pos + 2]))  # two digits in one codeword
        pos += 2
    else:
        codewords.append(ord(content[pos]) + 1)  # ASCII character
        pos += 1

side, n_data, n_ecc = next((s for s in DATA_MATRIX_SIZES if len(codewords) <= s[1]), DATA_MATRIX_SIZES[-1])
n_text = len(codewords)
for k in range(n_text + 1, n_data + 1):  # first pad is 129, later pads are randomised by position
    pad = 129 + (149 * k) % 253 + 1
    codewords.append(129 if k == n_text + 1 else pad - 254 if pad > 254 else pad)

# Reed-Solomon over GF(256), primitive polynomial 0x12D, generator roots alpha^1 .. alpha^n_ecc
gf_exp = [0] * 512
gf_log = [0] * 256
gf_x = 1
for i in range(255):
    gf_exp[i] = gf_x
    gf_log[gf_x] = i
    gf_x <<= 1
    if gf_x >= 256:
        gf_x ^= 0x12D
for i in range(255, 512):
    gf_exp[i] = gf_exp[i - 255]

generator = [1]
for root in range(1, n_ecc + 1):
    nxt = [0] * (len(generator) + 1)
    for j, coef in enumerate(generator):
        nxt[j] ^= coef
        if coef:
            nxt[j + 1] ^= gf_exp[(gf_log[coef] + root) % 255]
    generator = nxt

remainder = codewords + [0] * n_ecc
for i in range(len(codewords)):
    lead = remainder[i]
    if lead:
        for j in range(1, len(generator)):
            if generator[j]:
                remainder[i + j] ^= gf_exp[(gf_log[generator[j]] + gf_log[lead]) % 255]
all_codewords = codewords + remainder[len(codewords) :]

# ECC 200 module placement (ISO/IEC 16022 Annex F) on the data region, which is the symbol minus its border
n_row = n_col = side - 2
corner_cells = {  # four corner patterns: eight (row, col) cells, bit 1 (most significant) first
    1: [
        (n_row - 1, 0),
        (n_row - 1, 1),
        (n_row - 1, 2),
        (0, n_col - 2),
        (0, n_col - 1),
        (1, n_col - 1),
        (2, n_col - 1),
        (3, n_col - 1),
    ],
    2: [
        (n_row - 3, 0),
        (n_row - 2, 0),
        (n_row - 1, 0),
        (0, n_col - 4),
        (0, n_col - 3),
        (0, n_col - 2),
        (0, n_col - 1),
        (1, n_col - 1),
    ],
    3: [
        (n_row - 3, 0),
        (n_row - 2, 0),
        (n_row - 1, 0),
        (0, n_col - 2),
        (0, n_col - 1),
        (1, n_col - 1),
        (2, n_col - 1),
        (3, n_col - 1),
    ],
    4: [
        (n_row - 1, 0),
        (n_row - 1, n_col - 1),
        (0, n_col - 3),
        (0, n_col - 2),
        (0, n_col - 1),
        (1, n_col - 3),
        (1, n_col - 2),
        (1, n_col - 1),
    ],
}
utah_offsets = [(-2, -2), (-2, -1), (-1, -2), (-1, -1), (-1, 0), (0, -2), (0, -1), (0, 0)]
region = np.full((n_row, n_col), -1)


def place_codeword(cells, value):
    """Write the eight bits of one codeword into its cells; cells outside the region wrap to the far edge."""
    for bit, (cell_row, cell_col) in enumerate(cells):
        if cell_row < 0:
            cell_row += n_row
            cell_col += 4 - ((n_row + 4) % 8)
        if cell_col < 0:
            cell_col += n_col
            cell_row += 4 - ((n_col + 4) % 8)
        region[cell_row, cell_col] = (value >> (7 - bit)) & 1


placed = 0
row, col = 4, 0
while row < n_row or col < n_col:
    for corner, wanted in (
        (1, row == n_row and col == 0),
        (2, row == n_row - 2 and col == 0 and n_col % 4 != 0),
        (3, row == n_row - 2 and col == 0 and n_col % 8 == 4),
        (4, row == n_row + 4 and col == 2 and n_col % 8 == 0),
    ):
        if wanted:
            place_codeword(corner_cells[corner], all_codewords[placed])
            placed += 1
    for step_row, step_col in ((-2, 2), (2, -2)):  # diagonal sweeps: up and right, then down and left
        while True:
            inside = (row < n_row and col >= 0) if step_row < 0 else (row >= 0 and col < n_col)
            if inside and region[row, col] == -1:
                place_codeword([(row + dr, col + dc) for dr, dc in utah_offsets], all_codewords[placed])
                placed += 1
            row, col = row + step_row, col + step_col
            if not ((row >= 0 and col < n_col) if step_row < 0 else (row < n_row and col >= 0)):
                break
        row, col = (row + 1, col + 3) if step_row < 0 else (row + 3, col + 1)
if region[n_row - 1, n_col - 1] == -1:  # unfilled lower right corner is a fixed dark/light diagonal
    region[n_row - 1, n_col - 1] = region[n_row - 2, n_col - 2] = 1
    region[n_row - 1, n_col - 2] = region[n_row - 2, n_col - 1] = 0
region = np.where(region == -1, 0, region)

symbol = np.zeros((side, side), dtype=int)  # 1 = dark module
symbol[1:-1, 1:-1] = region
symbol[:, 0] = 1  # L finder: solid left column
symbol[-1, :] = 1  # L finder: solid bottom row
symbol[0, :] = (np.arange(side) % 2 == 0).astype(int)  # clock pattern along the top, dark first
symbol[:, -1] = ((side - 1 - np.arange(side)) % 2 == 0).astype(int)  # clock pattern along the right
dark_rows, dark_cols = np.nonzero(symbol)
dark_modules = pd.DataFrame({MODULE_ROW: dark_rows, MODULE_COL: dark_cols})

n_rows = int(dark_modules[MODULE_ROW].max()) + 1
n_cols = int(dark_modules[MODULE_COL].max()) + 1
tile_w = n_cols + 2 * QUIET_ZONE
tile_h = n_rows + 2 * QUIET_ZONE
is_finder = (dark_modules[MODULE_COL] == 0) | (dark_modules[MODULE_ROW] == n_rows - 1)
is_clock = (dark_modules[MODULE_ROW] == 0) | (dark_modules[MODULE_COL] == n_cols - 1)
dark_modules[MODULE_X] = dark_modules[MODULE_COL] + QUIET_ZONE + 0.5
dark_modules[MODULE_Y] = tile_h - 1 - (dark_modules[MODULE_ROW] + QUIET_ZONE) + 0.5
dark_modules[MODULE_TYPE] = np.where(is_finder, "L finder", np.where(is_clock, "Clock", "Data"))
modules = ColumnDataSource(dark_modules)

# Square canvas; the borders keep the frame square (180 + 180 left and right, 240 + 120 top and bottom)
p = figure(
    width=2400,
    height=2400,
    title="datamatrix-basic · python · bokeh · anyplot.ai",
    x_range=(-PAGE_MARGIN, tile_w + PAGE_MARGIN),
    y_range=(-PAGE_MARGIN, tile_h + PAGE_MARGIN),
    toolbar_location=None,
    min_border_left=180,
    min_border_right=180,
    min_border_top=240,
    min_border_bottom=120,
)
p.rect(x=tile_w / 2, y=tile_h / 2, width=tile_w, height=tile_h, fill_color=TILE_BG, line_color=None)
module_glyphs = p.rect(
    x=MODULE_X,
    y=MODULE_Y,
    width=1,
    height=1,
    source=modules,
    fill_color=MODULE_INK,
    line_color=MODULE_INK,
    line_width=0.5,
)
p.add_tools(
    HoverTool(
        renderers=[module_glyphs],
        tooltips=[("Type", f"@{{{MODULE_TYPE}}}"), ("Row", f"@{{{MODULE_ROW}}}"), ("Column", f"@{{{MODULE_COL}}}")],
    )
)

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.title.text_font_style = "normal"

# Save the interactive HTML, then screenshot it with headless Chrome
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
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Pin the viewport exactly: headless Chrome reserves a phantom title-bar height otherwise
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
