"""anyplot.ai
timeseries-decomposition: Time Series Decomposition Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from statsmodels.tsa.seasonal import seasonal_decompose


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per component in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SEASONAL_PERIOD = 12  # observations per seasonal cycle (monthly data, yearly cycle)
COMPONENTS = ["Original", "Trend", "Seasonal", "Residual"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
VALUE = "Passengers (k)"  # role: value
COMPONENT = "Component"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("passengers.csv")
np.random.seed(42)
n_months = 96
df = pd.DataFrame(
    {
        DATE: pd.date_range("2018-01-01", periods=n_months, freq="MS"),
        VALUE: (
            np.linspace(100, 180, n_months)
            + 30 * np.sin(2 * np.pi * np.arange(n_months) / 12)
            + np.random.normal(0, 8, n_months)
        ),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
series = df.set_index(DATE)[VALUE]
period = max(2, min(SEASONAL_PERIOD, len(series) // 2))  # a short table still holds two full cycles
decomposition = seasonal_decompose(series.interpolate(limit_direction="both"), model="additive", period=period)
parts = [series, decomposition.trend, decomposition.seasonal, decomposition.resid]
df_long = pd.concat(
    [
        pd.DataFrame({DATE: df[DATE].to_numpy(), VALUE: part.to_numpy(), COMPONENT: name})
        for name, part in zip(COMPONENTS, parts, strict=True)
    ]
)

chart = (
    alt.Chart(df_long)
    .mark_line(strokeWidth=1.8)
    .encode(
        x=alt.X(
            DATE.translate(ESCAPE),
            type="temporal",
            title=DATE,
            axis=alt.Axis(format="%Y", tickCount="year", labelAngle=0, labelFontSize=10, titleFontSize=12),
        ),
        y=alt.Y(
            VALUE.translate(ESCAPE),
            type="quantitative",
            title=VALUE,
            scale=alt.Scale(zero=False, nice=True),
            axis=alt.Axis(labelFontSize=10, titleFontSize=12, tickCount=4),
        ),
        color=alt.Color(
            COMPONENT.translate(ESCAPE),
            type="nominal",
            title=COMPONENT,
            sort=None,
            scale=alt.Scale(domain=COMPONENTS, range=IMPRINT_PALETTE),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip(DATE.translate(ESCAPE), type="temporal", title=DATE, format="%b %Y"),
            alt.Tooltip(VALUE.translate(ESCAPE), type="quantitative", title=VALUE, format=",.1f"),
            alt.Tooltip(COMPONENT.translate(ESCAPE), type="nominal", title=COMPONENT),
        ],
    )
    .properties(width=690, height=80)
    .facet(
        row=alt.Row(
            COMPONENT.translate(ESCAPE),
            type="nominal",
            sort=COMPONENTS,
            title=None,
            header=alt.Header(labelFontSize=12, labelFontWeight="bold", labelOrient="left", labelColor=INK),
        )
    )
    .properties(
        background=PAGE_BG,
        padding=10,
        title=alt.Title("timeseries-decomposition · python · altair · anyplot.ai", fontSize=15, anchor="middle"),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_facet(spacing=8)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.15, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_title(color=INK)
    .resolve_scale(y="independent")
    .interactive()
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
