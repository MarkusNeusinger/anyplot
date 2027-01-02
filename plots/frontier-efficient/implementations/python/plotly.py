"""anyplot.ai
frontier-efficient: Efficient Frontier for Portfolio Optimization
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.optimize import minimize


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Imprint sequential ramp (marks stops, per theme) for the Sharpe ratio colored points
IMPRINT_SEQ = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
RISK_FREE_RATE = 0.03  # annual return of the risk-free asset
N_SHOWN = 300  # portfolios drawn as the scatter cloud; the rest only trace the frontier
N_FRONTIER = 200  # target returns at which the lowest-risk portfolio is solved

# Columns: set these to your table's column names
RISK = "Risk (standard deviation)"  # role: risk
RETURN = "Expected return (annual)"  # role: return

# Data: replace this block with your own table, for example df = pd.read_csv("portfolios.csv")
# One row per simulated portfolio: the first N_SHOWN rows form the scatter cloud,
# the remaining rows are the larger pool that traces the efficient frontier.
np.random.seed(42)
expected_returns = np.array([0.08, 0.12, 0.15, 0.10, 0.18])
cov_matrix = np.array(
    [
        [0.04, 0.01, 0.02, 0.01, 0.02],
        [0.01, 0.06, 0.02, 0.01, 0.03],
        [0.02, 0.02, 0.09, 0.02, 0.04],
        [0.01, 0.01, 0.02, 0.05, 0.02],
        [0.02, 0.03, 0.04, 0.02, 0.12],
    ]
)
weights = np.random.random((N_SHOWN + 50000, len(expected_returns)))
weights /= weights.sum(axis=1, keepdims=True)
df = pd.DataFrame(weights, columns=[f"Weight of asset {i + 1}" for i in range(weights.shape[1])])
df[RISK] = np.sqrt(np.einsum("ij,jk,ik->i", weights, cov_matrix, weights))
df[RETURN] = weights @ expected_returns

# Plot: reads only df and the constants above
SHARPE = "Sharpe ratio"
df = df.dropna()
df[SHARPE] = (df[RETURN] - RISK_FREE_RATE) / df[RISK]
shown = df.iloc[:N_SHOWN]

# Asset model recovered from the portfolios: return is linear in the weights, variance quadratic
w_all = df.drop(columns=[RISK, RETURN, SHARPE]).to_numpy()
n_assets = w_all.shape[1]
pairs = [(i, j) for i in range(n_assets) for j in range(i, n_assets)]
w_pairs = np.column_stack([w_all[:, i] * w_all[:, j] for i, j in pairs])
expected_returns = np.linalg.lstsq(w_all, df[RETURN].to_numpy(), rcond=None)[0]
coef = np.linalg.lstsq(w_pairs, df[RISK].to_numpy() ** 2, rcond=None)[0]
cov_matrix = np.zeros((n_assets, n_assets))
for (i, j), c in zip(pairs, coef, strict=True):
    cov_matrix[i, j] = cov_matrix[j, i] = c if i == j else c / 2

# Efficient frontier: the lowest risk for each target return (long-only, fully invested),
# from the minimum variance portfolio up to the highest-return asset
constraints = [{"type": "eq", "fun": lambda w: w.sum() - 1}]
solver = {"bounds": [(0, 1)] * n_assets, "method": "SLSQP", "options": {"ftol": 1e-12, "maxiter": 500}}
w_start = np.full(n_assets, 1 / n_assets)
w_minvar = minimize(lambda w: w @ cov_matrix @ w, w_start, constraints=constraints, **solver).x
targets = np.linspace(w_minvar @ expected_returns, expected_returns.max(), N_FRONTIER)
frontier_risk = []
w_prev = w_minvar
for target in targets:
    pinned = [*constraints, {"type": "eq", "fun": lambda w, t=target: w @ expected_returns - t}]
    w_prev = minimize(lambda w: w @ cov_matrix @ w, w_prev, constraints=pinned, **solver).x
    frontier_risk.append(np.sqrt(w_prev @ cov_matrix @ w_prev))
frontier = pd.DataFrame({RISK: frontier_risk, RETURN: targets})
frontier[SHARPE] = (frontier[RETURN] - RISK_FREE_RATE) / frontier[RISK]

# Key portfolios sit on the frontier: its leftmost point, and the tangency point of the capital market line
min_var = frontier.loc[frontier[RISK].idxmin()]
max_sharpe = frontier.loc[frontier[SHARPE].idxmax()]

x_max = max(shown[RISK].max(), frontier[RISK].max()) * 1.05
y_max = max(shown[RETURN].max(), frontier[RETURN].max()) * 1.08
cml_x = np.array([0.0, x_max])
cml_y = RISK_FREE_RATE + max_sharpe[SHARPE] * cml_x

fig = go.Figure()

fig.add_trace(
    go.Scatter(
        x=shown[RISK],
        y=shown[RETURN],
        mode="markers",
        marker={
            "size": 5,
            "color": shown[SHARPE],
            "colorscale": IMPRINT_SEQ,
            "colorbar": {
                "title": {"text": SHARPE, "font": {"size": 12, "color": INK}},
                "tickfont": {"size": 10, "color": INK_SOFT},
                "thickness": 14,
                "len": 0.6,
                "outlinewidth": 0,
            },
        },
        name="Random portfolios",
        hovertemplate="Risk: %{x:.2%}<br>Return: %{y:.2%}<br>Sharpe: %{marker.color:.2f}<extra></extra>",
    )
)

fig.add_trace(
    go.Scatter(
        x=cml_x,
        y=cml_y,
        mode="lines",
        line={"color": IMPRINT_PALETTE[1], "width": 2, "dash": "dash"},
        name="Capital market line",
        hoverinfo="skip",
    )
)

fig.add_trace(
    go.Scatter(
        x=frontier[RISK],
        y=frontier[RETURN],
        mode="lines",
        line={"color": IMPRINT_PALETTE[0], "width": 4},
        name="Efficient frontier",
        hovertemplate="Risk: %{x:.2%}<br>Return: %{y:.2%}<extra></extra>",
    )
)

fig.add_trace(
    go.Scatter(
        x=[0],
        y=[RISK_FREE_RATE],
        mode="markers",
        marker={"size": 9, "color": INK_SOFT, "line": {"width": 1.5, "color": PAGE_BG}},
        name=f"Risk-free rate ({RISK_FREE_RATE:.0%})",
        hovertemplate="Risk: 0%<br>Return: %{y:.2%}<extra></extra>",
    )
)

fig.add_trace(
    go.Scatter(
        x=[min_var[RISK]],
        y=[min_var[RETURN]],
        mode="markers",
        marker={"size": 13, "color": IMPRINT_PALETTE[2], "symbol": "diamond", "line": {"width": 1.5, "color": PAGE_BG}},
        name="Minimum variance",
        hovertemplate="Risk: %{x:.2%}<br>Return: %{y:.2%}<extra></extra>",
    )
)

fig.add_trace(
    go.Scatter(
        x=[max_sharpe[RISK]],
        y=[max_sharpe[RETURN]],
        mode="markers",
        marker={"size": 15, "color": IMPRINT_PALETTE[3], "symbol": "star", "line": {"width": 1.5, "color": PAGE_BG}},
        name="Maximum Sharpe ratio",
        hovertemplate="Risk: %{x:.2%}<br>Return: %{y:.2%}<extra></extra>",
    )
)

# Style
fig.update_layout(
    title={
        "text": "frontier-efficient · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": RISK, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickformat": ".0%",
        "range": [0, x_max],
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    yaxis={
        "title": {"text": RETURN, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickformat": ".0%",
        "range": [0, y_max],
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.02,
        "y": 0.98,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    autosize=False,
    margin={"l": 70, "r": 30, "t": 60, "b": 55},
    width=800,
    height=450,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
