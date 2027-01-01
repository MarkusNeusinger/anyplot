""" anyplot.ai
chessboard-pieces: Chess Board with Pieces for Position Diagrams
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import os
import shutil

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_text,
    geom_tile,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Constants
FILES = "abcdefgh"
RANKS = "12345678"
PIECE_SYMBOLS = {
    "K": "♔",
    "Q": "♕",
    "R": "♖",
    "B": "♗",
    "N": "♘",
    "P": "♙",
    "k": "♚",
    "q": "♛",
    "r": "♜",
    "b": "♝",
    "n": "♞",
    "p": "♟",
}
LIGHT_SQUARE = "#F0D9B5"  # chess-standard board colors, identical in both themes
DARK_SQUARE = "#B58863"
WHITE_BODY = "#FFF4D6"  # cream body of the white pieces, outlined by the hollow glyph drawn beneath it
BLACK_BODY = "#1A1A17"  # solid near-black pieces and the outline of the white ones
PIECE_SIZE = 22
BISHOP = "b"
BISHOP_BODY = 0.95  # the bishop glyph has a heavy head: a slightly smaller cream body keeps its outline thin

# Columns: set these to your table's column names
SQUARE = "square"  # role: square
PIECE = "piece"  # role: piece

# Data: replace this block with your own position, one row per piece
# Opera Game (Morphy vs. Duke of Brunswick and Count Isouard, Paris 1858): final position after 17.Rd8 mate
pieces = {
    "c1": "K",
    "d8": "R",
    "g5": "B",
    "a2": "P",
    "b2": "P",
    "c2": "P",
    "e4": "P",
    "f2": "P",
    "g2": "P",
    "h2": "P",
    "e8": "k",
    "e6": "q",
    "h8": "r",
    "f8": "b",
    "b8": "n",
    "a7": "p",
    "e5": "p",
    "f7": "p",
    "g7": "p",
    "h7": "p",
}
df = pd.DataFrame({SQUARE: list(pieces.keys()), PIECE: list(pieces.values())})

# Plot: board squares and piece positions derive from df and the constants
squares = pd.DataFrame(
    [
        {"file": i + 0.5, "rank": j + 0.5, "shade": "light" if (i + j) % 2 == 1 else "dark"}
        for i in range(len(FILES))
        for j in range(len(RANKS))
    ]
)
placed = pd.DataFrame(
    {
        "file": [FILES.index(sq[0]) + 0.5 for sq in df[SQUARE]],
        "rank": [RANKS.index(sq[1]) + 0.5 for sq in df[SQUARE]],
        "outline": [PIECE_SYMBOLS[p] for p in df[PIECE]],
        "solid": [PIECE_SYMBOLS[p.lower()] for p in df[PIECE]],
        "bishop": [p.lower() == BISHOP for p in df[PIECE]],
        "white": [p.isupper() for p in df[PIECE]],
    }
)
whites = placed[placed["white"]]
whites_bishop = whites[whites["bishop"]]
whites_other = whites[~whites["bishop"]]
blacks = placed[~placed["white"]]
ticks = [i + 0.5 for i in range(len(FILES))]

plot = (
    ggplot()
    + geom_tile(aes(x="file", y="rank", fill="shade"), data=squares, width=1, height=1, color="#8B7355", size=0.25)
    + scale_fill_manual(values={"light": LIGHT_SQUARE, "dark": DARK_SQUARE}, guide="none")
    + geom_text(aes(x="file", y="rank", label="solid"), data=whites_other, size=PIECE_SIZE, color=WHITE_BODY)
    + geom_text(aes(x="file", y="rank", label="outline"), data=whites, size=PIECE_SIZE, color=BLACK_BODY)
    + geom_text(
        aes(x="file", y="rank", label="solid"), data=whites_bishop, size=PIECE_SIZE * BISHOP_BODY, color=WHITE_BODY
    )
    + geom_text(aes(x="file", y="rank", label="solid"), data=blacks, size=PIECE_SIZE, color=BLACK_BODY)
    + scale_x_continuous(breaks=ticks, labels=list(FILES), expand=[0, 0])
    + scale_y_continuous(breaks=ticks, labels=list(RANKS), expand=[0, 0])
    + coord_fixed(ratio=1)
    + labs(title="Opera Game, Paris 1858 · chessboard-pieces · python · letsplot · anyplot.ai")
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(size=11, hjust=0.5, face="bold", color=INK),
        axis_text=element_text(size=9, face="bold", color=INK_SOFT),
        axis_line=element_blank(),
        panel_border=element_blank(),
        plot_margin=20,
    )
)

# The fixed aspect leaves transparent strips: a one-panel grid paints the whole canvas
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save: ggsave writes into lets-plot-images, so move the files out
ggsave(plot, f"plot-{THEME}.png", scale=4)
ggsave(plot, f"plot-{THEME}.html")

if os.path.exists(f"lets-plot-images/plot-{THEME}.png"):
    shutil.move(f"lets-plot-images/plot-{THEME}.png", f"plot-{THEME}.png")
if os.path.exists(f"lets-plot-images/plot-{THEME}.html"):
    shutil.move(f"lets-plot-images/plot-{THEME}.html", f"plot-{THEME}.html")
if os.path.exists("lets-plot-images"):
    shutil.rmtree("lets-plot-images")
