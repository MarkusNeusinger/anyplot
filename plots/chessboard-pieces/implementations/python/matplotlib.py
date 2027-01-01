""" anyplot.ai
chessboard-pieces: Chess Board with Pieces for Position Diagrams
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-01
"""

import os

import matplotlib.patches as patches
import matplotlib.patheffects as path_effects
import matplotlib.pyplot as plt
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Board colors (identical in both themes, as on a physical board)
LIGHT_SQUARE = "#F0D9B5"
DARK_SQUARE = "#B58863"
HIGHLIGHT = "#FFD700"  # tinted square of the final position

# Piece colors (identical in both themes): white is a light body with a thin dark outline
WHITE_BODY = "#FFFFFF"
BLACK_BODY = "#1A1A17"
OUTLINE = "#1A1A17"

# Unicode chess symbols: the solid glyphs (U+265A-265F) for both colors, colored per side
PIECE_SYMBOLS = {"K": "♚", "Q": "♛", "R": "♜", "B": "♝", "N": "♞", "P": "♟"}

# Column constants
SQUARE = "square"  # role: square
PIECE = "piece"  # role: piece

# Constants
TINT_SQUARE = "d5"  # square tinted in the diagram: the knight that delivers the mate

# Data: Légal's mate after 1.e4 e5 2.Nf3 d6 3.Bc4 Bg4 4.Nc3 g6 5.Nxe5 Bxd1 6.Bxf7+ Ke7 7.Nd5#
# Uppercase = White, lowercase = Black
position = {
    "e1": "K",
    "a1": "R",
    "h1": "R",
    "c1": "B",
    "f7": "B",
    "d5": "N",
    "e5": "N",
    "a2": "P",
    "b2": "P",
    "c2": "P",
    "d2": "P",
    "e4": "P",
    "f2": "P",
    "g2": "P",
    "h2": "P",
    "e7": "k",
    "d8": "q",
    "a8": "r",
    "h8": "r",
    "d1": "b",
    "f8": "b",
    "b8": "n",
    "g8": "n",
    "a7": "p",
    "b7": "p",
    "c7": "p",
    "d6": "p",
    "g6": "p",
    "h7": "p",
}
df = pd.DataFrame({SQUARE: list(position.keys()), PIECE: list(position.values())})

# Plot
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

for row in range(8):
    for col in range(8):
        color = LIGHT_SQUARE if (col + row) % 2 == 1 else DARK_SQUARE
        ax.add_patch(patches.Rectangle((col, row), 1, 1, linewidth=0, facecolor=color))

# Tint the named square
tint_col, tint_row = ord(TINT_SQUARE[0]) - ord("a"), int(TINT_SQUARE[1]) - 1
ax.add_patch(patches.Rectangle((tint_col, tint_row), 1, 1, linewidth=0, facecolor=HIGHLIGHT, alpha=0.35, zorder=2))

# Pieces centered on their squares
for square, piece in zip(df[SQUARE], df[PIECE], strict=True):
    col = ord(square[0]) - ord("a")
    row = int(square[1]) - 1
    is_white = piece.isupper()
    ax.text(
        col + 0.5,
        row + 0.5,
        PIECE_SYMBOLS[piece.upper()],
        fontsize=40,
        ha="center",
        va="center",
        fontfamily="DejaVu Sans",
        color=WHITE_BODY if is_white else BLACK_BODY,
        path_effects=[path_effects.withStroke(linewidth=1.4, foreground=OUTLINE)] if is_white else None,
        zorder=3,
    )

# Coordinate labels at the rim: files a-h below, ranks 1-8 left
for i in range(8):
    ax.text(i + 0.5, -0.3, "abcdefgh"[i], fontsize=13, ha="center", va="center", fontweight="bold", color=INK)
    ax.text(-0.3, i + 0.5, "12345678"[i], fontsize=13, ha="center", va="center", fontweight="bold", color=INK)

ax.add_patch(patches.Rectangle((0, 0), 8, 8, linewidth=2, edgecolor=INK_SOFT, facecolor="none", zorder=4))

ax.set_xlim(-0.6, 8.2)
ax.set_ylim(-0.6, 8.2)
ax.set_aspect("equal")
ax.axis("off")

# Title centered over the board (board centre at x=4), no wider than the board
ax.set_title(
    "Légal's Mate · chessboard-pieces · python · matplotlib · anyplot.ai",
    fontsize=9,
    fontweight="medium",
    pad=4,
    color=INK,
    x=4.6 / 8.8,
)

fig.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.01)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
