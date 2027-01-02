"""anyplot.ai
smith-chart-basic: Smith Chart for RF/Impedance
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 for the locus, position 2 for the matched-condition marker
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Smith chart grid color (slightly stronger than a plain rule, thin so the locus dominates)
SMITH_GRID = "rgba(74,74,68,0.30)" if THEME == "light" else "rgba(184,183,176,0.30)"

# Constants
Z0 = 50  # reference impedance in ohms
R_VALUES = [0, 0.2, 0.5, 1, 2, 5]  # normalized resistance circles
X_VALUES = [0.2, 0.5, 1, 2, 5]  # normalized reactance arcs (drawn for + and -)
LOAD_R = 100  # parallel load resistance in ohms
LOAD_C = 0.5e-12  # parallel load capacitance in farads
LINE_LENGTH = 0.02  # air line between the load and the reference plane, in metres
SPEED_OF_LIGHT = 299792458  # m/s
N_LABELS = 4
BOX_OFFSETS = [
    (40, 85),
    (-70, -45),
    (10, -70),
    (0, 75),
]  # (dx, dy) in px per frequency box, clear of locus and labels  # frequency callouts along the locus

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
Z_REAL = "Resistance (ohm)"  # role: z_real
Z_IMAG = "Reactance (ohm)"  # role: z_imag

# Data: replace this block with your own table, for example df = pd.read_csv("s11.csv")
# Noise-free model: R || C load seen through a lossless air line of the reference impedance
_freq = np.linspace(1e9, 6e9, 50)
_omega = 2 * np.pi * _freq
_z_load = 1 / (1 / LOAD_R + 1j * _omega * LOAD_C)
_gamma_load = (_z_load - Z0) / (_z_load + Z0)
_gamma_in = _gamma_load * np.exp(-2j * _omega * LINE_LENGTH / SPEED_OF_LIGHT)
_z_in = Z0 * (1 + _gamma_in) / (1 - _gamma_in)
df = pd.DataFrame({FREQUENCY: _freq, Z_REAL: _z_in.real, Z_IMAG: _z_in.imag})

# Plot: reads only df and the constants above
z_norm = (df[Z_REAL].to_numpy() + 1j * df[Z_IMAG].to_numpy()) / Z0
gamma = (z_norm - 1) / (z_norm + 1)
freq_ghz = df[FREQUENCY].to_numpy() / 1e9
n_points = len(df)

fig = go.Figure()

# Constant resistance circles
theta_grid = np.linspace(0, 2 * np.pi, 200)
for r in R_VALUES:
    circle_x = r / (r + 1) + np.cos(theta_grid) / (r + 1)
    circle_y = np.sin(theta_grid) / (r + 1)
    mask = circle_x**2 + circle_y**2 <= 1.01
    fig.add_trace(
        go.Scatter(
            x=np.where(mask, circle_x, np.nan),
            y=np.where(mask, circle_y, np.nan),
            mode="lines",
            line=dict(color=SMITH_GRID, width=0.8),
            hoverinfo="skip",
            showlegend=False,
        )
    )

# Constant reactance arcs (positive and negative)
arc_theta = np.linspace(-np.pi, np.pi, 400)
for x in X_VALUES:
    arc_x = 1 + np.cos(arc_theta) / x
    arc_y = 1 / x + np.sin(arc_theta) / x
    mask = (arc_x**2 + arc_y**2 <= 1.01) & (arc_x >= -1)
    for sign in (1, -1):
        fig.add_trace(
            go.Scatter(
                x=np.where(mask, arc_x, np.nan),
                y=sign * np.where(mask, arc_y, np.nan),
                mode="lines",
                line=dict(color=SMITH_GRID, width=0.8),
                hoverinfo="skip",
                showlegend=False,
            )
        )

# Real axis
fig.add_trace(
    go.Scatter(
        x=[-1, 1], y=[0, 0], mode="lines", line=dict(color=SMITH_GRID, width=0.8), hoverinfo="skip", showlegend=False
    )
)

# Unit circle boundary (|Γ| = 1)
fig.add_trace(
    go.Scatter(
        x=np.cos(theta_grid),
        y=np.sin(theta_grid),
        mode="lines",
        line=dict(color=INK_SOFT, width=2),
        hoverinfo="skip",
        showlegend=False,
    )
)

# Impedance locus, one connected curve in frequency order
hover_text = [
    f"{f:.2f} GHz<br>Z = {zr:.1f} + j{zi:.1f} Ω" for f, zr, zi in zip(freq_ghz, df[Z_REAL], df[Z_IMAG], strict=True)
]
fig.add_trace(
    go.Scatter(
        x=gamma.real,
        y=gamma.imag,
        mode="lines+markers",
        line=dict(color=IMPRINT_PALETTE[0], width=4.0),
        marker=dict(size=7, color=IMPRINT_PALETTE[0]),
        name="Impedance Locus",
        text=hover_text,
        hoverinfo="text",
    )
)

# Frequency labels at evenly spaced points along the locus, offset away from the chart center
for k, idx in enumerate(np.linspace(0, n_points - 1, N_LABELS).astype(int)):
    fig.add_annotation(
        x=gamma[idx].real,
        y=gamma[idx].imag,
        text=f"{freq_ghz[idx]:.1f} GHz",
        showarrow=True,
        arrowhead=2,
        arrowsize=1,
        arrowwidth=1.5,
        arrowcolor=IMPRINT_PALETTE[0],
        ax=BOX_OFFSETS[k][0],
        ay=BOX_OFFSETS[k][1],
        font=dict(size=11, color=INK),
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        borderpad=3,
    )

# Matched condition marker (Z = Z₀, Γ = 0)
fig.add_trace(
    go.Scatter(
        x=[0],
        y=[0],
        mode="markers",
        marker=dict(size=14, color=IMPRINT_PALETTE[1], symbol="x", line=dict(color=IMPRINT_PALETTE[1], width=3)),
        name="Matched (Z = Z₀)",
        hoverinfo="name",
    )
)

# Resistance labels below the real axis, at the crossing of each circle with the axis
for r in R_VALUES:
    fig.add_annotation(
        x=(r - 1) / (r + 1),
        y=0,
        text=f"{r:g}",
        showarrow=False,
        font=dict(size=10, color=INK_SOFT),
        yshift=-17,
        xshift=-9 if r == 0 else 0,
    )

# Reactance labels just outside the boundary, where each arc meets the unit circle
for x in X_VALUES:
    edge = complex((x**2 - 1) / (x**2 + 1), 2 * x / (x**2 + 1))
    for sign, prefix in ((1, "+"), (-1, "−")):
        fig.add_annotation(
            x=1.1 * edge.real,
            y=sign * 1.1 * edge.imag,
            text=f"{prefix}j{x:g}",
            showarrow=False,
            font=dict(size=10, color=INK_SOFT),
        )

# Style
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    title=dict(
        text="smith-chart-basic · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5, xanchor="center"
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    xaxis=dict(range=[-1.16, 1.16], scaleanchor="y", scaleratio=1, visible=False),
    yaxis=dict(range=[-1.16, 1.16], visible=False),
    legend=dict(
        x=0.02,
        y=1.0,
        yanchor="top",
        font=dict(size=10, color=INK_SOFT),
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
    ),
    margin=dict(l=50, r=50, t=65, b=35),
)

fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
