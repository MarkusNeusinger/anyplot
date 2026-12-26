""" anyplot.ai
datamatrix-basic: Basic Data Matrix 2D Barcode
Library: plotly 7.1.0 | Python 3.14.11
Quality: 83/100 | Updated: 2026-12-26
"""

import os

import numpy as np
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# A printed label: black modules on a light tile in both themes, so a reader can scan either render
TILE = "#FAF8F1"
MODULE = "#1A1A17"

# Constants
QUIET_ZONE = 2  # blank modules around the symbol (the standard asks for at least 1)

# Data: a 16×16 ECC 200 symbol (ISO/IEC 16022) that decodes to `content`.
# 14×14 data region = 12 data codewords + 12 Reed-Solomon codewords, placed by the standard's diagonal scheme.
content = "SERIAL:12345678"
size = 16
region = size - 2

# ASCII encoding: a character is its code + 1, a pair of digits is 130 + value; pad with 129
codewords = []
i = 0
while i < len(content):
    if content[i : i + 2].isdigit():
        codewords.append(130 + int(content[i : i + 2]))
        i += 2
    else:
        codewords.append(ord(content[i]) + 1)
        i += 1
codewords.append(129)

# Reed-Solomon over GF(256) with polynomial 0x12D, generator roots 2^1 .. 2^12
exp_table = [1] * 255
for k in range(1, 255):
    exp_table[k] = exp_table[k - 1] * 2 ^ (0x12D if exp_table[k - 1] * 2 > 255 else 0)
log_table = {v: k for k, v in enumerate(exp_table)}
generator = [1]
for root in range(1, 13):
    shifted = generator + [0]
    scaled = [0] + [exp_table[(log_table[g] + root) % 255] if g else 0 for g in generator]
    generator = [a ^ b for a, b in zip(shifted, scaled, strict=True)]
remainder = [0] * 12
for word in codewords:
    lead = word ^ remainder[0]
    remainder = remainder[1:] + [0]
    if lead:
        remainder = [
            r ^ exp_table[(log_table[g] + log_table[lead]) % 255] if g else r
            for r, g in zip(remainder, generator[1:], strict=True)
        ]
codewords = codewords + remainder

# Diagonal "utah" module placement with wraparound in the 14×14 data region
placed = np.full((region, region), -1)


def put(row, col, word, bit):
    if row < 0:
        row += region
        col += 4 - ((region + 4) % 8)
    if col < 0:
        col += region
        row += 4 - ((region + 4) % 8)
    placed[row, col] = (codewords[word] >> (8 - bit)) & 1


UTAH = [(-2, -2), (-2, -1), (-1, -2), (-1, -1), (-1, 0), (0, -2), (0, -1), (0, 0)]
last = region - 1
CORNER = [  # the four special shapes the standard uses where the diagonal sweep meets a corner
    [(last, 0), (last, 1), (last, 2), (0, last - 1), (0, last), (1, last), (2, last), (3, last)],
    [(last - 2, 0), (last - 1, 0), (last, 0), (0, last - 3), (0, last - 2), (0, last - 1), (0, last), (1, last)],
    [(last - 2, 0), (last - 1, 0), (last, 0), (0, last - 1), (0, last), (1, last), (2, last), (3, last)],
    [(last, 0), (last, last), (0, last - 2), (0, last - 1), (0, last), (1, last - 2), (1, last - 1), (1, last)],
]

word, row, col = 0, 4, 0
while row < region or col < region:
    special = [
        row == region and col == 0,
        row == region - 2 and col == 0 and region % 4 != 0,
        row == region - 2 and col == 0 and region % 8 == 4,
        row == region + 4 and col == 2 and region % 8 == 0,
    ]
    for shape, active in zip(CORNER, special, strict=True):
        if active:
            for bit, (r, c) in enumerate(shape, 1):
                put(r, c, word, bit)
            word += 1
    while row >= 0 and col < region:
        if row < region and col >= 0 and placed[row, col] < 0:
            for bit, (dr, dc) in enumerate(UTAH, 1):
                put(row + dr, col + dc, word, bit)
            word += 1
        row, col = row - 2, col + 2
    row, col = row + 1, col + 3
    while row < region and col >= 0:
        if row >= 0 and col < region and placed[row, col] < 0:
            for bit, (dr, dc) in enumerate(UTAH, 1):
                put(row + dr, col + dc, word, bit)
            word += 1
        row, col = row + 2, col - 2
    row, col = row + 3, col + 1
# Fixed pattern in the lower right corner when the placement leaves it unset
if placed[region - 1, region - 1] < 0:
    placed[region - 1, region - 1] = placed[region - 2, region - 2] = 1
    placed[region - 1, region - 2] = placed[region - 2, region - 1] = 0

# Symbol: L-shaped finder (left column, bottom row), clock pattern (top row, right column), then the data region
matrix = np.zeros((size, size), dtype=int)
matrix[0, :] = (np.arange(size) + 1) % 2
matrix[:, -1] = np.arange(size) % 2
matrix[:, 0] = 1
matrix[-1, :] = 1
matrix[1:-1, 1:-1] = placed

# Cell type labels for interactive hover
cell_type = np.full((size, size), "Data", dtype=object)
cell_type[0, :] = cell_type[:, -1] = "Timing"
cell_type[:, 0] = cell_type[-1, :] = "Finder"

# Plot: the quiet zone is blank tile around the symbol
matrix = np.pad(matrix, QUIET_ZONE, constant_values=0)
cell_type = np.pad(cell_type, QUIET_ZONE, constant_values="Quiet zone")
axis_index = np.arange(matrix.shape[0])

fig = go.Figure()

fig.add_trace(
    go.Heatmap(
        z=matrix,
        x=axis_index,
        y=axis_index,
        customdata=cell_type,
        hovertemplate="<b>%{customdata}</b><extra></extra>",
        colorscale=[[0, TILE], [1, MODULE]],
        showscale=False,
        xgap=0,
        ygap=0,
    )
)

fig.update_layout(
    title={
        "text": "datamatrix-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "showticklabels": False,
        "showgrid": False,
        "zeroline": False,
        "scaleanchor": "y",
        "scaleratio": 1,
        "constrain": "domain",
    },
    yaxis={
        "showticklabels": False,
        "showgrid": False,
        "zeroline": False,
        "constrain": "domain",
        "autorange": "reversed",
    },
    plot_bgcolor=PAGE_BG,
    paper_bgcolor=PAGE_BG,
    autosize=False,
    width=600,
    height=600,
    margin={"l": 80, "r": 80, "t": 100, "b": 80},
)

# Save — square canvas (2400×2400 px) suits the symmetric barcode format
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
