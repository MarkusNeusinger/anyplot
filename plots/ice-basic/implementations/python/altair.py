""" anyplot.ai
ice-basic: Individual Conditional Expectation (ICE) Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
"""

import os
import sys


# Prevent this file from shadowing the altair package
_script_dir = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else os.getcwd()
if _script_dir in sys.path:
    sys.path.remove(_script_dir)

import altair as alt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402
from sklearn.ensemble import GradientBoostingRegressor  # noqa: E402


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ICE_LABEL = "Individual curves"
PDP_LABEL = "Partial dependence"

# Columns: set these to your table's column names
OBSERVATION = "Observation"  # role: observation_id
SQFT = "Square footage (sq ft)"  # role: feature_value
PRICE = "Predicted price ($K)"  # role: prediction
OBSERVED_SQFT = "Observed square footage (sq ft)"  # role: extra

# Data: replace this block with your own table, one row per observation and grid value
rng = np.random.default_rng(42)
n_obs = 100
sqft = rng.uniform(800, 3500, n_obs)
bedrooms = rng.integers(1, 6, n_obs)
house_age = rng.uniform(0, 50, n_obs)
house_price = 120 * sqft + 25000 * bedrooms - 600 * house_age + 0.008 * sqft**2 + rng.normal(0, 25000, n_obs)

model = GradientBoostingRegressor(n_estimators=200, max_depth=4, random_state=42)
model.fit(np.column_stack([sqft, bedrooms, house_age]), house_price)

# ICE: vary square footage across its observed range for every house, others held fixed
grid = np.linspace(sqft.min(), sqft.max(), 60)
frames = []
for i in range(n_obs):
    features = np.column_stack([grid, np.full(len(grid), bedrooms[i]), np.full(len(grid), house_age[i])])
    frames.append(
        pd.DataFrame({OBSERVATION: i, SQFT: grid, PRICE: model.predict(features) / 1000, OBSERVED_SQFT: sqft[i]})
    )
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
x_field, y_field = SQFT.translate(ESCAPE), PRICE.translate(ESCAPE)

pdp = df.groupby(SQFT, as_index=False)[PRICE].mean()
ice_df = df.assign(series=ICE_LABEL)
pdp_df = pdp.assign(series=PDP_LABEL)
rug_df = df.drop_duplicates(OBSERVATION)

color_scale = alt.Scale(domain=[ICE_LABEL, PDP_LABEL], range=IMPRINT_PALETTE[:2])
color_legend = alt.Legend(title=None, labelFontSize=10, symbolStrokeWidth=3, orient="top-left")
x_enc = alt.X(x_field, type="quantitative", title=SQFT)
y_enc = alt.Y(y_field, type="quantitative", title=PRICE, scale=alt.Scale(zero=False))

# Hovering a curve highlights it in the HTML export; the unselected branch is the static PNG state
hover = alt.selection_point(fields=[OBSERVATION], on="pointerover", empty=False)

ice_layer = (
    alt.Chart(ice_df)
    .mark_line(strokeWidth=1.5)
    .encode(
        x=x_enc,
        y=y_enc,
        detail=alt.Detail(OBSERVATION, type="nominal"),
        color=alt.Color("series:N", scale=color_scale, legend=color_legend),
        opacity=alt.condition(hover, alt.value(0.9), alt.value(0.2)),
    )
    .add_params(hover)
)

pdp_layer = (
    alt.Chart(pdp_df)
    .mark_line(strokeWidth=5)
    .encode(x=x_enc, y=y_enc, color=alt.Color("series:N", scale=color_scale, legend=color_legend))
)

# Rug plot: observed feature values along the bottom edge
rug_layer = (
    alt.Chart(rug_df)
    .mark_tick(thickness=1.5, size=10, opacity=0.5, color=INK_SOFT)
    .encode(
        x=alt.X(OBSERVED_SQFT.translate(ESCAPE), type="quantitative", title=SQFT), y=alt.value(alt.expr("height - 6"))
    )
)

chart = (
    alt.layer(ice_layer, pdp_layer, rug_layer)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("ice-basic · python · altair · anyplot.ai", fontSize=16),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domain=False,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, labelFontSize=10
    )
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Fit-to-canvas safety net: a no-op when the chart already lands on 3200x1800
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
