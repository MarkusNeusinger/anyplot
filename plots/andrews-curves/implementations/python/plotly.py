"""anyplot.ai
andrews-curves: Andrews Curves for Multivariate Data
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-15
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.datasets import load_iris


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

VARIABLES = ["Sepal length", "Sepal width", "Petal length", "Petal width"]  # role: variable_
SPECIES = "Species"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
iris = load_iris()
df = pd.DataFrame(iris.data, columns=VARIABLES)
df[SPECIES] = iris.target_names[iris.target]

# Plot
groups = list(df[SPECIES].dropna().unique())
values = df[VARIABLES].to_numpy(dtype=float)
normalized = (values - values.mean(axis=0)) / values.std(axis=0)

# Andrews basis: 1/sqrt(2), sin t, cos t, sin 2t, cos 2t, ...
t = np.linspace(-np.pi, np.pi, 200)
basis = [np.full_like(t, 1 / np.sqrt(2))]
for j in range(1, len(VARIABLES)):
    freq = (j + 1) // 2
    basis.append(np.sin(freq * t) if j % 2 == 1 else np.cos(freq * t))
curves = normalized @ np.array(basis)

fig = go.Figure()
for g, group in enumerate(groups):
    color = IMPRINT_PALETTE[g]
    for curve in curves[(df[SPECIES] == group).to_numpy()]:
        fig.add_trace(
            go.Scatter(
                x=t,
                y=curve,
                mode="lines",
                line=dict(color=color, width=1.5),
                opacity=0.4,
                name=group,
                legendgroup=group,
                showlegend=False,
                hovertemplate=f"{group}<br>t: %{{x:.2f}}<br>f(t): %{{y:.2f}}<extra></extra>",
            )
        )
    # Legend-only trace: full opacity so the legend glyph keeps the Imprint color
    fig.add_trace(
        go.Scatter(x=[None], y=[None], mode="lines", line=dict(color=color, width=3), name=group, legendgroup=group)
    )

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title=dict(
        text="andrews-curves · python · plotly · anyplot.ai", font=dict(size=20, color=INK), x=0.5, xanchor="center"
    ),
    xaxis=dict(
        title=dict(text="Parameter t (radians)", font=dict(size=16, color=INK)),
        tickfont=dict(size=14, color=INK_SOFT),
        gridcolor=GRID,
        gridwidth=0.5,
        zeroline=True,
        zerolinecolor=GRID,
        zerolinewidth=1,
        linecolor=INK_SOFT,
        range=[-np.pi, np.pi],
        tickvals=[-np.pi, -np.pi / 2, 0, np.pi / 2, np.pi],
        ticktext=["-π", "-π/2", "0", "π/2", "π"],
    ),
    yaxis=dict(
        title=dict(text="f(t) (normalized units)", font=dict(size=16, color=INK)),
        tickfont=dict(size=14, color=INK_SOFT),
        gridcolor=GRID,
        gridwidth=0.5,
        zeroline=True,
        zerolinecolor=GRID,
        zerolinewidth=1,
        linecolor=INK_SOFT,
        range=[curves.min() * 1.1, curves.max() * 1.3],
    ),
    legend=dict(
        font=dict(size=13, color=INK_SOFT),
        x=0.99,
        y=0.99,
        xanchor="right",
        yanchor="top",
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        tracegroupgap=0,
    ),
    margin=dict(l=80, r=40, t=60, b=60),
    plot_bgcolor=PAGE_BG,
    paper_bgcolor=PAGE_BG,
    font=dict(color=INK),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
