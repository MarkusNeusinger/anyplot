"""anyplot.ai
stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.stats import gaussian_kde


# Theme-adaptive chrome (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions in canonical order; feature types take them in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
STRIKE = "Strike (°)"  # role: strike
DIP = "Dip (°)"  # role: dip
DIP_DIRECTION = "Dip direction (°)"  # role: dip_direction
FEATURE_TYPE = "Feature type"  # role: feature_type

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
# Field measurements from a structural geology mapping campaign
rng = np.random.default_rng(42)
groups = [
    # name, count, mean strike, sd strike, mean dip, sd dip
    ("Bedding", 20, 45, 8, 30, 5),  # NE-striking, moderate SE dip
    ("Joint Set 1", 15, 0, 10, 80, 5),  # N-S striking, steep E dip
    ("Joint Set 2", 12, 90, 12, 75, 8),  # E-W striking, steep S dip
    ("Fault", 8, 130, 15, 55, 10),  # NW-SE striking, moderate dip
]
df = pd.DataFrame(
    {
        FEATURE_TYPE: np.repeat([g[0] for g in groups], [g[1] for g in groups]),
        STRIKE: np.concatenate([rng.normal(g[2], g[3], g[1]) for g in groups]) % 360,
        DIP: np.clip(np.concatenate([rng.normal(g[4], g[5], g[1]) for g in groups]), 0, 90),
    }
)
df[DIP_DIRECTION] = (df[STRIKE] + 90) % 360

# Plot
ft_values = df[FEATURE_TYPE].astype(str).to_numpy()
feature_types = list(dict.fromkeys(ft_values))
type_colors = {ft: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, ft in enumerate(feature_types)}

# Equal-area (Schmidt) projection of poles to planes
# Pole to plane: trend = dip direction + 180°, plunge = 90° - dip
pole_trend_rad = np.radians((df[DIP_DIRECTION].to_numpy() + 180) % 360)
pole_plunge_rad = np.radians(90 - df[DIP].to_numpy())
pole_r = np.sqrt(2) * np.sin((np.pi / 2 - pole_plunge_rad) / 2)
pole_x = pole_r * np.sin(pole_trend_rad)
pole_y = pole_r * np.cos(pole_trend_rad)

fig = go.Figure()

# Density contours on pole data (Gaussian kernel density), neutral ink lines without fill
# so the net keeps the page color.
finite = np.isfinite(pole_x) & np.isfinite(pole_y)
xy_poles = np.vstack([pole_x[finite], pole_y[finite]])
kde = gaussian_kde(xy_poles, bw_method=0.2)
grid_n = 150
gx = np.linspace(-1.02, 1.02, grid_n)
gy = np.linspace(-1.02, 1.02, grid_n)
GX, GY = np.meshgrid(gx, gy)
Z = kde(np.vstack([GX.ravel(), GY.ravel()])).reshape(grid_n, grid_n)
Z[GX**2 + GY**2 > 1.0] = np.nan

density_levels = [0.10, 0.35, 0.60, 0.85]  # fractions of the peak density
fig.add_trace(
    go.Contour(
        x=gx,
        y=gy,
        z=Z,
        contours={
            "coloring": "none",
            "start": density_levels[0] * np.nanmax(Z),
            "end": density_levels[-1] * np.nanmax(Z),
            "size": (density_levels[1] - density_levels[0]) * np.nanmax(Z),
            "showlines": True,
            "showlabels": False,
        },
        line={"color": INK, "width": 1.6},
        showscale=False,
        showlegend=False,
        hoverinfo="skip",
    )
)

# Stereonet grid - primitive circle
theta_circ = np.linspace(0, 2 * np.pi, 361)
fig.add_trace(
    go.Scatter(
        x=np.cos(theta_circ).tolist(),
        y=np.sin(theta_circ).tolist(),
        mode="lines",
        line={"color": INK, "width": 2.2},
        showlegend=False,
        hoverinfo="skip",
    )
)

# Grid: small circles at 30° and 60° inclination from center
grid_x, grid_y = [], []
for inc_deg in [30, 60]:
    r_grid = np.sqrt(2) * np.sin(np.radians(inc_deg) / 2)
    grid_x.extend(list(r_grid * np.cos(theta_circ)) + [None])
    grid_y.extend(list(r_grid * np.sin(theta_circ)) + [None])

# Grid: N-S and E-W diameter lines
for angle in [0, np.pi / 2]:
    grid_x.extend([-np.sin(angle), np.sin(angle), None])
    grid_y.extend([-np.cos(angle), np.cos(angle), None])

fig.add_trace(
    go.Scatter(
        x=grid_x,
        y=grid_y,
        mode="lines",
        line={"color": RULE, "width": 0.8, "dash": "dot"},
        showlegend=False,
        hoverinfo="skip",
    )
)

# Tick marks every 10° around perimeter
tick_x, tick_y = [], []
for tick_deg in range(0, 360, 10):
    tick_rad = np.radians(tick_deg)
    tick_len = 0.95 if tick_deg % 30 != 0 else 0.93
    tick_x.extend([np.sin(tick_rad), tick_len * np.sin(tick_rad), None])
    tick_y.extend([np.cos(tick_rad), tick_len * np.cos(tick_rad), None])

fig.add_trace(
    go.Scatter(
        x=tick_x, y=tick_y, mode="lines", line={"color": INK_SOFT, "width": 1.3}, showlegend=False, hoverinfo="skip"
    )
)

# Great circles for representative planes (subset to avoid clutter)
gc_alpha = np.linspace(0, np.pi, 180)
# Three evenly spaced planes per feature type
gc_indices = [
    i
    for ft in feature_types
    for i in np.flatnonzero((ft_values == ft) & finite)[
        np.linspace(0, ((ft_values == ft) & finite).sum() - 1, 3).round().astype(int)
    ]
]

for idx in gc_indices:
    trend_rad = pole_trend_rad[idx]
    plunge_rad = pole_plunge_rad[idx]
    cos_p, sin_p = np.cos(plunge_rad), np.sin(plunge_rad)
    cos_t, sin_t = np.cos(trend_rad), np.sin(trend_rad)

    # v1: horizontal vector perpendicular to pole trend
    v1 = np.array([-cos_t, sin_t, 0.0])
    # v2 = pole_vector × v1
    v2 = np.array([-sin_p * sin_t, -sin_p * cos_t, cos_p])

    # Great circle parameterization (lower hemisphere: alpha in [0, pi])
    gc_pts = np.outer(np.cos(gc_alpha), v1) + np.outer(np.sin(gc_alpha), v2)
    gc_vz = gc_pts[:, 2]
    lower = gc_vz >= 0
    if lower.sum() < 2:
        continue

    gc_vx, gc_vy, gc_vz = gc_pts[lower, 0], gc_pts[lower, 1], gc_pts[lower, 2]
    gc_plunge = np.arcsin(np.clip(gc_vz, -1, 1))
    gc_trend = np.arctan2(gc_vx, gc_vy)
    gc_r = np.sqrt(2) * np.sin((np.pi / 2 - gc_plunge) / 2)
    gc_proj_x = gc_r * np.sin(gc_trend)
    gc_proj_y = gc_r * np.cos(gc_trend)

    fig.add_trace(
        go.Scatter(
            x=gc_proj_x.tolist(),
            y=gc_proj_y.tolist(),
            mode="lines",
            line={"color": type_colors[ft_values[idx]], "width": 2.0},
            opacity=0.65,
            legendgroup=ft_values[idx],
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Plot poles by feature type with Plotly customdata + hovertemplate.
# Marker edge matches the page bg for a clean halo that separates overlapping poles.
for feat_type in feature_types:
    mask = ft_values == feat_type
    customdata = df.loc[mask, [STRIKE, DIP, DIP_DIRECTION]].to_numpy()
    fig.add_trace(
        go.Scatter(
            x=pole_x[mask].tolist(),
            y=pole_y[mask].tolist(),
            mode="markers",
            name=feat_type,
            legendgroup=feat_type,
            marker={
                "size": 12,
                "color": type_colors[feat_type],
                "line": {"width": 1.5, "color": PAGE_BG},
                "symbol": "circle",
            },
            customdata=customdata,
            hovertemplate=(
                f"<b>{feat_type}</b><br>"
                "Strike: %{customdata[0]:.0f}°<br>"
                "Dip: %{customdata[1]:.0f}°<br>"
                "Dip Direction: %{customdata[2]:.0f}°"
                "<extra></extra>"
            ),
        )
    )

# Cardinal direction and degree labels
for label, lx, ly in [("N", 0, 1.12), ("E", 1.12, 0), ("S", 0, -1.12), ("W", -1.12, 0)]:
    fig.add_annotation(
        x=lx,
        y=ly,
        text=f"<b>{label}</b>",
        showarrow=False,
        font={"size": 17, "color": INK},
        xanchor="center",
        yanchor="middle",
    )

for deg in range(0, 360, 30):
    if deg % 90 == 0:
        continue
    rad = np.radians(deg)
    fig.add_annotation(
        x=1.075 * np.sin(rad),
        y=1.075 * np.cos(rad),
        text=f"{deg}°",
        showarrow=False,
        font={"size": 12, "color": INK_MUTED},
        xanchor="center",
        yanchor="middle",
    )

# Interactive buttons for density contour toggle (Plotly-specific feature)
n_traces = len(fig.data)
density_visible_on = [True] * n_traces
density_visible_off = [True] * n_traces
density_visible_off[0] = False  # First trace is the density contour

# Style
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    updatemenus=[
        {
            "type": "buttons",
            "active": -1,
            "direction": "left",
            "buttons": [
                {"label": "Show Density", "method": "update", "args": [{"visible": density_visible_on}]},
                {"label": "Hide Density", "method": "update", "args": [{"visible": density_visible_off}]},
            ],
            "x": 0.01,
            "y": 0.04,
            "xanchor": "left",
            "yanchor": "bottom",
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_SOFT,
            "font": {"size": 11, "color": INK},
        }
    ],
    title={
        "text": (
            "stereonet-equal-area · python · plotly · anyplot.ai"
            f"<br><sup style='color:{INK_SOFT}'>Lower Hemisphere, Equal-Area (Schmidt) Projection · 3 great circles per type"
            f"<br>Contours: kernel density at {', '.join(f'{int(q * 100)}' for q in density_levels)} % of peak</sup>"
        ),
        "font": {"size": 18, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.975,
        "yanchor": "top",
    },
    xaxis={
        "scaleanchor": "y",
        "scaleratio": 1,
        "showgrid": False,
        "zeroline": False,
        "showticklabels": False,
        "showline": False,
        "range": [-1.2, 1.2],
    },
    yaxis={"showgrid": False, "zeroline": False, "showticklabels": False, "showline": False, "range": [-1.2, 1.2]},
    legend={
        "title": {"text": FEATURE_TYPE, "font": {"size": 13, "color": INK}},
        "font": {"size": 12, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 0.01,
        "y": 1.03,
        "xanchor": "left",
        "yanchor": "top",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 20, "r": 20, "t": 95, "b": 20},
)

# Annotation highlighting dominant bedding cluster (first feature type), offset in pixels
bedding = (ft_values == feature_types[0]) & finite
fig.add_annotation(
    x=pole_x[bedding].mean(),
    y=pole_y[bedding].mean(),
    ax=-50,
    ay=-185,
    axref="pixel",
    ayref="pixel",
    text=f"Dominant {feature_types[0].lower()} fabric<br>(mean strike {df.loc[bedding, STRIKE].mean():.0f}°)",
    showarrow=True,
    arrowhead=2,
    arrowsize=1,
    arrowwidth=1.5,
    arrowcolor=IMPRINT_PALETTE[0],
    font={"size": 11, "color": INK},
    bgcolor=ELEVATED_BG,
    bordercolor=IMPRINT_PALETTE[0],
    borderwidth=1,
    borderpad=4,
)

# Save — square canvas (radially symmetric stereonet): 600×600 × scale 4 = 2400×2400
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
