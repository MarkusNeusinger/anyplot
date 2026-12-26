"""anyplot.ai
datamatrix-basic: Basic Data Matrix 2D Barcode
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import os
import sys


# Remove this file's directory from sys.path to avoid circular import with the altair package
if sys.path and os.path.exists(os.path.join(sys.path[0] or ".", "altair.py")):
    sys.path = sys.path[1:]

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Constants: a Data Matrix is black modules on a white tile in both themes
MODULE_ON = "#000000"
MODULE_OFF = "#FFFFFF"

# Columns
COLUMN = "Column"  # role: extra
ROW = "Row"  # role: extra
MODULE = "Module"  # role: extra

# Data: 16×16 ECC 200 symbol (ISO/IEC 16022) for the content, one row per module (1 = black),
# quiet zone included. Replace CONTENT to encode other text (up to 12 codewords fit this size).
CONTENT = "SERIAL:12345678"
SIZE = 16  # modules per side, without the quiet zone
QUIET_ZONE = 1  # modules of blank margin on every side
N_DATA = N_ECC = 12  # data and error-correction codewords of a 16×16 symbol
INNER = SIZE - 2  # data region inside the finder and clock edges

# ASCII encoding: a digit pair is one codeword (130 + value), any other character is its code + 1
codewords, i = [], 0
while i < len(CONTENT):
    pair = CONTENT[i : i + 2]
    if len(pair) == 2 and pair.isdigit():
        codewords.append(130 + int(pair))
        i += 2
    else:
        codewords.append(ord(CONTENT[i]) + 1)
        i += 1
if len(codewords) < N_DATA:
    codewords.append(129)  # pad
while len(codewords) < N_DATA:
    pad = 129 + (149 * (len(codewords) + 1)) % 253 + 1  # randomised 253-state pad
    codewords.append(pad if pad <= 254 else pad - 254)

# Reed-Solomon over GF(256), polynomial 0x12D, generator roots 2^1 .. 2^12
exp, log = [1] * 255, [0] * 256
for k in range(1, 255):
    exp[k] = exp[k - 1] * 2 ^ (0x12D if exp[k - 1] * 2 > 255 else 0)
    log[exp[k]] = k
generator = [1]
for root in range(1, N_ECC + 1):
    scaled = [0] + [exp[(log[g] + root) % 255] if g else 0 for g in generator]
    generator = [a ^ b for a, b in zip(generator + [0], scaled, strict=False)]
remainder = [0] * N_ECC
for word in codewords:
    lead = word ^ remainder[0]
    remainder = remainder[1:] + [0]
    if lead:
        remainder = [
            r ^ (exp[(log[g] + log[lead]) % 255] if g else 0) for r, g in zip(remainder, generator[1:], strict=False)
        ]
codewords += remainder

# Module placement of the standard: diagonal "utah" shape with wraparound, corner cases, fixed lower right
region = np.full((INNER, INNER), -1)
UTAH = [(-2, -2), (-2, -1), (-1, -2), (-1, -1), (-1, 0), (0, -2), (0, -1), (0, 0)]
n = INNER
CORNERS = [
    (n - 1, 0, [(n - 1, 0), (n - 1, 1), (n - 1, 2), (0, n - 2), (0, n - 1), (1, n - 1), (2, n - 1), (3, n - 1)]),
    (n - 3, 0, [(n - 3, 0), (n - 2, 0), (n - 1, 0), (0, n - 4), (0, n - 3), (0, n - 2), (0, n - 1), (1, n - 1)]),
    (n - 3, 0, [(n - 3, 0), (n - 2, 0), (n - 1, 0), (0, n - 2), (0, n - 1), (1, n - 1), (2, n - 1), (3, n - 1)]),
    (n - 1, 0, [(n - 1, 0), (n - 1, n - 1), (0, n - 3), (0, n - 2), (0, n - 1), (1, n - 3), (1, n - 2), (1, n - 1)]),
]


def put(row, col, word, bit):
    if row < 0:  # wrap over the top edge
        row, col = row + n, col + 4 - (n + 4) % 8
    if col < 0:  # wrap over the left edge
        row, col = row + 4 - (n + 4) % 8, col + n
    region[row, col] = codewords[word] >> (7 - bit) & 1


word = 0
row, col = 4, 0
while True:
    corner = None
    if row == n and col == 0:
        corner = CORNERS[0]
    elif row == n - 2 and col == 0 and n % 4:
        corner = CORNERS[1]
    elif row == n - 2 and col == 0 and n % 8 == 4:
        corner = CORNERS[2]
    elif row == n + 4 and col == 2 and n % 8 == 0:
        corner = CORNERS[3]
    if corner:
        for bit, (cr, cc) in enumerate(corner[2]):
            put(cr, cc, word, bit)
        word += 1
    while True:  # sweep up and to the right
        if row < n and col >= 0 and region[row, col] < 0:
            for bit, (dr, dc) in enumerate(UTAH):
                put(row + dr, col + dc, word, bit)
            word += 1
        row, col = row - 2, col + 2
        if row < 0 or col >= n:
            break
    row, col = row + 1, col + 3
    while True:  # sweep down and to the left
        if row >= 0 and col < n and region[row, col] < 0:
            for bit, (dr, dc) in enumerate(UTAH):
                put(row + dr, col + dc, word, bit)
            word += 1
        row, col = row + 2, col - 2
        if row >= n or col < 0:
            break
    row, col = row + 3, col + 1
    if row >= n and col >= n:
        break
if region[n - 1, n - 1] < 0:  # fixed pattern in the lower right corner
    region[n - 1, n - 1] = region[n - 2, n - 2] = 1
    region[n - 1, n - 2] = region[n - 2, n - 1] = 0

grid = np.zeros((SIZE, SIZE), dtype=int)
grid[:, 0] = 1  # finder: solid left edge
grid[-1, :] = 1  # finder: solid bottom edge
grid[0, :] = (np.arange(SIZE) % 2 == 0).astype(int)  # clock: alternating top edge, black at the left
grid[:, -1] = (np.arange(SIZE) % 2 == 1).astype(int)  # clock: alternating right edge, white at the top
grid[-1, -1] = 1
grid[1:-1, 1:-1] = region

symbol = np.pad(grid, QUIET_ZONE, constant_values=0)
rows, cols = np.indices(symbol.shape)
df = pd.DataFrame({COLUMN: cols.ravel(), ROW: rows.ravel(), MODULE: symbol.ravel()})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
title = "datamatrix-basic · python · altair · anyplot.ai"
no_pad = alt.Scale(paddingInner=0, paddingOuter=0)  # modules touch: no sub-pixel gaps

# Square canvas; the title takes TITLE_BAND px of height, so the side padding is widened by the
# same amount to keep the view (the symbol tile) square.
TITLE_BAND = 36
side = 10 + TITLE_BAND // 2

chart = (
    alt.Chart(df)
    .mark_rect(stroke=None)
    .encode(
        x=alt.X(COLUMN.translate(ESCAPE), type="ordinal", axis=None, scale=no_pad),
        y=alt.Y(ROW.translate(ESCAPE), type="ordinal", axis=None, scale=no_pad),
        color=alt.Color(
            MODULE.translate(ESCAPE),
            type="nominal",
            legend=None,
            scale=alt.Scale(domain=[1, 0], range=[MODULE_ON, MODULE_OFF]),
        ),
    )
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding={"left": side, "right": side, "top": 10, "bottom": 10},
        background=PAGE_BG,
        title=alt.Title(
            title,
            subtitle=f"Content: {CONTENT}  ·  {SIZE}×{SIZE} ECC 200  ·  {QUIET_ZONE}-module quiet zone",
            fontSize=16,
            subtitleFontSize=12,
            color=INK,
            subtitleColor=INK_SOFT,
            anchor="middle",
        ),
    )
    .configure_view(fill=MODULE_OFF, strokeWidth=0)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
