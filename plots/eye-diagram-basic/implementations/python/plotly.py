"""anyplot.ai
eye-diagram-basic: Signal Integrity Eye Diagram
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-18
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint sequential ramp for colored cells (fields stops, per theme)
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)
BRAND = "#009E73"
ACCENT = BRAND

# Constants
V_BINS = 120  # voltage bins of the density grid

# Columns: set these to your table's column names
TIME = "Time (UI)"  # role: time
VOLTAGE = "Voltage (V)"  # role: voltage
TRACE_ID = "Trace"  # role: trace_id

# Data: replace this block with your own table, for example df = pd.read_csv("scope_capture.csv")
np.random.seed(42)
n_traces = 400
samples_per_ui = 150
n_ui = 2
n_bits = 4
rolloff = 0.15  # transition sharpness (fraction of UI)
noise_sigma = 0.05  # 5% of amplitude
jitter_sigma = 0.03  # 3% of UI

time = np.linspace(0, n_ui, n_ui * samples_per_ui)
bit_sequences = np.random.randint(0, 2, size=(n_traces, n_bits))
jitter = np.random.normal(0, jitter_sigma, (n_traces, n_bits))

# Smooth NRZ waveforms: a tanh edge at each bit boundary, shifted by jitter
voltage = np.full((n_traces, time.size), bit_sequences[:, 0:1], dtype=float)
for b in range(1, n_bits):
    edge = 0.5 * (1 + np.tanh((time[None, :] - (b - 1.0) - jitter[:, b : b + 1]) / rolloff))
    voltage = voltage * (1 - edge) + bit_sequences[:, b : b + 1] * edge
voltage += np.random.normal(0, noise_sigma, voltage.shape)

df = pd.DataFrame(
    {TIME: np.tile(time, n_traces), VOLTAGE: voltage.ravel(), TRACE_ID: np.repeat(np.arange(n_traces), time.size)}
)

# Plot
df = df.dropna(subset=[TIME, VOLTAGE])
t_min, t_max = df[TIME].min(), df[TIME].max()
v_span = df[VOLTAGE].max() - df[VOLTAGE].min()
v_mid = df[VOLTAGE].min() + v_span / 2

# Eye width: the widest gap in the first half of the window where no trace crosses the mid-level band
first_ui = (df[TIME] < (t_min + t_max) / 2) & (df[TIME] > t_min)
band = df[TIME][first_ui & df[VOLTAGE].between(v_mid - 0.08 * v_span, v_mid + 0.08 * v_span)].sort_values().to_numpy()
gaps = np.diff(band)
widest = int(np.argmax(gaps))
eye_open_start, eye_open_end = band[widest], band[widest + 1]
eye_width_ui = eye_open_end - eye_open_start
eye_center = (eye_open_start + eye_open_end) / 2

# Eye height: separation of the mean high and low levels around the eye center
near_center = df[(df[TIME] - eye_center).abs() < 0.12 * (t_max - t_min)]
mean_high = near_center[VOLTAGE][near_center[VOLTAGE] > v_mid].mean()
mean_low = near_center[VOLTAGE][near_center[VOLTAGE] <= v_mid].mean()
eye_height = mean_high - mean_low

# Density of traces per cell; empty cells stay transparent so the page shows through
counts, t_edges, v_edges = np.histogram2d(df[TIME], df[VOLTAGE], bins=(df[TIME].nunique() // 2, V_BINS))
density = np.where(counts > 0, counts, np.nan).T

fig = go.Figure(
    data=go.Heatmap(
        x=(t_edges[:-1] + t_edges[1:]) / 2,
        y=(v_edges[:-1] + v_edges[1:]) / 2,
        z=density,
        zsmooth="best",
        colorscale=SEQ_FIELDS,
        colorbar={
            "title": {"text": "Trace density", "font": {"size": 12, "color": INK_SOFT}},
            "tickfont": {"size": 10, "color": INK_SOFT},
            "thickness": 14,
            "len": 0.7,
            "outlinewidth": 0,
            "bgcolor": "rgba(0,0,0,0)",
            "borderwidth": 0,
            "y": 0.5,
        },
        hovertemplate="Time: %{x:.2f} UI<br>Voltage: %{y:.3f} V<br>Traces: %{z}<extra></extra>",
    )
)

# Bracket lines marking eye height and eye width
fig.add_shape(
    type="line",
    x0=eye_center,
    x1=eye_center,
    y0=mean_low,
    y1=mean_high,
    line={"color": ACCENT, "width": 2, "dash": "dot"},
)
fig.add_shape(
    type="line",
    x0=eye_open_start,
    x1=eye_open_end,
    y0=v_mid,
    y1=v_mid,
    line={"color": ACCENT, "width": 2, "dash": "dot"},
)

fig.add_annotation(
    x=eye_center,
    y=v_mid,
    text=f"Eye Height: {eye_height:.2f} V<br>Eye Width:  {eye_width_ui:.2f} UI",
    showarrow=False,
    font={"size": 10, "color": ACCENT, "family": "monospace"},
    bgcolor=ELEVATED_BG,
    bordercolor=ACCENT,
    borderwidth=1,
    borderpad=6,
    align="left",
)

# Title
title = "eye-diagram-basic · python · plotly · anyplot.ai"

fig.update_layout(
    autosize=False,
    title={
        "text": title,
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
        "yanchor": "top",
    },
    xaxis={
        "title": {"text": TIME, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": np.arange(t_min, t_max + 0.01, 0.5),
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "mirror": False,
    },
    yaxis={
        "title": {"text": VOLTAGE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "mirror": False,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 80, "r": 60, "t": 80, "b": 65},
)

# Save — landscape 3200×1800 (800×450 scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
