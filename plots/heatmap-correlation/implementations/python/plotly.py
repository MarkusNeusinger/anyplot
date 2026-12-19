"""anyplot.ai
heatmap-correlation: Correlation Matrix Heatmap
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2026-12-19
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint diverging colormap — matte red (negative) -> theme midpoint -> blue (positive)
midpoint = PAGE_BG
imprint_div = [[0.0, "#AE3030"], [0.5, midpoint], [1.0, "#4467A3"]]

# Constants
STRONG = 0.7  # |r| at or above this is a strong pair (outlined and labelled "Strong")
MODERATE = 0.4  # |r| at or above this is a moderate pair


def cell_text_color(r):
    # Sample the fill the colorscale gives this r, then pick the legible ink —
    # the midpoint stop is theme-adaptive, so a fixed threshold on |r| would
    # pick the wrong tone for one of the two themes.
    fill = sample_colorscale(imprint_div, [float(np.clip((r + 1) / 2, 0, 1))])[0]
    red, green, blue = (float(v) for v in fill[4:-1].split(","))
    luminance = 0.299 * red + 0.587 * green + 0.114 * blue
    return "#1A1A17" if luminance > 140 else "#FAF8F1"


# Columns: set these to your table's labels
VARIABLES = [
    "Heart Rate",
    "Blood Pressure",
    "Cholesterol",
    "BMI",
    "Sleep Hours",
    "Exercise (hrs)",
    "Stress Level",
    "Resting O2",
]  # role: variable_

# Data: replace this block with your own table, one row per observation and one numeric column per variable
np.random.seed(42)

# Simulate observations with realistic health relationships
base = np.random.randn(200, len(VARIABLES))  # BMI (3) and Stress (6) stay independent columns
base[:, 1] = base[:, 0] * 0.65 + np.random.randn(200) * 0.4  # BP ~ Heart Rate
base[:, 2] = base[:, 0] * 0.5 + base[:, 3] * 0.6 + np.random.randn(200) * 0.4  # Cholesterol
base[:, 4] = -base[:, 6] * 0.7 + np.random.randn(200) * 0.4  # Sleep ~ -Stress
base[:, 5] = (
    -base[:, 0] * 0.5 - base[:, 6] * 0.4 + np.random.randn(200) * 0.5
)  # Exercise inversely related to HR and Stress
base[:, 7] = base[:, 4] * 0.6 + np.random.randn(200) * 0.5  # O2 ~ Sleep

df = pd.DataFrame(base, columns=VARIABLES)

# Plot: reads only df and the constants above
corr = df.corr(numeric_only=True)  # pairwise Pearson correlations of the variable columns
variables = list(corr.index)
n_vars = len(variables)
correlation_matrix = corr.to_numpy()
CORRELATION = "Pearson r"
AXIS_TITLE = "Health Metrics"

# Mask the strict upper triangle so each unique pair is shown once
mask = np.triu(np.ones_like(correlation_matrix, dtype=bool), k=1)
masked_corr = np.where(mask, np.nan, correlation_matrix)

# Numeric axis positions keep shape placement simple (see strong-pair highlight below)
positions = list(range(n_vars))

# Cell annotations — text color follows the actual interpolated cell color so it
# stays legible whether that cell renders light (near the theme midpoint) or a
# fully saturated red/blue (near the fixed scale endpoints).
annotations = []
for i in range(n_vars):
    for j in range(n_vars):
        if mask[i, j]:
            continue
        r = correlation_matrix[i, j]
        annotations.append(
            {"x": j, "y": i, "text": f"{r:.2f}", "showarrow": False, "font": {"size": 11, "color": cell_text_color(r)}}
        )

# Rich hover text interpreting correlation strength and direction
hover_text = []
for i in range(n_vars):
    row = []
    for j in range(n_vars):
        if mask[i, j]:
            row.append("")
        else:
            r = correlation_matrix[i, j]
            if abs(r) >= STRONG:
                strength = "Strong"
            elif abs(r) >= MODERATE:
                strength = "Moderate"
            else:
                strength = "Weak"
            direction = "positive" if r > 0 else "negative" if r < 0 else "none"
            row.append(
                f"<b>{variables[i]}</b> vs <b>{variables[j]}</b><br>"
                f"Correlation: <b>{r:.3f}</b><br>"
                f"Strength: {strength} {direction}"
            )
    hover_text.append(row)

# Heatmap — Imprint diverging scale, thin page-background gaps replace axis gridlines
fig = go.Figure(
    data=go.Heatmap(
        z=masked_corr,
        x=positions,
        y=positions,
        colorscale=imprint_div,
        zmin=-1,
        zmax=1,
        xgap=2,
        ygap=2,
        colorbar={
            "title": {"text": CORRELATION, "font": {"size": 11, "color": INK}},
            "tickfont": {"size": 10, "color": INK_SOFT},
            "thickness": 15,
            "len": 0.8,
            "tickvals": [-1, -0.5, 0, 0.5, 1],
            "outlinewidth": 0,
        },
        hoverongaps=False,
        hovertemplate="%{customdata}<extra></extra>",
        customdata=hover_text,
    )
)

# Highlight strong pairs (|r| >= 0.7, off-diagonal) with an outlined cell border —
# a real data-driven emphasis, not a simulated interaction. The stroke color
# contrasts against PAGE_BG (the xgap/ygap color the border sits on top of), not
# against the cell fill — otherwise a fill that interpolates near PAGE_BG makes
# the border blend into the surrounding gap and disappear.
for i in range(n_vars):
    for j in range(i):
        r = correlation_matrix[i, j]
        if abs(r) >= STRONG:
            fig.add_shape(
                type="rect",
                x0=j - 0.5,
                x1=j + 0.5,
                y0=i - 0.5,
                y1=i + 0.5,
                line={"color": INK, "width": 2.5},
                fillcolor="rgba(0,0,0,0)",
                layer="above",
            )

# Layout for 2400x2400 px (square — symmetric matrix)
fig.update_layout(
    autosize=False,
    title={
        "text": "heatmap-correlation · python · plotly · anyplot.ai",
        "font": {"size": 18, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "constrain": "domain",
        "title": {"text": AXIS_TITLE, "font": {"size": 13, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickmode": "array",
        "tickvals": positions,
        "ticktext": variables,
        "side": "bottom",
        "tickangle": 45,
        "showgrid": False,
        "zeroline": False,
        "showline": False,
    },
    yaxis={
        "scaleanchor": "x",
        "scaleratio": 1,
        "constrain": "domain",
        "title": {"text": AXIS_TITLE, "font": {"size": 13, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickmode": "array",
        "tickvals": positions,
        "ticktext": variables,
        "autorange": "reversed",
        "showgrid": False,
        "zeroline": False,
        "showline": False,
    },
    annotations=annotations
    + [
        {
            "text": f"Outlined cell: |r| ≥ {STRONG:.1f}",
            "xref": "paper",
            "yref": "paper",
            "x": 0.98,
            "y": 0.96,
            "xanchor": "right",
            "yanchor": "top",
            "showarrow": False,
            "font": {"size": 11, "color": INK_SOFT},
        }
    ],
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 70, "r": 30, "t": 60, "b": 90},
    width=600,
    height=600,
)

# Save as PNG and HTML with theme-suffixed filenames
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
