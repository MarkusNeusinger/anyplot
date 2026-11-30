"""anyplot.ai
piano-roll-midi: MIDI Piano Roll Visualization
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os
import sys


# Prevent this file from shadowing the plotly package (same-name script workaround)
sys.path = [p for p in sys.path if p != os.path.dirname(os.path.abspath(__file__))]

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint diverging scale for marks, soft (blue) to loud (red), grey midpoint that keeps 3:1 on the page
VEL_SCALE = [[0.0, "#4467A3"], [0.5, "#6B6A63" if THEME == "light" else "#686762"], [1.0, "#AE3030"]]

# Constants
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
BLACK_KEY_INDICES = {1, 3, 6, 8, 10}  # pitch classes of the black piano keys
BEATS_PER_MEASURE = 4
MIN_VIS_WIDTH = 0.12  # shortest drawn note, in beats, so very short notes stay visible
GRID_PAD = 0.3  # how far the row shading and separators reach past the first and last beat
X_PAD = 0.5  # axis margin around the beat range

# Columns: set these to your table's column names
START = "start"  # role: start
DURATION = "duration"  # role: duration
PITCH = "pitch"  # role: pitch
VELOCITY = "velocity"  # role: velocity
CHORD = "chord"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("notes.csv")
# C major chord progression (I-V-vi-IV) with a melody over 4 measures
chord_names = ["C maj", "G maj", "A min", "F maj"]
notes = [
    # (start_beat, duration, midi_pitch, velocity)
    # Measure 1 - C major chord
    (0.0, 2.0, 48, 80),
    (0.0, 2.0, 55, 75),
    (0.0, 2.0, 60, 70),
    (0.0, 2.0, 64, 72),
    (0.0, 0.5, 72, 100),
    (0.5, 0.5, 74, 95),
    (1.0, 1.0, 76, 110),
    (2.0, 2.0, 48, 78),
    (2.0, 2.0, 55, 73),
    (2.0, 2.0, 60, 68),
    (2.0, 2.0, 64, 70),
    (2.0, 0.75, 79, 105),
    (2.75, 0.25, 76, 85),
    (3.0, 1.0, 77, 100),
    # Measure 2 - G major chord
    (4.0, 2.0, 47, 82),
    (4.0, 2.0, 55, 76),
    (4.0, 2.0, 59, 72),
    (4.0, 2.0, 62, 74),
    (4.0, 0.5, 76, 108),
    (4.5, 0.5, 74, 90),
    (5.0, 1.0, 72, 100),
    (6.0, 2.0, 47, 80),
    (6.0, 2.0, 55, 74),
    (6.0, 2.0, 59, 70),
    (6.0, 2.0, 62, 72),
    (6.0, 1.0, 67, 95),
    (7.0, 0.5, 69, 88),
    (7.5, 0.5, 71, 92),
    # Measure 3 - A minor chord
    (8.0, 2.0, 45, 85),
    (8.0, 2.0, 52, 78),
    (8.0, 2.0, 57, 72),
    (8.0, 2.0, 60, 74),
    (8.0, 1.0, 72, 112),
    (9.0, 0.5, 74, 96),
    (9.5, 0.5, 76, 90),
    (10.0, 2.0, 45, 83),
    (10.0, 2.0, 52, 76),
    (10.0, 2.0, 57, 70),
    (10.0, 2.0, 64, 72),
    (10.0, 1.5, 76, 105),
    (11.5, 0.5, 74, 88),
    # Measure 4 - F major chord
    (12.0, 2.0, 53, 88),
    (12.0, 2.0, 57, 80),
    (12.0, 2.0, 60, 74),
    (12.0, 2.0, 65, 76),
    (12.0, 1.0, 72, 115),
    (13.0, 0.5, 71, 92),
    (13.5, 0.5, 69, 85),
    (14.0, 2.0, 53, 86),
    (14.0, 2.0, 57, 78),
    (14.0, 2.0, 60, 72),
    (14.0, 2.0, 65, 74),
    (14.0, 2.0, 72, 120),
]
df = pd.DataFrame(notes, columns=[START, DURATION, PITCH, VELOCITY])
df[CHORD] = [chord_names[int(s // BEATS_PER_MEASURE)] for s in df[START]]

# Plot: reads only df and the constants above
starts = df[START].to_numpy()
durations = df[DURATION].to_numpy()
pitches = df[PITCH].to_numpy()
velocities = df[VELOCITY].to_numpy()

pitch_min = int(np.nanmin(pitches)) - 1
pitch_max = int(np.nanmax(pitches)) + 1
n_measures = int(np.ceil(np.nanmax(starts + durations) / BEATS_PER_MEASURE))
total_beats = n_measures * BEATS_PER_MEASURE

# Melody = the highest pitch at each onset, accompaniment = the rest
is_melody = (df.groupby(START)[PITCH].transform("max") == df[PITCH]).fillna(False).to_numpy(dtype=bool)

# Velocity to color on the Imprint diverging scale
vel_min, vel_max = float(np.nanmin(velocities)), float(np.nanmax(velocities))
vel_norm = (velocities - vel_min) / (vel_max - vel_min)
note_colors = sample_colorscale(VEL_SCALE, list(np.nan_to_num(vel_norm, nan=0.5)))

# Theme-adaptive structural colors
black_key_fill = "rgba(26,26,23,0.07)" if THEME == "light" else "rgba(240,239,232,0.07)"
measure_line = "rgba(26,26,23,0.35)" if THEME == "light" else "rgba(240,239,232,0.35)"
beat_line = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"
pitch_line = "rgba(26,26,23,0.05)" if THEME == "light" else "rgba(240,239,232,0.05)"

fig = go.Figure()

# Black key row shading
for p in range(pitch_min, pitch_max + 1):
    if (p % 12) in BLACK_KEY_INDICES:
        fig.add_shape(
            type="rect",
            x0=-GRID_PAD,
            x1=total_beats + GRID_PAD,
            y0=p - 0.5,
            y1=p + 0.5,
            fillcolor=black_key_fill,
            line={"width": 0},
            layer="below",
        )

# Measure boundary lines
for m in range(n_measures + 1):
    fig.add_shape(
        type="line",
        x0=m * BEATS_PER_MEASURE,
        x1=m * BEATS_PER_MEASURE,
        y0=pitch_min - 0.8,
        y1=pitch_max + 0.8,
        line={"color": measure_line, "width": 2},
        layer="below",
    )

# Beat subdivision grid lines
for b in range(total_beats + 1):
    if b % BEATS_PER_MEASURE != 0:
        fig.add_shape(
            type="line",
            x0=b,
            x1=b,
            y0=pitch_min - 0.8,
            y1=pitch_max + 0.8,
            line={"color": beat_line, "width": 0.75, "dash": "dot"},
            layer="below",
        )

# Horizontal pitch separator lines
for p in range(pitch_min, pitch_max + 2):
    fig.add_shape(
        type="line",
        x0=-GRID_PAD,
        x1=total_beats + GRID_PAD,
        y0=p - 0.5,
        y1=p - 0.5,
        line={"color": pitch_line, "width": 0.5},
        layer="below",
    )

# Measure number labels
for m in range(n_measures):
    fig.add_annotation(
        x=m * BEATS_PER_MEASURE + BEATS_PER_MEASURE / 2,
        y=pitch_max + 1.5,
        text=f"<b>Measure {m + 1}</b>",
        showarrow=False,
        font={"size": 10, "color": INK_MUTED, "family": "Arial"},
        yref="y",
    )

# Chord labels below the roll: the chord of the first note in each measure
for m in range(n_measures):
    in_measure = (starts >= m * BEATS_PER_MEASURE) & (starts < (m + 1) * BEATS_PER_MEASURE)
    if in_measure.any():
        fig.add_annotation(
            x=m * BEATS_PER_MEASURE + BEATS_PER_MEASURE / 2,
            y=pitch_min - 1.8,
            text=f"<i>{df[CHORD][in_measure].iloc[0]}</i>",
            showarrow=False,
            font={"size": 10, "color": INK_MUTED, "family": "Arial"},
            yref="y",
        )

# Note rectangles: melody notes taller and more opaque for visual hierarchy
for i in range(len(df)):
    vis_dur = np.fmax(durations[i], MIN_VIS_WIDTH)
    height = 0.42 if is_melody[i] else 0.32
    opacity = 0.95 if is_melody[i] else 0.72
    border_w = 2.0 if is_melody[i] else 1.0
    border_col = "rgba(255,255,255,0.9)" if is_melody[i] else "rgba(255,255,255,0.6)"
    fig.add_shape(
        type="rect",
        x0=starts[i],
        x1=starts[i] + vis_dur,
        y0=pitches[i] - height,
        y1=pitches[i] + height,
        fillcolor=note_colors[i],
        line={"color": border_col, "width": border_w},
        layer="above",
        opacity=opacity,
    )

# Invisible scatter: hover tooltips + colorbar
hover_labels = [
    f"{'♪ ' if is_melody[i] else ''}{NOTE_NAMES[int(p) % 12]}{int(p) // 12 - 1}"
    f"<br>Beat: {s:.1f}<br>Duration: {d:.2g} beats<br>Velocity: {v}"
    f"<br>{'Melody' if is_melody[i] else 'Accompaniment'}"
    for i, (s, d, p, v) in enumerate(zip(starts, durations, pitches, velocities, strict=True))
]
fig.add_trace(
    go.Scatter(
        x=starts + durations / 2,
        y=pitches,
        mode="markers",
        marker={
            "size": 1,
            "opacity": 0,
            "color": velocities,
            "colorscale": VEL_SCALE,
            "colorbar": {
                "title": {"text": "Velocity", "font": {"size": 10, "color": INK}},
                "tickfont": {"size": 10, "color": INK_SOFT},
                "tickvals": [vel_min, vel_max],
                "ticktext": [f"{int(vel_min)} soft", f"{int(vel_max)} loud"],
                "thickness": 18,
                "len": 0.55,
                "outlinewidth": 0,
                "y": 0.5,
                "bgcolor": ELEVATED_BG,
                "bordercolor": INK_SOFT,
                "borderwidth": 1,
            },
            "cmin": vel_min,
            "cmax": vel_max,
        },
        text=hover_labels,
        hoverinfo="text",
        showlegend=False,
    )
)

# Y-axis: every other white key to avoid crowding at half-step pairs
pitch_range = list(range(pitch_min, pitch_max + 1))
white_keys = [p for p in pitch_range if (p % 12) not in BLACK_KEY_INDICES]
display_pitches = white_keys[::2]
display_labels = [f"{NOTE_NAMES[p % 12]}{p // 12 - 1}" for p in display_pitches]

# X-axis: measure.beat labels
beat_ticks = list(range(total_beats + 1))
beat_labels = [f"M{b // BEATS_PER_MEASURE + 1}.{b % BEATS_PER_MEASURE + 1}" for b in beat_ticks]

title_text = "piano-roll-midi · python · plotly · anyplot.ai"
title_n = len(title_text)
title_fontsize = round(16 * 67 / title_n) if title_n > 67 else 16

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": title_text,
        "font": {"size": title_fontsize, "family": "Arial, sans-serif", "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": "Beat Position (Measure.Beat)", "font": {"size": 12, "color": INK}},
        "tickvals": beat_ticks,
        "ticktext": beat_labels,
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [-X_PAD, total_beats + X_PAD],
        "showgrid": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": "Pitch (MIDI Note Name)", "font": {"size": 12, "color": INK}},
        "tickvals": display_pitches,
        "ticktext": display_labels,
        "tickfont": {"size": 10, "color": INK_SOFT},
        "range": [pitch_min - 2.5, pitch_max + 2.2],
        "showgrid": False,
        "zeroline": False,
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"family": "Arial, Helvetica, sans-serif", "color": INK},
    margin={"l": 80, "r": 110, "t": 80, "b": 90},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
