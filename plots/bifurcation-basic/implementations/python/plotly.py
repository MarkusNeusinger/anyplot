"""anyplot.ai
bifurcation-basic: Bifurcation Diagram for Dynamical Systems
Library: plotly 6.8.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-17
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (Imprint palette + adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1 — always first series

# Columns: set these to your table's column names
PARAMETER = "Growth Rate (r)"  # role: parameter
STATE = "Steady-State Population (x)"  # role: state

# Data: replace this block with your own table, for example df = pd.read_csv("orbits.csv")
# Logistic map x(n+1) = r * x(n) * (1 - x(n))
r_values = np.linspace(2.5, 4.0, 2000)
transient = 200
iterations = 100

r_all = []
x_all = []

for r in r_values:
    x = 0.5
    for _ in range(transient):
        x = r * x * (1.0 - x)
    for _ in range(iterations):
        x = r * x * (1.0 - x)
        r_all.append(r)
        x_all.append(x)

df = pd.DataFrame({PARAMETER: r_all, STATE: x_all})

# Plot
fig = go.Figure()

fig.add_trace(
    go.Scatter(
        x=df[PARAMETER],
        y=df[STATE],
        mode="markers",
        marker={"size": 1, "color": BRAND, "opacity": 0.18},
        showlegend=False,
        hovertemplate="r = %{x:.4f}<br>x = %{y:.4f}<extra></extra>",
    )
)

# Key bifurcation points — vertical reference lines + annotations
# Period-4 and Period-8 are only 0.095 r-units apart, so they're staggered
# vertically to avoid overlap at 3200×1800.
bifurcation_points = [
    (3.0, "Period-2", "center", 1.04),
    (3.449, "Period-4", "center", 1.04),
    (3.544, "Period-8", "right", 1.22),
    (3.5699, "Chaos onset", "left", 1.04),
]

annotations = []
vline_color = "rgba(174,48,48,0.40)"  # Imprint matte red, subdued

for r_bif, label, xanchor, y_pos in bifurcation_points:
    fig.add_vline(x=r_bif, line={"color": vline_color, "width": 1.5, "dash": "dot"})
    annotations.append(
        {
            "x": r_bif,
            "y": y_pos,
            "yref": "paper",
            "text": f"<b>{label}</b><br>r ≈ {r_bif}",
            "showarrow": False,
            "font": {"size": 12, "color": INK_SOFT, "family": "Arial, sans-serif"},
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "borderpad": 4,
            "xanchor": xanchor,
        }
    )

# Title — scale fontsize if longer than 67-char baseline
title = "Logistic Map · bifurcation-basic · python · plotly · anyplot.ai"
n = len(title)
ratio = 67 / n if n > 67 else 1.0
title_fontsize = max(11, round(16 * ratio))

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": title,
        "font": {"size": title_fontsize, "color": INK, "family": "Arial, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
    },
    xaxis={
        "title": {"text": PARAMETER, "font": {"size": 12, "color": INK}, "standoff": 12},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "showline": True,
        "mirror": False,
        "range": [df[PARAMETER].min() - 0.05, df[PARAMETER].max() + 0.05],
        "zeroline": False,
        "dtick": 0.25,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": STATE, "font": {"size": 12, "color": INK}, "standoff": 12},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "showline": True,
        "mirror": False,
        "gridwidth": 1,
        "gridcolor": GRID,
        "range": [-0.05, 1.05],
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    margin={"l": 80, "r": 40, "t": 150, "b": 70},
    annotations=annotations,
    hoverlabel={"bgcolor": ELEVATED_BG, "font_size": 12, "font_color": INK},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
