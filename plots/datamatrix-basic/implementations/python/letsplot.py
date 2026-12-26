"""anyplot.ai
datamatrix-basic: Basic Data Matrix 2D Barcode
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_tile,
    gggrid,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_fill_manual,
    theme,
    theme_void,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Constants
CONTENT = "MED-SN:A7B2C9D1"  # 15 characters: 15 data codewords in ASCII mode (character + 1)
SIZE = 18  # modules per side; the 18x18 ECC 200 symbol holds 18 data + 14 error-correction codewords
N_DATA, N_ECC = 18, 14
QUIET_ZONE = 1  # modules of blank border

# role: x position of the module (column)
X = "x"
# role: y position of the module (row, counted from the bottom)
Y = "y"
# role: 1 for a black module, 0 for a white one
VALUE = "value"
# role: structural region of the symbol, shown in the tooltip
REGION = "region"

# Data
# Data codewords (ISO/IEC 16022 ASCII mode), then the padding: 129 and the randomized pads
codewords = [ord(ch) + 1 for ch in CONTENT]
codewords.append(129)
while len(codewords) < N_DATA:
    pad = 129 + (149 * (len(codewords) + 1)) % 253 + 1
    codewords.append(pad - 254 if pad > 254 else pad)

# Reed-Solomon over GF(256) with the polynomial 0x12D, generator roots 2^1 .. 2^N_ECC
exp, log = [0] * 510, [0] * 256
v = 1
for i in range(255):
    exp[i], log[v] = v, i
    v <<= 1
    if v > 255:
        v ^= 0x12D
for i in range(255, 510):
    exp[i] = exp[i - 255]
generator = [1]
for root in range(1, N_ECC + 1):
    nxt = [0] * (len(generator) + 1)
    for k, coef in enumerate(generator):
        nxt[k] ^= coef
        if coef:
            nxt[k + 1] ^= exp[log[coef] + root]
    generator = nxt
remainder = [0] * N_ECC
for cw in codewords:
    lead = cw ^ remainder[0]
    remainder = remainder[1:] + [0]
    if lead:
        for k in range(N_ECC):
            remainder[k] ^= exp[log[lead] + log[generator[k + 1]]]
codewords += remainder

# Module placement (ISO/IEC 16022 Annex F): diagonal "utah" shapes with wraparound
n = SIZE - 2
grid = np.full((n, n), -1)


def put(row, col, cw, bit):
    if row < 0:
        row, col = row + n, col + 4 - ((n + 4) % 8)
    if col < 0:
        row, col = row + 4 - ((n + 4) % 8), col + n
    grid[row, col] = (codewords[cw] >> (8 - bit)) & 1


def utah(row, col, cw):
    for bit, (dr, dc) in enumerate([(-2, -2), (-2, -1), (-1, -2), (-1, -1), (-1, 0), (0, -2), (0, -1), (0, 0)], 1):
        put(row + dr, col + dc, cw, bit)


def corner(cw, cells):
    for bit, (row, col) in enumerate(cells, 1):
        put(row, col, cw, bit)


corners = {
    1: [(n - 1, 0), (n - 1, 1), (n - 1, 2), (0, n - 2), (0, n - 1), (1, n - 1), (2, n - 1), (3, n - 1)],
    2: [(n - 3, 0), (n - 2, 0), (n - 1, 0), (0, n - 4), (0, n - 3), (0, n - 2), (0, n - 1), (1, n - 1)],
    3: [(n - 3, 0), (n - 2, 0), (n - 1, 0), (0, n - 2), (0, n - 1), (1, n - 1), (2, n - 1), (3, n - 1)],
    4: [(n - 1, 0), (n - 1, n - 1), (0, n - 3), (0, n - 2), (0, n - 1), (1, n - 3), (1, n - 2), (1, n - 1)],
}
cw, row, col = 0, 4, 0
while True:
    if row == n and col == 0:
        corner(cw, corners[1])
        cw += 1
    if row == n - 2 and col == 0 and n % 4:
        corner(cw, corners[2])
        cw += 1
    if row == n - 2 and col == 0 and n % 8 == 4:
        corner(cw, corners[3])
        cw += 1
    if row == n + 4 and col == 2 and n % 8 == 0:
        corner(cw, corners[4])
        cw += 1
    while True:  # up and to the right
        if row < n and col >= 0 and grid[row, col] == -1:
            utah(row, col, cw)
            cw += 1
        row, col = row - 2, col + 2
        if row < 0 or col >= n:
            break
    row, col = row + 1, col + 3
    while True:  # down and to the left
        if row >= 0 and col < n and grid[row, col] == -1:
            utah(row, col, cw)
            cw += 1
        row, col = row + 2, col - 2
        if row >= n or col < 0:
            break
    row, col = row + 3, col + 1
    if row >= n and col >= n:
        break

# Finder L (left column and bottom row), clock pattern (top row and right column)
matrix = np.zeros((SIZE, SIZE), dtype=int)
matrix[1:-1, 1:-1] = grid
matrix[:, 0] = 1
matrix[-1, :] = 1
clock = np.arange(SIZE) % 2 == 0  # black at the finder corners, alternating from there
matrix[0, :] = clock
matrix[:, -1] = clock[::-1]

full = np.pad(matrix, QUIET_ZONE)
rows = []
for i in range(full.shape[0]):
    for j in range(full.shape[1]):
        qi, qj = i - QUIET_ZONE, j - QUIET_ZONE
        if not (0 <= qi < SIZE and 0 <= qj < SIZE):
            region = "Quiet Zone"
        elif qj == 0 or qi == SIZE - 1:
            region = "Finder Pattern (L-shape)"
        elif qi == 0 or qj == SIZE - 1:
            region = "Timing Pattern (alternating)"
        else:
            region = "Data Region (ECC 200)"
        rows.append({X: j, Y: full.shape[0] - 1 - i, VALUE: int(full[i, j]), REGION: region})

df = pd.DataFrame(rows)

# Plot
modules = df[X].max() + 1 - 2 * QUIET_ZONE
tooltips = layer_tooltips().line(f"@{REGION}").line(f"Encoded: {CONTENT}")

plot = (
    ggplot(df, aes(x=X, y=Y, fill=VALUE))
    + geom_tile(tooltips=tooltips)
    + scale_fill_manual(values=["#FFFFFF", "#000000"])
    + coord_fixed()
    + labs(
        title="datamatrix-basic · python · letsplot · anyplot.ai",
        subtitle=f"Encoded: {CONTENT}  ·  {modules}×{modules} ECC 200  ·  ISO/IEC 16022",
    )
    + theme_void()
    + theme(
        plot_title=element_text(size=16, face="bold", hjust=0.5, color=INK),
        plot_subtitle=element_text(size=12, hjust=0.5, color=INK_SOFT),
        legend_position="none",
    )
)

# The one-panel grid paints the whole square canvas in the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
