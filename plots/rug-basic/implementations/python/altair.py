"""anyplot.ai
rug-basic: Basic Rug Plot
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 is the single series
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
VALUE = "Response time (ms)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("latency.csv")
np.random.seed(42)
df = pd.DataFrame(
    {
        VALUE: np.concatenate(
            [
                np.random.normal(25, 5, 60),  # dense cluster around 25 ms
                np.random.normal(55, 8, 40),  # sparser cluster around 55 ms
            ]
        )
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
lo, hi = df[VALUE].min(), df[VALUE].max()
pad = (hi - lo) * 0.08

rug = (
    alt.Chart(df)
    .mark_rule(strokeWidth=3, opacity=0.6, color=IMPRINT_PALETTE[0])
    .encode(
        x=alt.X(
            VALUE.translate(ESCAPE), type="quantitative", title=VALUE, scale=alt.Scale(domain=[lo - pad, hi + pad])
        ),
        # Ticks run from the baseline up to 15% of the plot height
        y=alt.Y(datum=0, type="quantitative", scale=alt.Scale(domain=[0, 4]), axis=None),
        y2=alt.Y2(datum=0.6),
    )
)

chart = (
    rug.properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title("rug-basic · python · altair · anyplot.ai", fontSize=16),
        background=PAGE_BG,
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
    .configure_title(color=INK)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Canvas hard contract: scale an overshoot down, centre on the exact target (never crop).
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
