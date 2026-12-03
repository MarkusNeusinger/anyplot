"""anyplot.ai
frontier-efficient: Efficient Frontier for Portfolio Optimization
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-17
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
    scale_x_continuous,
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

# Imprint sequential ramp for marks (colored points on the page), low -> high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
RANDOM_LABEL = "Random portfolio"
FRONTIER_LABEL = "Efficient frontier"

# Columns: set these to your table's column names
RISK = "Risk (standard deviation)"  # role: risk
RETURN = "Expected return"  # role: return
SHARPE = "Sharpe ratio"  # role: extra
SERIES = "Series"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("portfolios.csv")
np.random.seed(42)

n_assets = 5
n_portfolios = 300
risk_free_rate = 0.03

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

weights = np.random.dirichlet(np.ones(n_assets), size=n_portfolios)
random_returns = weights @ expected_returns
random_risks = np.sqrt(np.diag(weights @ cov_matrix @ weights.T))

target_returns = np.linspace(expected_returns.min() + 0.01, expected_returns.max() - 0.01, 100)
frontier_risks = []
frontier_returns = []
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
        SERIES: [RANDOM_LABEL] * n_portfolios + [FRONTIER_LABEL] * len(frontier_risks),
    }
)
df[SHARPE] = (df[RETURN] - risk_free_rate) / df[RISK]

# Plot: reads only df and the constants above
random_df = df[df[SERIES] != FRONTIER_LABEL]
frontier_all = df[df[SERIES] == FRONTIER_LABEL]
if frontier_all.empty:  # a table without a computed frontier: take its non-dominated portfolios
    by_risk = df.sort_values(RISK)
    frontier_all = by_risk[by_risk[RETURN] >= by_risk[RETURN].cummax()]
min_var = frontier_all.loc[frontier_all[RISK].idxmin()]
frontier = frontier_all[frontier_all[RETURN] >= min_var[RETURN]]  # efficient branch only
max_sharpe = frontier.loc[frontier[SHARPE].idxmax()]

risk_span = df[RISK].max() - df[RISK].min()
return_span = df[RETURN].max() - df[RETURN].min()

plot = (
    ggplot()
    + geom_point(random_df, aes(x=RISK, y=RETURN, color=SHARPE), size=1.6, alpha=0.65)
    + geom_line(frontier, aes(x=RISK, y=RETURN), color=IMPRINT_PALETTE[0], size=1.6)
    + annotate("point", x=min_var[RISK], y=min_var[RETURN], color=INK, fill=IMPRINT_PALETTE[4], size=3.5, shape="s")
    + annotate(
        "point", x=max_sharpe[RISK], y=max_sharpe[RETURN], color=INK, fill=IMPRINT_PALETTE[1], size=3.5, shape="D"
    )
    + annotate(
        "text",
        x=min_var[RISK] - 0.025 * risk_span,
        y=min_var[RETURN],
        label="Minimum variance",
        size=8,
        ha="right",
        color=INK,
    )
    + annotate(
        "text",
        x=max_sharpe[RISK] - 0.025 * risk_span,
        y=max_sharpe[RETURN],
        label="Maximum Sharpe",
        size=8,
        ha="right",
        color=INK,
    )
    + scale_color_gradientn(colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS], name=SHARPE)
    + scale_x_continuous(limits=(df[RISK].min() - 0.4 * risk_span, df[RISK].max() + 0.03 * risk_span))
    + labs(x=RISK, y=RETURN, title="frontier-efficient · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.12),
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
ggsave(plot, filename=f"plot-{THEME}.png", dpi=400, width=8, height=4.5)
