"""anyplot.ai
andrews-curves: Andrews Curves for Multivariate Data
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-15
"""

import os

import numpy as np
import plotly.graph_objects as go
from sklearn.datasets import load_iris


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
VARIABLES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]  # role: variable_
SPECIES = "Species"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
iris = load_iris(as_frame=True)
df = iris.data.set_axis(VARIABLES, axis=1)
df[SPECIES] = iris.target.map(dict(enumerate(iris.target_names)))

# Plot
# Normalize each variable to zero mean and unit variance so no variable dominates
normalized = (df[VARIABLES] - df[VARIABLES].mean()) / df[VARIABLES].std(ddof=0)

# Parameter t over one full period, dense enough for smooth curves
t = np.linspace(-np.pi, np.pi, 200)

# Andrews basis: 1/sqrt(2), sin t, cos t, sin 2t, cos 2t, ...
basis = [np.full_like(t, 1 / np.sqrt(2))]
for j in range(1, len(VARIABLES)):
    harmonic = (j + 1) // 2
    basis.append(np.sin(harmonic * t) if j % 2 == 1 else np.cos(harmonic * t))
curves = normalized.to_numpy() @ np.array(basis)

fig = go.Figure()
groups = list(df[SPECIES].unique())

# Legend-only traces: full-opacity glyphs, one entry per species
for i, group in enumerate(groups):
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="lines",
            line=dict(color=IMPRINT_PALETTE[i], width=3),
            name=str(group),
            legendgroup=str(group),
        )
    )

# One translucent curve per observation
for i, group in enumerate(groups):
    for curve in curves[(df[SPECIES] == group).fillna(False).to_numpy(dtype=bool)]:
        fig.add_trace(
            go.Scatter(
                x=t,
                y=curve,
                mode="lines",
                line=dict(color=IMPRINT_PALETTE[i], width=1.5),
                opacity=0.4,
                name=str(group),
                legendgroup=str(group),
                showlegend=False,
                hovertemplate=f"{group}<br>t: %{{x:.2f}}<br>f(t): %{{y:.2f}}<extra></extra>",
            )
        )

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin=dict(l=80, r=40, t=60, b=60),
    title=dict(
        text="andrews-curves · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5, xanchor="center"
    ),
    xaxis=dict(
        title=dict(text="Parameter t (radians)", font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        gridcolor=GRID,
        gridwidth=0.5,
        zeroline=True,
        zerolinecolor=GRID,
        zerolinewidth=1,
        linecolor=INK_SOFT,
        range=[t.min(), t.max()],
        tickvals=np.pi * np.arange(-2, 3) / 2,
        ticktext=["-π", "-π/2", "0", "π/2", "π"],
    ),
    yaxis=dict(
        title=dict(text="f(t) (normalized units)", font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        gridcolor=GRID,
        gridwidth=0.5,
        zeroline=True,
        zerolinecolor=GRID,
        zerolinewidth=1,
        linecolor=INK_SOFT,
    ),
    legend=dict(
        title=dict(text=SPECIES, font=dict(size=11, color=INK)),
        font=dict(size=11, color=INK_SOFT),
        x=0.98,
        y=0.98,
        xanchor="right",
        yanchor="top",
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
    ),
    plot_bgcolor=PAGE_BG,
    paper_bgcolor=PAGE_BG,
    font=dict(color=INK),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
