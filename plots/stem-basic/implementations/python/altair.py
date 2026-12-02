""" anyplot.ai
stem-basic: Basic Stem Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-02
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

# Imprint palette: single series, position 1
BRAND = "#009E73"

# Columns: set these to your table's column names
SAMPLE = "Sample Index (n)"  # role: x
AMPLITUDE = "Amplitude (a.u.)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("signal.csv")
# Acoustic impulse response: a decaying oscillation with a little noise
np.random.seed(42)
n_samples = 30
sample_index = np.arange(n_samples)
amplitude = np.exp(-sample_index / 8) * np.cos(sample_index * 0.9) + np.random.randn(n_samples) * 0.03
df = pd.DataFrame({SAMPLE: sample_index, AMPLITUDE: amplitude})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
x_field = SAMPLE.translate(ESCAPE)
y_field = AMPLITUDE.translate(ESCAPE)

x_domain = [df[SAMPLE].min() - 1, df[SAMPLE].max() + 1]
y_pad = (df[AMPLITUDE].max() - df[AMPLITUDE].min()) * 0.06
y_domain = [df[AMPLITUDE].min() - y_pad, df[AMPLITUDE].max() + y_pad]

# Baseline at zero
baseline_rule = (
    alt.Chart(df).mark_rule(color=INK_SOFT, strokeWidth=1.5).transform_calculate(base="0").encode(y=alt.Y("base:Q"))
)

# Stems: thin vertical rules from the baseline to each value
stems = (
    alt.Chart(df)
    .mark_rule(color=BRAND, strokeWidth=1.6)
    .transform_calculate(base="0")
    .encode(
        x=alt.X(x_field, type="quantitative", title=SAMPLE, scale=alt.Scale(domain=x_domain, nice=False)),
        y=alt.Y("base:Q"),
        y2=alt.Y2(y_field),
    )
)

# Hover highlight: an Altair param that only shows in the interactive HTML
hover = alt.selection_point(fields=[SAMPLE], on="pointerover", nearest=True, empty=False)

# Markers at the tip of each stem, one size throughout
markers = (
    alt.Chart(df)
    .mark_circle(color=BRAND, opacity=1, stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        x=alt.X(x_field, type="quantitative", title=SAMPLE, scale=alt.Scale(domain=x_domain, nice=False)),
        y=alt.Y(y_field, type="quantitative", title=AMPLITUDE, scale=alt.Scale(domain=y_domain, nice=False)),
        size=alt.condition(hover, alt.value(220), alt.value(150)),
        tooltip=[
            alt.Tooltip(x_field, type="quantitative", title=SAMPLE),
            alt.Tooltip(y_field, type="quantitative", title=AMPLITUDE, format=".3f"),
        ],
    )
    .add_params(hover)
)

chart = (
    (baseline_rule + stems + markers)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("stem-basic · python · altair · anyplot.ai", fontSize=18, fontWeight="bold", anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        grid=False,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=14,
    )
    .configure_title(color=INK)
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
