"""anyplot.ai
span-basic: Basic Span Plot (Highlighted Region)
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Created: 2026-12-02
"""

import os
import sys

import numpy as np
import pandas as pd


# Pop script dir so this file (pygal.py) doesn't shadow the installed pygal package
_script_dir = sys.path.pop(0)
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


sys.path.insert(0, _script_dir)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
VERTICAL, HORIZONTAL = "vertical", "horizontal"  # the spec's two span directions

# Semantic colors (style guide's semantic exception): the recession is a negative event
# (Imprint matte red), the risk zone a warning threshold (amber anchor), which frees
# brand green for the primary price line
SPAN_COLORS = {VERTICAL: IMPRINT_PALETTE[4], HORIZONTAL: "#DDCC77"}
PRICE_COLOR = IMPRINT_PALETTE[0]

# Span fill opacity stays within the spec's 0.2-0.3 range on both themes
SPAN_OPACITY = ".3" if THEME == "dark" else ".25"

# Columns: set these to your table's column names
START = "Start"  # role: start
END = "End"  # role: end
DIRECTION = "Direction"  # role: direction
LABEL = "Region"  # role: extra
YEAR = "Year"  # role: extra
PRICE = "Price ($)"  # role: extra

# Data: replace this block with your own tables, for example df = pd.read_csv("spans.csv")
np.random.seed(42)
years = np.arange(2006, 2016, 0.1)
price = 100 + np.cumsum(np.random.randn(len(years)) * 2)
recession = (years >= 2008) & (years < 2010)
price[recession] -= np.linspace(0, 30, recession.sum())
price[years >= 2010] -= 30
price = price + np.abs(price.min()) + 50
spans = pd.DataFrame(
    {
        LABEL: ["Recession Period", "Risk Zone"],
        START: [2008.0, 140.0],
        END: [2009.0, 160.0],
        DIRECTION: [VERTICAL, HORIZONTAL],
    }
)
line = pd.DataFrame({LABEL: "Stock Price", YEAR: years, PRICE: price, DIRECTION: "series"})
df = pd.concat([spans, line], ignore_index=True)

# Plot: reads only df and the constants above
spans = df[df[YEAR].isna()].dropna(subset=[START, END])
series = df[df[YEAR].notna()].dropna(subset=[PRICE])
x_lo, x_hi = series[YEAR].min() - 0.5, series[YEAR].max() + 0.6
y_lo, y_hi = series[PRICE].min() - 20, series[PRICE].max() + 15

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(
        *[SPAN_COLORS.get(d, IMPRINT_PALETTE[(i + 1) % len(IMPRINT_PALETTE)]) for i, d in enumerate(spans[DIRECTION])],
        PRICE_COLOR,
    ),
    opacity=SPAN_OPACITY,
    opacity_hover=".5",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

# pygal's XY chart has no span primitive, so each span is a closed rectangle polygon;
# spacing pads the legend and titles away from the canvas edge; the inline css softens
# pygal's solid axis box lines
chart = pygal.XY(
    style=custom_style,
    width=3200,
    height=1800,
    title="span-basic · python · pygal · anyplot.ai",
    x_title=YEAR,
    y_title=PRICE,
    show_dots=False,
    show_x_guides=False,
    show_y_guides=True,
    range=(y_lo, y_hi),
    xrange=(x_lo, x_hi),
    fill=True,
    stroke=True,
    truncate_legend=-1,
    human_readable=True,
    spacing=28,
    css=("file://style.css", "file://graph.css", "inline:.axis .line { stroke-opacity: .25; }"),
)

# pygal pads the plot area by about 2% of the range on each side, and spans must reach its frame
x_pad, y_pad = 0.021 * (x_hi - x_lo), 0.021 * (y_hi - y_lo)
for _, span in spans.iterrows():
    if span[DIRECTION] == VERTICAL:
        x0, x1, y0, y1 = span[START], span[END], y_lo - y_pad, y_hi + y_pad
    else:
        x0, x1, y0, y1 = x_lo - x_pad, x_hi + x_pad, span[START], span[END]
    chart.add(span[LABEL], [(x0, y0), (x0, y1), (x1, y1), (x1, y0), (x0, y0)])

# Main line: dict format gives each point a formatted tooltip label in the HTML export
points = [
    {"value": (float(x), float(y)), "label": f"${y:.0f}"} for x, y in zip(series[YEAR], series[PRICE], strict=True)
]
chart.add(PRICE, points, fill=False, stroke=True)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
