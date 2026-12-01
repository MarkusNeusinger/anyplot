""" anyplot.ai
lightcurve-transit: Astronomical Light Curve
Library: plotly 7.1.0 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: observations take position 1, the transit model position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LIMB_U1, LIMB_U2 = 0.4, 0.2  # quadratic limb-darkening coefficients


def transit_model(phase, center, half_width, depth):
    """Quadratic limb-darkened transit profile, 1.0 outside the transit."""
    flux = np.ones_like(phase, dtype=float)
    inside = np.abs(phase - center) < half_width
    mu = np.sqrt(1 - (np.abs(phase[inside] - center) / half_width) ** 2)
    flux[inside] = 1 - depth * (1 - LIMB_U1 * (1 - mu) - LIMB_U2 * (1 - mu) ** 2)
    return flux


# Columns: set these to your table's column names
TIME = "Time (days)"  # role: time
PERIOD = "Period (days)"  # role: period
FLUX = "Relative Flux"  # role: flux
FLUX_ERR = "Flux uncertainty"  # role: flux_err
MODEL_FLUX = "Model flux"  # role: model_flux

# Data: replace this block with your own table, for example df = pd.read_csv("lightcurve.csv")
np.random.seed(42)
n_points = 500
phase = np.sort(np.random.uniform(0.0, 1.0, n_points))

# One phase-folded period of 3.2 days: ~1% deep transit, 0.06 phase half-width
period = 3.2
model_flux = transit_model(phase, 0.5, 0.06, 0.01)

flux_err = np.random.uniform(0.0008, 0.0020, n_points)
flux = model_flux + np.random.normal(0, 1, n_points) * flux_err
df = pd.DataFrame({TIME: phase * period, PERIOD: period, FLUX: flux, FLUX_ERR: flux_err, MODEL_FLUX: model_flux})

# Plot
PHASE = "Orbital Phase"
df[PHASE] = (df[TIME] % df[PERIOD]) / df[PERIOD]
baseline = df[MODEL_FLUX].max()
in_transit = df[df[MODEL_FLUX] < baseline]
t_start, t_end = in_transit[PHASE].min(), in_transit[PHASE].max()
t_depth = baseline - df[MODEL_FLUX].min()
min_model = baseline - t_depth

# Smooth model curve: the transit profile fitted to the extent and depth of the model column
phase_fine = np.linspace(df[PHASE].min(), df[PHASE].max(), 2000)
model_fine = transit_model(phase_fine, (t_start + t_end) / 2, (t_end - t_start) / 2, t_depth)

fig = go.Figure()

fig.add_trace(
    go.Scatter(
        x=df[PHASE],
        y=df[FLUX],
        mode="markers",
        name="Observations",
        marker={"size": 8, "color": IMPRINT_PALETTE[0], "opacity": 0.55, "line": {"width": 0.5, "color": PAGE_BG}},
        error_y={
            "type": "data",
            "array": df[FLUX_ERR],
            "visible": True,
            "color": "rgba(0,158,115,0.35)",
            "thickness": 1.5,
            "width": 0,
        },
        hovertemplate="Phase: %{x:.4f}<br>Flux: %{y:.5f}<extra></extra>",
    )
)

fig.add_trace(
    go.Scatter(
        x=phase_fine,
        y=model_fine,
        mode="lines",
        name="Transit Model",
        line={"color": IMPRINT_PALETTE[1], "width": 3},
        hovertemplate="Phase: %{x:.4f}<br>Model: %{y:.5f}<extra></extra>",
    )
)

# Transit window highlight
fig.add_vrect(
    x0=t_start,
    x1=t_end,
    fillcolor="rgba(196,117,253,0.06)",
    line_width=0,
    annotation_text="Transit Window",
    annotation_position="top",
    annotation_font={"size": 13, "color": INK_MUTED},
)

# Baseline reference line
fig.add_hline(y=baseline, line_dash="dot", line_color=INK_MUTED, line_width=1.5)

# Transit depth annotation
fig.add_annotation(
    x=t_end + 0.026,
    xanchor="left",
    y=(baseline + min_model) / 2,
    text=f"Depth: {t_depth * 100:.1f}%",
    showarrow=False,
    font={"size": 13, "color": INK_SOFT},
    bgcolor=ELEVATED_BG,
    borderpad=4,
)

# Bracket lines for transit depth
bracket_x = t_end + 0.015
fig.add_shape(
    type="line", x0=bracket_x, x1=bracket_x, y0=baseline, y1=min_model, line={"color": INK_SOFT, "width": 1.2}
)
fig.add_shape(
    type="line",
    x0=bracket_x - 0.005,
    x1=bracket_x + 0.005,
    y0=baseline,
    y1=baseline,
    line={"color": INK_SOFT, "width": 1.2},
)
fig.add_shape(
    type="line",
    x0=bracket_x - 0.005,
    x1=bracket_x + 0.005,
    y0=min_model,
    y1=min_model,
    line={"color": INK_SOFT, "width": 1.2},
)

# Ingress/egress contact markers
for label, xpos, anchor in [("T₁", t_start, "right"), ("T₄", t_end, "left")]:
    fig.add_annotation(
        x=xpos,
        y=min_model - 0.15 * t_depth,
        text=label,
        showarrow=False,
        xanchor=anchor,
        font={"size": 14, "color": INK_MUTED},
    )

# Title length 69 chars → ratio 67/69 ≈ 0.97 → rounds to 16px (at default floor)
title = "Exoplanet Transit · lightcurve-transit · python · plotly · anyplot.ai"

# Style
fig.update_layout(
    autosize=False,
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": PHASE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "showline": False,
        "zeroline": False,
        "range": [df[PHASE].min() - 0.02, df[PHASE].max() + 0.02],
        "linecolor": INK_SOFT,
        "spikemode": "across",
        "spikethickness": 1,
        "spikecolor": GRID,
        "spikedash": "dot",
    },
    yaxis={
        "title": {"text": FLUX, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "showline": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "spikemode": "across",
        "spikethickness": 1,
        "spikecolor": GRID,
        "spikedash": "dot",
    },
    hoverdistance=20,
    hovermode="closest",
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.02,
        "y": 0.02,
        "xanchor": "left",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
)

# Save — 3200×1800 landscape (width=800 × scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn", config={"displayModeBar": True, "scrollZoom": True})
