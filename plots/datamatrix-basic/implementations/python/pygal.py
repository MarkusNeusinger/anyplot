"""anyplot.ai
datamatrix-basic: Basic Data Matrix 2D Barcode
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import os
import sys

import numpy as np


# This file is named pygal.py, which shadows the installed package.
# Temporarily remove the script directory from sys.path so the real package loads.
_script_dir = os.path.dirname(os.path.abspath(__file__))
_removed = [p for p in list(sys.path) if p in ("", ".") or os.path.abspath(p) == _script_dir]
for _p in _removed:
    sys.path.remove(_p)

try:
    import pygal
    from pygal.style import Style
finally:
    for _p in _removed:
        sys.path.insert(0, _p)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
TILE_BG = "#FFFDF6"  # light tile behind the symbol in both themes, for scan contrast

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
QUIET_ZONE = 2  # modules of blank margin around the symbol (the spec asks for at least 1)
# ECC 200 square symbols with one data region: (rows, cols, data codewords, error-correction codewords)
SYMBOL_SIZES = [
    (10, 10, 3, 5),
    (12, 12, 5, 7),
    (14, 14, 8, 10),
    (16, 16, 12, 12),
    (18, 18, 18, 14),
    (20, 20, 22, 18),
    (22, 22, 30, 20),
    (24, 24, 36, 24),
    (26, 26, 44, 28),
]
# Galois field GF(256) log tables, primitive polynomial 0x12D (ISO/IEC 16022)
GF_EXP = [0] * 512
GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    GF_EXP[_i] = _x
    GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x12D
for _i in range(255, 512):
    GF_EXP[_i] = GF_EXP[_i - 255]

# Data: replace this block with your own text, for example CONTENT = "SERIAL:12345678"
# Pharmaceutical serialization: the NDC (National Drug Code) of a drug package
CONTENT = "NDC:0069-0069-20"

# Plot
# ASCII encoding: each character becomes its code point + 1
codewords = [ord(ch) + 1 for ch in CONTENT if ord(ch) < 128]

# Smallest symbol that holds the data
rows, cols, data_cap, ec_count = next((s for s in SYMBOL_SIZES if len(codewords) <= s[2]), SYMBOL_SIZES[-1])

# Pad to capacity: one 129, then the randomised 253-state padding (position is 1-based)
if len(codewords) < data_cap:
    codewords.append(129)
while len(codewords) < data_cap:
    pad = 129 + (149 * (len(codewords) + 1)) % 253 + 1
    codewords.append(pad - 254 if pad > 254 else pad)
codewords = codewords[:data_cap]

# Reed-Solomon check codewords: generator polynomial with roots alpha^1 .. alpha^n
generator = [1]
for i in range(1, ec_count + 1):
    nxt = [0] * (len(generator) + 1)
    for j, g in enumerate(generator):
        nxt[j] ^= g
        if g:
            nxt[j + 1] ^= GF_EXP[GF_LOG[g] + i]
    generator = nxt
remainder = [0] * ec_count
for cw in codewords:
    lead = cw ^ remainder[0]
    remainder = remainder[1:] + [0]
    if lead:
        for j in range(ec_count):
            if generator[j + 1]:
                remainder[j] ^= GF_EXP[GF_LOG[generator[j + 1]] + GF_LOG[lead]]
stream = iter(codewords + remainder)

# Module placement of ISO/IEC 16022 (Annex F) inside the data region, which is 2 modules smaller each way
nrow, ncol = rows - 2, cols - 2
bits = np.full((nrow, ncol), -1)
UTAH = [(-2, -2), (-2, -1), (-1, -2), (-1, -1), (-1, 0), (0, -2), (0, -1), (0, 0)]
CORNERS = [
    [
        (nrow - 1, 0),
        (nrow - 1, 1),
        (nrow - 1, 2),
        (0, ncol - 2),
        (0, ncol - 1),
        (1, ncol - 1),
        (2, ncol - 1),
        (3, ncol - 1),
    ],
    [
        (nrow - 3, 0),
        (nrow - 2, 0),
        (nrow - 1, 0),
        (0, ncol - 4),
        (0, ncol - 3),
        (0, ncol - 2),
        (0, ncol - 1),
        (1, ncol - 1),
    ],
    [
        (nrow - 3, 0),
        (nrow - 2, 0),
        (nrow - 1, 0),
        (0, ncol - 2),
        (0, ncol - 1),
        (1, ncol - 1),
        (2, ncol - 1),
        (3, ncol - 1),
    ],
    [
        (nrow - 1, 0),
        (nrow - 1, ncol - 1),
        (0, ncol - 3),
        (0, ncol - 2),
        (0, ncol - 1),
        (1, ncol - 3),
        (1, ncol - 2),
        (1, ncol - 1),
    ],
]


def place(cells):
    """Write the next codeword, most significant bit first, into 8 modules (wrapping past the edges)."""
    codeword = next(stream, 0)
    for bit, (r, c) in enumerate(cells):
        if r < 0:
            r, c = r + nrow, c + 4 - (nrow + 4) % 8
        if c < 0:
            r, c = r + 4 - (ncol + 4) % 8, c + ncol
        bits[r, c] = codeword >> (7 - bit) & 1


row, col = 4, 0
while True:
    if row == nrow and col == 0:
        place(CORNERS[0])
    if row == nrow - 2 and col == 0 and ncol % 4:
        place(CORNERS[1])
    if row == nrow - 2 and col == 0 and ncol % 8 == 4:
        place(CORNERS[2])
    if row == nrow + 4 and col == 2 and ncol % 8 == 0:
        place(CORNERS[3])
    while True:  # diagonal sweep up and to the right
        if row < nrow and col >= 0 and bits[row, col] < 0:
            place([(row + dr, col + dc) for dr, dc in UTAH])
        row, col = row - 2, col + 2
        if row < 0 or col >= ncol:
            break
    row, col = row + 1, col + 3
    while True:  # diagonal sweep down and to the left
        if row >= 0 and col < ncol and bits[row, col] < 0:
            place([(row + dr, col + dc) for dr, dc in UTAH])
        row, col = row + 2, col - 2
        if row >= nrow or col < 0:
            break
    row, col = row + 3, col + 1
    if row >= nrow and col >= ncol:
        break
if bits[nrow - 1, ncol - 1] < 0:  # fixed pattern when the bit count leaves the corner unused
    bits[nrow - 1, ncol - 1] = bits[nrow - 2, ncol - 2] = 1

# Full symbol: L-shaped finder (left column, bottom row), clock track (top row, right column), data inside
modules = np.zeros((rows, cols), dtype=bool)
modules[1:-1, 1:-1] = bits == 1
modules[0, :] = np.arange(cols) % 2 == 0
modules[:, -1] = (rows - 1 - np.arange(rows)) % 2 == 0
modules[:, 0] = True
modules[-1, :] = True

# Captions below the symbol, derived from the encoded symbol
caption = f"Encoded: {CONTENT}"
caption_detail = (
    f"Matrix: {rows} × {cols} | ECC 200 | {ec_count} of {data_cap + ec_count} codewords for error correction"
)


# Dark modules as horizontal runs, one line piece per run: pygal draws each run as a thick line
CELL = 88  # whole-pixel module size in the saved PNG, so adjacent modules meet without seams
total = max(rows, cols) + 2 * QUIET_ZONE
runs = []
for r in range(rows):
    c = 0
    while c < cols:
        if not modules[r, c]:
            c += 1
            continue
        start = c
        while c < cols and modules[r, c]:
            c += 1
        y = total - (r + QUIET_ZONE + 0.5)  # row 0 at the top
        runs += [(start + QUIET_ZONE, y), (c + QUIET_ZONE, y), None]
runs = runs[:-1]

# Style
SYMBOL_INK = "#1A1A17"  # the symbol stays black on its light tile in both themes, for scan contrast
custom_style = Style(
    background=PAGE_BG,
    plot_background=TILE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    colors=(SYMBOL_INK,),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=36,
    value_font_size=36,
    opacity="1",
    stroke_opacity="1",
    stroke_width=CELL,
)

side = total * CELL
margin_side = (2400 - side) // 2
chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="datamatrix-basic · python · pygal · anyplot.ai",
    x_title=caption,
    show_legend=True,
    legend_at_bottom=True,
    margin_left=margin_side,
    margin_right=margin_side,
    margin_top=60,
    margin_bottom=206,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(0, total),
    range=(0, total),
    allow_interruptions=True,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.legends .legend rect { stroke-width: 2px !important; }",
        "inline:.series .line { stroke-linecap: butt; shape-rendering: crispEdges; }",
        f"inline:.plot .background {{ stroke: {INK_SOFT}; stroke-width: 2px; }}",
    ],
)
chart.add(
    caption_detail,
    [{"value": p, "node": {"r": CELL // 2, "opacity": 0}} if p is not None else None for p in runs],
    stroke_style={"linecap": "butt"},
    show_dots=True,
    formatter=lambda p: f"{caption} ({rows} × {cols} Data Matrix)",
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
