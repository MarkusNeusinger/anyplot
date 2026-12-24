""" anyplot.ai
ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
Library: plotly 7.1.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.ndimage import gaussian_filter


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1, the one line color of the ridge map

# Constants
RIDGE_RISE = 16.0  # the highest point rises this many profile spacings above its baseline

# Columns: set these to your table's column names
EAST = "Distance east (km)"  # role: x_km
NORTH = "Distance north (km)"  # role: y_km
ELEVATION = "Elevation (m)"  # role: elevation_m

# Data: an invented island wildlife reserve, replace with your own grid, for example df = pd.read_csv("dem.csv")
np.random.seed(42)
east = np.linspace(0, 80, 360)
north = np.linspace(0, 36, 80)
gx, gy = np.meshgrid(east, north)

peaks = [(28, 22, 1450, 4.8), (38, 16, 900, 3.8), (50, 23, 1180, 4.5), (18, 13, 650, 4.0), (60, 14, 560, 3.5)]
terrain = sum(h * np.exp(-((gx - px) ** 2 + (gy - py) ** 2) / (2 * s**2)) for px, py, h, s in peaks)

smooth = gaussian_filter(np.random.normal(0, 1, gx.shape), sigma=(2.5, 9))
smooth /= smooth.std()
fine = gaussian_filter(np.random.normal(0, 1, gx.shape), sigma=(1, 2.5))
fine /= fine.std()

coast = np.sqrt(((gx - 40) / 35) ** 2 + ((gy - 18) / 16) ** 2) + 0.07 * smooth
elev = terrain * (1 + 0.15 * smooth) + 70 * smooth + 18 * fine + 380 * (1 - coast) - 40
elev = np.where(coast < 1.0, np.maximum(elev, 400 * (1 - coast)), np.nan)

lake = ((gx - 42) / 3.6) ** 2 + ((gy - 8) / 1.6) ** 2 < 1
elev[lake] = np.nanmin(elev[lake])  # a lake is a flat stretch at the lowest point of its basin

df = pd.DataFrame({EAST: gx.ravel(), NORTH: gy.ravel(), ELEVATION: elev.ravel()})

# Plot: reads only df and the constants above
profiles = sorted(df[NORTH].dropna().unique(), reverse=True)  # north first, so southern ridges paint over it
spacing = float(np.median(np.abs(np.diff(profiles)))) if len(profiles) > 1 else 1.0
top_elev = df[ELEVATION].max()
height_scale = RIDGE_RISE * spacing / top_elev if top_elev > 0 else 1.0  # page km per metre, one for all profiles
exaggeration = height_scale * 1000  # page length of 1 km of height over page length of 1 km west-east

fig = go.Figure()
for y_base in profiles:
    rows = df[df[NORTH] == y_base].sort_values(EAST)
    xs = rows[EAST].to_numpy(dtype=float)
    zs = rows[ELEVATION].to_numpy(dtype=float)
    ys = y_base + zs * height_scale

    land = ~np.isnan(zs)
    edges = np.flatnonzero(np.diff(np.concatenate(([0], land.astype(int), [0]))))
    poly_x, poly_y = [], []
    for start, stop in zip(edges[::2], edges[1::2], strict=True):  # coastline crossings come in pairs
        poly_x += [*xs[start:stop], *xs[start:stop][::-1], None]
        poly_y += [*ys[start:stop], *[y_base] * (stop - start), None]
    if poly_x:
        fig.add_trace(
            go.Scatter(
                x=poly_x,
                y=poly_y,
                mode="lines",
                fill="toself",
                fillcolor=PAGE_BG,
                line=dict(width=0),
                hoverinfo="skip",
                showlegend=False,
            )
        )
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            line=dict(color=BRAND, width=1.1, simplify=False),
            connectgaps=False,
            customdata=np.column_stack([np.full(len(xs), y_base), zs]),
            hovertemplate=(
                f"{EAST}: %{{x:.1f}}<br>{NORTH}: %{{customdata[0]:.1f}}<br>"
                f"{ELEVATION}: %{{customdata[1]:.0f}}<extra></extra>"
            ),
            showlegend=False,
        )
    )

land_cells = df.dropna(subset=[ELEVATION])  # fit the view to the land, not to the all-sea rows and columns
y_top = np.nanmax([y + df.loc[df[NORTH] == y, ELEVATION].max() * height_scale for y in profiles])
x_min, x_max = land_cells[EAST].min(), land_cells[EAST].max()
y_min = land_cells[NORTH].min()
pad = spacing * 0.5

title = "Ridge map of an invented island reserve · ridgeline-terrain-map · python · plotly · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin=dict(l=30, r=30, t=52, b=46),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    title=dict(text=title, font=dict(size=title_size, color=INK), x=0.5, xanchor="center", y=0.96),
    xaxis=dict(visible=False, range=[x_min, x_max], constrain="domain"),
    yaxis=dict(visible=False, range=[y_min - pad, y_top + pad], scaleanchor="x", scaleratio=1, constrain="domain"),
    hovermode="closest",
    annotations=[
        dict(
            text="Invented landscape, not a real place",
            xref="paper",
            yref="paper",
            x=0.0,
            y=-0.06,
            xanchor="left",
            yanchor="top",
            showarrow=False,
            font=dict(size=11, color=INK_SOFT),
        ),
        dict(
            text=f"Vertical exaggeration {exaggeration:.1f}× (height vs west–east distance)",
            xref="paper",
            yref="paper",
            x=1.0,
            y=-0.06,
            xanchor="right",
            yanchor="top",
            showarrow=False,
            font=dict(size=11, color=INK_SOFT),
        ),
    ],
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
