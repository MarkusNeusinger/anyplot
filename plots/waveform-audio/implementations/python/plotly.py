"""anyplot.ai
waveform-audio: Audio Waveform Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import sys


# Prevent self-import: remove this script's own directory from sys.path so that
# "import plotly" resolves to the installed package, not this file.
_here = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _here]

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme-adaptive chrome (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
BLOCK_CYCLES = 2  # each min/max block spans at least this many cycles of the lowest tone
LOWEST_TONE_HZ = 220  # lowest tone expected in the signal

# Columns: set these to your table's column names
TIME = "Time (seconds)"  # role: time
AMPLITUDE = "Amplitude"  # role: amplitude
PHASE = "Phase"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("audio.csv")
np.random.seed(42)
sample_rate = 22050
duration = 1.5
num_samples = int(sample_rate * duration)
time = np.linspace(0, duration, num_samples)

# Synthesize audio: fundamental tone + harmonics with amplitude envelope
fundamental_freq = 220
signal = (
    0.6 * np.sin(2 * np.pi * fundamental_freq * time)
    + 0.25 * np.sin(2 * np.pi * fundamental_freq * 2 * time)
    + 0.1 * np.sin(2 * np.pi * fundamental_freq * 3 * time)
    + 0.05 * np.sin(2 * np.pi * fundamental_freq * 5 * time)
)

# Amplitude envelope: attack-sustain-decay shape
envelope = np.ones_like(time)
attack_end = int(0.1 * num_samples)
decay_start = int(0.7 * num_samples)
envelope[:attack_end] = np.linspace(0, 1, attack_end)
envelope[decay_start:] = np.linspace(1, 0.15, num_samples - decay_start)
phase = np.where(np.arange(num_samples) < attack_end, "Attack", "Sustain")
phase = np.where(np.arange(num_samples) >= decay_start, "Decay", phase)

# Slight tremolo and noise for realism
tremolo = 1.0 + 0.08 * np.sin(2 * np.pi * 5.5 * time)
amplitude = signal * envelope * tremolo
amplitude += np.random.normal(0, 0.02, num_samples)
amplitude = np.clip(amplitude, -1.0, 1.0)

df = pd.DataFrame({TIME: time, AMPLITUDE: amplitude, PHASE: phase})

# Plot
# Min/max envelope over blocks that span whole cycles, so the outline follows the true peaks
rate = 1 / df[TIME].diff().median()
block_size = int(np.ceil(BLOCK_CYCLES * rate / LOWEST_TONE_HZ))
num_blocks = len(df) // block_size
used = num_blocks * block_size
amp_blocks = df[AMPLITUDE].to_numpy()[:used].reshape(num_blocks, block_size)
time_blocks = df[TIME].to_numpy()[:used].reshape(num_blocks, block_size).mean(axis=1)
amp_max = amp_blocks.max(axis=1)
amp_min = amp_blocks.min(axis=1)

# Inner envelope: 70th percentile of absolute amplitude per block (RMS-like energy)
amp_p70 = np.percentile(np.abs(amp_blocks), 70, axis=1)

fig = go.Figure()

# Outer waveform envelope (Imprint brand green fill)
fig.add_trace(
    go.Scatter(
        x=np.concatenate([time_blocks, time_blocks[::-1]]),
        y=np.concatenate([amp_max, amp_min[::-1]]),
        fill="toself",
        fillcolor="rgba(0,158,115,0.18)",
        line={"color": "rgba(0,158,115,0.5)", "width": 0.5},
        name="Peak envelope (min / max)",
        legendgroup="peak-envelope",
        hoverinfo="skip",
    )
)

# Inner envelope for visual depth
fig.add_trace(
    go.Scatter(
        x=np.concatenate([time_blocks, time_blocks[::-1]]),
        y=np.concatenate([amp_p70, -amp_p70[::-1]]),
        fill="toself",
        fillcolor="rgba(0,158,115,0.32)",
        line={"width": 0},
        name="Typical level (70th pct.)",
        hoverinfo="skip",
    )
)

# Peak envelope lines for crisp edge definition
for edge in (amp_max, amp_min):
    fig.add_trace(
        go.Scatter(
            x=time_blocks,
            y=edge,
            mode="lines",
            line={"color": BRAND, "width": 1.2},
            showlegend=False,
            legendgroup="peak-envelope",
            hoverinfo="skip",
        )
    )

# Invisible read-out trace: one tooltip at any height, with the block's time, maximum and minimum
fig.add_trace(
    go.Scatter(
        x=time_blocks,
        y=np.zeros_like(time_blocks),
        mode="lines",
        line={"color": "rgba(0,0,0,0)", "width": 0},
        showlegend=False,
        customdata=np.column_stack([amp_max, amp_min]),
        hovertemplate="Time: %{x:.3f} s, max %{customdata[0]:.2f}, min %{customdata[1]:.2f}<extra></extra>",
    )
)

# Zero reference line
fig.add_hline(y=0, line_dash="solid", line_color=GRID, line_width=1)

# Phase regions: subtle bands, boundary lines and labels, positioned from the phase column
phase_colors = {"Attack": BRAND, "Sustain": INK_MUTED, "Decay": INK_SOFT}
phase_fills = {"Attack": "rgba(0,158,115,0.06)", "Sustain": "rgba(0,0,0,0)", "Decay": "rgba(221,204,119,0.08)"}
amp_limit = max(1.0, df[AMPLITUDE].abs().max()) * 1.12
for i, (name, rows) in enumerate(df.groupby(PHASE, sort=False)):
    start, end = rows[TIME].min(), rows[TIME].max()
    fig.add_vrect(x0=start, x1=end, fillcolor=phase_fills.get(name, "rgba(0,0,0,0)"), line_width=0)
    if i > 0:
        fig.add_vline(x=start, line_dash="dot", line_color=INK_MUTED, line_width=0.8)
    fig.add_annotation(
        x=(start + end) / 2,
        y=amp_limit * 0.93,
        text=str(name).upper(),
        showarrow=False,
        font={"size": 11, "color": phase_colors.get(name, INK_SOFT), "family": "Arial Black, sans-serif"},
    )

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    hovermode="x",
    hoverlabel={
        "bgcolor": "#FFFDF6" if THEME == "light" else "#242420",
        "bordercolor": INK_SOFT,
        "font": {"size": 12, "color": INK},
    },
    title={
        "text": "waveform-audio · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK, "family": "Arial Black, sans-serif"},
        "x": 0.02,
        "xanchor": "left",
        "y": 0.97,
        "yanchor": "top",
    },
    xaxis={
        "title": {"text": TIME, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "zeroline": False,
        "hoverformat": ".3f",
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "ticks": "outside",
        "tickcolor": INK_SOFT,
        "ticklen": 5,
    },
    yaxis={
        "title": {"text": AMPLITUDE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [-amp_limit, amp_limit],
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "zeroline": False,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "ticks": "outside",
        "tickcolor": INK_SOFT,
        "ticklen": 5,
        "dtick": 0.5,
    },
    showlegend=True,
    legend={
        "x": 0.99,
        "y": 0.03,
        "xanchor": "right",
        "yanchor": "bottom",
        "bgcolor": "#FFFDF6" if THEME == "light" else "#242420",
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "tracegroupgap": 0,
        "font": {"size": 10, "color": INK_SOFT},
    },
    margin={"l": 80, "r": 40, "t": 45, "b": 60},
)

# Save: landscape 800 x 450 at scale 4 gives 3200 x 1800 px
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
