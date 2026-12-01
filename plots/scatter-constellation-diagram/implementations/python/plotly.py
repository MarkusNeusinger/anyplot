""" anyplot.ai
scatter-constellation-diagram: Digital Modulation Constellation Diagram
Library: plotly 7.1.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint sequential ramp, marks stops (colored points on the page), per theme
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)
ANYPLOT_RED = "#AE3030"  # Imprint position 5, semantic anchor for the reference targets

# Columns: set these to your table's column names
I_COMP = "In-Phase (I)"  # role: i
Q_COMP = "Quadrature (Q)"  # role: q
IDEAL_I = "Ideal in-phase (I)"  # role: ideal_i
IDEAL_Q = "Ideal quadrature (Q)"  # role: ideal_q

# Data: replace this block with your own table, for example df = pd.read_csv("symbols.csv")
np.random.seed(42)
levels = np.array([-3, -1, 1, 3])
grid_i, grid_q = np.meshgrid(levels, levels)
grid_i = grid_i.flatten()
grid_q = grid_q.flatten()

n_symbols = 1200
snr_linear = 10 ** (20 / 10)
noise_std = np.sqrt(np.mean(grid_i**2 + grid_q**2) / snr_linear / 2)
symbol_indices = np.random.randint(0, 16, n_symbols)
noise_i = np.random.normal(0, noise_std, n_symbols)
noise_q = np.random.normal(0, noise_std, n_symbols)

# Carrier phase error of about 5 degrees
phase_offset = np.deg2rad(5)
sent_i = grid_i[symbol_indices]
sent_q = grid_q[symbol_indices]
df = pd.DataFrame(
    {
        I_COMP: sent_i * np.cos(phase_offset) - sent_q * np.sin(phase_offset) + noise_i,
        Q_COMP: sent_i * np.sin(phase_offset) + sent_q * np.cos(phase_offset) + noise_q,
        IDEAL_I: sent_i,
        IDEAL_Q: sent_q,
    }
)

# Plot
ideal = df[[IDEAL_I, IDEAL_Q]].drop_duplicates()
error = np.hypot(df[I_COMP] - df[IDEAL_I], df[Q_COMP] - df[IDEAL_Q])
signal_power = (df[IDEAL_I] ** 2 + df[IDEAL_Q] ** 2).mean()
evm_rms = np.sqrt((error**2).mean() / signal_power) * 100
snr_est = -20 * np.log10(evm_rms / 100)
received = df[I_COMP] + 1j * df[Q_COMP]
reference = df[IDEAL_I] + 1j * df[IDEAL_Q]
phase_est = np.degrees(np.angle((received * np.conj(reference)).sum()))

# Symmetric square limits around the origin; boundaries midway between neighbouring ideal levels
limit = np.ceil(df[[I_COMP, Q_COMP]].abs().to_numpy().max()) + 1
ideal_levels = np.sort(pd.concat([ideal[IDEAL_I], ideal[IDEAL_Q]]).dropna().unique())
boundaries = (ideal_levels[:-1] + ideal_levels[1:]) / 2

fig = go.Figure()

# Received symbols colored by error magnitude
fig.add_trace(
    go.Scatter(
        x=df[I_COMP],
        y=df[Q_COMP],
        mode="markers",
        marker={
            "size": 9,
            "color": error,
            "colorscale": SEQ_MARKS,
            "opacity": 0.6,
            "colorbar": {
                "title": {"text": "Error<br>magnitude", "font": {"size": 12, "color": INK_SOFT}},
                "tickfont": {"size": 10, "color": INK_SOFT},
                "thickness": 16,
                "len": 0.45,
                "y": 0.25,
                "outlinewidth": 0,
                "bgcolor": ELEVATED_BG,
                "bordercolor": INK_SOFT,
                "borderwidth": 1,
            },
            "cmin": 0,
            "cmax": error.quantile(0.97),
        },
        name="Received symbols",
        hovertemplate="I: %{x:.3f}<br>Q: %{y:.3f}<br>Error: %{marker.color:.3f}<extra></extra>",
    )
)

# Ideal constellation points: red X markers
fig.add_trace(
    go.Scatter(
        x=ideal[IDEAL_I],
        y=ideal[IDEAL_Q],
        mode="markers",
        marker={"size": 20, "color": "rgba(0,0,0,0)", "symbol": "x", "line": {"width": 3, "color": ANYPLOT_RED}},
        name="Ideal points",
        hovertemplate="I: %{x}<br>Q: %{y}<extra></extra>",
    )
)

# Decision boundaries
for boundary in boundaries:
    fig.add_shape(
        type="line", x0=boundary, y0=-limit, x1=boundary, y1=limit, line={"color": GRID, "width": 1, "dash": "dash"}
    )
    fig.add_shape(
        type="line", x0=-limit, y0=boundary, x1=limit, y1=boundary, line={"color": GRID, "width": 1, "dash": "dash"}
    )

# EVM annotation, every number computed from df
fig.add_annotation(
    x=0.98,
    y=0.98,
    xref="paper",
    yref="paper",
    text=(
        f"<b>EVM = {evm_rms:.1f}%</b><br>"
        f"<span style='font-size:10px'>SNR ≈ {snr_est:.0f} dB · Phase offset ≈ {phase_est:.0f}°</span>"
    ),
    showarrow=False,
    font={"size": 12, "color": INK, "family": "Arial"},
    bgcolor=ELEVATED_BG,
    bordercolor=INK_SOFT,
    borderwidth=1,
    borderpad=10,
    xanchor="right",
    yanchor="top",
    align="right",
)

TITLE = "scatter-constellation-diagram · python · plotly · anyplot.ai"

fig.update_layout(
    autosize=False,
    title={"text": TITLE, "font": {"size": 16, "color": INK, "family": "Arial"}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": I_COMP, "font": {"size": 12, "color": INK, "family": "Arial"}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [-limit, limit],
        "zeroline": True,
        "zerolinewidth": 1.5,
        "zerolinecolor": INK_SOFT,
        "dtick": 1,
        "showgrid": False,
        "constrain": "domain",
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": Q_COMP, "font": {"size": 12, "color": INK, "family": "Arial"}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [-limit, limit],
        "scaleanchor": "x",
        "scaleratio": 1,
        "constrain": "domain",
        "zeroline": True,
        "zerolinewidth": 1.5,
        "zerolinecolor": INK_SOFT,
        "dtick": 1,
        "showgrid": False,
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "font": {"size": 10, "color": INK_SOFT, "family": "Arial"},
        "x": 0.02,
        "y": 0.98,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    margin={"l": 80, "r": 100, "t": 80, "b": 60},
)

# Save — square 2400×2400 (equal aspect required for constellation geometry)
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
