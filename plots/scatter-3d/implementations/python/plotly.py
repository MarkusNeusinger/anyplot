"""anyplot.ai
scatter-3d: 3D Scatter Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-20
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
SHADOW = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint continuous ramp for marks (colored points on the page), low -> high
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
DISTANCE = "Distance inland (km)"  # role: x
ALONG = "Along the coast (km)"  # role: y
DEPTH = "Depth (km)"  # role: z
MAGNITUDE = "Magnitude"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("quakes.csv")
# 300 invented earthquake foci on a thin plate that dips under a coast
rng = np.random.default_rng(42)
n = 300
distance = rng.uniform(0, 300, n)
along = rng.uniform(0, 200, n)
depth = 6 + 0.55 * distance + 0.0007 * distance**2 + 0.03 * along + rng.normal(0, 5, n)
magnitude = 2 + rng.exponential(0.45, n)
magnitude = 2 + 4 * (magnitude - magnitude.min()) / (magnitude.max() - magnitude.min())
df = pd.DataFrame({DISTANCE: distance, ALONG: along, DEPTH: np.clip(depth, 1, None), MAGNITUDE: magnitude})

# Plot
# Axis limits from the data, rounded up to a multiple of 50 km; magnitude key in whole steps
x_max = np.ceil(df[DISTANCE].max() / 50) * 50
y_max = np.ceil(df[ALONG].max() / 50) * 50
z_max = np.ceil(df[DEPTH].max() / 50) * 50
m_lo, m_hi = np.floor(df[MAGNITUDE].min()), np.ceil(df[MAGNITUDE].max())

axis_style = dict(
    tickfont=dict(size=11, color=INK_SOFT),
    gridcolor=GRID,
    gridwidth=1,
    linecolor=INK_SOFT,
    zeroline=False,
    showbackground=True,
    backgroundcolor=PAGE_BG,
)

fig = go.Figure(
    data=[
        # Floor shadow: a faint gray disc under every point, just above the floor
        go.Scatter3d(
            x=df[DISTANCE],
            y=df[ALONG],
            z=np.full(len(df), z_max * 0.99),
            mode="markers",
            marker=dict(size=4, color=SHADOW, opacity=0.22, line=dict(width=0)),
            hoverinfo="skip",
            showlegend=False,
        ),
        go.Scatter3d(
            x=df[DISTANCE],
            y=df[ALONG],
            z=df[DEPTH],
            mode="markers",
            marker=dict(
                size=5,
                color=df[MAGNITUDE],
                colorscale=SEQ_MARKS,
                cmin=m_lo,
                cmax=m_hi,
                opacity=1,
                line=dict(width=0.5, color=PAGE_BG),
                colorbar=dict(
                    title=dict(text=MAGNITUDE, font=dict(size=14, color=INK)),
                    tickfont=dict(size=12, color=INK_SOFT),
                    tickmode="linear",
                    tick0=m_lo,
                    dtick=1,
                    tickformat=".0f",
                    outlinewidth=0,
                    x=0.9,
                    thickness=16,
                    len=0.7,
                ),
            ),
            customdata=df[[MAGNITUDE]],
            hovertemplate=(
                f"{DISTANCE}: %{{x:.0f}}<br>{ALONG}: %{{y:.0f}}<br>{DEPTH}: %{{z:.0f}}<br>{MAGNITUDE}: %{{customdata[0]:.1f}}<extra></extra>"
            ),
            showlegend=False,
        ),
    ]
)

fig.update_layout(
    autosize=False,
    title=dict(
        text="Earthquakes under a Coast · scatter-3d · python · plotly · anyplot.ai",
        font=dict(size=16, color=INK),
        x=0.5,
        xanchor="center",
    ),
    scene=dict(
        xaxis=dict(title=dict(text=DISTANCE, font=dict(size=14, color=INK)), range=[0, x_max], **axis_style),
        yaxis=dict(title=dict(text=ALONG, font=dict(size=14, color=INK)), range=[0, y_max], **axis_style),
        zaxis=dict(title=dict(text=DEPTH, font=dict(size=14, color=INK)), range=[z_max, 0], **axis_style),
        aspectmode="data",
        camera=dict(eye=dict(x=-1.0, y=-1.4, z=1.5), center=dict(x=0.05, y=-0.02, z=-0.2)),
        domain=dict(x=[0.0, 0.9], y=[0.0, 1.0]),
        bgcolor=PAGE_BG,
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    margin=dict(l=0, r=0, t=36, b=0),
)

# Save outputs (theme-suffixed filenames)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
