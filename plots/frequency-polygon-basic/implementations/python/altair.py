"""anyplot.ai
frequency-polygon-basic: Frequency Polygon for Distribution Comparison
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import site
import sys


# Workaround for script name shadowing the altair package
sys.path = (
    site.getsitepackages()
    + [site.getusersitepackages()]
    + [p for p in sys.path if p not in site.getsitepackages() + [site.getusersitepackages()]]
)

import altair as alt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
DASHES = [[1, 0], [8, 4], [2, 3]]  # solid, dashed, dotted: a non-color cue per group
BINS = 20  # shared by every group so the vertices align

# Columns: set these to your table's column names
RESPONSE_TIME = "Response Time (ms)"  # role: values
CONDITION = "Condition"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("response_times.csv")
np.random.seed(42)
control = np.random.normal(loc=450, scale=80, size=200)
treatment_a = np.random.normal(loc=380, scale=60, size=200)
treatment_b = np.random.normal(loc=420, scale=100, size=200)
df = pd.DataFrame(
    {
        RESPONSE_TIME: np.concatenate([control, treatment_a, treatment_b]),
        CONDITION: ["Control"] * 200 + ["Treatment A"] * 200 + ["Treatment B"] * 200,
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
FREQUENCY = "Frequency"
groups = list(df[CONDITION].unique())

# One set of bin edges for all groups; vertices at bin midpoints, closed to zero at the midpoint of one empty bin
# beyond the first and the last bin
bin_edges = np.histogram_bin_edges(df[RESPONSE_TIME].dropna(), bins=BINS)
bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2
bin_width = bin_edges[1] - bin_edges[0]
x_poly = np.concatenate([[bin_centers[0] - bin_width], bin_centers, [bin_centers[-1] + bin_width]])
frames = []
for group in groups:
    counts, _ = np.histogram(df.loc[df[CONDITION] == group, RESPONSE_TIME].dropna(), bins=bin_edges)
    frames.append(
        pd.DataFrame({RESPONSE_TIME: x_poly, FREQUENCY: np.concatenate([[0], counts, [0]]), CONDITION: group})
    )
poly = pd.concat(frames, ignore_index=True)

chart = (
    alt.Chart(poly)
    .mark_line(strokeWidth=2.5)
    .encode(
        x=alt.X(RESPONSE_TIME.translate(ESCAPE), type="quantitative", title=RESPONSE_TIME),
        y=alt.Y(FREQUENCY, type="quantitative", title=FREQUENCY),
        color=alt.Color(
            CONDITION, type="nominal", title=CONDITION, sort=None, scale=alt.Scale(domain=groups, range=IMPRINT_PALETTE)
        ),
        tooltip=[
            alt.Tooltip(CONDITION, type="nominal"),
            alt.Tooltip(RESPONSE_TIME.translate(ESCAPE), type="quantitative", title=RESPONSE_TIME, format=".0f"),
            alt.Tooltip(FREQUENCY, type="quantitative"),
        ],
        strokeDash=alt.StrokeDash(
            CONDITION,
            type="nominal",
            title=CONDITION,
            sort=None,
            scale=alt.Scale(domain=groups, range=[DASHES[i % len(DASHES)] for i in range(len(groups))]),
        ),
    )
    .properties(
        width=800,
        height=450,
        background=PAGE_BG,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        title="frequency-polygon-basic · python · altair · anyplot.ai",
    )
    .configure_title(fontSize=16, anchor="middle", color=INK)
    .configure_axis(
        labelFontSize=11,
        titleFontSize=13,
        labelColor=INK_SOFT,
        titleColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridOpacity=0.10,
        gridColor=INK,
    )
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        titleColor=INK,
        labelColor=INK_SOFT,
        titleFontSize=12,
        labelFontSize=11,
        symbolStrokeWidth=2.5,
        symbolSize=900,
        padding=8,
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
)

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
