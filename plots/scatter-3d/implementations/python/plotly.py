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
SHADOW = "#6E6E68"

# Imprint sequential ramp for marks (colored points on the page), per theme
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Columns: set these to your table's column names
INLAND = "Distance inland (km)"  # role: x
COAST = "Along the coast (km)"  # role: y
DEPTH = "Depth (km)"  # role: z
MAGNITUDE = "Magnitude"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("foci.csv")
# 300 invented earthquake foci on a plate that dips under a coast
rng = np.random.default_rng(7)
n = 300
inland = rng.uniform(4, 296, n)
along = rng.uniform(4, 196, n)
# The plate sinks with distance inland and bends a little along the coast
depth = 0.78 * inland + 12 * np.sin(along / 200 * 2 * np.pi) + rng.normal(0, 7, n) + 6
df = pd.DataFrame(
    {INLAND: inland, COAST: along, DEPTH: np.clip(depth, 3, 247), MAGNITUDE: np.clip(2 + rng.exponential(0.8, n), 2, 6)}
)

# Plot
# Axis limits are the data maxima rounded up to the next 50 km; depth counts downward
x_max, y_max, z_max = (np.ceil(df[c].max() / 50) * 50 for c in (INLAND, COAST, DEPTH))
m_lo, m_hi = np.floor(df[MAGNITUDE].min()), np.ceil(df[MAGNITUDE].max())

axis_style = dict(
    tickfont=dict(size=10, color=INK_SOFT),
    gridcolor=GRID,
    gridwidth=1,
    linecolor=INK_SOFT,
    zerolinecolor=INK_SOFT,
    showbackground=True,
    backgroundcolor=PAGE_BG,
    showspikes=False,
)

# Faint gray shadow: one whole disc under every focus, just above the floor of the box
shadow = go.Scatter3d(
    x=df[INLAND],
    y=df[COAST],
    z=np.full(len(df), z_max - 2.0),
    mode="markers",
    marker=dict(size=5, color=SHADOW, opacity=0.3, line=dict(width=0)),
    hoverinfo="skip",
    showlegend=False,
)

foci = go.Scatter3d(
    x=df[INLAND],
    y=df[COAST],
    z=df[DEPTH],
    mode="markers",
    customdata=df[MAGNITUDE],
    marker=dict(
        size=5,
        color=df[MAGNITUDE],
        colorscale=SEQ_MARKS,
        cmin=m_lo,
        cmax=m_hi,
        opacity=1,
        line=dict(width=0.5, color=PAGE_BG),
        colorbar=dict(
            title=dict(text=MAGNITUDE, font=dict(size=12, color=INK)),
            tickfont=dict(size=10, color=INK_SOFT),
            tickvals=np.arange(m_lo, m_hi + 1),
            tickformat=".0f",
            outlinewidth=0,
            x=0.9,
            thickness=14,
            len=0.7,
        ),
    ),
    hovertemplate=(
        f"{INLAND}: %{{x:.0f}}<br>{COAST}: %{{y:.0f}}<br>{DEPTH}: %{{z:.0f}}<br>{MAGNITUDE}: %{{customdata:.1f}}<extra></extra>"
    ),
    showlegend=False,
)

fig = go.Figure(data=[shadow, foci])

fig.update_layout(
    autosize=False,
    title=dict(
        text="Earthquakes under a Coast · scatter-3d · python · plotly · anyplot.ai",
        font=dict(size=16, color=INK),
        x=0.5,
        xanchor="center",
        y=0.97,
    ),
    scene=dict(
        # The inland 0 is left out: it would sit against the depth end number at the lower-left corner
        xaxis=dict(
            title=dict(text=INLAND, font=dict(size=12, color=INK)),
            range=[0, x_max],
            tickvals=np.linspace(0, x_max, 7)[1:],
            **axis_style,
        ),
        yaxis=dict(title=dict(text=COAST, font=dict(size=12, color=INK)), range=[0, y_max], **axis_style),
        zaxis=dict(title=dict(text=DEPTH, font=dict(size=12, color=INK)), range=[z_max, 0], **axis_style),
        aspectmode="data",
        camera=dict(eye=dict(x=1.42, y=-1.8, z=0.66), center=dict(x=0, y=0, z=-0.13)),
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
