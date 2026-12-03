"""anyplot.ai
frontier-efficient: Efficient Frontier for Portfolio Optimization
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_gradientn,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (colored points on the page), per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
RISK_FREE_RATE = 0.03  # annual risk-free rate for the Sharpe ratio and the capital market line

# Columns: set these to your table's column names
RISK = "Annualized risk, σ (%)"  # role: risk
RETURN = "Expected annual return (%)"  # role: return
SHARPE = "Sharpe ratio"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("portfolios.csv")
np.random.seed(42)
n_assets = 6
n_portfolios = 300
asset_returns = np.array([0.08, 0.10, 0.12, 0.15, 0.07, 0.18])
asset_volatility = np.array([0.12, 0.15, 0.18, 0.25, 0.10, 0.30])
corr_matrix = np.array(
    [
        [1.00, 0.30, 0.25, 0.20, 0.50, 0.15],
        [0.30, 1.00, 0.40, 0.35, 0.25, 0.30],
        [0.25, 0.40, 1.00, 0.50, 0.20, 0.45],
        [0.20, 0.35, 0.50, 1.00, 0.15, 0.60],
        [0.50, 0.25, 0.20, 0.15, 1.00, 0.10],
        [0.15, 0.30, 0.45, 0.60, 0.10, 1.00],
    ]
)
cov_matrix = np.outer(asset_volatility, asset_volatility) * corr_matrix

portfolio_returns = []
portfolio_risks = []
for _ in range(n_portfolios):
    weights = np.random.random(n_assets)
    weights /= np.sum(weights)
    portfolio_returns.append(np.sum(weights * asset_returns))
    portfolio_risks.append(np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights))))

# Frontier: lowest-risk random portfolio near each target return
frontier_risks = []
frontier_returns = []
for target in np.linspace(0.07, 0.18, 50):
    best_risk = float("inf")
    best_return = target
    for _ in range(2000):
        weights = np.random.random(n_assets)
        weights /= np.sum(weights)
        port_return = np.sum(weights * asset_returns)
        port_vol = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
        if abs(port_return - target) < 0.003 and port_vol < best_risk:
            best_risk = port_vol
            best_return = port_return
    if best_risk < float("inf"):
        frontier_risks.append(best_risk)
        frontier_returns.append(best_return)

risks = np.array(portfolio_risks + frontier_risks)
returns = np.array(portfolio_returns + frontier_returns)
df = pd.DataFrame({RISK: risks * 100, RETURN: returns * 100, SHARPE: (returns - RISK_FREE_RATE) / risks})

# Plot: reads only df and the constants above
# Efficient frontier: portfolios that beat every lower-risk portfolio on return
by_risk = df.sort_values(RISK)
frontier = by_risk[by_risk[RETURN] > by_risk[RETURN].cummax().shift(fill_value=-np.inf)]
cloud = df

min_var = frontier.loc[frontier[RISK].idxmin()]
max_sharpe = frontier.loc[frontier[SHARPE].idxmax()]
special = pd.DataFrame(
    {
        RISK: [min_var[RISK], max_sharpe[RISK]],
        RETURN: [min_var[RETURN], max_sharpe[RETURN]],
        "label": ["Minimum variance", "Maximum Sharpe"],
    }
)

# Capital market line: from the risk-free rate at zero risk through the tangency portfolio
cml_risks = np.array([0.0, max_sharpe[RISK] * 1.8])
cml = pd.DataFrame({RISK: cml_risks, RETURN: RISK_FREE_RATE * 100 + max_sharpe[SHARPE] * cml_risks})

title = "frontier-efficient · python · letsplot · anyplot.ai"

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    plot_title=element_text(size=16, color=INK),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(size=10, color=INK_SOFT),
    legend_title=element_text(size=11, color=INK),
    legend_position="right",
)

plot = (
    ggplot()
    + geom_point(data=cloud, mapping=aes(x=RISK, y=RETURN, color=SHARPE), size=2.2, alpha=0.65)
    + geom_line(data=cml, mapping=aes(x=RISK, y=RETURN), color=INK_SOFT, size=0.8, linetype="dashed")
    + geom_line(data=frontier, mapping=aes(x=RISK, y=RETURN), color=INK, size=1.6)
    + geom_point(
        data=special,
        mapping=aes(x=RISK, y=RETURN, fill="label"),
        color=INK,
        size=6,
        shape=23,
        stroke=1.2,
        show_legend=False,
    )
    + geom_text(
        data=special,
        mapping=aes(x=RISK, y=RETURN, label="label"),
        color=INK,
        size=4,
        hjust="left",
        nudge_x=0.4,
        nudge_y=-0.6,
        show_legend=False,
    )
    + scale_color_gradientn(colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)])
    + scale_x_continuous(format="{.0f}%")
    + scale_y_continuous(format="{.0f}%")
    + scale_fill_manual(values=[IMPRINT_PALETTE[1], IMPRINT_PALETTE[3]])
    + labs(title=title)
    + ggsize(800, 450)
    + theme_minimal()
    + anyplot_theme
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
