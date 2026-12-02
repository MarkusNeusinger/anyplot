""" anyplot.ai
qq-basic: Basic Q-Q Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-02
"""

import os
import sys


# The file is named altair.py; remove its own directory from sys.path so
# `import altair` resolves to the library, not this script.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if not p or os.path.abspath(p) != _HERE]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.stats import norm


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 for the single series
BRAND = "#009E73"

# Columns: set these to your table's column names
TORQUE = "Torque (N·m)"  # role: sample
THEORETICAL = "Theoretical Quantiles (N·m)"  # role: extra
SAMPLE_Q = "Sample Quantiles (N·m)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("torque.csv")
# Bolt torque QC readings (N·m) from two assembly-line stations: most bolts
# come from a well-calibrated station, a smaller batch from a drifting
# station running hot, producing a bimodal mixture that departs from
# normality in an S-curve.
np.random.seed(42)
df = pd.DataFrame({TORQUE: np.concatenate([np.random.normal(45, 3, 80), np.random.normal(58, 2, 20)])})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
sorted_sample = np.sort(df[TORQUE].dropna().to_numpy())
n = len(sorted_sample)
p = (np.arange(1, n + 1) - 0.5) / n
theoretical_scaled = norm.ppf(p) * sorted_sample.std(ddof=1) + sorted_sample.mean()
qq = pd.DataFrame({THEORETICAL: theoretical_scaled, SAMPLE_Q: sorted_sample})

# y = x line: theoretical quantiles carry the sample's mean and std
line_min = min(theoretical_scaled.min(), sorted_sample.min())
line_max = max(theoretical_scaled.max(), sorted_sample.max())
line_df = pd.DataFrame({"x": [line_min, line_max], "y": [line_min, line_max]})
label_df = pd.DataFrame({"x": [line_max], "y": [line_max], "label": ["y = x"]})

# Pointer-hover selection that enlarges the nearest marker, so overlapping
# mid-quantile points can be told apart interactively.
hover = alt.selection_point(on="pointerover", nearest=True, empty=False)

points = (
    alt.Chart(qq)
    .mark_point(size=60, color=BRAND, filled=True, opacity=0.65, stroke=PAGE_BG, strokeWidth=0.5)
    .encode(
        x=alt.X(THEORETICAL.translate(ESCAPE), type="quantitative", title=THEORETICAL, scale=alt.Scale(zero=False)),
        y=alt.Y(SAMPLE_Q.translate(ESCAPE), type="quantitative", title=SAMPLE_Q, scale=alt.Scale(zero=False)),
        tooltip=[
            alt.Tooltip(THEORETICAL.translate(ESCAPE), type="quantitative", title=THEORETICAL, format=".1f"),
            alt.Tooltip(SAMPLE_Q.translate(ESCAPE), type="quantitative", title=SAMPLE_Q, format=".1f"),
        ],
        size=alt.condition(hover, alt.value(200), alt.value(60)),
    )
    .add_params(hover)
)

reference_line = alt.Chart(line_df).mark_line(color=INK_SOFT, strokeWidth=2, strokeDash=[8, 4]).encode(x="x:Q", y="y:Q")

line_label = (
    alt.Chart(label_df)
    .mark_text(align="right", baseline="bottom", dx=-4, dy=-4, fontSize=11, color=INK_SOFT, fontStyle="italic")
    .encode(x="x:Q", y="y:Q", text="label:N")
)

chart = (
    alt.layer(reference_line, line_label, points)
    .properties(
        background=PAGE_BG,
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title("Bolt Torque QC · qq-basic · python · altair · anyplot.ai", fontSize=16),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        gridDash=[4, 4],
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=12,
    )
    .configure_title(color=INK)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Canvas contract: a single fitted chart saves at exactly 3200x1800; pad (never crop) if not.
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
