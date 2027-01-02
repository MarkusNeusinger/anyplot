"""anyplot.ai
frontier-efficient: Efficient Frontier for Portfolio Optimization
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.optimize import minimize


# Theme tokens (see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Imprint sequential colormap (single polarity, marks stops), used for the Sharpe ratio coloring
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
RISK_FREE = 0.02  # annualized risk-free rate for the Sharpe ratio and the capital market line
# Five-asset universe: expected returns and covariance matrix, the inputs of the frontier optimization
ASSET_RETURNS = np.array([0.08, 0.10, 0.12, 0.15, 0.18])
ASSET_COV = np.array(
    [
        [0.04, 0.01, 0.02, 0.01, 0.02],
        [0.01, 0.06, 0.02, 0.03, 0.02],
        [0.02, 0.02, 0.09, 0.04, 0.03],
        [0.01, 0.03, 0.04, 0.12, 0.05],
        [0.02, 0.02, 0.03, 0.05, 0.16],
    ]
)

# Columns: set these to your table's column names
RISK = "Risk (standard deviation)"  # role: risk
RETURN = "Expected return"  # role: return

# Data: replace this block with your own table, for example df = pd.read_csv("portfolios.csv")
# One row per random portfolio: its annualized risk and expected return.
rng = np.random.default_rng(42)
weights = rng.random((300, len(ASSET_RETURNS)))
weights /= weights.sum(axis=1, keepdims=True)
df = pd.DataFrame(
    {RISK: np.sqrt(np.einsum("ij,jk,ik->i", weights, ASSET_COV, weights)), RETURN: weights @ ASSET_RETURNS}
)

# Plot: reads only df and the constants above
SHARPE = "Sharpe ratio"
PORTFOLIO = "Portfolio"
CURVE = "Curve"
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

cloud_df = df.dropna(subset=[RISK, RETURN]).copy()
cloud_df[SHARPE] = (cloud_df[RETURN] - RISK_FREE) / cloud_df[RISK]

# Efficient frontier: the lowest variance for each target return (long-only, weights sum to 1),
# from the minimum variance portfolio up to the asset with the highest return
n_assets = len(ASSET_RETURNS)
bounds = [(0.0, 1.0)] * n_assets
x0 = np.full(n_assets, 1.0 / n_assets)
min_var = minimize(
    lambda w: w @ ASSET_COV @ w,
    x0,
    method="SLSQP",
    bounds=bounds,
    constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1.0}],
)
frontier_rows = []
w_prev = min_var.x
for target in np.linspace(min_var.x @ ASSET_RETURNS, ASSET_RETURNS.max(), 80):
    res = minimize(
        lambda w: w @ ASSET_COV @ w,
        w_prev,
        method="SLSQP",
        bounds=bounds,
        constraints=[
            {"type": "eq", "fun": lambda w: w.sum() - 1.0},
            {"type": "eq", "fun": lambda w, t=target: w @ ASSET_RETURNS - t},
        ],
    )
    w_prev = res.x
    frontier_rows.append((np.sqrt(res.x @ ASSET_COV @ res.x), res.x @ ASSET_RETURNS))
frontier_df = pd.DataFrame(frontier_rows, columns=[RISK, RETURN])

min_risk_point = frontier_df.iloc[0]
tangent_idx = ((frontier_df[RETURN] - RISK_FREE) / frontier_df[RISK]).idxmax()
tangent_risk = frontier_df.loc[tangent_idx, RISK]
tangent_return = frontier_df.loc[tangent_idx, RETURN]

cml_risk = np.array([0.0, tangent_risk * 1.5])
cml_df = pd.DataFrame({RISK: cml_risk, RETURN: RISK_FREE + (tangent_return - RISK_FREE) / tangent_risk * cml_risk})

frontier_df[CURVE] = "Efficient frontier"
cml_df[CURVE] = "Capital market line"
curves_df = pd.concat([frontier_df, cml_df], ignore_index=True)

key_df = pd.DataFrame(
    {
        PORTFOLIO: ["Minimum variance", "Maximum Sharpe ratio", "Risk-free rate"],
        RISK: [min_risk_point[RISK], tangent_risk, 0.0],
        RETURN: [min_risk_point[RETURN], tangent_return, RISK_FREE],
    }
)

x_enc = alt.X(
    RISK.translate(ESCAPE),
    type="quantitative",
    title=RISK,
    scale=alt.Scale(domain=[0, curves_df[RISK].max() * 1.05], nice=False),
    axis=alt.Axis(format=".0%"),
)
y_enc = alt.Y(
    RETURN.translate(ESCAPE),
    type="quantitative",
    title=RETURN,
    scale=alt.Scale(domain=[0, curves_df[RETURN].max() * 1.08], nice=False),
    axis=alt.Axis(format=".0%"),
)

sharpe_lo, sharpe_hi = cloud_df[SHARPE].min(), cloud_df[SHARPE].max()
sharpe_ticks = [round(v, 2) for v in np.arange(np.ceil(sharpe_lo / 0.02) * 0.02, sharpe_hi, 0.02)]

cloud = (
    alt.Chart(cloud_df)
    .mark_circle(size=25, opacity=0.4)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            SHARPE,
            type="quantitative",
            title=SHARPE,
            scale=alt.Scale(
                domain=[sharpe_lo + p * (sharpe_hi - sharpe_lo) for p, _ in SEQ_MARKS],
                range=[c for _, c in SEQ_MARKS],
                interpolate="rgb",
            ),
            legend=alt.Legend(
                orient="right", gradientLength=200, direction="vertical", values=sharpe_ticks, format=".2f"
            ),
        ),
        tooltip=[
            alt.Tooltip(RISK.translate(ESCAPE), title=RISK, format=".3f"),
            alt.Tooltip(RETURN.translate(ESCAPE), title=RETURN, format=".3f"),
            alt.Tooltip(SHARPE, title=SHARPE, format=".2f"),
        ],
    )
)

curves = (
    alt.Chart(curves_df)
    .mark_line(strokeWidth=2.5)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            CURVE,
            type="nominal",
            title=None,
            scale=alt.Scale(domain=["Efficient frontier", "Capital market line"], range=[INK, IMPRINT_PALETTE[0]]),
            legend=alt.Legend(symbolType="stroke", symbolStrokeWidth=3),
        ),
        strokeDash=alt.StrokeDash(
            CURVE,
            type="nominal",
            scale=alt.Scale(domain=["Efficient frontier", "Capital market line"], range=[[1, 0], [6, 4]]),
            legend=None,
        ),
        order=alt.Order(CURVE, type="nominal"),
    )
)

key_points = (
    alt.Chart(key_df)
    .mark_point(size=170, filled=True, stroke=PAGE_BG, strokeWidth=1.5, opacity=1)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            PORTFOLIO,
            type="nominal",
            title="Key portfolios",
            scale=alt.Scale(domain=key_df[PORTFOLIO].tolist(), range=IMPRINT_PALETTE[1:4]),
            legend=alt.Legend(symbolType="diamond"),
        ),
        shape=alt.Shape(
            PORTFOLIO,
            type="nominal",
            scale=alt.Scale(domain=key_df[PORTFOLIO].tolist(), range=["diamond", "square", "triangle-up"]),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip(PORTFOLIO, title=PORTFOLIO),
            alt.Tooltip(RISK.translate(ESCAPE), title=RISK, format=".3f"),
            alt.Tooltip(RETURN.translate(ESCAPE), title=RETURN, format=".3f"),
        ],
    )
)

title = "frontier-efficient · python · altair · anyplot.ai"
chart = (
    alt.layer(cloud, curves, key_points)
    .resolve_scale(color="independent", shape="independent", strokeDash="independent")
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        padding=10,
        title=alt.Title(title, fontSize=16, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        labelFontSize=10,
        titleColor=INK,
        titleFontSize=12,
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=6,
        labelColor=INK_SOFT,
        titleColor=INK,
        titleFontSize=10,
        labelFontSize=10,
        symbolSize=90,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad (never crop) the render to the canonical 3200 x 1800 canvas
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.width > TW or img.height > TH:
    raise SystemExit(f"altair render {img.size} exceeds the {TW}x{TH} target; shrink width/height")
canvas = Image.new("RGB", (TW, TH), PAGE_BG)
canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
canvas.save(f"plot-{THEME}.png")
