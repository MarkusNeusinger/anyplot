""" anyplot.ai
frontier-efficient: Efficient Frontier for Portfolio Optimization
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    ggplot,
    ggsave,
    labs,
    scale_color_gradientn,
    theme,
    theme_minimal,
)
from scipy.optimize import minimize


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored points on the page), per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
RISK_FREE_RATE = 0.03  # annual risk-free rate behind the Sharpe ratio

# Columns: set these to your table's column names
RISK = "Risk (Standard Deviation)"  # role: risk
RETURN = "Expected Return"  # role: return
SET = "Portfolio set"  # role: extra
RANDOM, FRONTIER = "Random", "Efficient frontier"

# Data: replace this block with your own table, for example df = pd.read_csv("portfolios.csv")
np.random.seed(42)
n_assets = 5
expected_returns = np.array([0.08, 0.12, 0.15, 0.10, 0.18])
cov_matrix = np.array(
    [
        [0.04, 0.01, 0.02, 0.01, 0.02],
        [0.01, 0.09, 0.03, 0.02, 0.04],
        [0.02, 0.03, 0.16, 0.04, 0.06],
        [0.01, 0.02, 0.04, 0.06, 0.03],
        [0.02, 0.04, 0.06, 0.03, 0.25],
    ]
)
weights = np.random.dirichlet(np.ones(n_assets), size=300)
random_returns = weights @ expected_returns
random_risks = np.sqrt(np.diag(weights @ cov_matrix @ weights.T))

target_returns = np.linspace(expected_returns.min() + 0.01, expected_returns.max() - 0.01, 100)
frontier_risks, frontier_returns = [], []
for target in target_returns:
    constraints = [
        {"type": "eq", "fun": lambda w: np.sum(w) - 1},
        {"type": "eq", "fun": lambda w, t=target: w @ expected_returns - t},
    ]
    result = minimize(
        lambda w: w @ cov_matrix @ w,
        np.ones(n_assets) / n_assets,
        method="SLSQP",
        bounds=[(0, 1)] * n_assets,
        constraints=constraints,
    )
    if result.success:
        frontier_risks.append(np.sqrt(result.fun))
        frontier_returns.append(target)

df = pd.DataFrame(
    {
        RISK: np.concatenate([random_risks, frontier_risks]),
        RETURN: np.concatenate([random_returns, frontier_returns]),
        SET: [RANDOM] * len(random_risks) + [FRONTIER] * len(frontier_risks),
    }
)

# Plot: reads only df and the constants above
SHARPE = "Sharpe Ratio"
df[SHARPE] = (df[RETURN] - RISK_FREE_RATE) / df[RISK]
cloud = df[df[SET] == RANDOM]
curve = df[df[SET] == FRONTIER].reset_index(drop=True)

# Label offsets as fractions of the data range keep the text clear of the cloud
risk_span = df[RISK].max() - df[RISK].min()
return_span = df[RETURN].max() - df[RETURN].min()

# The efficient branch starts at the minimum-variance portfolio; a table without a frontier shows the cloud only
frontier_layers = []
if not curve.empty:
    min_var = curve.loc[curve[RISK].idxmin()]
    curve = curve[curve[RETURN] >= min_var[RETURN]]
    max_sharpe = curve.loc[curve[SHARPE].idxmax()]
    frontier_layers = [
        geom_line(curve, aes(x=RISK, y=RETURN), color=IMPRINT_PALETTE[0], size=1.4),
        annotate("point", x=min_var[RISK], y=min_var[RETURN], color=IMPRINT_PALETTE[4], size=4, shape="s"),
        annotate("point", x=max_sharpe[RISK], y=max_sharpe[RETURN], color=IMPRINT_PALETTE[4], size=4, shape="D"),
        annotate(
            "text",
            x=min_var[RISK] + 0.025 * risk_span,
            y=min_var[RETURN],
            label="Min Var",
            size=9,
            ha="left",
            color=INK,
        ),
        annotate(
            "text",
            x=max_sharpe[RISK] - 0.02 * risk_span,
            y=max_sharpe[RETURN] + 0.04 * return_span,
            label="Max Sharpe",
            size=9,
            ha="right",
            color=INK,
        ),
    ]
sharpe_step = 0.04
sharpe_breaks = None  # automatic breaks when the table has no random portfolios
if cloud[SHARPE].notna().any():
    sharpe_low, sharpe_high = cloud[SHARPE].min(), cloud[SHARPE].max()
    sharpe_breaks = np.arange(np.ceil(sharpe_low / sharpe_step) * sharpe_step, sharpe_high, sharpe_step).round(2)

plot = (
    ggplot()
    + geom_point(cloud, aes(x=RISK, y=RETURN, color=SHARPE), size=2, alpha=0.6)
    + frontier_layers
    + scale_color_gradientn(
        colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS], breaks=sharpe_breaks, name=SHARPE
    )
    + labs(x=RISK, y=RETURN, title="frontier-efficient · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
        panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_line=element_line(color=INK_SOFT),
        plot_title=element_text(size=12, color=INK),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
    )
)

# Save
ggsave(plot, filename=f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
