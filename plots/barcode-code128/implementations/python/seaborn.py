"""anyplot.ai
barcode-code128: Code 128 Barcode
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# The symbol is black bars on a light tile in both themes: light bars on a dark ground are not a Code 128 symbol
TILE_BG = "#FAF8F1"
BAR_INK = "#1A1A17"

# Imprint palette, canonical order, for the structure strip
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233"]

sns.set_theme(
    style="white",
    rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "axes.edgecolor": INK_SOFT, "text.color": INK},
)

# Code 128 bar/space patterns (11 modules each), indexed by symbol value.
# Values 0-94 are subset B printable ASCII (value = ord(char) - 32), 95-102 are DEL and function/shift/code
# switches, 103-105 are Start A/B/C. The stop pattern is kept separately.
CODE128_PATTERNS = [
    "11011001100",
    "11001101100",
    "11001100110",
    "10010011000",
    "10010001100",
    "10001001100",
    "10011001000",
    "10011000100",
    "10001100100",
    "11001001000",
    "11001000100",
    "11000100100",
    "10110011100",
    "10011011100",
    "10011001110",
    "10111001100",
    "10011101100",
    "10011100110",
    "11001110010",
    "11001011100",
    "11001001110",
    "11011100100",
    "11001110100",
    "11101101110",
    "11101001100",
    "11100101100",
    "11100100110",
    "11101100100",
    "11100110100",
    "11100110010",
    "11011011000",
    "11011000110",
    "11000110110",
    "10100011000",
    "10001011000",
    "10001000110",
    "10110001000",
    "10001101000",
    "10001100010",
    "11010001000",
    "11000101000",
    "11000100010",
    "10110111000",
    "10110001110",
    "10001101110",
    "10111011000",
    "10111000110",
    "10001110110",
    "11101110110",
    "11010001110",
    "11000101110",
    "11011101000",
    "11011100010",
    "11011101110",
    "11101011000",
    "11101000110",
    "11100010110",
    "11101101000",
    "11101100010",
    "11100011010",
    "11101111010",
    "11001000010",
    "11110001010",
    "10100110000",
    "10100001100",
    "10010110000",
    "10010000110",
    "10000101100",
    "10000100110",
    "10110010000",
    "10110000100",
    "10011010000",
    "10011000010",
    "10000110100",
    "10000110010",
    "11000010010",
    "11001010000",
    "11110111010",
    "11000010100",
    "10001111010",
    "10100111100",
    "10010111100",
    "10010011110",
    "10111100100",
    "10011110100",
    "10011110010",
    "11110100100",
    "11110010100",
    "11110010010",
    "11011011110",
    "11011110110",
    "11110110110",
    "10101111000",
    "10100011110",
    "10001011110",
    "10111101000",
    "10111100010",
    "11110101000",
    "11110100010",
    "10111011110",
    "10111101110",
    "11101011110",
    "11110101110",
    "11010000100",
    "11010010000",
    "11010011100",
]

START_B = "11010010000"
STOP = "1100011101011"
QUIET = "0" * 10

# Data
content = "LAB-7731-B204"  # hospital specimen tube ID

# Encode using Code 128 subset B with modulo-103 check digit
values = [ord(char) - 32 for char in content]
checksum = 104 + sum(value * (i + 1) for i, value in enumerate(values))
check_value = checksum % 103

barcode_binary = START_B + "".join(CODE128_PATTERNS[v] for v in values) + CODE128_PATTERNS[check_value] + STOP
barcode_with_quiet = QUIET + barcode_binary + QUIET

# Plot: zone boundaries, barcode matrix and annotation strip all derive from the encoded string
n_cols = len(barcode_with_quiet)
q = len(QUIET)
s = len(START_B)
d = len(content) * 11
ck = len(CODE128_PATTERNS[check_value])
st = len(STOP)

# (start, end, fill, label colour, label)
zone_defs = [
    (0, q, INK_SOFT, INK, ""),
    (q, q + s, IMPRINT[0], BAR_INK, "Start"),
    (q + s, q + s + d, IMPRINT[1], BAR_INK, f"Data · {len(content)} chars"),
    (q + s + d, q + s + d + ck, IMPRINT[2], "white", "Check"),
    (q + s + d + ck, q + s + d + ck + st, IMPRINT[3], BAR_INK, "Stop"),
    (n_cols - q, n_cols, INK_SOFT, INK, ""),
]

# Build 2D barcode matrix
barcode_array = np.array([[int(bit) for bit in barcode_with_quiet]])
barcode_data = np.pad(np.repeat(barcode_array, 40, axis=0), ((4, 4), (0, 0)))  # tile margin above and below the bars

# Seaborn-native two-color blend palette as colormap: tile colour for spaces and quiet zones, bar ink for bars
cmap = sns.blend_palette([TILE_BG, BAR_INK], n_colors=256, as_cmap=True)

# Layout: barcode panel + zone annotation strip
fig, (ax, ax_ann) = plt.subplots(
    2, 1, figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG, gridspec_kw={"height_ratios": [6, 1], "hspace": 0.03}
)

# Barcode panel
sns.heatmap(barcode_data, cmap=cmap, cbar=False, xticklabels=False, yticklabels=False, linewidths=0, ax=ax)
sns.despine(ax=ax, left=True, bottom=True, top=True, right=True)
ax.set_title("barcode-code128 · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10)

# Zone annotation strip: structural callouts for each barcode section
ax_ann.set_facecolor(ELEVATED_BG)
ax_ann.set_xlim(0, n_cols)
ax_ann.set_ylim(0, 1)

for x0, x1, color, text_color, label in zone_defs:
    alpha = 0.2 if not label else 1.0
    ax_ann.add_patch(plt.Rectangle((x0, 0), x1 - x0, 1, color=color, alpha=alpha))
    if label:
        ax_ann.text(
            (x0 + x1) / 2, 0.5, label, ha="center", va="center", fontsize=7, color=text_color, fontweight="bold"
        )

sns.despine(ax=ax_ann, left=True, bottom=True, top=True, right=True)
ax_ann.set_xticks([])
ax_ann.set_yticks([])

fig.subplots_adjust(top=0.88, bottom=0.11, left=0.02, right=0.98)
fig.text(
    0.5, 0.04, content, ha="center", va="center", fontsize=10, fontfamily="monospace", fontweight="bold", color=INK
)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
