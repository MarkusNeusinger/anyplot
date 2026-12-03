""" anyplot.ai
count-basic: Basic Count Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-03
"""

import os
import sys


sys.path = [p for p in sys.path if not p.endswith("implementations/python")]

import altair as alt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
RESPONSE = "Survey response"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("responses.csv")
np.random.seed(42)
responses = np.random.choice(
    ["Excellent", "Good", "Average", "Poor", "Very Poor"], size=200, p=[0.25, 0.35, 0.20, 0.12, 0.08]
)
df = pd.DataFrame({RESPONSE: responses})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
FIELD = RESPONSE.translate(ESCAPE)

# Counts and each category's share of the total, computed in the chart spec;
# bars run in descending frequency (sort="-y" on the shared aggregated data).
base = (
    alt.Chart(df)
    .transform_aggregate(count="count()", groupby=[FIELD])
    .transform_joinaggregate(total="sum(count)")
    .transform_calculate(pct="datum.count / datum.total * 100")
    .transform_calculate(label="format(datum.count, 'd') + ' (' + format(datum.pct, '.0f') + '%)'")
)

# Hover highlight: a real selection, functional in the interactive HTML export
hover = alt.selection_point(on="pointerover", fields=[FIELD], empty=False)

x_enc = alt.X(FIELD, type="nominal", sort="-y", title=RESPONSE, axis=alt.Axis(labelAngle=0))

bars = (
    base.mark_bar(color=IMPRINT_PALETTE[0], cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
    .encode(
        x=x_enc,
        y=alt.Y("count:Q", title="Number of responses", axis=alt.Axis(tickMinStep=1)),
        opacity=alt.when(hover).then(alt.value(1.0)).otherwise(alt.value(0.9)),
        tooltip=[
            alt.Tooltip(FIELD, type="nominal", title=RESPONSE),
            alt.Tooltip("count:Q", title="Count"),
            alt.Tooltip("pct:Q", title="Share (%)", format=".1f"),
        ],
    )
    .add_params(hover)
)

labels = base.mark_text(align="center", baseline="bottom", dy=-6, fontSize=13, color=INK).encode(
    x=x_enc, y="count:Q", text="label:N"
)

chart = (
    alt.layer(bars, labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "count-basic · python · altair · anyplot.ai",
            subtitle=f"n = {len(df)} survey responses",
            fontSize=18,
            color=INK,
            subtitleFontSize=13,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=14,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Canvas contract: scale an overshoot down and centre on the target canvas, never crop
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
