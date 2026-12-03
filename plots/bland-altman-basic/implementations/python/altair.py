"""anyplot.ai
bland-altman-basic: Bland-Altman Agreement Plot
Library: altair 6.2.2 | Python 3.13.14
Quality: pending | Updated: 2026-08-11
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 for the points and the bias, position 2 for the limits
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LOA_SD = 1.96  # limits of agreement: mean difference ± 1.96 SD

# Columns: set these to your table's column names
METHOD1 = "Method 1 (mmHg)"  # role: method1
METHOD2 = "Method 2 (mmHg)"  # role: method2

# Data: replace this block with your own table, for example df = pd.read_csv("readings.csv")
# Simulated systolic blood pressure from two sphygmomanometers on the same subjects
np.random.seed(42)
reference = np.random.normal(loc=125, scale=15, size=80)
df = pd.DataFrame({METHOD1: reference, METHOD2: reference + np.random.normal(loc=2.5, scale=5, size=80)})

# Plot: reads only df and the constants above
MEAN = "Mean of two methods (mmHg)"
DIFF = "Difference: Method 1 − Method 2 (mmHg)"
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

pairs = pd.DataFrame({MEAN: (df[METHOD1] + df[METHOD2]) / 2, DIFF: df[METHOD1] - df[METHOD2]})
bias = pairs[DIFF].mean()
spread = pairs[DIFF].std(ddof=1)
upper_loa = bias + LOA_SD * spread
lower_loa = bias - LOA_SD * spread

# Axis ranges with headroom for the limit lines and their labels
x_pad = pairs[MEAN].std() * 0.25
x_min, x_max = pairs[MEAN].min() - x_pad, pairs[MEAN].max() + x_pad
y_pad = spread * 0.9
y_min = min(pairs[DIFF].min(), lower_loa) - y_pad
y_max = max(pairs[DIFF].max(), upper_loa) + y_pad
x_scale = alt.Scale(domain=[x_min, x_max], zero=False)
y_scale = alt.Scale(domain=[y_min, y_max], zero=False)

# One point per pair, semi-transparent so that overlapping observations read darker
scatter = (
    alt.Chart(pairs)
    .mark_point(size=130, filled=True, opacity=0.65, color=IMPRINT_PALETTE[0])
    .encode(
        x=alt.X(MEAN.translate(ESCAPE), type="quantitative", title=MEAN, scale=x_scale),
        y=alt.Y(DIFF.translate(ESCAPE), type="quantitative", title=DIFF, scale=y_scale),
        tooltip=[
            alt.Tooltip(MEAN.translate(ESCAPE), type="quantitative", format=".1f", title=MEAN),
            alt.Tooltip(DIFF.translate(ESCAPE), type="quantitative", format=".1f", title=DIFF),
        ],
    )
)

# Mean bias (solid) and limits of agreement (dashed)
bias_line = (
    alt.Chart(pd.DataFrame({"y": [bias]}))
    .mark_rule(strokeWidth=3, color=IMPRINT_PALETTE[0])
    .encode(y=alt.Y("y:Q", scale=y_scale))
)
loa_lines = (
    alt.Chart(pd.DataFrame({"y": [upper_loa, lower_loa]}))
    .mark_rule(strokeWidth=2.5, strokeDash=[10, 5], color=IMPRINT_PALETTE[1])
    .encode(y=alt.Y("y:Q", scale=y_scale))
)

# Value labels at the right edge, each set just beside its line inside an elevated box
x_right = x_max - (x_max - x_min) * 0.01
label_gap = (y_max - y_min) * 0.045
labels = pd.DataFrame(
    {
        "y": [bias + label_gap, upper_loa + label_gap, lower_loa - label_gap],
        "text": [f"Mean bias: {bias:.2f}", f"+{LOA_SD} SD: {upper_loa:.2f}", f"−{LOA_SD} SD: {lower_loa:.2f}"],
    }
).assign(x=x_right)
labels = labels.assign(
    x0=labels["x"] - (x_max - x_min) * 0.215,
    y0=labels["y"] - (y_max - y_min) * 0.04,
    y1=labels["y"] + (y_max - y_min) * 0.04,
)
label_boxes = (
    alt.Chart(labels)
    .mark_rect(fill=ELEVATED_BG, stroke=INK_SOFT, strokeWidth=1, cornerRadius=3, opacity=0.95)
    .encode(x=alt.X("x0:Q", scale=x_scale), x2="x:Q", y=alt.Y("y0:Q", scale=y_scale), y2="y1:Q")
)
label_text = (
    alt.Chart(labels.assign(x=labels["x"] - (x_max - x_min) * 0.01))
    .mark_text(align="right", fontSize=15, fontWeight="bold", color=INK)
    .encode(x=alt.X("x:Q", scale=x_scale), y=alt.Y("y:Q", scale=y_scale), text="text:N")
)

# Title — length-based fontsize formula (see prompts/plot-generator.md)
title_text = "bland-altman-basic · python · altair · anyplot.ai"
title_fontsize = round(16 * min(1.0, 67 / len(title_text)))

chart = (
    (label_boxes + scatter + bias_line + loa_lines + label_text)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(title_text, fontSize=title_fontsize, anchor="middle", color=INK),
    )
    .interactive()
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=14,
        titleFontSize=16,
    )
)

# Save PNG; scale to the exact canonical target, never crop (see prompts/library/altair.md)
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
