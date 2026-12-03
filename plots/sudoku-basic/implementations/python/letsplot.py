""" anyplot.ai
sudoku-basic: Basic Sudoku Grid
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-03
"""

import os

from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_segment,
    geom_text,
    geom_tile,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


LetsPlot.setup_html()

# Imprint palette theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Data: a classic Sudoku puzzle, 0 = empty cell
grid = [
    [5, 3, 0, 0, 7, 0, 0, 0, 0],
    [6, 0, 0, 1, 9, 5, 0, 0, 0],
    [0, 9, 8, 0, 0, 0, 0, 6, 0],
    [8, 0, 0, 0, 6, 0, 0, 0, 3],
    [4, 0, 0, 8, 0, 3, 0, 0, 1],
    [7, 0, 0, 0, 2, 0, 0, 0, 6],
    [0, 6, 0, 0, 0, 0, 2, 8, 0],
    [0, 0, 0, 4, 1, 9, 0, 0, 5],
    [0, 0, 0, 0, 8, 0, 0, 7, 9],
]

# Plot
n = len(grid)
box = round(n**0.5)
rows = [(r, c) for r in range(n) for c in range(n)]

# Cell data with position metadata for tooltips
cells = {
    "x": [c + 0.5 for r, c in rows],
    "y": [n - r - 0.5 for r, c in rows],
    "label": [str(grid[r][c]) if grid[r][c] else "" for r, c in rows],
    "row": [r + 1 for r, c in rows],
    "col": [c + 1 for r, c in rows],
    "box": [(r // box) * box + c // box + 1 for r, c in rows],
    "status": ["given" if grid[r][c] else "empty" for r, c in rows],
}


def lines(positions):
    """Vertical and horizontal full-length segments at the given grid positions."""
    return {
        "x": list(positions) + [0] * len(positions),
        "y": [0] * len(positions) + list(positions),
        "xend": list(positions) + [n] * len(positions),
        "yend": [n] * len(positions) + list(positions),
    }


thin_lines = lines([i for i in range(n + 1) if i % box])
thick_lines = lines(list(range(0, n + 1, box)))

# Tooltips: show cell position and box number on hover (HTML interactivity)
cell_tooltips = layer_tooltips().line("Row @row, Col @col").line("Box @box").line("@status")

plot = (
    ggplot()
    + geom_tile(aes(x="x", y="y"), data=cells, fill=PAGE_BG, color=PAGE_BG, width=1, height=1, tooltips=cell_tooltips)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=thin_lines, color=INK_SOFT, size=0.4)
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=thick_lines, color=INK, size=2.0)
    + geom_text(aes(x="x", y="y", label="label"), data=cells, size=9, color=INK, fontface="bold")
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=[-0.1, n + 0.1], expand=[0, 0])
    + scale_y_continuous(limits=[-0.1, n + 0.1], expand=[0, 0])
    + labs(title="sudoku-basic · python · letsplot · anyplot.ai")
    + theme_void()
    + theme(
        plot_title=element_text(size=16, color=INK, hjust=0.5, face="bold"),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=[40, 40, 40, 40],
    )
)

# One-panel grid paints the whole square canvas in the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save — scale=4 yields 2400×2400 px (canonical square canvas)
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
