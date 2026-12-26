""" anyplot.ai
datamatrix-basic: Basic Data Matrix 2D Barcode
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 82/100 | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# Barcode modules stay black on white in both themes (scanner contrast)
MODULE_OFF = "#FFFFFF"
MODULE_ON = "#000000"

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": MODULE_OFF,
        "axes.edgecolor": INK_SOFT,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
    },
)

# Column constants
CONTENT = "content"  # role: content
SIZE = "size"  # role: size

# Data: the symbol to draw, a Data Matrix (ISO/IEC 16022 ECC 200); the size is a minimum, the content may need more
df = pd.DataFrame({CONTENT: ["ANYPLOT"], SIZE: ["14x14"]})

# Codewords: ASCII value + 1 per character, then pad codewords (the first is 129, the rest are scrambled)
text = df[CONTENT].iloc[0]
data_words = [ord(ch) + 1 for ch in text]

# Square symbols with one data region: side -> (data codewords, error-correction codewords)
capacity = {
    10: (3, 5),
    12: (5, 7),
    14: (8, 10),
    16: (12, 12),
    18: (18, 14),
    20: (22, 18),
    22: (30, 20),
    24: (36, 24),
    26: (44, 28),
}
wanted = int(df[SIZE].iloc[0].split("x")[0])
side = next(s for s in capacity if s >= wanted and capacity[s][0] >= len(data_words))
n_data, n_ecc = capacity[side]
while len(data_words) < n_data:
    pos = len(data_words) + 1
    scrambled = 129 + (149 * pos) % 253 + 1
    data_words.append(129 if len(data_words) == len(text) else scrambled - 254 * (scrambled > 254))

# Reed-Solomon check codewords over GF(256), polynomial 0x12D, generator roots 2^1 .. 2^n_ecc
gf_exp = np.zeros(512, dtype=int)
gf_log = np.zeros(256, dtype=int)
x = 1
for i in range(255):
    gf_exp[i] = x
    gf_log[x] = i
    x <<= 1
    if x > 255:
        x ^= 0x12D
gf_exp[255:510] = gf_exp[:255]
generator = [1]
for i in range(1, n_ecc + 1):
    nxt = generator + [0]
    for j, coef in enumerate(generator):
        if coef:
            nxt[j + 1] ^= gf_exp[gf_log[coef] + i]
    generator = nxt
remainder = [0] * n_ecc
for word in data_words:
    lead = word ^ remainder[0]
    remainder = remainder[1:] + [0]
    if lead:
        for j in range(n_ecc):
            remainder[j] ^= gf_exp[gf_log[lead] + gf_log[generator[j + 1]]]
codewords = data_words + remainder

# Module placement in the data region (ISO/IEC 16022 Annex F): bits of each codeword, most significant first
region = side - 2
bits = -np.ones((region, region), dtype=int)


def put(row, col, pos, bit):
    """Set one bit of codeword pos, wrapping a module that falls off the region as the standard says."""
    if row < 0:
        row, col = row + region, col + 4 - (region + 4) % 8
    if col < 0:
        row, col = row + 4 - (region + 4) % 8, col + region
    bits[row, col] = (codewords[pos] >> (8 - bit)) & 1


utah = [(-2, -2), (-2, -1), (-1, -2), (-1, -1), (-1, 0), (0, -2), (0, -1), (0, 0)]
corner_1 = [
    (region - 1, 0),
    (region - 1, 1),
    (region - 1, 2),
    (0, region - 2),
    (0, region - 1),
    (1, region - 1),
    (2, region - 1),
    (3, region - 1),
]
row, col, pos = 4, 0, 0
while row < region or col < region:
    if row == region and col == 0:
        for bit, (r, c) in enumerate(corner_1, start=1):
            put(r, c, pos, bit)
        pos += 1
    while row >= 0 and col < region:
        if row < region and col >= 0 and bits[row, col] < 0:
            for bit, (dr, dc) in enumerate(utah, start=1):
                put(row + dr, col + dc, pos, bit)
            pos += 1
        row, col = row - 2, col + 2
    row, col = row + 1, col + 3
    while row < region and col >= 0:
        if row >= 0 and col < region and bits[row, col] < 0:
            for bit, (dr, dc) in enumerate(utah, start=1):
                put(row + dr, col + dc, pos, bit)
            pos += 1
        row, col = row + 2, col - 2
    row, col = row + 3, col + 1
if bits[-1, -1] < 0:  # unused corner: the standard's fixed pattern
    bits[-1, -1] = bits[-2, -2] = 1
    bits[-1, -2] = bits[-2, -1] = 0

# Plot: square canvas, 2400x2400 px
n_rows = n_cols = side
grid = np.zeros((n_rows, n_cols), dtype=int)
grid[0, :] = (np.arange(n_cols) + 1) % 2  # clock pattern along the top, black at the left corner
grid[:, -1] = np.arange(n_rows) % 2  # clock pattern along the right, white at the top corner
grid[:, 0] = 1  # L-shaped finder: solid left column, up to the top left corner
grid[-1, :] = 1  # L-shaped finder: solid bottom row
grid[1:-1, 1:-1] = bits

fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)

sns.heatmap(
    grid,
    cmap=[MODULE_OFF, MODULE_ON],
    vmin=0,
    vmax=1,
    cbar=False,
    square=True,
    linewidths=0,
    xticklabels=False,
    yticklabels=False,
    ax=ax,
)

# Quiet zone: one blank white module on every side (ISO/IEC 16022)
ax.set_xlim(-1, n_cols + 1)
ax.set_ylim(n_rows + 1, -1)

ax.set_title("datamatrix-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=12)
ax.set_xlabel(
    f"Encoded: '{df[CONTENT].iloc[0]}' · ISO/IEC 16022 ECC 200 · {n_rows}×{n_cols}", fontsize=10, color=INK_SOFT
)
ax.set_ylabel("")
for spine in ax.spines.values():
    spine.set_visible(False)

fig.subplots_adjust(left=0.08, right=0.92, top=0.93, bottom=0.1)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
