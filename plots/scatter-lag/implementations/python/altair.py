"""anyplot.ai
scatter-lag: Lag Plot for Time Series Autocorrelation Diagnosis
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1

# Imprint sequential ramp for colored marks, (position, hex) stops low → high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
VALUE = "Value"  # role: value
LAG = "Lag order (k)"  # role: lag
TIME_INDEX = "Time index"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("series.csv")
# One row per observation in chronological order; the lag column holds the lag order k.
rng = np.random.default_rng(42)
n_obs = 500
phi = 0.85  # AR(1) coefficient: strong positive autocorrelation
noise = rng.normal(0, 1, n_obs)
series = np.zeros(n_obs)
series[0] = noise[0]
for i in range(1, n_obs):
    series[i] = phi * series[i - 1] + noise[i]
df = pd.DataFrame({VALUE: series, LAG: 1, TIME_INDEX: np.arange(n_obs)})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
lag = int(df[LAG].iloc[0])
x_name = "y(t)"
y_name = f"y(t + {lag})"
pairs = pd.DataFrame(
    {
        x_name: df[VALUE].to_numpy()[:-lag],
        y_name: df[VALUE].to_numpy()[lag:],
        TIME_INDEX: df[TIME_INDEX].to_numpy()[:-lag],
    }
)
r_value = pairs[x_name].corr(pairs[y_name])

# Shared axis domain: both axes show the same variable, so the y = x line is the diagonal
lo = min(pairs[x_name].min(), pairs[y_name].min())
hi = max(pairs[x_name].max(), pairs[y_name].max())
span = hi - lo
domain = [lo - 0.05 * span, hi + 0.05 * span]

ref_df = pd.DataFrame({"x": domain, "y": domain})
annot_df = pd.DataFrame(
    {"x": [domain[0] + 0.02 * span], "y": [domain[1] - 0.02 * span], "label": [f"r = {r_value:.3f}"]}
)

# Direct labels for the two lines, near their upper ends (the fit's end value from a least-squares line)
slope = r_value * pairs[y_name].std() / pairs[x_name].std()
intercept = pairs[y_name].mean() - slope * pairs[x_name].mean()
diag_x = domain[1] - 0.04 * span  # top-right end of the diagonal
fit_x = pairs[x_name].max()  # right end of the fit
line_labels = pd.DataFrame(
    {"x": [diag_x, fit_x], "y": [diag_x, slope * fit_x + intercept], "label": ["y = x", "OLS fit"]}
)

title_str = "scatter-lag · python · altair · anyplot.ai"
subtitle_str = f"AR(1) process | lag = {lag} | n = {len(pairs)}"

# Time-index color: piecewise Imprint ramp placed by position in the data's range
t_lo, t_hi = pairs[TIME_INDEX].min(), pairs[TIME_INDEX].max()
time_scale = alt.Scale(
    domain=[t_lo + p * (t_hi - t_lo) for p, _ in SEQ_MARKS], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
)

reference_line = (
    alt.Chart(ref_df).mark_line(strokeDash=[8, 6], strokeWidth=1.5, color=INK_MUTED).encode(x="x:Q", y="y:Q")
)

points = (
    alt.Chart(pairs)
    .mark_point(size=40, filled=True, strokeWidth=0.5, stroke=PAGE_BG, opacity=0.5)
    .encode(
        x=alt.X(x_name.translate(ESCAPE), type="quantitative", title=x_name, scale=alt.Scale(domain=domain)),
        y=alt.Y(y_name.translate(ESCAPE), type="quantitative", title=y_name, scale=alt.Scale(domain=domain)),
        color=alt.Color(
            TIME_INDEX.translate(ESCAPE),
            type="quantitative",
            title=TIME_INDEX,
            scale=time_scale,
            legend=alt.Legend(
                titleFontSize=10, labelFontSize=10, gradientLength=180, gradientThickness=12, offset=8, padding=6
            ),
        ),
        tooltip=[
            alt.Tooltip(x_name.translate(ESCAPE), type="quantitative", title=x_name, format=".2f"),
            alt.Tooltip(y_name.translate(ESCAPE), type="quantitative", title=y_name, format=".2f"),
            alt.Tooltip(TIME_INDEX.translate(ESCAPE), type="quantitative", title=TIME_INDEX),
        ],
    )
)

# OLS regression line — slope ≈ φ, contrasts with the y = x diagonal
regression_line = (
    alt.Chart(pairs)
    .transform_regression(x_name.translate(ESCAPE), y_name.translate(ESCAPE), method="linear")
    .mark_line(strokeWidth=2.5, color=BRAND, opacity=0.85)
    .encode(
        x=alt.X(x_name.translate(ESCAPE), type="quantitative"), y=alt.Y(y_name.translate(ESCAPE), type="quantitative")
    )
)

annotation = (
    alt.Chart(annot_df)
    .mark_text(align="left", baseline="top", fontSize=12, fontWeight="bold", color=INK)
    .encode(x="x:Q", y="y:Q", text="label:N")
)

label_style = {"align": "right", "fontSize": 11, "fontWeight": "bold", "color": INK_SOFT}
label_encoding = {"x": "x:Q", "y": "y:Q", "text": "label:N"}
line_label_marks = alt.Chart(line_labels.iloc[[0]]).mark_text(dy=-10, **label_style).encode(
    **label_encoding
) + alt.Chart(line_labels.iloc[[1]]).mark_text(dx=8, **{**label_style, "align": "left"}).encode(**label_encoding)

chart = (
    (reference_line + points + regression_line + annotation + line_label_marks)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title_str, fontSize=16, subtitle=subtitle_str, subtitleFontSize=12, subtitleColor=INK_SOFT),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        tickCount=8,
        grid=True,
        gridOpacity=0.12,
        gridWidth=0.5,
        gridColor=INK,
        domainWidth=0,
        tickSize=4,
        tickWidth=0.8,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_title(anchor="start", offset=12, color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save PNG + HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Fit-to-canvas block (altair hard contract: 3200×1800). Never crop.
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
