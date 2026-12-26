"""anyplot.ai
barcode-ean13: EAN-13 Barcode
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os
import sys
from itertools import groupby


# Prevent this file (plotly.py) from shadowing the installed plotly package
sys.path = [p for p in sys.path if p not in ("", os.path.dirname(os.path.abspath(__file__)))]

import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
# The symbol sits on a light tile with near-black bars in both themes, so a barcode reader returns the number
TILE_BG = "#FAF8F1"
BAR = "#1A1A17"
BAR_SOFT = "#4A4A44"

# Constants: the EAN-13 standard, true for any code
L_CODES = ["0001101", "0011001", "0010011", "0111101", "0100011", "0110001", "0101111", "0111011", "0110111", "0001011"]
G_CODES = ["0100111", "0110011", "0011011", "0100001", "0011101", "0111001", "0000101", "0010001", "0001001", "0010111"]
R_CODES = ["1110010", "1100110", "1101100", "1000010", "1011100", "1001110", "1010000", "1000100", "1001000", "1110100"]
# The first digit selects the L/G parity of the six left digits
PARITY = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG", "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"]
START_GUARD = "101"
CENTER_GUARD = "01010"
END_GUARD = "101"
QUIET_LEFT = 11  # minimum quiet zone on the left, in modules
QUIET_RIGHT = 7  # minimum quiet zone on the right, in modules

# Data: replace with your own 12 or 13 digit code (the check digit is added to a 12 digit code)
EAN_CODE = "4006381333931"  # German product

# Plot: encode the code into modules, then draw the bars as one bar trace
code = EAN_CODE
if len(code) == 12:
    weighted = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(code))
    code += str((10 - weighted % 10) % 10)

parity = PARITY[int(code[0])]
left = "".join((L_CODES if p == "L" else G_CODES)[int(d)] for p, d in zip(parity, code[1:7], strict=True))
right = "".join(R_CODES[int(d)] for d in code[7:])
pattern = START_GUARD + left + CENTER_GUARD + right + END_GUARD

# Module index ranges of the three guards
center_start = len(START_GUARD) + len(left)
guards = (
    set(range(len(START_GUARD)))
    | set(range(center_start, center_start + len(CENTER_GUARD)))
    | set(range(len(pattern) - len(END_GUARD), len(pattern)))
)

module = 3  # width of one module in plot units
bar_top = 200
bar_bottom = 0
guard_bottom = -30  # guard bars reach down between the digit groups
quiet = QUIET_LEFT * module
total_width = quiet + len(pattern) * module + QUIET_RIGHT * module
tile_pad = 14  # tile margin around the symbol's text, in plot units
tile_bottom = -100

# One bar per run of consecutive 1-modules; guards never touch digit bars
runs = [[m[0] for m in run] for is_bar, run in groupby(enumerate(pattern), key=lambda m: m[1] == "1") if is_bar]
bar_centre = [quiet + (r[0] + len(r) / 2) * module for r in runs]
bar_width = [len(r) * module for r in runs]
bar_base = [guard_bottom if r[0] in guards else bar_bottom for r in runs]
bar_modules = [f"{len(r)} module{'s' if len(r) > 1 else ''}" for r in runs]

# Human-readable digits: the first outside the left guard, six under each half
digit_y = -48
digit_width = 7 * module
left_start = quiet + len(START_GUARD) * module
right_start = quiet + (center_start + len(CENTER_GUARD)) * module
first_x = quiet - 4 * module
digit_xs = (
    [first_x]
    + [left_start + (i + 0.5) * digit_width for i in range(6)]
    + [right_start + (i + 0.5) * digit_width for i in range(6)]
)

# Segment labels: country prefix, manufacturer, product, check digit
segment_y = -80
segments = [
    ((digit_xs[0] + digit_xs[2]) / 2, "Country"),
    (left_start + 4.0 * digit_width, "Manufacturer"),
    (right_start + 2.5 * digit_width, "Product"),
    (right_start + 5.5 * digit_width, "Check"),
]

fig = go.Figure()
fig.add_shape(
    type="rect",
    x0=0,
    x1=total_width,
    y0=tile_bottom,
    y1=bar_top + tile_pad,
    fillcolor=TILE_BG,
    line={"width": 0},
    layer="below",
)
fig.add_trace(
    go.Bar(
        x=bar_centre,
        y=[bar_top] * len(runs),
        base=bar_base,
        width=bar_width,
        marker={"color": BAR, "line": {"width": 0}},
        customdata=bar_modules,
        hovertemplate="%{customdata}<extra></extra>",
    )
)
fig.add_trace(
    go.Scatter(
        x=digit_xs,
        y=[digit_y] * len(digit_xs),
        mode="text",
        text=list(code),
        textfont={"size": 22, "family": "monospace", "color": BAR},
        hoverinfo="skip",
    )
)
fig.add_trace(
    go.Scatter(
        x=[x for x, _ in segments],
        y=[segment_y] * len(segments),
        mode="text",
        text=[label for _, label in segments],
        textfont={"size": 14, "color": BAR_SOFT},
        hoverinfo="skip",
    )
)

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": "barcode-ean13 · python · plotly · anyplot.ai",
        "font": {"size": 20, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={"visible": False, "range": [-tile_pad, total_width + tile_pad]},
    yaxis={"visible": False, "range": [tile_bottom - tile_pad, bar_top + tile_pad + 12]},
    plot_bgcolor=PAGE_BG,
    paper_bgcolor=PAGE_BG,
    margin={"l": 40, "r": 40, "t": 60, "b": 30},
    width=800,
    height=450,
    showlegend=False,
    bargap=0,
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
