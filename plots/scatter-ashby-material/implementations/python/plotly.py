"""anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.spatial import ConvexHull


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
MINOR_GRID = "rgba(26,26,23,0.07)" if THEME == "light" else "rgba(240,239,232,0.07)"
GUIDE_LINE = "rgba(26,26,23,0.20)" if THEME == "light" else "rgba(240,239,232,0.20)"

# Imprint palette: all eight positions, one per family in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SYMBOLS = ["circle", "square", "diamond", "triangle-up", "cross", "star", "x", "hexagon"]  # redundant shape per family
GUIDE_VALUES = [0.001, 0.01, 0.1, 1, 10]  # E/rho levels of the guide lines
HULL_PAD = 0.06  # envelope padding beyond the outermost points, in decades
LABEL_BESIDE = {"Polymers", "Elastomers", "Composites"}  # families whose label sits right of the envelope

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
np.random.seed(42)
# family: (density range kg/m³, modulus range GPa, points, log-space correlation)
specs = {
    "Metals": ((5000, 11000), (50, 220), 30, 0.4),
    "Ceramics": ((2200, 4000), (180, 500), 25, 0.3),
    "Polymers": ((900, 1500), (0.2, 4), 25, 0.5),
    "Composites": ((1400, 2200), (10, 180), 22, 0.6),
    "Elastomers": ((700, 1500), (0.001, 0.1), 20, 0.3),
    "Foams": ((20, 300), (0.001, 1), 20, 0.7),
    "Natural Materials": ((150, 1300), (0.5, 20), 18, 0.5),
}
parts = []
for family, (d_range, m_range, n, r) in specs.items():
    log_d_min, log_d_max = np.log10(d_range)
    log_m_min, log_m_max = np.log10(m_range)
    mean = [0.5 * (log_d_min + log_d_max), 0.5 * (log_m_min + log_m_max)]
    std_d = (log_d_max - log_d_min) / 4
    std_m = (log_m_max - log_m_min) / 4
    cov = [[std_d**2, r * std_d * std_m], [r * std_d * std_m, std_m**2]]
    pts = np.random.multivariate_normal(mean, cov, n)
    parts.append(
        pd.DataFrame(
            {
                MATERIAL: [f"{family} {i + 1}" for i in range(n)],
                FAMILY: family,
                DENSITY: 10 ** np.clip(pts[:, 0], log_d_min, log_d_max),
                MODULUS: 10 ** np.clip(pts[:, 1], log_m_min, log_m_max),
            }
        )
    )
df = pd.concat(parts, ignore_index=True)

# Plot
fig = go.Figure()

for i, (family, rows) in enumerate(df.groupby(FAMILY, sort=False)):
    rows = rows.dropna(subset=[DENSITY, MODULUS])
    d = rows[DENSITY].to_numpy()
    m = rows[MODULUS].to_numpy()
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    r_val, g_val, b_val = (int(color[k : k + 2], 16) for k in (1, 3, 5))
    fill_color = f"rgba({r_val}, {g_val}, {b_val}, 0.15)"

    # Convex hull envelope for each family region
    log_pts = np.column_stack([np.log10(d), np.log10(m)])
    hull = ConvexHull(log_pts) if len(rows) >= 3 else None
    hull_indices = np.append(hull.vertices, hull.vertices[0]) if hull is not None else []
    # Pad the hull outward from its centroid so the envelope encloses the marker outlines
    hull_pts = log_pts[hull_indices]
    offsets = hull_pts - log_pts.mean(axis=0)
    hull_pts = hull_pts + HULL_PAD * offsets / np.linalg.norm(offsets, axis=1, keepdims=True)
    fig.add_trace(
        go.Scatter(
            x=10 ** hull_pts[:, 0],
            y=10 ** hull_pts[:, 1],
            mode="lines",
            line={"color": color, "width": 2},
            fill="toself",
            fillcolor=fill_color,
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Scatter points — distinct shape per family (7 series requires redundant encoding)
    e_over_rho = m / (d / 1000)
    fig.add_trace(
        go.Scatter(
            x=d,
            y=m,
            mode="markers",
            name=family,
            legendgroup=family,
            marker={
                "size": 12,
                "color": color,
                "symbol": SYMBOLS[i % len(SYMBOLS)],
                "line": {"width": 1.5, "color": PAGE_BG},
                "opacity": 0.85,
            },
            text=rows[MATERIAL],
            customdata=e_over_rho,
            hovertemplate=(
                "<b>%{text}</b><br>"
                f"{DENSITY}: " + "%{x:.0f}<br>"
                f"{MODULUS}: " + "%{y:.3g}<br>"
                "E/ρ: %{customdata:.3g} GPa·m³/Mg"
                "<extra></extra>"
            ),
        )
    )

    # Family label beside its envelope (right of it or above it), so it never covers points
    beside = family in LABEL_BESIDE
    fig.add_annotation(
        x=np.log10(d).max() if beside else np.log10(d).mean(),
        y=np.log10(m).mean() if beside else np.log10(m).max(),
        xanchor="left" if beside else "center",
        xshift=10 if beside else 0,
        yanchor="middle" if beside else "bottom",
        yshift=0 if beside else 8,
        xref="x",
        yref="y",
        text=f"<b>{family}</b>",
        showarrow=False,
        font={"size": 12, "color": INK, "family": "Arial, Helvetica, sans-serif"},
        bgcolor=ELEVATED_BG,
        borderpad=5,
        bordercolor=INK_SOFT,
        borderwidth=1,
    )

# Axis limits: a little outside the data, in log space
log_d_all, log_m_all = np.log10(df[DENSITY]), np.log10(df[MODULUS])
x_range = [log_d_all.min() - 0.3, log_d_all.max() + 0.3]
y_range = [log_m_all.min() - 0.3, log_m_all.max() + 0.7]

# Performance index guide lines: E/rho = constant (lightweight stiffness)
density_line = 10 ** np.array(x_range)
for gv in GUIDE_VALUES:
    modulus_line = gv * density_line
    if modulus_line.max() >= 10 ** y_range[0] and modulus_line.min() <= 10 ** y_range[1]:
        fig.add_trace(
            go.Scatter(
                x=density_line,
                y=modulus_line,
                mode="lines",
                line={"color": GUIDE_LINE, "width": 1.2, "dash": "dot"},
                showlegend=False,
                hoverinfo="skip",
            )
        )

# Guide line label, on the E/rho = 1 line near the left edge
fig.add_annotation(
    x=x_range[0] + 0.6,
    y=x_range[0] + 0.6,
    xref="x",
    yref="y",
    text="<i>E/ρ = const</i>",
    showarrow=False,
    font={"size": 12, "color": INK_SOFT, "family": "Arial, Helvetica, sans-serif"},
    bgcolor=ELEVATED_BG,
    borderpad=4,
    textangle=-38,
)

# Title length scaling (floor 11px per plotly family rule)
title = "scatter-ashby-material · python · plotly · anyplot.ai"
title_fontsize = max(11, round(16 * min(1.0, 67 / len(title))))

# Layout — canvas 800×450 @ scale=4 → 3200×1800
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    template="plotly_white",
    margin={"l": 80, "r": 190, "t": 100, "b": 80},
    title={
        "text": title,
        "font": {"size": title_fontsize, "color": INK, "family": "Arial, Helvetica, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": DENSITY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "type": "log",
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "mirror": False,
        "range": x_range,
        "dtick": 1,
        "minor": {"showgrid": True, "gridcolor": MINOR_GRID},
        "zerolinecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": MODULUS, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "type": "log",
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "mirror": False,
        "range": y_range,
        "minor": {"showgrid": True, "gridcolor": MINOR_GRID},
        "zerolinecolor": INK_SOFT,
    },
    legend={
        "title": {"text": FAMILY, "font": {"size": 12, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 1.02,
        "y": 1,
        "xanchor": "left",
        "yanchor": "top",
        "itemsizing": "constant",
    },
    font={"family": "Arial, Helvetica, sans-serif", "color": INK},
)

# Save — canvas: 3200×1800 (landscape)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
