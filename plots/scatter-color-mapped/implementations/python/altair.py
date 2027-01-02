"""anyplot.ai
scatter-color-mapped: Color-Mapped Scatter Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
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
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"

# Imprint palette continuous ramp for colored marks: (position, hex) stops, low to high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
X_POS = "Nitrogen applied (kg/ha)"  # role: x
Y_POS = "Rainfall in the growing season (mm)"  # role: y
INTENSITY = "Wheat yield (t/ha)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("field_trial.csv")
# Invented field trial: 150 wheat plots, yield rising with nitrogen (saturating) and with rainfall
rng = np.random.default_rng(42)
n_points = 150
nitrogen = rng.uniform(0, 200, n_points)
rainfall = rng.uniform(225, 585, n_points)
wheat_yield = 0.9 + 3.4 * (1 - np.exp(-nitrogen / 80)) + 0.0098 * (rainfall - 220) + rng.normal(0, 0.45, n_points)
df = pd.DataFrame({X_POS: nitrogen, Y_POS: rainfall, INTENSITY: wheat_yield})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
lo, hi = df[INTENSITY].min(), df[INTENSITY].max()
x_max = float(np.ceil(df[X_POS].max() / 20) * 20)
y_lo, y_hi = float(np.floor(df[Y_POS].min() / 100) * 100), float(np.ceil(df[Y_POS].max() / 100) * 100)
x_ticks = [float(v) for v in np.arange(0, x_max + 1, 20)]
bar_ticks = [float(v) for v in range(int(np.ceil(lo)), int(np.floor(hi)) + 1)]
title = "scatter-color-mapped · python · altair · anyplot.ai"

chart = (
    alt.Chart(df)
    .mark_circle(size=90, opacity=1, strokeWidth=0.8, stroke=PAGE_BG)
    .encode(
        x=alt.X(
            X_POS.translate(ESCAPE),
            type="quantitative",
            title=X_POS,
            scale=alt.Scale(domain=[0, x_max], nice=False),
            axis=alt.Axis(values=x_ticks),
        ),
        y=alt.Y(
            Y_POS.translate(ESCAPE), type="quantitative", title=Y_POS, scale=alt.Scale(domain=[y_lo, y_hi], nice=False)
        ),
        color=alt.Color(
            INTENSITY.translate(ESCAPE),
            type="quantitative",
            title=INTENSITY,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_MARKS], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
            ),
            legend=alt.Legend(gradientLength=250, gradientThickness=16, values=bar_ticks),
        ),
        tooltip=[
            alt.Tooltip(X_POS.translate(ESCAPE), type="quantitative", title=X_POS, format=".0f"),
            alt.Tooltip(Y_POS.translate(ESCAPE), type="quantitative", title=Y_POS, format=".0f"),
            alt.Tooltip(INTENSITY.translate(ESCAPE), type="quantitative", title=INTENSITY, format=".2f"),
        ],
    )
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        title=alt.Title(title, fontSize=16, anchor="middle"),
        background=PAGE_BG,
    )
    .configure_axis(
        labelFontSize=11,
        titleFontSize=13,
        gridOpacity=0.1,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=13,
        padding=8,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
