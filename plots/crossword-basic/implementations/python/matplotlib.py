""" anyplot.ai
crossword-basic: Crossword Puzzle Grid
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 83/100 | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Monochrome print design: the grid itself looks the same in both themes, only the page and frame flip
CELL_WHITE = "#FFFFFF"
CELL_BLACK = "#1A1A17" if THEME == "light" else "#050503"
CELL_INK = "#1A1A17"  # clue numbers and cell lines on the white cells

# Data: 15x15 crossword pattern, "#" = blocked cell, "." = entry cell
# 180-degree rotationally symmetric, every word at least 3 letters, entry cells form one area
pattern = [
    "...##...#......",
    "...............",
    "...............",
    ".....#...#...##",
    "...#...#...#...",
    "...#...##......",
    "#...#...#......",
    "##...#...#...##",
    "......#...#...#",
    "......##...#...",
    "...#...#...#...",
    "##...#...#.....",
    "...............",
    "...............",
    "......#...##...",
]
grid = np.array([[ch == "#" for ch in line] for line in pattern], dtype=int)
grid_size = len(grid)

# Plot: calculate clue numbers (cells that start an across or down word)
numbers = {}
clue_num = 1

for row in range(grid_size):
    for col in range(grid_size):
        if grid[row, col] == 1:
            continue
        starts_across = (col == 0 or grid[row, col - 1] == 1) and (col < grid_size - 1 and grid[row, col + 1] == 0)
        starts_down = (row == 0 or grid[row - 1, col] == 1) and (row < grid_size - 1 and grid[row + 1, col] == 0)
        if starts_across or starts_down:
            numbers[(row, col)] = clue_num
            clue_num += 1

# Square format (2400x2400 px) suits the 1:1 crossword grid
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

cell_size = 1.0

for row in range(grid_size):
    for col in range(grid_size):
        x = col * cell_size
        y = (grid_size - 1 - row) * cell_size  # flip y so row 0 is at top

        face = CELL_BLACK if grid[row, col] == 1 else CELL_WHITE
        rect = Rectangle((x, y), cell_size, cell_size, facecolor=face, edgecolor="#4A4A44", linewidth=0.8)
        ax.add_patch(rect)

        if (row, col) in numbers:
            ax.text(
                x + 0.07,
                y + cell_size - 0.07,
                str(numbers[(row, col)]),
                fontsize=9,
                fontweight="bold",
                color=CELL_INK,
                ha="left",
                va="top",
            )

# Outer border frame around the full grid
border = Rectangle(
    (0, 0), grid_size * cell_size, grid_size * cell_size, fill=False, edgecolor=INK, linewidth=2.5, zorder=10
)
ax.add_patch(border)

# Style
ax.set_xlim(0, grid_size * cell_size)
ax.set_ylim(0, grid_size * cell_size)
ax.set_aspect("equal")
ax.axis("off")
ax.set_title("crossword-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=20)

plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
