"""anyplot.ai
rug-basic: Basic Rug Plot
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-25
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1

# Column constants
VALUES = "Response Time (ms)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("latency.csv")
# Trimodal server latency: cache hit, computed response, cold start.
rng = np.random.default_rng(42)
df = pd.DataFrame({VALUES: np.concatenate([rng.normal(20, 3, 60), rng.normal(60, 6, 55), rng.normal(100, 9, 35)])})

# Plot
values = df[VALUES].dropna().to_numpy()
x_kde = np.linspace(values.min() - 5, values.max() + 5, 400)
density = stats.gaussian_kde(values, bw_method="scott")(x_kde)
rug_y = np.full_like(values, -density.max() * 0.06)

# Figure
fig = go.Figure()

# Filled KDE density curve
fig.add_trace(
    go.Scatter(
        x=x_kde,
        y=density,
        mode="lines",
        line=dict(color=BRAND, width=2.5),
        fill="tozeroy",
        fillcolor="rgba(0,158,115,0.15)",
        name="Density (KDE)",
        hovertemplate="Response Time: %{x:.1f} ms<br>Density: %{y:.4f}<extra></extra>",
    )
)

# Rug ticks — individual observations as vertical marks below the x-axis
fig.add_trace(
    go.Scatter(
        x=values,
        y=rug_y,
        mode="markers",
        marker=dict(symbol="line-ns", size=20, line=dict(width=1.5, color=BRAND), color=BRAND),
        opacity=0.65,
        name="Observations",
        hovertemplate="Response Time: %{x:.2f} ms<extra></extra>",
    )
)

# Layout
fig.update_layout(
    autosize=False,
    title=dict(text="rug-basic · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5, xanchor="center"),
    xaxis=dict(
        title=dict(text=VALUES, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        showgrid=True,
        gridcolor=GRID,
        gridwidth=1,
        zeroline=False,
        linecolor=INK_SOFT,
        showline=True,
    ),
    yaxis=dict(
        title=dict(text="Density", font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        showgrid=False,
        tickmode="array",
        tickvals=np.linspace(0, density.max(), 5),
        tickformat=".3f",
        zeroline=True,
        zerolinecolor=INK_SOFT,
        zerolinewidth=1,
        linecolor=INK_SOFT,
        showline=True,
        range=[-density.max() * 0.15, density.max() * 1.15],
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    legend=dict(
        bgcolor=ELEVATED_BG, bordercolor=INK_SOFT, borderwidth=1, font=dict(size=10, color=INK_SOFT), x=0.78, y=0.95
    ),
    margin=dict(l=70, r=40, t=70, b=55),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
