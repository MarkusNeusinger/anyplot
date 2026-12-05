""" anyplot.ai
sudoku-basic: Basic Sudoku Grid
Library: pygal 3.1.3 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-05
"""

import os
import sys


# Drop script dir from sys.path so `import pygal` resolves to the library, not this file
sys.path[:] = [p for p in sys.path if p not in ("", ".", os.path.dirname(os.path.abspath(__file__)))]

import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Constants
BOX = 3  # a 3×3 box: thick lines every third cell

# Data: classic Sudoku puzzle (0 = empty cell)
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

# Plot: the board is a StackedBar — one series per row, one unit-high cell per column,
# the given printed as the cell's value and the 3×3 box tint as the cell's own color
n = len(grid)
CANVAS = 2400
TITLE_BAND = 76  # height pygal reserves for the 66 px title
MARGIN_TOP = 40
MARGIN_BOTTOM = 110
plot_size = CANVAS - MARGIN_TOP - TITLE_BAND - MARGIN_BOTTOM
margin_side = (CANVAS - plot_size) / 2  # a square plot area gives square cells
cell_font_size = int(plot_size / n * 0.55)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(INK,) * n,  # monochrome: every given in ink
    value_colors=(INK,) * n,
    opacity="1",
    opacity_hover="0.85",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    stroke_width="2",
    stroke_width_hover="2",
    title_font_size=66,
    value_font_size=cell_font_size,
    tooltip_font_size=44,
    font_family="DejaVu Sans, Arial, sans-serif",
)

chart = pygal.StackedBar(
    width=CANVAS,
    height=CANVAS,
    style=custom_style,
    title="sudoku-basic · python · pygal · anyplot.ai",
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    range=(0, n),
    print_values=True,
    css=["file://style.css", "file://graph.css", "inline:.text-overlay .value { font-weight: bold; }"],
    margin_top=MARGIN_TOP,
    margin_bottom=MARGIN_BOTTOM,
    margin_left=margin_side,
    margin_right=margin_side,
)
chart._series_margin = 0  # cells touch, so the cell outlines form the thin grid lines

# pygal stacks the first series at the bottom: add the rows bottom-up so row 0 sits on top
for row in reversed(range(n)):
    chart.add(
        f"Row {row + 1}",
        [
            {
                "value": 1,
                "style": f"fill: {ELEVATED_BG if (row // BOX + col // BOX) % 2 == 0 else PAGE_BG}; stroke: {INK_SOFT}",
                "formatter": lambda _, d=digit: str(d) if d else "",
                "label": f"Row {row + 1}, column {col + 1}",
            }
            for col, digit in enumerate(grid[row])
        ],
    )


# Thick 3×3 box lines and the outer border: a frame laid over the cells pygal drew
def add_box_frame(root):
    cells = [r for r in root.iter("rect") if "reactive" in r.get("class", "")]
    overlay = next(g for g in root.iter("g") if g.get("class") == "plot overlay")
    left = min(float(r.get("x")) for r in cells)
    top = min(float(r.get("y")) for r in cells)
    right = max(float(r.get("x")) + float(r.get("width")) for r in cells)
    bottom = max(float(r.get("y")) + float(r.get("height")) for r in cells)
    frame = overlay.makeelement("g", {"stroke": INK, "fill": "none", "stroke-linecap": "square"})
    for k in range(BOX, n, BOX):
        x = left + (right - left) * k / n
        y = top + (bottom - top) * k / n
        frame.append(frame.makeelement("line", {"x1": str(x), "y1": str(top), "x2": str(x), "y2": str(bottom)}))
        frame.append(frame.makeelement("line", {"x1": str(left), "y1": str(y), "x2": str(right), "y2": str(y)}))
    for line in frame:
        line.set("stroke-width", "10")
    border = {"x": left, "y": top, "width": right - left, "height": bottom - top, "stroke-width": 16}
    frame.append(frame.makeelement("rect", {k: str(v) for k, v in border.items()}))
    overlay.append(frame)
    return root


chart.add_xml_filter(add_box_frame)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
