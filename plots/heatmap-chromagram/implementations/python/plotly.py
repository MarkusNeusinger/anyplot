"""anyplot.ai
heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme — Imprint palette chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for colored cells that fill the plot (fields stops)
imprint_seq = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)

# Constants
PITCH_ORDER = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Columns
TIME = "Time (seconds)"  # role: time
PITCH = "Pitch Class"  # role: pitch_class
ENERGY = "Energy"  # role: energy
CHORD = "Chord"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("chroma.csv")
np.random.seed(42)

n_frames = 120
frame_duration = 0.05

# Chord profiles (energy distribution across the 12 pitch classes C..B)
chord_profiles = {
    "C maj": np.array([1.0, 0.05, 0.1, 0.05, 0.8, 0.1, 0.05, 0.7, 0.05, 0.1, 0.05, 0.1]),
    "G maj": np.array([0.1, 0.05, 0.7, 0.05, 0.1, 0.05, 0.05, 1.0, 0.05, 0.1, 0.05, 0.8]),
    "A min": np.array([0.7, 0.05, 0.1, 0.05, 0.8, 0.1, 0.05, 0.1, 0.05, 1.0, 0.05, 0.1]),
    "F maj": np.array([0.8, 0.05, 0.1, 0.05, 0.1, 1.0, 0.05, 0.1, 0.05, 0.7, 0.05, 0.1]),
}
names = list(chord_profiles)
profiles = list(chord_profiles.values())
segment_length = n_frames // len(profiles)
frame_chord = [names[min(t // segment_length, len(names) - 1)] for t in range(n_frames)]

# Chromagram for the progression C -> G -> Am -> F, one noisy frame at a time
frames = np.zeros((12, n_frames))
for t in range(n_frames):
    frames[:, t] = np.clip(chord_profiles[frame_chord[t]] + np.random.normal(0, 0.06, 12), 0, 1.2)

# Smooth transitions between chords
blend_width = 4
for i in range(1, len(profiles)):
    for offset in range(-blend_width, blend_width):
        t = i * segment_length + offset
        alpha = (offset + blend_width) / (2 * blend_width)
        blended = (1 - alpha) * profiles[i - 1] + alpha * profiles[i]
        frames[:, t] = np.clip(blended + np.random.normal(0, 0.04, 12), 0, 1.2)

df = pd.DataFrame(
    {
        TIME: np.tile(np.round(np.arange(n_frames) * frame_duration, 2), 12),
        PITCH: np.repeat(PITCH_ORDER, n_frames),
        ENERGY: frames.ravel(),
        CHORD: np.tile(frame_chord, 12),
    }
)

# Plot
energy = df.pivot_table(index=PITCH, columns=TIME, values=ENERGY, aggfunc="mean").reindex(PITCH_ORDER)
times = energy.columns.to_numpy()
step = times[1] - times[0]

# One entry per chord section, in order of appearance: first and last frame time
sections = df.groupby(CHORD, sort=False)[TIME].agg(["min", "max"])

fig = go.Figure(
    data=go.Heatmap(
        z=energy.to_numpy(),
        x=times,
        y=energy.index.to_list(),
        colorscale=imprint_seq,
        zmin=0,
        zmax=df[ENERGY].max(),
        colorbar={
            "title": {"text": ENERGY, "font": {"size": 12, "color": INK}},
            "tickfont": {"size": 10, "color": INK_SOFT},
            "thickness": 15,
            "len": 0.8,
            "outlinewidth": 0,
        },
        hoverongaps=False,
        hovertemplate="<b>%{y}</b> at %{x}s<br>" + ENERGY + ": %{z:.3f}<extra></extra>",
        xgap=0.5,
        ygap=1,
    )
)

# Chord section labels, bracket line and dotted boundaries (white stays visible on the colored cells)
sep_color = "rgba(255,255,255,0.65)"
for i, (chord, row) in enumerate(sections.iterrows()):
    fig.add_annotation(
        x=(row["min"] + row["max"]) / 2,
        y=1.12,
        yref="paper",
        text=f"<b>{chord}</b>",
        showarrow=False,
        font={"size": 13, "color": INK},
    )
    if i > 0:
        fig.add_shape(
            type="line",
            x0=row["min"] - step / 2,
            x1=row["min"] - step / 2,
            y0=0,
            y1=1,
            yref="paper",
            line={"color": sep_color, "width": 2, "dash": "dot"},
        )

fig.add_shape(
    type="line", x0=times.min(), x1=times.max(), y0=1.04, y1=1.04, yref="paper", line={"color": INK_SOFT, "width": 2.5}
)

# Layout
fig.update_layout(
    autosize=False,
    title={
        "text": "heatmap-chromagram · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
    },
    xaxis={
        "title": {"text": TIME, "font": {"size": 12, "color": INK}, "standoff": 10},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "dtick": 0.5,
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "ticks": "outside",
        "tickcolor": INK_SOFT,
        "ticklen": 5,
    },
    yaxis={
        "title": {"text": PITCH, "font": {"size": 12, "color": INK}, "standoff": 8},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "categoryorder": "array",
        "categoryarray": PITCH_ORDER,
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "ticks": "outside",
        "tickcolor": INK_SOFT,
        "ticklen": 5,
    },
    template="plotly_white",
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    margin={"l": 80, "r": 50, "t": 100, "b": 60},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
