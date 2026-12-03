"""anyplot.ai
ice-basic: Individual Conditional Expectation (ICE) Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import sys


# Prevent this file (plotly.py) from shadowing the plotly package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.normpath(os.path.abspath(p or ".")) != _here]

import numpy as np
import pandas as pd
import plotly.colors as pc
import plotly.graph_objects as go
from sklearn.ensemble import GradientBoostingRegressor


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Continuous ramp (Imprint marks stops): colored lines on the page
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
FEATURE = "Square Footage (sq ft)"  # role: feature_value
PREDICTION = "Predicted Sale Price (USD)"  # role: prediction
HOUSE = "House ID"  # role: observation_id
HOUSE_AGE = "House Age (yrs)"  # role: extra
OBSERVED = "Observed Square Footage (sq ft)"  # role: extra

# Data: replace this block with your own long table, one row per house and grid value
np.random.seed(42)
n_houses = 120

sqft = np.random.uniform(800, 3500, n_houses)
bedrooms = np.random.randint(2, 6, n_houses).astype(float)
house_age = np.random.uniform(1, 50, n_houses)
lot_size = np.random.uniform(3000, 15000, n_houses)
neighborhood_score = np.random.uniform(3, 10, n_houses)

sale_price = (
    150 * sqft
    + 8000 * bedrooms
    - 1200 * house_age
    + 5 * lot_size
    + 15000 * neighborhood_score
    + np.random.normal(0, 25000, n_houses)
)

X = np.column_stack([sqft, bedrooms, house_age, lot_size, neighborhood_score])
model = GradientBoostingRegressor(n_estimators=100, max_depth=4, random_state=42)
model.fit(X, sale_price)

# ICE predictions: vary square footage, hold all other features fixed per house
sqft_grid = np.linspace(sqft.min(), sqft.max(), 80)
ice_preds = np.zeros((n_houses, len(sqft_grid)))
for j, val in enumerate(sqft_grid):
    X_mod = X.copy()
    X_mod[:, 0] = val
    ice_preds[:, j] = model.predict(X_mod)

df = pd.DataFrame(
    {
        HOUSE: np.repeat(np.arange(n_houses), len(sqft_grid)),
        FEATURE: np.tile(sqft_grid, n_houses),
        PREDICTION: ice_preds.ravel(),
        HOUSE_AGE: np.repeat(house_age, len(sqft_grid)),
        OBSERVED: np.repeat(sqft, len(sqft_grid)),
    }
)

# Plot
houses = df.drop_duplicates(HOUSE)
age = houses[HOUSE_AGE].to_numpy()
age_min, age_max = age.min(), age.max()
raw_colors = pc.sample_colorscale(SEQ_MARKS, ((age - age_min) / (age_max - age_min)).tolist())
ice_colors = [c.replace("rgb(", "rgba(").replace(")", ", 0.30)") for c in raw_colors]

pdp = df.groupby(FEATURE, sort=False)[PREDICTION].mean()
y_min, y_max = df[PREDICTION].min(), df[PREDICTION].max()
y_range = y_max - y_min
y_rug = y_min - y_range * 0.05

fig = go.Figure()

# ICE lines colored by house age
for color, (_, rows) in zip(ice_colors, df.groupby(HOUSE, sort=False), strict=True):
    fig.add_trace(
        go.Scatter(
            x=rows[FEATURE],
            y=rows[PREDICTION],
            mode="lines",
            line=dict(width=1, color=color),
            showlegend=False,
            hoverinfo="skip",
        )
    )

# PDP overlay: bold opaque ink curve, off the house-age ramp so it stays distinct from every line
fig.add_trace(
    go.Scatter(
        x=pdp.index,
        y=pdp.to_numpy(),
        mode="lines",
        name="Partial Dependence (PDP)",
        line=dict(width=4, color=INK),
        showlegend=True,
    )
)

# Rug: distribution of the observed square footage values
fig.add_trace(
    go.Scatter(
        x=houses[OBSERVED],
        y=[y_rug] * len(houses),
        mode="markers",
        marker=dict(symbol="line-ns", size=10, color=INK_SOFT, line=dict(width=1, color=INK_SOFT)),
        showlegend=False,
        hoverinfo="skip",
    )
)

# Dummy trace that carries the house age colorbar
fig.add_trace(
    go.Scatter(
        x=[None],
        y=[None],
        mode="markers",
        marker=dict(
            colorscale=SEQ_MARKS,
            color=[age_min, age_max],
            cmin=age_min,
            cmax=age_max,
            colorbar=dict(
                title=dict(text=HOUSE_AGE, font=dict(size=12, color=INK_SOFT)),
                tickfont=dict(size=11, color=INK_SOFT),
                thickness=14,
                len=0.75,
                x=1.02,
                bgcolor=ELEVATED_BG,
                bordercolor=INK_SOFT,
                borderwidth=1,
            ),
            showscale=True,
        ),
        showlegend=False,
        hoverinfo="skip",
    )
)

# Style
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    title=dict(text="ice-basic · python · plotly · anyplot.ai", font=dict(size=18, color=INK), x=0.5, xanchor="center"),
    xaxis=dict(
        title=dict(text=FEATURE, font=dict(size=13, color=INK)),
        tickfont=dict(size=11, color=INK_SOFT),
        gridcolor=GRID,
        linecolor=INK_SOFT,
        zerolinecolor=GRID,
        showgrid=True,
        mirror=False,
    ),
    yaxis=dict(
        title=dict(text=PREDICTION, font=dict(size=13, color=INK)),
        tickfont=dict(size=11, color=INK_SOFT),
        gridcolor=GRID,
        linecolor=INK_SOFT,
        zerolinecolor=GRID,
        showgrid=True,
        tickformat="$,.0f",
        range=[y_rug - y_range * 0.02, y_max + y_range * 0.03],
    ),
    legend=dict(
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        font=dict(size=11, color=INK_SOFT),
        x=0.02,
        y=0.98,
        xanchor="left",
        yanchor="top",
    ),
    margin=dict(l=75, r=115, t=60, b=55),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
