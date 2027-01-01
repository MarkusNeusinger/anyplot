"""anyplot.ai
chessboard-pieces: Chess Board with Pieces for Position Diagrams
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import importlib
import os
import sys

import pandas as pd


# This file is named pygal.py; strip its directory from sys.path so that
# importlib resolves to the installed package, not this script itself.
_self_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.realpath(p or ".") != _self_dir]

pygal = importlib.import_module("pygal")
Style = importlib.import_module("pygal.style").Style

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
LIGHT_SQUARE = "#E8D5C4"
DARK_SQUARE = "#B5956F"
WHITE_PIECE_COLOR = "#FFFFFF"
BLACK_PIECE_COLOR = "#1A1A17"
# Thin contours keep both piece colors readable on light and dark squares in either theme
WHITE_PIECE_EDGE = "#1A1A17"
BLACK_PIECE_EDGE = "#FFFFFF"
EDGE_WIDTH = 3

IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477")

PIECE_NAMES = {"k": "king", "q": "queen", "r": "rook", "b": "bishop", "n": "knight", "p": "pawn"}
PIECE_UNICODE = {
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

# Columns: set these to your table's column names
SQUARE = "Square"  # role: square
PIECE = "Piece"  # role: piece

# Data: replace this block with your own position, for example df = pd.read_csv("position.csv")
_back_rank = "RNBQKBNR"
_squares = [f"{f}{r}" for r in "12" for f in "abcdefgh"] + [f"{f}{r}" for r in "78" for f in "abcdefgh"]
_codes = list(_back_rank) + ["P"] * 8 + ["p"] * 8 + list(_back_rank.lower())
df = pd.DataFrame({SQUARE: _squares, PIECE: _codes})

# Plot
# One StackedBar series per rank and piece color, every value 1: each bar is one square, colored by the datum.
# The piece glyph is the bar's printed value; white and black pieces sit in separate series so each gets its own ink.
FILES = "abcdefgh"
RANKS = "12345678"
piece_at = dict(zip(df[SQUARE], df[PIECE], strict=True))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    opacity="1",
    opacity_hover="1",
    title_font_size=52,
    label_font_size=40,
    major_label_font_size=40,
    value_font_size=160,
    value_colors=tuple(c for _ in RANKS for c in (WHITE_PIECE_COLOR, BLACK_PIECE_COLOR)),
)

CHART_ID = (
    "chessboard"  # pygal's own stylesheet silences text strokes under the chart id, so the contour rules need it too
)
chart = pygal.StackedBar(
    width=2400,
    height=2400,
    title="chessboard-pieces · python · pygal · anyplot.ai",
    style=custom_style,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    print_values=True,
    print_zeroes=False,
    range=(0, 8),
    margin=60,
    css=[
        "file://style.css",
        "file://graph.css",
        *[
            f"inline:#chart-{CHART_ID} .text-overlay .serie-{2 * i + k} text.value {{ stroke: {edge} !important; "
            f"stroke-width: {EDGE_WIDTH}px !important; "
            "stroke-linejoin: round !important; }"
            for i in range(len(RANKS))
            for k, edge in enumerate((WHITE_PIECE_EDGE, BLACK_PIECE_EDGE))
        ],
    ],
)
chart.uuid = CHART_ID
chart._series_margin = 0  # squares touch: no gap between the files
chart._serie_margin = 0
chart.x_labels = list(FILES)
chart.y_labels = [{"value": i + 0.5, "label": number} for i, number in enumerate(RANKS)]

for rank in RANKS:
    for is_white in (True, False):
        points = []
        for file in FILES:
            square = f"{file}{rank}"
            piece = piece_at.get(square)
            has_piece = piece is not None and piece.isupper() == is_white
            if (piece is not None and not has_piece) or (piece is None and not is_white):
                points.append({"value": 0})
                continue
            dark = (FILES.index(file) + RANKS.index(rank)) % 2 == 0  # a1 dark, h1 light
            name = (
                f"{'White' if is_white else 'Black'} {PIECE_NAMES[piece.lower()]} on {square}" if has_piece else square
            )
            glyph = PIECE_UNICODE[piece.lower()] if has_piece else ""
            points.append(
                {
                    "value": 1,
                    "color": DARK_SQUARE if dark else LIGHT_SQUARE,
                    "label": name,
                    "formatter": lambda _, g=glyph: g,
                }
            )
        chart.add(f"{rank}{'w' if is_white else 'b'}", points)

# Save
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.svg")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
