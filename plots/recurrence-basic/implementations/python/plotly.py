"""anyplot.ai
recurrence-basic: Recurrence Plot for Nonlinear Time Series
Library: plotly 6.8.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import os
import sys


# Remove this script's directory from sys.path so "plotly.py" doesn't shadow the installed package
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.integrate import solve_ivp
from scipy.spatial.distance import cdist


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 marks the recurrent pairs, identical in both themes
BRAND = "#009E73"

# Constants
EMBEDDING_DIM = 3  # time-delay embedding dimension (Takens' theorem)
DELAY = 5  # samples between embedding coordinates
RECURRENCE_RATE = 15  # percentile of all pairwise distances used as the threshold

# Columns: set these to your table's column names
TIME = "Time index"  # role: time
VALUE = "Lorenz x(t)"  # role: value
THRESHOLD = "Distance threshold"  # role: threshold

# Data: replace this block with your own table, for example df = pd.read_csv("series.csv")
sol = solve_ivp(
    lambda t, s: [10 * (s[1] - s[0]), s[0] * (28 - s[2]) - s[1], s[0] * s[1] - (8 / 3) * s[2]],
    [0, 50],
    [1.0, 1.0, 1.0],
    dense_output=True,
    max_step=0.01,
)
t_eval = np.linspace(10, 50, 500)  # skip the initial transient
df = pd.DataFrame({TIME: np.arange(len(t_eval)), VALUE: sol.sol(t_eval)[0]})

# Plot: reads only df and the constants above
series = df[VALUE].to_numpy()
n_embedded = len(series) - (EMBEDDING_DIM - 1) * DELAY
embedded = np.column_stack([series[i * DELAY : i * DELAY + n_embedded] for i in range(EMBEDDING_DIM)])

# Binary recurrence matrix: 1 where the Euclidean distance is within the threshold
distance_matrix = cdist(embedded, embedded, metric="euclidean")
threshold = np.percentile(distance_matrix, RECURRENCE_RATE)
recurrence_matrix = (distance_matrix <= threshold).astype(float)
indices = df[TIME].to_numpy()[:n_embedded]

fig = go.Figure(
    go.Heatmap(
        z=recurrence_matrix,
        x=indices,
        y=indices,
        colorscale=[[0.0, PAGE_BG], [1.0, BRAND]],
        zmin=0,
        zmax=1,
        showscale=False,
        hovertemplate="i: %{x}<br>j: %{y}<br>Recurrent: %{z}<extra></extra>",
    )
)

axis_style = {
    "tickfont": {"size": 10, "color": INK_SOFT},
    "showgrid": False,
    "zeroline": False,
    "showline": True,
    "mirror": True,
    "linecolor": INK_SOFT,
}
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Palatino, Georgia, serif"},
    title={
        "text": "recurrence-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    margin={"l": 80, "r": 40, "t": 60, "b": 60},
)
fig.update_xaxes(title={"text": f"{TIME} (i)", "font": {"size": 12, "color": INK}}, **axis_style)
fig.update_yaxes(
    title={"text": f"{TIME} (j)", "font": {"size": 12, "color": INK}},
    scaleanchor="x",
    scaleratio=1,
    constrain="domain",
    **axis_style,
)

# Save — theme-suffixed PNG + HTML (interactive)
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
