""" anyplot.ai
rug-basic: Basic Rug Plot
Library: pygal 3.1.3 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import os
import sys


# Pop script directory so local pygal.py doesn't shadow the installed package
_script_dir = sys.path.pop(0)
import cairosvg  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


sys.path.insert(0, _script_dir)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (position 1 is the brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
TICK_LENGTH = 0.003  # rug tick height in y units (the y axis spans 0 to 0.05)
FLOOR = 0.001  # lowest tick base, keeps ticks clear of the tick labels
JITTER = 0.002  # upward baseline shift of a tick; its length stays fixed

# Columns: set this to your table's column name
RESPONSE_TIME = "Response Time (ms)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("responses.csv")
# API response times (ms) with a realistic multi-modal distribution
np.random.seed(42)
values = np.concatenate(
    [
        np.random.normal(150, 20, 60),  # Typical fast responses
        np.random.normal(250, 30, 25),  # Medium responses
        np.random.normal(400, 15, 10),  # Slow outlier cluster
        np.random.uniform(50, 100, 5),  # Very fast cache hits
    ]
)
values = np.sort(np.clip(values, 30, 500))
df = pd.DataFrame({RESPONSE_TIME: values})

# Plot: reads only df and the constants above
# Small vertical jitter so overlapping ticks in the densest cluster stay
# separable; it shifts the baseline only, never a tick along the value axis.
jitter = np.random.default_rng(42).uniform(FLOOR, FLOOR + JITTER, size=len(df))

# Each rug tick is its own series (pygal has no native rug mark), so the color
# tuple repeats brand green once per point; otherwise pygal auto-darkens colors
# when the list runs out and the ticks would fade toward black.
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(BRAND,) * len(df),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=5,
    opacity=0.7,
)

span = df[RESPONSE_TIME].max() - df[RESPONSE_TIME].min()
chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="rug-basic · python · pygal · anyplot.ai",
    x_title=RESPONSE_TIME,
    y_title=None,
    show_legend=False,
    show_dots=False,
    stroke=True,
    show_x_guides=False,
    show_y_guides=False,
    show_y_labels=False,
    print_values=False,
    explicit_size=True,
    margin=60,
    margin_top=100,
    margin_bottom=200,
    xrange=(df[RESPONSE_TIME].min() - 0.05 * span, df[RESPONSE_TIME].max() + 0.05 * span),
    range=(0, 0.05),
)

# Rug ticks: short vertical marks at each value; only the baseline is jittered
for val, dy in zip(df[RESPONSE_TIME], jitter, strict=True):
    chart.add(
        f"{val:.1f} ms", [(float(val), dy), (float(val), dy + TICK_LENGTH)], stroke_style={"width": 5}, show_dots=False
    )

# Post-process SVG: pygal draws a full border rect around the plot area with no
# built-in option to suppress it, so hide the rect stroke via CSS injection.
# It also draws a full-height axis baseline (`.axis.x path.line`) at the plot's
# left edge regardless of the data range, which floats above the jittered tick
# band - suppress every path in the x-axis group the same way.
_svg = chart.render()
_frame_css = (
    b'<style type="text/css">'
    b".graph .plot .background{stroke:none!important}"
    b".graph .plot rect.background{stroke:none!important}"
    b".graph .axis.x path{stroke:none!important}"
    b"</style>"
)
_svg_patched = (
    _svg.replace(b"</defs>", _frame_css + b"</defs>", 1)
    if b"</defs>" in _svg
    else _svg.replace(b"</svg>", _frame_css + b"</svg>", 1)
)

# Save
cairosvg.svg2png(bytestring=_svg_patched, write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(_svg_patched)
