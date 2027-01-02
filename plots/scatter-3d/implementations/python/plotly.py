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
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint sequential ramp for marks (colored points sit on the page)
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
AXIS_STEP = 50  # axis limits round up to a multiple of this many km

# Columns: set these to your table's column names
INLAND = "Distance inland (km)"  # role: x
COAST = "Along the coast (km)"  # role: y
DEPTH = "Depth (km)"  # role: z
MAGNITUDE = "Magnitude"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("foci.csv")
# 300 invented earthquake foci on a thin plate that dips under a coast
rng = np.random.default_rng(42)
n_foci = 300
inland = rng.uniform(10, 285, n_foci)
df = pd.DataFrame(
    {
        INLAND: inland,
        COAST: rng.uniform(5, 195, n_foci),
        DEPTH: np.clip(10 + 0.8 * inland + rng.normal(0, 6, n_foci), 1, 250),
        MAGNITUDE: np.minimum(2 + rng.exponential(0.6, n_foci), 6),
    }
)

# Plot
inland_max, coast_max, depth_max = np.ceil(df[[INLAND, COAST, DEPTH]].max() / AXIS_STEP) * AXIS_STEP
floor = depth_max - 0.012 * depth_max  # shadow discs sit just above the floor (depth grows downward)
mag_lo, mag_hi = np.floor(df[MAGNITUDE].min()), np.ceil(df[MAGNITUDE].max())

# Tick values: the inland axis leaves out its 0 and the coast axis its end value, so no two end numbers meet at a corner
inland_ticks = np.arange(AXIS_STEP, inland_max + 1, AXIS_STEP)
coast_ticks = np.arange(0, coast_max, AXIS_STEP)
depth_ticks = np.arange(0, depth_max + 1, AXIS_STEP)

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
        go.Scatter3d(
            x=df[INLAND],
            y=df[COAST],
            z=np.full(len(df), floor),
            mode="markers",
            marker=dict(size=4, color=MUTED, opacity=0.25, line=dict(width=0)),
            hoverinfo="skip",
            showlegend=False,
        ),
        go.Scatter3d(
            x=df[INLAND],
            y=df[COAST],
            z=df[DEPTH],
            mode="markers",
            customdata=df[MAGNITUDE],
            marker=dict(
                size=5,
                color=df[MAGNITUDE],
                colorscale=SEQ_MARKS,
                cmin=mag_lo,
                cmax=mag_hi,
                opacity=1,
                line=dict(width=0.5, color=PAGE_BG),
                colorbar=dict(
                    title=dict(text=MAGNITUDE, font=dict(size=13, color=INK)),
                    tickfont=dict(size=11, color=INK_SOFT),
                    nticks=6,
                    outlinewidth=0,
                    x=0.95,
                    thickness=16,
                    len=0.75,
                ),
            ),
            hovertemplate=(
                f"{INLAND}: %{{x:.0f}}<br>{COAST}: %{{y:.0f}}<br>{DEPTH}: %{{z:.0f}}<br>{MAGNITUDE}: %{{customdata:.1f}}<extra></extra>"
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
        xaxis=dict(
            title=dict(text=INLAND, font=dict(size=13, color=INK)),
            range=[0, inland_max],
            tickvals=inland_ticks,
            **axis_style,
        ),
        yaxis=dict(
            title=dict(text=COAST, font=dict(size=13, color=INK)),
            range=[0, coast_max],
            tickvals=coast_ticks,
            **axis_style,
        ),
        zaxis=dict(
            title=dict(text=DEPTH, font=dict(size=13, color=INK)),
            range=[depth_max, 0],
            tickvals=depth_ticks,
            **axis_style,
        ),
        aspectmode="data",
        camera=dict(eye=dict(x=-2.0, y=-0.95, z=0.65), center=dict(x=0, y=0, z=-0.15)),
        domain=dict(x=[0.0, 0.92], y=[0.0, 1.0]),
        bgcolor=PAGE_BG,
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    margin=dict(l=0, r=0, t=40, b=0),
)

# Save outputs (theme-suffixed filenames)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
