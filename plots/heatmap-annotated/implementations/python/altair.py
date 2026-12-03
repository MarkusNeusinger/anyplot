""" anyplot.ai
heatmap-annotated: Annotated Heatmap
Library: altair 6.3.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-03
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint diverging ramp (fields): red <-> page color at zero <-> blue
DIV_FIELDS_RANGE = ["#AE3030", PAGE_BG, "#4467A3"]

# Constants
STRONG = 0.5  # |r| above this counts as a strong relationship: white text on the saturated cell

# Columns: set these to your table's column names
ROW = "Business metric (row)"  # role: y
COLUMN = "Business metric (column)"  # role: x
CORRELATION = "Correlation"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("correlations.csv")
np.random.seed(42)
metrics = ["Revenue", "Marketing", "R&D", "Support", "Profit", "Growth", "Efficiency"]
n_obs = 150
base_data = np.random.randn(n_obs, len(metrics))
base_data[:, 1] = base_data[:, 0] * 0.7 + np.random.randn(n_obs) * 0.3  # Marketing <-> Revenue
base_data[:, 2] = base_data[:, 0] * 0.6 + np.random.randn(n_obs) * 0.4  # R&D <-> Revenue
base_data[:, 3] = -base_data[:, 1] * 0.5 + np.random.randn(n_obs) * 0.5  # Support <-> Marketing (inverse)
base_data[:, 4] = base_data[:, 0] * 0.8 - base_data[:, 3] * 0.3 + np.random.randn(n_obs) * 0.2  # Profit
base_data[:, 5] = base_data[:, 2] * 0.65 + np.random.randn(n_obs) * 0.35  # Growth <-> R&D
base_data[:, 6] = -base_data[:, 1] * 0.4 + base_data[:, 0] * 0.3 + np.random.randn(n_obs) * 0.5  # Efficiency
corr_matrix = np.corrcoef(base_data.T)
df = pd.DataFrame(
    {
        ROW: np.repeat(metrics, len(metrics)),
        COLUMN: np.tile(metrics, len(metrics)),
        CORRELATION: np.round(corr_matrix.ravel(), 2),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
ABS_CORRELATION = "abs_correlation"
order = list(dict.fromkeys(df[ROW]))
plot_df = df.copy()
plot_df[ABS_CORRELATION] = plot_df[CORRELATION].abs()
limit = max(1.0, plot_df[ABS_CORRELATION].max())

heat = (
    alt.Chart(plot_df)
    .mark_rect(stroke=PAGE_BG, strokeWidth=2)
    .encode(
        x=alt.X(
            COLUMN.translate(ESCAPE),
            type="nominal",
            title=COLUMN,
            sort=order,
            axis=alt.Axis(labelFontSize=11, titleFontSize=12, labelAngle=-45),
        ),
        y=alt.Y(
            ROW.translate(ESCAPE),
            type="nominal",
            title=ROW,
            sort=order,
            axis=alt.Axis(labelFontSize=11, titleFontSize=12),
        ),
        color=alt.Color(
            CORRELATION.translate(ESCAPE),
            type="quantitative",
            # imprint_div: matte red <-> page color at zero <-> blue
            scale=alt.Scale(range=DIV_FIELDS_RANGE, domain=[-limit, limit], domainMid=0, interpolate="rgb"),
            legend=alt.Legend(
                title=CORRELATION,
                titleFontSize=10,
                labelFontSize=10,
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                gradientStrokeColor=INK_SOFT,
                gradientStrokeWidth=0.5,
                padding=8,
            ),
        ),
        tooltip=[
            alt.Tooltip(COLUMN.translate(ESCAPE), type="nominal", title=COLUMN),
            alt.Tooltip(ROW.translate(ESCAPE), type="nominal", title=ROW),
            alt.Tooltip(CORRELATION.translate(ESCAPE), type="quantitative", title=CORRELATION, format=".2f"),
        ],
    )
)

# Annotation size scales with |correlation|: the strongest relationships dominate the grid
strong = f"abs(datum['{CORRELATION}']) > {STRONG}"
text = (
    alt.Chart(plot_df)
    .mark_text(fontWeight="bold")
    .encode(
        x=alt.X(COLUMN.translate(ESCAPE), type="nominal", sort=order),
        y=alt.Y(ROW.translate(ESCAPE), type="nominal", sort=order),
        text=alt.Text(CORRELATION.translate(ESCAPE), type="quantitative", format=".2f"),
        size=alt.Size(
            ABS_CORRELATION, type="quantitative", scale=alt.Scale(domain=[0, limit], range=[10, 15]), legend=None
        ),
        color=alt.condition(strong, alt.value("white"), alt.value(INK_SOFT)),
    )
)

chart = (
    (heat + text)
    .properties(
        width=600,
        height=600,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        title=alt.Title("heatmap-annotated · python · altair · anyplot.ai", fontSize=16, anchor="middle"),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(domainColor=INK_SOFT, tickColor=INK_SOFT, gridOpacity=0.0, labelColor=INK_SOFT, titleColor=INK)
    .configure_title(color=INK, fontSize=16, anchor="middle")
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        titleFontSize=10,
        labelFontSize=10,
    )
)

# Save: square canvas, 2400 x 2400
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
