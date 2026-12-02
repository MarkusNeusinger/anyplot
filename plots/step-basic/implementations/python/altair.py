"""anyplot.ai
step-basic: Basic Step Plot
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
"""

import os
import sys


# Workaround: this file is named altair.py, which shadows the altair module
_cwd = os.getcwd()
if _cwd in sys.path:
    sys.path.remove(_cwd)
if "" in sys.path:
    sys.path.remove("")

import altair as alt  # noqa: E402, I001

sys.path.insert(0, _cwd)

import pandas as pd  # noqa: E402, I001
from PIL import Image  # noqa: E402, I001

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: single series, position 1
BRAND = "#009E73"

# Columns: set these to your table's column names
MONTH = "Month"  # role: x
REVENUE = "Cumulative Revenue (thousands $)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("revenue.csv")
# (monthly cumulative software subscription revenue)
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        REVENUE: [12, 25, 31, 48, 52, 67, 89, 95, 108, 124, 145, 168],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
x_enc = alt.X(MONTH.translate(ESCAPE), type="ordinal", title=MONTH, sort=None, axis=alt.Axis(labelAngle=0))
y_enc = alt.Y(REVENUE.translate(ESCAPE), type="quantitative", title=REVENUE)

# Step line: each value holds until the next month ("post" style)
line = alt.Chart(df).mark_line(interpolate="step-after", strokeWidth=3, color=BRAND).encode(x=x_enc, y=y_enc)

# Markers at each data point
points = alt.Chart(df).mark_point(size=90, color=BRAND, filled=True, opacity=1.0).encode(x=x_enc, y=y_enc)

chart = (
    (line + points)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("step-basic · python · altair · anyplot.ai", fontSize=16, color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Fit-to-canvas safety net (see prompts/library/altair.md "Canvas"); a no-op on a chart that fits
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
