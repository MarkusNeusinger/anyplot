"""anyplot.ai
sudoku-basic: Basic Sudoku Grid
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-25
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette is not needed: the Sudoku is monochrome (INK on PAGE_BG)

# Columns: set these to your table's column names
ROW = "Row"
COLUMN = "Column"
DIGIT = "Digit"

# Data: replace this block with your own table, one row per given digit
# (row and column counted from 1 at the top left), for example df = pd.read_csv("puzzle.csv")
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
df = pd.DataFrame(
    [
        {ROW: r + 1, COLUMN: c + 1, DIGIT: value}
        for r, line in enumerate(grid)
        for c, value in enumerate(line)
        if value != 0
    ]
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
N = max(df[ROW].max(), df[COLUMN].max())  # grid size (9)
BOX = round(N**0.5)  # box size (3)

# Cell centres (row 1 at the top) plus the tooltip metadata
df_numbers = pd.DataFrame(
    {
        "col": df[COLUMN] - 0.5,
        "row": N - df[ROW] + 0.5,
        DIGIT: df[DIGIT].astype(str),
        ROW: df[ROW],
        COLUMN: df[COLUMN],
        "Box": (df[ROW] - 1) // BOX * BOX + (df[COLUMN] - 1) // BOX + 1,
    }
)

# Alternating box backgrounds: checkerboard pattern for visual depth
df_shaded = pd.DataFrame(
    [
        {"x": bc * BOX, "x2": (bc + 1) * BOX, "y": br * BOX, "y2": (br + 1) * BOX}
        for br in range(BOX)
        for bc in range(BOX)
        if (br + bc) % 2 == 0
    ]
)

# Grid lines: thin for cells, thick for box boundaries
thin_lines = []
thick_lines = []
for i in range(N + 1):
    v_line = {"x": i, "x2": i, "y": 0, "y2": N}
    h_line = {"x": 0, "x2": N, "y": i, "y2": i}
    if i % BOX == 0:
        thick_lines += [v_line, h_line]
    else:
        thin_lines += [v_line, h_line]

df_thin = pd.DataFrame(thin_lines)
df_thick = pd.DataFrame(thick_lines)

# Layer 1: subtle checkerboard shading for 3×3 box regions
box_bg = alt.Chart(df_shaded).mark_rect(color=INK, fillOpacity=0.07).encode(x="x:Q", x2="x2:Q", y="y:Q", y2="y2:Q")

# Layer 2 & 3: thin cell lines, thick box-separator lines
thin_grid = alt.Chart(df_thin).mark_rule(color=INK_SOFT, strokeWidth=1.0).encode(x="x:Q", x2="x2:Q", y="y:Q", y2="y2:Q")

thick_grid = alt.Chart(df_thick).mark_rule(color=INK, strokeWidth=4.5).encode(x="x:Q", x2="x2:Q", y="y:Q", y2="y2:Q")

# Layer 4: numbers with interactive tooltips for the HTML output
numbers = (
    alt.Chart(df_numbers)
    .mark_text(fontSize=40, fontWeight="bold", color=INK)
    .encode(
        x="col:Q",
        y="row:Q",
        text=alt.Text(DIGIT.translate(ESCAPE), type="nominal"),
        tooltip=[
            alt.Tooltip(ROW.translate(ESCAPE), type="quantitative", title=ROW),
            alt.Tooltip(COLUMN.translate(ESCAPE), type="quantitative", title=COLUMN),
            alt.Tooltip(DIGIT.translate(ESCAPE), type="nominal", title=DIGIT),
            alt.Tooltip("Box:Q", title="Box"),
        ],
    )
)

chart = (
    alt.layer(box_bg, thin_grid, thick_grid, numbers)
    .properties(
        width=600,
        height=600,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "sudoku-basic · python · altair · anyplot.ai",
            fontSize=16,
            fontWeight="normal",
            color=INK,
            anchor="middle",
            offset=16,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(grid=False, domain=False, ticks=False, labels=False, title=None)
    .configure_scale(bandPaddingInner=0, bandPaddingOuter=0)
)

# Save — square target 2400×2400
TW, TH = 2400, 2400
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad to exact target dimensions (vl-convert inner-view is smaller than the PNG target)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
_w, _h = _img.size
if _w > TW or _h > TH:
    raise SystemExit(
        f"altair vl-convert produced {_w}×{_h}, exceeds target {TW}×{TH}. "
        f"Shrink chart .properties(width=, height=) values and re-render."
    )
if _w < TW or _h < TH:
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _w) // 2, (TH - _h) // 2))
    _canvas.save(f"plot-{THEME}.png")
