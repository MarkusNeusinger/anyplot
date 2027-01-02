"""anyplot.ai
eye-diagram-basic: Signal Integrity Eye Diagram
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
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

# Imprint sequential ramp, fields stops: density cells fill the plot
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)
ACCENT = "#009E73"  # Imprint position 1

# Columns: set these to your table's column names
TIME = "Time (UI)"  # role: time
VOLTAGE = "Voltage (V)"  # role: voltage
TRACE = "Trace"  # role: trace_id

# Data: replace this block with your own table, for example df = pd.read_csv("eye.csv")
rng = np.random.default_rng(42)
n_traces = 400
samples_per_ui = 150
n_bits = 4
rolloff = 0.15  # transition sharpness (fraction of UI)
noise_sigma = 0.05  # 5% of amplitude
jitter_sigma = 0.03  # 3% of UI

t = np.linspace(0, n_bits // 2, samples_per_ui * n_bits // 2)
bits = rng.integers(0, 2, size=(n_traces, n_bits))
jitter = rng.normal(0, jitter_sigma, (n_traces, n_bits))

# Smooth NRZ waveform: tanh transition at each bit boundary, jittered per trace
v = np.repeat(bits[:, :1].astype(float), len(t), axis=1)
for b in range(1, n_bits):
    step = 0.5 * (1 + np.tanh((t[None, :] - (b - 1.0) - jitter[:, b : b + 1]) / rolloff))
    v = v * (1 - step) + bits[:, b : b + 1] * step
v += rng.normal(0, noise_sigma, v.shape)

df = pd.DataFrame({TRACE: np.repeat(np.arange(n_traces), len(t)), TIME: np.tile(t, n_traces), VOLTAGE: v.ravel()})

# Plot: reads only df and the constants above
time = df[TIME].to_numpy()
voltage = df[VOLTAGE].to_numpy()
t_min, t_max = time.min(), time.max()
v_min, v_max = np.nanmin(voltage), np.nanmax(voltage)
mid_level = (v_max + v_min) / 2

# Eye width: widest gap in time between traces crossing the mid level inside the first UI
first_ui = (time > t_min) & (time < (t_min + t_max) / 2)
crossing = first_ui & (np.abs(voltage - mid_level) < 0.1 * (v_max - v_min))
crossing_times = np.sort(time[crossing])
gaps = np.diff(crossing_times)
widest = int(np.argmax(gaps))
eye_start, eye_end = crossing_times[widest], crossing_times[widest + 1]
eye_width = eye_end - eye_start
eye_center = (eye_start + eye_end) / 2

# Eye height: inner opening at the eye center, from the lowest high-level trace
# to the highest low-level trace (0.5th / 99.5th percentile, ignoring stray outliers)
near_center = np.abs(time - eye_center) < 0.05 * (t_max - t_min)
upper = voltage[near_center & (voltage > mid_level)]
lower = voltage[near_center & (voltage < mid_level)]
eye_top = np.percentile(upper, 0.5)
eye_bottom = np.percentile(lower, 99.5)
eye_height = eye_top - eye_bottom

# Time bins: a whole number of sample steps wide, starting half a step before the first sample,
# so every column counts the same number of samples per trace
sample_step = np.diff(np.sort(df[TIME].unique())).mean()
bin_width = 2 * sample_step
n_time_bins = int(np.ceil((t_max - t_min + sample_step) / bin_width))
time_start = t_min - sample_step / 2

fig = go.Figure(
    data=go.Histogram2d(
        x=time,
        y=voltage,
        xbins={"start": time_start, "end": time_start + n_time_bins * bin_width, "size": bin_width},
        autobinx=False,
        nbinsy=300,
        zsmooth="best",
        colorscale=SEQ_FIELDS,
        colorbar={
            "title": {"text": "Trace density", "font": {"size": 12, "color": INK_SOFT}},
            "tickfont": {"size": 10, "color": INK_SOFT},
            "thickness": 14,
            "len": 0.7,
            "outlinewidth": 0,
        },
        hovertemplate="Time: %{x:.2f} UI<br>Voltage: %{y:.3f} V<br>Density: %{z}<extra></extra>",
    )
)

# Bracket lines marking the eye height and eye width
fig.add_shape(
    type="line",
    x0=eye_center,
    x1=eye_center,
    y0=eye_bottom,
    y1=eye_top,
    line={"color": ACCENT, "width": 2, "dash": "dot"},
)
fig.add_shape(
    type="line", x0=eye_start, x1=eye_end, y0=mid_level, y1=mid_level, line={"color": ACCENT, "width": 2, "dash": "dot"}
)

fig.add_annotation(
    x=eye_center,
    y=mid_level,
    text=f"Eye Height: {eye_height:.2f} V<br>Eye Width:  {eye_width:.2f} UI",
    showarrow=False,
    font={"size": 10, "color": ACCENT, "family": "monospace"},
    bgcolor=ELEVATED_BG,
    bordercolor=ACCENT,
    borderwidth=1,
    borderpad=6,
    align="left",
)

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": "eye-diagram-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": TIME, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": np.arange(t_min, t_max + 0.25, 0.5),
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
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
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"l": 80, "r": 60, "t": 60, "b": 65},
)

# Save: landscape 3200x1800
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
