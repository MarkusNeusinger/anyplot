""" anyplot.ai
bode-basic: Bode Plot for Frequency Response
Library: plotly 7.1.0 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import os
import sys


# This file is named plotly.py — remove its directory from sys.path so
# 'import plotly' resolves to the installed package, not this script.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or os.getcwd()) != _here]

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# Theme — Imprint palette chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
GRID_MINOR = "rgba(26,26,23,0.07)" if THEME == "light" else "rgba(240,239,232,0.07)"

# Imprint palette colors — positions 1→3 in canonical order
CLR_MAIN = "#009E73"  # Imprint green (position 1) — main Bode curve
CLR_GAIN = "#C475FD"  # Imprint lavender (position 2) — gain margin annotation
CLR_PHASE = "#4467A3"  # Imprint blue (position 3) — phase margin annotation

# Constants
GAIN_REF_DB = 0  # gain crossover level of a Bode plot
PHASE_REF_DEG = -180  # phase crossover level of a Bode plot

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency_hz
MAGNITUDE = "Magnitude (dB)"  # role: magnitude_db
PHASE = "Phase (degrees)"  # role: phase_deg

# Data: replace this block with your own table, for example df = pd.read_csv("response.csv")
# Third-order transfer function: H(s) = K / [(s/p1+1)(s²/wn²+2ζs/wn+1)]
# Complex pair at wn=10 Hz with ζ=0.2 produces a clear resonance peak;
# single real pole at 200 Hz ensures a finite gain margin (phase crosses -180°).
K = 2
p1 = 2 * np.pi * 200  # real pole at 200 Hz (well above resonance)
wn = 2 * np.pi * 10  # resonance at 10 Hz
zeta = 0.2  # underdamped — visible resonance peak
freq = np.logspace(-1, 4, 800)
s = 1j * 2 * np.pi * freq
H = K / ((s / p1 + 1) * (s**2 / wn**2 + 2 * zeta * s / wn + 1))
df = pd.DataFrame({FREQUENCY: freq, MAGNITUDE: 20 * np.log10(np.abs(H)), PHASE: np.degrees(np.unwrap(np.angle(H)))})

# Plot
frequency_hz = df[FREQUENCY].to_numpy()
magnitude_db = df[MAGNITUDE].to_numpy()
phase_deg = df[PHASE].to_numpy()

# Gain crossover: where magnitude crosses the 0 dB reference
gain_cross_idx = np.where(np.diff(np.sign(magnitude_db - GAIN_REF_DB)))[0]
gc_found = len(gain_cross_idx) > 0
if gc_found:
    i = gain_cross_idx[-1]
    # interpolate between the two samples around the crossing (linear in log frequency, as drawn)
    t = (GAIN_REF_DB - magnitude_db[i]) / (magnitude_db[i + 1] - magnitude_db[i])
    gc_freq = 10 ** (np.log10(frequency_hz[i]) + t * (np.log10(frequency_hz[i + 1]) - np.log10(frequency_hz[i])))
    gc_phase = phase_deg[i] + t * (phase_deg[i + 1] - phase_deg[i])
    phase_margin = gc_phase - PHASE_REF_DEG

# Phase crossover: where phase crosses the -180 degree reference
phase_cross_idx = np.where(np.diff(np.sign(phase_deg - PHASE_REF_DEG)))[0]
pc_found = len(phase_cross_idx) > 0
if pc_found:
    i = phase_cross_idx[0]
    t = (PHASE_REF_DEG - phase_deg[i]) / (phase_deg[i + 1] - phase_deg[i])
    pc_freq = 10 ** (np.log10(frequency_hz[i]) + t * (np.log10(frequency_hz[i + 1]) - np.log10(frequency_hz[i])))
    pc_mag = magnitude_db[i] + t * (magnitude_db[i + 1] - magnitude_db[i])
    gain_margin = GAIN_REF_DB - pc_mag

# Figure — dual-panel Bode layout
fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08, row_heights=[0.55, 0.45])

# Magnitude trace (Imprint green — first series)
fig.add_trace(
    go.Scatter(
        x=frequency_hz,
        y=magnitude_db,
        mode="lines",
        line={"color": CLR_MAIN, "width": 2.5, "simplify": False},
        hovertemplate=f"{FREQUENCY}: %{{x:.3g}}<br>{MAGNITUDE}: %{{y:.1f}}<extra></extra>",
        showlegend=False,
    ),
    row=1,
    col=1,
)
fig.add_hline(y=GAIN_REF_DB, row=1, col=1, line={"color": INK_SOFT, "width": 1, "dash": "dash"})

# Phase trace (same Imprint green — single-system Bode)
fig.add_trace(
    go.Scatter(
        x=frequency_hz,
        y=phase_deg,
        mode="lines",
        line={"color": CLR_MAIN, "width": 2.5, "simplify": False},
        hovertemplate=f"{FREQUENCY}: %{{x:.3g}}<br>{PHASE}: %{{y:.1f}}<extra></extra>",
        showlegend=False,
    ),
    row=2,
    col=1,
)
fig.add_hline(y=PHASE_REF_DEG, row=2, col=1, line={"color": INK_SOFT, "width": 1, "dash": "dash"})

# Gain margin: from the magnitude curve to the 0 dB line at the phase crossover
if pc_found:
    fig.add_trace(
        go.Scatter(
            x=[pc_freq, pc_freq],
            y=[pc_mag, GAIN_REF_DB],
            mode="lines+markers",
            line={"color": CLR_GAIN, "width": 2},
            marker={"size": 8, "symbol": "diamond"},
            hovertemplate=f"Gain margin: {gain_margin:.1f} dB at %{{x:.3g}} Hz<extra></extra>",
            showlegend=False,
        ),
        row=1,
        col=1,
    )
    fig.add_annotation(
        x=np.log10(pc_freq),
        y=(pc_mag + GAIN_REF_DB) / 2,
        text=f"<b>GM = {gain_margin:.1f} dB</b>",
        showarrow=True,
        arrowhead=0,
        arrowwidth=1.5,
        arrowcolor=CLR_GAIN,
        ax=65,
        ay=-30,
        font={"size": 12, "color": CLR_GAIN},
        bgcolor=ELEVATED_BG,
        bordercolor=CLR_GAIN,
        borderwidth=1.5,
        borderpad=4,
        xref="x",
        yref="y",
    )
    # Phase crossover point on the phase panel
    fig.add_trace(
        go.Scatter(
            x=[pc_freq],
            y=[PHASE_REF_DEG],
            mode="markers",
            marker={"size": 10, "color": CLR_GAIN, "symbol": "diamond"},
            hovertemplate=f"Gain margin: {gain_margin:.1f} dB at %{{x:.3g}} Hz<extra></extra>",
            showlegend=False,
        ),
        row=2,
        col=1,
    )

# Phase margin: from the phase curve to the -180 line at the gain crossover
if gc_found:
    fig.add_trace(
        go.Scatter(
            x=[gc_freq, gc_freq],
            y=[gc_phase, PHASE_REF_DEG],
            mode="lines+markers",
            line={"color": CLR_PHASE, "width": 2, "dash": "dash"},
            marker={"size": 8, "symbol": "square"},
            hovertemplate=f"Phase margin: {phase_margin:.1f}° at %{{x:.3g}} Hz<extra></extra>",
            showlegend=False,
        ),
        row=2,
        col=1,
    )
    fig.add_annotation(
        x=np.log10(gc_freq),
        y=(gc_phase + PHASE_REF_DEG) / 2,
        text=f"<b>PM = {phase_margin:.1f}°</b>",
        showarrow=True,
        arrowhead=0,
        arrowwidth=1.5,
        arrowcolor=CLR_PHASE,
        ax=-65,
        ay=32,
        font={"size": 12, "color": CLR_PHASE},
        bgcolor=ELEVATED_BG,
        bordercolor=CLR_PHASE,
        borderwidth=1.5,
        borderpad=4,
        xref="x2",
        yref="y2",
    )
    # Gain crossover point on the magnitude panel
    fig.add_trace(
        go.Scatter(
            x=[gc_freq],
            y=[GAIN_REF_DB],
            mode="markers",
            marker={"size": 10, "color": CLR_PHASE, "symbol": "square"},
            hovertemplate=f"Phase margin: {phase_margin:.1f}° at %{{x:.3g}} Hz<extra></extra>",
            showlegend=False,
        ),
        row=1,
        col=1,
    )

# Layout — theme-adaptive chrome
fig.update_layout(
    autosize=False,
    title={
        "text": "bode-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "y": 0.98,
        "yanchor": "top",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    margin={"l": 80, "r": 40, "t": 40, "b": 60},
)

# X-axes (log scale — shared between both panels)
fig.update_xaxes(
    type="log",
    row=2,
    col=1,
    title={"text": FREQUENCY, "font": {"size": 12, "color": INK}},
    tickfont={"size": 10, "color": INK_SOFT},
    showgrid=True,
    gridcolor=GRID,
    gridwidth=1,
    showline=True,
    linecolor=INK_SOFT,
    mirror=False,
    zeroline=False,
    minor={"showgrid": True, "gridcolor": GRID_MINOR},
)
fig.update_xaxes(
    type="log",
    row=1,
    col=1,
    tickfont={"size": 10, "color": INK_SOFT},
    showgrid=True,
    gridcolor=GRID,
    gridwidth=1,
    showline=False,
    linecolor=INK_SOFT,
    mirror=False,
    zeroline=False,
    minor={"showgrid": True, "gridcolor": GRID_MINOR},
)

# Y-axes
fig.update_yaxes(
    row=1,
    col=1,
    title={"text": MAGNITUDE, "font": {"size": 12, "color": INK}},
    tickfont={"size": 10, "color": INK_SOFT},
    showgrid=True,
    gridcolor=GRID,
    gridwidth=1,
    showline=True,
    linecolor=INK_SOFT,
    mirror=False,
    zeroline=False,  # suppress solid zeroline so only the dashed add_hline renders
    range=[magnitude_db.min() - 5, magnitude_db.max() + 8],
)
fig.update_yaxes(
    row=2,
    col=1,
    title={"text": PHASE, "font": {"size": 12, "color": INK}},
    tickfont={"size": 10, "color": INK_SOFT},
    showgrid=True,
    gridcolor=GRID,
    gridwidth=1,
    showline=True,
    linecolor=INK_SOFT,
    mirror=False,
    zeroline=False,
)

# Save — landscape 3200 × 1800 (width=800, height=450, scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
