"""anyplot.ai
datamatrix-basic: Basic Data Matrix 2D Barcode
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os
import sys


# Work around filename shadowing the plotnine library
sys.path.pop(0)
import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_tile,
    ggplot,
    labs,
    scale_fill_manual,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Constants
QUIET_ZONE = 2  # blank modules around the symbol (the spec asks for at least 1)
DARK, LIGHT = "#000000", "#FFFFFF"  # barcode modules stay black on white in both themes
X, Y, MODULE = "column", "row", "module"  # columns of the tile table


def gf_mul(a, b):
    """Multiply in GF(256) with the Data Matrix polynomial 0x12D."""
    out = 0
    while b:
        out ^= a * (b & 1)
        a = (a << 1) ^ (0x12D if a & 0x80 else 0)
        b >>= 1
    return out


# Data: ISO/IEC 16022 ECC 200 encoding of CONTENT; change CONTENT to encode your own text
CONTENT = "PT-0482-7316"
N = 12  # data region side of the 14x14 symbol (8 data + 10 error-correction codewords)
N_ECC = 10

# ASCII mode: a digit pair is one codeword (130 + value), any other character is ASCII + 1
codewords, i = [], 0
while i < len(CONTENT):
    if CONTENT[i : i + 2].isdigit():
        codewords.append(130 + int(CONTENT[i : i + 2]))
        i += 2
    else:
        codewords.append(ord(CONTENT[i]) + 1)
        i += 1

# Reed-Solomon over GF(256): generator polynomial with roots 2^1 .. 2^N_ECC
generator, root = [1], 1
for _ in range(N_ECC):
    root = gf_mul(root, 2)
    generator = [a ^ gf_mul(b, root) for a, b in zip(generator + [0], [0] + generator, strict=True)]
remainder = [0] * N_ECC
for cw in codewords:
    lead = cw ^ remainder[0]
    remainder = [r ^ gf_mul(lead, g) for r, g in zip(remainder[1:] + [0], generator[1:], strict=True)]
codewords += remainder

# Module placement of the standard (diagonal "utah" walk with wraparound and corner case)
UTAH = [(-2, -2), (-2, -1), (-1, -2), (-1, -1), (-1, 0), (0, -2), (0, -1), (0, 0)]
CORNER = [(N - 1, 0), (N - 1, 1), (N - 1, 2), (0, N - 2), (0, N - 1), (1, N - 1), (2, N - 1), (3, N - 1)]
placed = np.full((N, N), -1)  # bit of the codeword stream, -1 while unplaced


def put(row, col, cw_index, bit):
    if row < 0:
        row, col = row + N, col + 4 - (N + 4) % 8
    if col < 0:
        row, col = row + 4 - (N + 4) % 8, col + N
    placed[row, col] = (codewords[cw_index] >> (8 - bit)) & 1


cw_index, row, col = 0, 4, 0
while row < N or col < N:
    if row == N and col == 0:  # corner case of the placement walk
        for bit, (r, c) in enumerate(CORNER, 1):
            put(r, c, cw_index, bit)
        cw_index += 1
    while row >= 0 and col < N:
        if row < N and col >= 0 and placed[row, col] < 0:
            for bit, (dr, dc) in enumerate(UTAH, 1):
                put(row + dr, col + dc, cw_index, bit)
            cw_index += 1
        row, col = row - 2, col + 2
    row, col = row + 1, col + 3
    while row < N and col >= 0:
        if row >= 0 and col < N and placed[row, col] < 0:
            for bit, (dr, dc) in enumerate(UTAH, 1):
                put(row + dr, col + dc, cw_index, bit)
            cw_index += 1
        row, col = row + 2, col - 2
    row, col = row + 3, col + 1
if placed[N - 1, N - 1] < 0:  # fixed pattern of the unused lower-right corner
    placed[N - 1, N - 1] = placed[N - 2, N - 2] = 1

# Matrix (1 = black): data region inside the finder (left, bottom) and clock (top, right) edges
size = N + 2
matrix = np.zeros((size, size), dtype=int)
matrix[1:-1, 1:-1] = np.maximum(placed, 0)
matrix[0, :] = 1 - np.arange(size) % 2  # clock pattern along the top edge, black at the left
matrix[:, -1] = 1 - (size - 1 - np.arange(size)) % 2  # clock pattern along the right edge
matrix[:, 0] = 1  # L-shaped finder: solid left edge
matrix[-1, :] = 1  # L-shaped finder: solid bottom edge

# Plot
padded = np.pad(matrix, QUIET_ZONE, constant_values=0)
rows, cols = np.indices(padded.shape)
df = pd.DataFrame(
    {
        X: cols.ravel(),
        Y: (padded.shape[0] - 1 - rows).ravel(),  # flip y so row 0 is on top
        MODULE: np.where(padded.ravel() == 1, "dark", "light"),
    }
)

plot = (
    ggplot(df, aes(x=X, y=Y, fill=MODULE))
    + geom_tile(color=None, size=0)
    + scale_fill_manual(values={"dark": DARK, "light": LIGHT}, limits=["light", "dark"])
    + coord_fixed()
    + labs(
        title="datamatrix-basic · python · plotnine · anyplot.ai",
        subtitle=f"{size}×{size} ECC 200 symbol · {QUIET_ZONE}-module quiet zone",
        caption=f"Encoded: {CONTENT}",
    )
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=12, weight="bold", ha="center", color=INK),
        plot_subtitle=element_text(size=9, ha="center", color=INK_SOFT),
        plot_caption=element_text(size=9, ha="right", color=INK_SOFT),
        panel_background=element_rect(fill=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG),
        plot_margin_top=0.03,  # keep the title's ascenders clear of the canvas edge
        plot_margin_bottom=0.02,  # same for the caption at the bottom edge
        legend_position="none",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
