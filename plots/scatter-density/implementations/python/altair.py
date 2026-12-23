""" anyplot.ai
scatter-density: Scatter Plot Colored by Point Density
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.stats import gaussian_kde


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Sequential Imprint ramp for marks: the points sit on the page, so the marks stops apply
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
DENSITY = "Point density (KDE, peak = 1)"

# Columns: set these to your table's column names
RADIOCARBON_AGE = "Radiocarbon age (cal years BP)"  # role: x
HYDRATION_AGE = "Obsidian hydration age (years BP)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("site_dates.csv")
np.random.seed(42)
n_core, n_fringe = 3600, 300
# Most dated contexts fall in a few occupation phases; hydration rims track the radiocarbon age
true_age = np.concatenate(
    [
        np.random.normal(3200, 380, int(n_core * 0.55)),
        np.random.normal(5600, 520, int(n_core * 0.30)),
        np.random.normal(1400, 260, n_core - int(n_core * 0.55) - int(n_core * 0.30)),
        np.random.uniform(600, 9500, n_fringe),
    ]
)
radiocarbon = true_age + np.random.normal(0, 90, true_age.size)
core = np.arange(true_age.size) < n_core
# Clean rims scatter a few percent; reworked or burnt obsidian scatters wide in either direction
hydration = true_age * np.exp(np.random.normal(0, np.where(core, 0.07, 0.25)))
df = pd.DataFrame({RADIOCARBON_AGE: radiocarbon.round(0), HYDRATION_AGE: hydration.round(0)})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
x_field, y_field, d_field = (c.translate(ESCAPE) for c in (RADIOCARBON_AGE, HYDRATION_AGE, DENSITY))

points = df.dropna(subset=[RADIOCARBON_AGE, HYDRATION_AGE]).copy()
# Both axes hold years BP, so the KDE measures distances on the raw scale; sparse points first
kde = gaussian_kde(points[[RADIOCARBON_AGE, HYDRATION_AGE]].to_numpy().T)
density = kde(points[[RADIOCARBON_AGE, HYDRATION_AGE]].to_numpy().T)
points[DENSITY] = density / density.max()
points = points.sort_values(DENSITY, kind="stable").reset_index(drop=True)

# One shared scale on both axes for the equal-aspect 1:1 comparison
lo = min(points[RADIOCARBON_AGE].min(), points[HYDRATION_AGE].min())
hi = max(points[RADIOCARBON_AGE].max(), points[HYDRATION_AGE].max())
pad = 0.03 * (hi - lo)
age_domain = [max(0.0, lo - pad), hi + pad]
axis_scale = alt.Scale(domain=age_domain, nice=False, zero=False)

d_lo, d_hi = points[DENSITY].min(), points[DENSITY].max()
color_scale = alt.Scale(
    domain=[d_lo + p * (d_hi - d_lo) for p, _ in SEQ_MARKS], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
)

scatter = (
    alt.Chart(points)
    .mark_circle(size=16, opacity=1, strokeWidth=0)
    .encode(
        x=alt.X(x_field, type="quantitative", title=RADIOCARBON_AGE, scale=axis_scale),
        y=alt.Y(y_field, type="quantitative", title=HYDRATION_AGE, scale=axis_scale),
        color=alt.Color(
            d_field,
            type="quantitative",
            title=DENSITY,
            scale=color_scale,
            legend=alt.Legend(
                orient="top-left",
                gradientLength=150,
                gradientThickness=12,
                format=".1f",
                direction="vertical",
                tickCount=5,
            ),
        ),
        order=alt.Order(d_field, type="quantitative", sort="ascending"),
        tooltip=[
            alt.Tooltip(x_field, type="quantitative", title=RADIOCARBON_AGE, format=",.0f"),
            alt.Tooltip(y_field, type="quantitative", title=HYDRATION_AGE, format=",.0f"),
            alt.Tooltip(d_field, type="quantitative", title=DENSITY, format=".3f"),
        ],
    )
)

identity = pd.DataFrame({RADIOCARBON_AGE: age_domain, HYDRATION_AGE: age_domain})
identity_line = (
    alt.Chart(identity)
    .mark_line(color=INK_SOFT, strokeWidth=1.5, strokeDash=[6, 4])
    .encode(
        x=alt.X(x_field, type="quantitative", scale=axis_scale), y=alt.Y(y_field, type="quantitative", scale=axis_scale)
    )
)
label_at = age_domain[0] + 0.93 * (age_domain[1] - age_domain[0])
identity_label = (
    alt.Chart(pd.DataFrame({RADIOCARBON_AGE: [label_at], HYDRATION_AGE: [label_at], "label": ["1:1 line"]}))
    .mark_text(align="right", baseline="bottom", dx=-8, dy=-4, fontSize=11, color=INK_SOFT, fontStyle="italic")
    .encode(
        x=alt.X(x_field, type="quantitative", scale=axis_scale),
        y=alt.Y(y_field, type="quantitative", scale=axis_scale),
        text="label:N",
    )
)

# Square canvas and one shared domain: the fitted view comes out (near) square, so both axes keep equal aspect
chart = (
    alt.layer(identity_line, scatter, identity_label)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding={"left": 10, "right": 10, "top": 12, "bottom": 12},  # 4 px more height trim: a square view
        background=PAGE_BG,
        title=alt.Title(
            "scatter-density · python · altair · anyplot.ai", fontSize=16, fontWeight="bold", anchor="start"
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        ticks=False,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        titleFontWeight="normal",
        labelPadding=6,
        titlePadding=10,
        format=",.0f",
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=10,
        offset=12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
        titleFontWeight="normal",
        titleLimit=300,
    )
    .interactive()
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    # Scale an overshoot down as a whole (never crop), then centre the chart on the canvas with PAGE_BG
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
